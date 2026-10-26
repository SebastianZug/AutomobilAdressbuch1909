"""
Ortsnamen bereinigen und dem Gemeindeverzeichnis 1910 zuordnen.

Ablauf (siehe run):
    1. Hoheitsgebiet aus dem Kennzeichen bestimmen (Land, bei Preußen Provinz,
       sonst Regierungsbezirk/Kreishauptmannschaft/Oberämter). Einträge, deren
       Buchseite nicht zum Kennzeichen passt, werden über die Seite korrigiert.
    2. Ortsnamen normalisieren (historische Schreibweisen, Abkürzungen, Präfixe),
       bestätigte Schreibfehler korrigieren, eingemeindete Vororte auflösen.
    3. Abgleich mit dem Gemeindeverzeichnis 1910 - nur innerhalb des Gebiets.

Das erklärende Notebook ist notebooks/A_PreprocessData/A08_preprocess_Orte.ipynb.
"""

import re
from collections import defaultdict
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# Regeln für die Normalisierung
# ---------------------------------------------------------------------------

HISTORISCHE_SCHREIBWEISEN = {
    # C → K Schreibweisen
    'Cöln': 'Köln',
    'Crefeld': 'Krefeld',
    'Cöpenick': 'Köpenick',
    'Cölleda': 'Kölleda',
    'Cönnern': 'Könnern',
    'Coblenz': 'Koblenz',
    'Cassel': 'Kassel',
    # K → C (umgekehrt, wenn GV die C-Schreibweise hat)
    'Kottbus': 'Cottbus',
    'Koburg': 'Coburg',
    # Sonstige Schreibvarianten
    'Kolmar': 'Colmar',
    'Neuß': 'Neuss',
}

ABKUERZUNGEN_AUFLOESUNG = {
    'Frankfurt a. M.': 'Frankfurt am Main',
    'Frankfurt a.M.': 'Frankfurt am Main',
    'Frankfurt a. O.': 'Frankfurt an der Oder',
    'Frankfurt a.O.': 'Frankfurt an der Oder',
    'Mülheim a. Rh.': 'Mülheim am Rhein',
    'Mülheim a.Rh.': 'Mülheim am Rhein',
    'Mülheim a. R.': 'Mülheim am Rhein',
    'Mülheim a. d. R.': 'Mülheim an der Ruhr',
    'Mülheim a.d.R.': 'Mülheim an der Ruhr',
    'Mülheim a. d. Ruhr': 'Mülheim an der Ruhr',
    'Plauen i. V.': 'Plauen',
    'Plauen i.V.': 'Plauen',
    'Reichenbach i. V.': 'Reichenbach',
    'Reichenbach i.V.': 'Reichenbach',
    'Auerbach i. V.': 'Auerbach',
    'Auerbach i.V.': 'Auerbach',
    'Mühlhausen i. Th.': 'Mühlhausen',
    'Mühlhausen i.Th.': 'Mühlhausen',
    'Naumburg a. S.': 'Naumburg an der Saale',
    'Naumburg a.S.': 'Naumburg an der Saale',
    'Halle a. S.': 'Halle (Saale)',
    'Halle a.S.': 'Halle (Saale)',
    'Höchst a. M.': 'Höchst am Main',
    'Höchst a.M.': 'Höchst am Main',
    'Mülh.': 'Mülhausen',  # Elsass
}

# Präfixe die entfernt werden sollen
PRAEFIX_ENTFERNEN = ['Stadt ', 'Provinz ', 'Kreis ', 'Amt ', 'Bezirk ']

# Stadtpräfixe -> separate Gemeinden im GV
STADTPRAEFIX_MAPPING = {
    'Berlin-Schöneberg': 'Schöneberg',
    'Berlin-Rixdorf': 'Rixdorf',
    'Berlin-Charlottenburg': 'Charlottenburg',
    'Berlin-Wilmersdorf': 'Wilmersdorf',
    'Berlin-Steglitz': 'Steglitz',
    'Berlin-Friedenau': 'Friedenau',
    'Berlin-Lichtenberg': 'Lichtenberg',
    'Berlin-Pankow': 'Pankow',
    'Berlin-Weißensee': 'Weißensee',
    'Berlin-Reinickendorf': 'Reinickendorf',
}

# Bindestrich → Leerzeichen (GV verwendet oft Leerzeichen)
BINDESTRICH_LEERZEICHEN = {
    'Groß-Lichterfelde': 'Groß Lichterfelde',
    'Klein-Glienicke': 'Klein Glienicke',
    'Mönchen-Gladbach': 'München Gladbach',
    'M.-Gladbach': 'München Gladbach',
}

# Großstädte, die bis 1910 zahlreiche Vororte eingemeindet hatten
GROSSSTAEDTE_MIT_EINGEMEINDUNGEN = [
    # Preußen
    'Berlin', 'Köln', 'Düsseldorf', 'Essen', 'Duisburg', 'Dortmund',
    'Hannover', 'Magdeburg', 'Stettin', 'Königsberg', 'Breslau',
    'Frankfurt', 'Wiesbaden', 'Kiel', 'Altona', 'Elberfeld', 'Barmen',
    'Bochum', 'Gelsenkirchen', 'Krefeld', 'Aachen', 'Mülheim',
    # Sachsen
    'Leipzig', 'Dresden', 'Chemnitz', 'Plauen', 'Zwickau',
    # Bayern
    'München', 'Nürnberg', 'Augsburg', 'Würzburg',
    # Württemberg
    'Stuttgart', 'Ulm',
    # Baden
    'Mannheim', 'Karlsruhe', 'Freiburg',
    # Hessen
    'Darmstadt', 'Mainz', 'Offenbach',
    # Weitere
    'Hamburg', 'Bremen', 'Lübeck', 'Straßburg', 'Metz',
]

# Bekannte Vororte, die nicht dem Muster "Stadt-Ortsteil" folgen
VORORT_MAPPINGS = {
    # Leipzig - eingemeindete Vororte (1889-1891)
    'Gohlis': ('Leipzig', 'Gohlis'),
    'Reudnitz': ('Leipzig', 'Reudnitz'),
    'Eutritzsch': ('Leipzig', 'Eutritzsch'),
    'Lindenau': ('Leipzig', 'Lindenau'),
    'Plagwitz': ('Leipzig', 'Plagwitz'),
    'Connewitz': ('Leipzig', 'Connewitz'),
    'Volkmarsdorf': ('Leipzig', 'Volkmarsdorf'),
    'Sellerhausen': ('Leipzig', 'Sellerhausen'),
    'Schleußig': ('Leipzig', 'Schleußig'),
    # Berlin - Vororte (vor Groß-Berlin 1920)
    'Oberschönweide': ('Berlin', 'Oberschönweide'),
    'Niederschönweide': ('Berlin', 'Niederschönweide'),
    'Tempelhof': ('Berlin', 'Tempelhof'),
    'Neukölln': ('Berlin', 'Neukölln'),
    # Köln
    'Kalk': ('Köln', 'Kalk'),
    'Deutz': ('Köln', 'Deutz'),
    'Mülheim': ('Köln', 'Mülheim'),  # Köln-Mülheim, nicht Mülheim/Ruhr
    # Stuttgart
    'Cannstatt': ('Stuttgart', 'Cannstatt'),
    'Untertürkheim': ('Stuttgart', 'Untertürkheim'),
    'Feuerbach': ('Stuttgart', 'Feuerbach'),
}

KREIS_PRAEFIXE = ['Stadt ', 'Provinz ', 'Kreis ', 'Amt ', 'Bezirk ',
                  'Regierungsbezirk ', 'Reg.-Bez. ', 'Reg.- ']
VERWALTUNGS_BEZEICHNUNGEN = ["Stadt", "Provinz", "Bezirk", "Kreis", "Amt", "L.R.A.B.", "OAB."]


# ---------------------------------------------------------------------------
# Schritt 1: Hoheitsgebiet aus dem Kennzeichen
# ---------------------------------------------------------------------------

def load_gebiete(path: Path) -> pd.DataFrame:
    """Lädt data/reference/kennzeichen/kennzeichen_1909.csv, indiziert nach Kennzeichen."""
    gebiete = pd.read_csv(path, sep="\t", dtype=str, keep_default_na=False)
    gebiete["seite_von"] = gebiete["seite_von"].astype(int)
    gebiete["seite_bis"] = gebiete["seite_bis"].astype(int)
    return gebiete.set_index("kennzeichen")


def kennzeichen_nach_seite(seite: int, gebiete: pd.DataFrame) -> list:
    """Alle Kennzeichen, deren Seitenbereich im Buch die Seite enthält."""
    passend = (gebiete["seite_von"] <= seite) & (seite <= gebiete["seite_bis"])
    return list(gebiete.index[passend])


def gebiet_bestimmen(kennzeichen: str, seite: int, gebiete: pd.DataFrame) -> tuple:
    """
    Ordnet einem Eintrag sein Kennzeichen-Gebiet zu.

    Liegt die Seite außerhalb des Bereichs des Kennzeichens und passt genau ein
    anderes Kennzeichen zur Seite, gilt das Kennzeichen als Erfassungsfehler
    (z.B. "VI B" statt "IV B") und wird ersetzt.

    Returns:
        tuple: (kennzeichen, wurde_korrigiert)
    """
    if kennzeichen in gebiete.index:
        g = gebiete.loc[kennzeichen]
        if g["seite_von"] <= seite <= g["seite_bis"]:
            return kennzeichen, False
    kandidaten = kennzeichen_nach_seite(seite, gebiete)
    if len(kandidaten) == 1:
        return kandidaten[0], True
    return kennzeichen, False


def staat_name(gebiet: pd.Series) -> str:
    """'Königreich Sachsen', 'Großherzogtum Sachsen', 'Königreich Preußen', ..."""
    return f"{gebiet['gv_staatsform']} {gebiet['gv_land']}"


# ---------------------------------------------------------------------------
# Schritt 2: Ortsnamen normalisieren
# ---------------------------------------------------------------------------

def normalize_ortname(name) -> tuple:
    """
    Normalisiert einen Ortsnamen für den Abgleich mit dem Gemeindeverzeichnis.

    Returns:
        tuple: (normalisierter_name, wurde_geaendert, aenderungstyp)
    """
    if pd.isna(name) or name == '-':
        return name, False, None

    original = str(name).strip()
    result = original
    change_type = None

    # 1. Direkte Mappings prüfen (höchste Priorität)
    if result in HISTORISCHE_SCHREIBWEISEN:
        result = HISTORISCHE_SCHREIBWEISEN[result]
        change_type = 'historische_schreibweise'
    elif result in ABKUERZUNGEN_AUFLOESUNG:
        result = ABKUERZUNGEN_AUFLOESUNG[result]
        change_type = 'abkuerzung'
    elif result in STADTPRAEFIX_MAPPING:
        result = STADTPRAEFIX_MAPPING[result]
        change_type = 'stadtpraefix'
    elif result in BINDESTRICH_LEERZEICHEN:
        result = BINDESTRICH_LEERZEICHEN[result]
        change_type = 'bindestrich'

    # 2. Präfixe entfernen (wenn noch keine Änderung)
    if change_type is None:
        for prefix in PRAEFIX_ENTFERNEN:
            if result.startswith(prefix):
                result = result[len(prefix):]
                change_type = 'praefix_entfernt'
                break

    # 3. Trailing Punkt/Leerzeichen entfernen
    result = result.rstrip('. ')
    if result != original and change_type is None:
        change_type = 'trailing_bereinigt'

    changed = result != original
    return result, changed, change_type if changed else None


def load_schreibfehler(path: Path) -> dict:
    """Bestätigte Schreibfehler-Korrekturen (original -> korrigiert)."""
    if not path.exists():
        return {}
    df = pd.read_csv(path, sep='\t')
    df = df[df['bestaetigt'] == True]  # noqa: E712 - Spalte enthält auch NaN
    return dict(zip(df['original'], df['korrigiert']))


def detect_eingemeindung(ort, kreis=None) -> tuple:
    """
    Erkennt ob ein Ort ein eingemeindeter Vorort ist.

    Returns:
        tuple: (hauptstadt, ortsteil) oder (None, None) wenn kein Vorort
    """
    if pd.isna(ort) or ort == '-':
        return None, None

    ort = str(ort).strip()

    # 1. Muster "Großstadt-Ortsteil" (z.B. "Leipzig-Gohlis")
    for stadt in GROSSSTAEDTE_MIT_EINGEMEINDUNGEN:
        if ort.startswith(f'{stadt}-'):
            ortsteil = ort[len(stadt) + 1:].strip()
            if ortsteil:
                return stadt, ortsteil

    # 2. Spezielle Vorort-Mappings
    if ort in VORORT_MAPPINGS:
        mapped_stadt, mapped_ortsteil = VORORT_MAPPINGS[ort]

        # Wenn Kreis-Info zur Stadt passt, Mapping anwenden
        if kreis and not pd.isna(kreis):
            kreis_lower = str(kreis).lower()
            stadt_lower = mapped_stadt.lower()
            if stadt_lower in kreis_lower or kreis_lower in stadt_lower:
                return mapped_stadt, mapped_ortsteil

        # Ohne passende Kreis-Info nur für eindeutige Fälle
        if mapped_stadt in ('Leipzig', 'Stuttgart'):
            return mapped_stadt, mapped_ortsteil

    return None, None


def normalize_kreis(kreis) -> str:
    """Normalisiert Kreis-Bezeichnungen für den Vergleich ('Bezirk Adelsheim' -> 'Adelsheim')."""
    if pd.isna(kreis) or kreis == '-':
        return ''

    s = str(kreis).strip()
    for prefix in KREIS_PRAEFIXE:
        if s.startswith(prefix):
            s = s[len(prefix):]
    for suffix in [' Land', ' Stadt']:
        if s.endswith(suffix):
            s = s[:-len(suffix)]
    return s.strip()


# ---------------------------------------------------------------------------
# Schritt 3: Abgleich mit dem Gemeindeverzeichnis 1910
# ---------------------------------------------------------------------------

# Namenszusätze im GV, unter denen der Ort im Adressbuch meist ohne Zusatz steht
# ("Linden in Hannover", "Reichenbach (Oberlausitz)", "Syke, Flecken")
GV_NAMENSZUSATZ = re.compile(r'^(.+?)(?: in | an der | am | bei | vor der | \(|, (?:Stadt|Flecken|Städtel)$)')


def gv_kurzname(name: str):
    """Name ohne Zusatz, oder None wenn kein Zusatz vorhanden."""
    m = GV_NAMENSZUSATZ.match(name)
    return m.group(1).strip() if m else None


def build_gv_index(df_gv: pd.DataFrame) -> dict:
    """
    Gemeindename -> Liste aller Einträge im Gemeindeverzeichnis.

    Einträge mit Namenszusatz stehen zusätzlich unter dem Kurznamen,
    damit "Linden" auch "Linden in Hannover" findet.
    """
    gv_index = defaultdict(list)
    for row in df_gv.rename(columns={'Einwohner 1910': 'Einwohner'}).itertuples(index=False):
        name = str(row.Gemeindename).strip() if pd.notna(row.Gemeindename) else ''
        if not name:
            continue
        kurz = gv_kurzname(name)
        for key in [name] + ([kurz] if kurz else []):
            gv_index[key].append({
                'name': name,
                'staatsform': row.Staatsform,
                'land': row.Land,
                'provinz': row.Provinz,
                'bezirk': row.Bezirk,
                'kreisname': row.Kreisname,
                'kreisart': row.Kreisart,
                'gemeindeart': row.Gemeindeart,
                'einwohner': row.Einwohner,
            })
    return gv_index


def im_gebiet(entry: dict, gebiet: pd.Series) -> bool:
    """Liegt ein GV-Eintrag im Hoheitsgebiet eines Kennzeichens?"""
    if entry['staatsform'] != gebiet['gv_staatsform'] or entry['land'] != gebiet['gv_land']:
        return False
    if gebiet['gv_provinz'] and entry['provinz'] != gebiet['gv_provinz']:
        return False
    if gebiet['gv_bezirk'] and entry['bezirk'] != gebiet['gv_bezirk']:
        return False
    if gebiet['gv_kreise'] and entry['kreisname'] not in gebiet['gv_kreise'].split('|'):
        return False
    if gebiet['gv_kreisart'] and entry['kreisart'] != gebiet['gv_kreisart']:
        return False
    return True


def _kreis_kontext(entries: list, kreis_norm: str) -> tuple:
    """
    Wählt per Kreisangabe aus mehreren Einträgen (exakt vor Bezirk vor Teilmatch).
    Passen mehrere gleich gut, gewinnt die größte Gemeinde.
    """
    if not kreis_norm:
        return None, None
    k = kreis_norm.lower()
    for quality, test in [
        ('kreis_match', lambda e: k == normalize_kreis(e['kreisname']).lower()),
        ('bezirk_match', lambda e: k == normalize_kreis(e['bezirk']).lower()),
        ('kreis_teilmatch', lambda e: k in normalize_kreis(e['kreisname']).lower()
                                      or normalize_kreis(e['kreisname']).lower() in k),
    ]:
        treffer = [e for e in entries if test(e)]
        if treffer:
            return quality, _groesste(treffer)
    return None, None


# Zusatz im Adressbuch: "Winsen a. L", "Stolp i. Pomm", "Neustadt a. Hdt", "Landsberg a/W"
AAB_ZUSATZ = re.compile(r'^(.+?)\s+(a\.|i\.|a/)\s*([A-ZÄÖÜ][a-zäöü]*)\.?$')
# Präposition im Adressbuch -> passende Präpositionen im Gemeindeverzeichnis
PRAEPOSITIONEN = {'a.': r'(?:an der|am|an)', 'a/': r'(?:an der|am|an)', 'i.': r'(?:in der|in|im)'}


def aab_zusatz(ort: str) -> tuple:
    """('Winsen a. L') -> ('Winsen', 'a.', 'L'); ohne Zusatz (None, None, None)."""
    m = AAB_ZUSATZ.match(ort)
    return (m.group(1).strip(), m.group(2), m.group(3)) if m else (None, None, None)


def namensvarianten(ort: str) -> list:
    """
    Alternative Schreibweisen, die nur probiert werden, wenn der Name im Gebiet fehlt:
    C/K am Wortanfang ('Köthen' -> 'Cöthen'), Oe/Ö ('Oederan' -> 'Öderan'),
    Bindestrich nach Neu/Alt/Groß/Klein ('Neu-Ruppin' -> 'Neuruppin', 'Neu Ruppin')
    und Name ohne Zusatz ('Winsen a. L' -> 'Winsen').
    """
    varianten = []
    if ort[:1] == 'K':
        varianten.append('C' + ort[1:])
    if ort[:1] == 'C':
        varianten.append('K' + ort[1:])
    for alt, neu in [('Oe', 'Ö'), ('Ue', 'Ü'), ('Ae', 'Ä')]:
        if ort.startswith(alt):
            varianten.append(neu + ort[2:])
    m = re.match(r'^(Neu|Alt|Groß|Klein)-(.+)$', ort)
    if m:
        varianten += [m.group(1) + m.group(2).lower(), f'{m.group(1)} {m.group(2)}']
    basis, _, _ = aab_zusatz(ort)
    if basis:
        varianten.append(basis)
    return [v for v in dict.fromkeys(varianten) if v != ort]


def zusatz_staerke(gv_name: str, ort: str) -> int:
    """
    Wie gut passt ein GV-Name zum Zusatz im Adressbuch?
    'Steinau a. O':  'Steinau an der Oder' -> 3, 'Steinau (Oder)' -> 2,
                     'Steinau (Oberschlesien)' -> 2, 'Steinau' -> 0.
    Ohne Zusatz im Adressbuch gilt jeder Name (1).
    """
    basis, praep, hinweis = aab_zusatz(ort)
    if not basis:
        return 1
    rest = gv_name[len(basis):]
    if re.match(rf'^\s+{PRAEPOSITIONEN[praep]}\s+{hinweis}', rest):
        return 3
    if re.match(rf'^\s*\(\s*{hinweis}', rest):
        return 2
    return 1 if re.search(rf'\b{hinweis}', rest) else 0


def _groesste(entries: list) -> dict:
    return max(entries, key=lambda e: e['einwohner'] if pd.notna(e['einwohner']) else 0)


def match_gv(ort, kreis_norm: str, gebiet, gv_index: dict) -> tuple:
    """
    Sucht einen Ort im Gemeindeverzeichnis, bevorzugt im Hoheitsgebiet des Kennzeichens.

    Returns:
        tuple: (match_qualitaet, gv_eintrag oder None)

    match_qualitaet:
        leer               kein Wohnort angegeben
        nicht_gefunden     Name nicht im GV
        exakt              Name im ganzen Reich nur einmal, und im Gebiet
        gebiet_eindeutig   mehrfach im Reich, aber nur einmal im Gebiet
        kreis_match / bezirk_match / kreis_teilmatch
                           im Gebiet mehrfach, per Kreisangabe gewählt
        groesste_gemeinde  im Gebiet mehrfach, größte gewählt (unsicher)
        schreibvariante    erst über andere Schreibweise im Gebiet gefunden
                           ('Köthen' -> 'Cöthen', 'Winsen a. L' -> 'Winsen an der Luhe')
        ausserhalb_gebiet  Name existiert, aber nicht im Gebiet (Wohnort außerhalb,
                           Namensvariante oder Fehler) - Wahl wie bisher reichsweit
    """
    if pd.isna(ort) or ort in ('-', ''):
        return 'leer', None

    ort = str(ort).strip()
    entries = gv_index.get(ort, [])
    innen = [e for e in entries if gebiet is not None and im_gebiet(e, gebiet)]

    if len(innen) == 1:
        return ('exakt' if len(entries) == 1 else 'gebiet_eindeutig'), innen[0]
    if len(innen) > 1:
        quality, entry = _kreis_kontext(innen, kreis_norm)
        return (quality, entry) if entry else ('groesste_gemeinde', _groesste(innen))

    # Im Gebiet nichts gefunden: andere Schreibweise versuchen - aber nur im Gebiet
    if gebiet is not None:
        for variante in namensvarianten(ort):
            treffer = [e for e in gv_index.get(variante, []) if im_gebiet(e, gebiet)]
            staerke = {id(e): zusatz_staerke(e['name'], ort) for e in treffer}
            beste = max(staerke.values(), default=0)
            treffer = [e for e in treffer if beste > 0 and staerke[id(e)] == beste]
            if treffer:
                _, entry = _kreis_kontext(treffer, kreis_norm)
                return 'schreibvariante', entry or _groesste(treffer)

    if not entries:
        return 'nicht_gefunden', None
    _, entry = _kreis_kontext(entries, kreis_norm)
    return 'ausserhalb_gebiet', entry or _groesste(entries)


# ---------------------------------------------------------------------------
# Pipeline-Schritt
# ---------------------------------------------------------------------------

OUTPUT_COLUMNS = [
    'idx',
    'Wohnort',
    'Wohnort_korrigiert',
    'Kreis_Stadt',
    '_Ortsteil',
    '_Ort_Adaption',
    '_Ort_Korrektur_Typ',
    'Staat_1909',
    'Provinz_1909',
    '_Gebiet_Kennzeichen',
    '_Gebiet_Seitenkorrektur',
    '_GV_Match_Qualitaet',
    '_GV_Land',
    '_GV_Provinz',
    '_GV_Bezirk',
    '_GV_Kreisname',
    '_GV_Gemeindename',
    '_GV_Gemeindeart',
    '_GV_Einwohner',
]


def preprocess_orte(df: pd.DataFrame, df_gv: pd.DataFrame, gebiete: pd.DataFrame,
                    schreibfehler: dict) -> pd.DataFrame:
    """Wendet alle drei Schritte auf den reindexierten Datensatz an."""
    df = df.copy()

    # Schritt 1: Gebiet
    zuordnung = [gebiet_bestimmen(kz, int(s), gebiete)
                 for kz, s in zip(df['_Kfz_Bezirk_Original'], df['Seite'])]
    df['_Gebiet_Kennzeichen'] = [kz for kz, _ in zuordnung]
    df['_Gebiet_Seitenkorrektur'] = [korr for _, korr in zuordnung]
    bekannt = df['_Gebiet_Kennzeichen'].isin(gebiete.index)
    df['Staat_1909'] = df['_Gebiet_Kennzeichen'].map(
        {kz: staat_name(g) for kz, g in gebiete.iterrows()}).where(bekannt)
    provinz = df['_Gebiet_Kennzeichen'].map(gebiete['gv_provinz'])
    df['Provinz_1909'] = provinz.where(provinz != '')

    # Schritt 2: Normalisierung, Schreibfehler, Eingemeindungen
    norm = df['Wohnort'].map(normalize_ortname)
    df['Wohnort_korrigiert'] = [n for n, _, _ in norm]
    df['_Ort_Adaption'] = [c for _, c, _ in norm]
    df['_Ort_Korrektur_Typ'] = [t for _, _, t in norm]

    fehler = df['Wohnort_korrigiert'].isin(schreibfehler)
    df.loc[fehler, 'Wohnort_korrigiert'] = df.loc[fehler, 'Wohnort_korrigiert'].map(schreibfehler)
    df.loc[fehler, '_Ort_Adaption'] = True
    df.loc[fehler & df['_Ort_Korrektur_Typ'].isna(), '_Ort_Korrektur_Typ'] = 'schreibfehler'

    eingemeindet = [detect_eingemeindung(o, k) for o, k in zip(df['Wohnort_korrigiert'], df['Kreis_Stadt'])]
    df['_Ortsteil'] = [teil for _, teil in eingemeindet]
    treffer = df['_Ortsteil'].notna()
    df.loc[treffer, 'Wohnort_korrigiert'] = [stadt for stadt, _ in eingemeindet if stadt]
    df.loc[treffer, '_Ort_Adaption'] = True
    df.loc[treffer, '_Ort_Korrektur_Typ'] = 'eingemeindung'

    # Schritt 3: Gemeindeverzeichnis - je eindeutiger Kombination nur einmal
    gv_index = build_gv_index(df_gv)
    df['_Kreis_norm'] = df['Kreis_Stadt'].map(normalize_kreis)
    keys = ['Wohnort_korrigiert', '_Kreis_norm', '_Gebiet_Kennzeichen']
    combos = df[keys].drop_duplicates()
    results = {}
    for ort, kreis_norm, kz in combos.itertuples(index=False):
        gebiet = gebiete.loc[kz] if kz in gebiete.index else None
        results[(ort, kreis_norm, kz)] = match_gv(ort, kreis_norm, gebiet, gv_index)
    matched = [results[k] for k in zip(*(df[c] for c in keys))]
    df['_GV_Match_Qualitaet'] = [q for q, _ in matched]
    for col, field in [('_GV_Land', 'land'), ('_GV_Provinz', 'provinz'), ('_GV_Bezirk', 'bezirk'),
                       ('_GV_Kreisname', 'kreisname'), ('_GV_Gemeindename', 'name'),
                       ('_GV_Gemeindeart', 'gemeindeart'),
                       ('_GV_Einwohner', 'einwohner')]:
        df[col] = [e[field] if e else None for _, e in matched]

    # Kreis-Feld bereinigen (Verwaltungspräfixe entfernen)
    for vwbz in VERWALTUNGS_BEZEICHNUNGEN:
        df['Kreis_Stadt'] = df['Kreis_Stadt'].str.replace(f'^{vwbz} ', '', regex=True).str.strip()

    return df[OUTPUT_COLUMNS]


def run(config: dict) -> pd.DataFrame:
    """Pipeline-Schritt: liest aab_reindexed, schreibt aab_orte."""
    from config_loader import get_path, get_csv_settings

    sep = get_csv_settings(config)["separator"]
    root = config["_project_root"]
    df = pd.read_csv(get_path(config, "processed", "aab_reindexed"), sep=sep)
    df_gv = pd.read_excel(get_path(config, "raw", "gemeindeverzeichnis_1910"))
    gebiete = load_gebiete(get_path(config, "reference", "kennzeichen_gebiete"))
    schreibfehler = load_schreibfehler(root / "data/reference/orte/schreibfehler.csv")

    result = preprocess_orte(df, df_gv, gebiete, schreibfehler)
    result.to_csv(get_path(config, "processed", "aab_orte"), sep=sep, index=False)

    print(f"      Seitenkorrekturen Kennzeichen: {result['_Gebiet_Seitenkorrektur'].sum()}")
    for quality, n in result['_GV_Match_Qualitaet'].value_counts().items():
        print(f"      {quality:20} {n:6,}")
    return result
