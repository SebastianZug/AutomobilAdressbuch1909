"""
Ortsnamen bereinigen und dem Gemeindeverzeichnis 1910 zuordnen.

Ablauf (siehe run):
    1. Hoheitsgebiet aus dem Kennzeichen bestimmen (Land, bei Preußen Provinz,
       sonst Regierungsbezirk/Kreishauptmannschaft/Oberämter). Einträge, deren
       Buchseite nicht zum Kennzeichen passt, werden über die Seite korrigiert.
    2. Ortsnamen normalisieren (historische Schreibweisen, Abkürzungen, Präfixe),
       bestätigte Schreibfehler korrigieren, eingemeindete Vororte auflösen.
    3. Abgleich mit dem Gemeindeverzeichnis 1910 - nur innerhalb des Gebiets.

Das erklärende Notebook ist notebooks/A_PreprocessData/A03a_Ortsnamen_zuordnen.ipynb.
"""

import difflib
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

# Das Buch nennt in diesen Abschnitten nur die Straße, die Stadt steht in der Überschrift. Beim Erfassen wurde daraus 'Berlin'
ABSCHNITT_STATT_BERLIN = {
    'Stadt Charlottenburg': 'Charlottenburg',
    'Stadt Berlin-Schöneberg': 'Schöneberg',
    'Stadt Berlin-Rixdorf': 'Rixdorf',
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

# Eingemeindete Vororte ohne Stadt im Namen, 'Stadt-Ortsteil' löst stadtteil_finden auf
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
    # Köln
    'Kalk': ('Köln', 'Kalk'),
    'Deutz': ('Köln', 'Deutz'),
    # Stuttgart
    'Cannstatt': ('Stuttgart', 'Cannstatt'),
    'Untertürkheim': ('Stuttgart', 'Untertürkheim'),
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


def stadtteil_finden(ort: str, kreis_norm: str, gebiet: pd.Series, gv_index: dict):
    """
    Löst 'Stadt-Teil' über das Gemeindeverzeichnis auf, 'Küstrin-Altst' gehört zu Küstrin.

    Die Stadt muss im Gebiet des Kennzeichens liegen. Steht der Teil im selben Kreis als eigene Gemeinde,
    gilt diese: Leubnitz war 1910 keine Eingemeindung von Werdau.

    Returns:
        tuple: (gv_eintrag, ortsteil), ortsteil ist bei einer eigenen Gemeinde None; None ohne Stadt
    """
    stadt, trenner, teil = ort.partition('-')
    stadt, teil = stadt.strip(), teil.strip()
    if not trenner or not teil:
        return None
    staedte = [e for e in gv_index.get(stadt, []) if im_gebiet(e, gebiet) and e['gemeindeart'] == 'Stadt']
    if not staedte:
        return None
    _, entry = _kreis_kontext(staedte, kreis_norm)
    entry = entry or _groesste(staedte)
    eigene = [e for e in gv_index.get(teil, []) if e['kreisname'] == entry['kreisname']]
    return (_groesste(eigene), None) if eigene else (entry, teil)


def ort_aus_abschnitt(ort, abschnitt):
    """'Berlin' im Abschnitt 'Stadt Charlottenburg' ist Charlottenburg, die Überschrift des Buchs gilt."""
    return ABSCHNITT_STATT_BERLIN.get(abschnitt, ort) if ort == 'Berlin' else ort


def normalize_kreis(kreis) -> str:
    """
    Normalisiert Kreis-Bezeichnungen für den Vergleich ('Bezirk Adelsheim' -> 'Adelsheim').

    Eine Kreishauptmannschaft ist ein ganzer Bezirk, das Kennzeichen sagt das schon. Als Kreis gelesen
    gewänne das Dorf Auerbach im Kreis Zwickau gegen die Stadt Auerbach im Vogtland.
    """
    if pd.isna(kreis) or kreis == '-':
        return ''

    s = str(kreis).strip()
    if s.startswith('Kreishauptman'):
        return ''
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


# Zusätze im Adressbuch, die vor der Suche abgetrennt werden. Reihenfolge = Priorität.
#   "Elze, Kreis Gronau", "Bunde, Kr. Weener"  -> Kreisangabe
#   "Limmer bei Hannover"                       -> Nachbarort
#   "Winsen a. L", "Werne a. d. L", "Rothenburg o. Tbr", "Stolp i. Pomm"
#   "Seelze (Hann.)", "Roßlau, Anh", "Friedeberg Nm", "Recklinghausen Süd"
#   "Berlin C. 2.", "Zabrze N"                  -> Postbezirk, Ortsteilkürzel
#   "Danzig/Langfuhr"                           -> Gemeinde/Ortsteil
AAB_ZUSAETZE = [
    ('kreis', re.compile(r'^(.+?),?\s+(?:Kreis|Kr\.)\s+(.+)$')),
    ('bei', re.compile(r'^(.+?)\s+(?:bei|b\.)\s+(.+)$')),
    ('praep', re.compile(r'^(.+?)\s+(a\.\s*d\.|a\.|i\.|a/|o\.|u\.)\s*(\S.*)$')),
    ('klammer', re.compile(r'^(.+?)\s*\((.+)\)$')),
    ('komma', re.compile(r'^(.+?),\s*(.+)$')),
    ('kuerzel', re.compile(r'^(.+?)\s+(Nm|N\.-L|O\.-L|Süd|Nord|Ost|West)\.?$')),
    ('postbezirk', re.compile(r'^(.+?)\s+([A-ZÄÖÜ]{1,2}\.?(?:\s*\d+\.?)?)$')),
    ('schraegstrich', re.compile(r'^(.+?)/(.+)$')),
]
# Präposition im Adressbuch -> passende Präpositionen im Gemeindeverzeichnis
PRAEPOSITIONEN = {
    'a.': r'(?:an der|am|an)', 'a/': r'(?:an der|am|an)', 'a.d.': r'(?:an der)',
    'i.': r'(?:in der|in|im)', 'o.': r'(?:ob der|ober)', 'u.': r'(?:unter)',
}

# Vorsilben-Abkürzungen im Adressbuch -> Schreibweisen im Gemeindeverzeichnis
VORSILBEN = [
    (r'^Dt\.?[- ]*', ['Deutsch ', 'Deutsch-']),
    (r'^Pr\.?[- ]*', ['Preußisch ', 'Preußisch-']),
    (r'^St\.\s*', ['Sankt ', 'Saint ', 'Saint-']),
    (r'^Gr\.[- ]*', ['Groß ', 'Groß-']),
    (r'^Kl\.[- ]*', ['Klein ', 'Klein-']),
    (r'^B\.-', ['Bergisch ']),
    (r'^M\.-', ['München-']),
    (r'^Hann\.-', ['']),
    (r'^Bad[- ]', ['Bad ', '']),
]


def zusatz_trennen(ort: str) -> tuple:
    """
    Trennt einen Zusatz vom Ortsnamen.

    Returns:
        tuple: (basis, art, praeposition, zusatz) oder (None, None, None, None)
        'Winsen a. L' -> ('Winsen', 'praep', 'a.', 'L')
    """
    for art, muster in AAB_ZUSAETZE:
        m = muster.match(ort)
        if m:
            if art == 'praep':
                praep = re.sub(r'\s+', '', m.group(2))
                return m.group(1).strip(), art, praep, m.group(3).strip()
            return m.group(1).strip(), art, None, m.group(2).strip()
    return None, None, None, None


# Typische Lesefehler der Texterkennung (OCR): falsch -> richtig
OCR_FEHLER = [
    (r'^l(?=[a-zäöü])', 'I'),          # 'llmenau' -> 'Ilmenau', 'lngolstadt' -> 'Ingolstadt'
    (r'(?<=[a-zäöü])I(?=[a-zäöü]|$)', 'l'),  # 'CelIe' -> 'Celle'
    (r'(?<= )ll', 'Il'),                # 'Grube llse' -> 'Grube Ilse'
    (r'ii', 'ü'),                       # 'Königsbriick' -> 'Königsbrück'
    (r'cl(?=$|[^a-zäöü])', 'd'),        # 'Grunewalcl' -> 'Grunewald'
    (r'rn', 'm'),                       # 'Harnborn' -> 'Hamborn'
    (r'm$', 'rn'),                      # 'Geldem' -> 'Geldern'
    (r'thai$', 'thal'),                 # 'Hoffnungsthai' -> 'Hoffnungsthal'
    (r'ei(?=s?heim|sdorf)', 'el'),      # 'Reicheisdorf' -> 'Reichelsdorf'
]


def ocr_korrekturen(name: str) -> list:
    """Varianten mit je einer korrigierten OCR-Verwechslung."""
    return [v for muster, ersatz in OCR_FEHLER
            if (v := re.sub(muster, ersatz, name, count=1)) != name]


def schreibweisen(name: str) -> list:
    """
    Andere Schreibweisen eines Namens (ohne den Namen selbst):
    Vorsilben ('Dt. Eylau' -> 'Deutsch Eylau'), C/K, Oe/Ö, Ue/Ü, Ae/Ä am Wortanfang,
    Bindestrich/Leerzeichen ('Königs-Wusterhausen' -> 'Königs Wusterhausen', 'Neu-Ruppin' -> 'Neuruppin'),
    OCR-Fehler ('llmenau' -> 'Ilmenau').
    """
    ergebnis = [name] + ocr_korrekturen(name)
    for muster, ersatz in VORSILBEN:
        if re.match(muster, name):
            ergebnis += [re.sub(muster, e, name, count=1).strip() for e in ersatz]
    for n in list(ergebnis):
        tausch = [('K', 'C'), ('C', 'K'), ('Oe', 'Ö'), ('Ö', 'Oe'), ('Ue', 'Ü'), ('Ü', 'Ue'), ('Ae', 'Ä'), ('Ä', 'Ae')]
        ergebnis += [neu + n[len(alt):] for alt, neu in tausch if n.startswith(alt)]
    for n in list(ergebnis):
        if '-' in n:
            ergebnis += [n.replace('-', ' '), re.sub(r'-(\w)', lambda m: m.group(1).lower(), n)]
        elif ' ' in n:
            ergebnis.append(n.replace(' ', '-'))
    return [v for v in dict.fromkeys(ergebnis) if v and v != name]


def namensvarianten(ort: str) -> list:
    """
    Kandidaten für die Suche, wenn der Name im Gebiet fehlt - in dieser Reihenfolge:
    andere Schreibweisen, Name ohne Zusatz, dessen Schreibweisen.
    """
    basis, _, _, _ = zusatz_trennen(ort)
    varianten = schreibweisen(ort)
    if basis:
        varianten += [basis] + schreibweisen(basis)
    return [v for v in dict.fromkeys(varianten) if v != ort]


def zusatz_staerke(gv_name: str, ort: str) -> int:
    """
    Wie gut passt ein GV-Name zum Zusatz im Adressbuch?
    'Steinau a. O':  'Steinau an der Oder' -> 3, 'Steinau (Oder)' -> 2,
                     'Steinau (Oberschlesien)' -> 2, 'Steinau' -> 1,
                     'Steinau, Pfarrwiedemuth' -> 0 (anderer Zusatz).
    Ohne Zusatz im Adressbuch, oder bei Kreis-/Nachbarortangabe, gilt jeder Name (1).
    """
    basis, art, praep, zusatz = zusatz_trennen(ort)
    if not basis or art in ('kreis', 'bei'):
        return 1
    m = re.match(r'[A-Za-zÄÖÜäöüß]+', zusatz)
    if not m:
        return 1
    # Kürzel als Buchstabenfolge: 'Nm' -> N…m (Neumark), 'Rhld' -> R…h…l…d (Rheinland)
    kuerzel = m.group(0)[:4]
    hinweis = kuerzel[0] + ''.join(rf'\w*{re.escape(c)}' for c in kuerzel[1:])
    teile = re.split(r'(?= an der | am | an | in der | in | im | ob der | ober | unter | \(|, )', gv_name, maxsplit=1)
    rest = teile[1] if len(teile) > 1 else ''
    if not rest.strip():
        return 1
    if praep and re.match(rf'^\s+{PRAEPOSITIONEN[praep]}\s+{hinweis}', rest):
        return 3
    if re.match(rf'^\s*(?:\(|an der|am|an|in der|in|im|ob der|unter)\s*{hinweis}', rest):
        return 2
    return 1 if re.search(rf'\b{hinweis}', rest) else 0


def kreis_aus_zusatz(ort: str):
    """
    Kreis oder Nachbarort aus dem Zusatz, als Kreisangabe nutzbar, sonst None.
    'Elze, Kreis Gronau' -> 'Gronau', 'Limmer bei Hannover' -> 'Hannover'
    """
    basis, art, _, zusatz = zusatz_trennen(ort)
    return normalize_kreis(zusatz) if art in ('kreis', 'bei') else None


def aehnlicher_name(ort: str, namen_im_gebiet: list):
    """
    Für Erfassungsfehler: ähnlichster Name im Gebiet ('Frankenthai' -> 'Frankenthal')
    oder eindeutige Ergänzung eines abgeschnittenen Namens ('Ludwigsh' -> 'Ludwigshafen').
    Gibt None zurück, wenn es keinen klaren Kandidaten gibt. Kurze Namen sind zu
    unsicher: Ergänzung erst ab 6, Ähnlichkeit erst ab 7 Buchstaben. Forsten sind ausgeschlossen.
    """
    if len(ort) < 5:
        return None
    gleicher_anfang = [n for n in namen_im_gebiet
                       if n[:1] == ort[:1] and n != ort and 'forst' not in n.lower()]
    ergaenzt = {n for n in gleicher_anfang
                if len(ort) >= 6 and n.startswith(ort) and len(n) >= len(ort) + 2
                and ' ' not in n[len(ort):].strip()}
    if len(ergaenzt) == 1:
        return ergaenzt.pop()
    if len(ort) < 7:
        return None
    kandidaten = difflib.get_close_matches(ort, gleicher_anfang, n=2, cutoff=0.9)
    if len(kandidaten) == 1:
        return kandidaten[0]
    if len(kandidaten) == 2:
        r1, r2 = (difflib.SequenceMatcher(None, ort, k).ratio() for k in kandidaten)
        if r1 - r2 >= 0.05:
            return kandidaten[0]
    return None


# Hinweise auf Auslandsorte im Namen -> Staat 1909
AUSLAND_MARKER = [
    (r'Belgien', 'Belgien'),
    (r'\bHoll(?:\.|and)', 'Niederlande'),
    (r'Schweiz', 'Schweiz'),
    (r'Fran?[km]kr\.|Frankreich|\(Fr\.\)', 'Frankreich'),
    (r'Österr|Tirol|\bi\. Bö\b|Böhmen|Mähr\.', 'Österreich-Ungarn'),
    (r'England', 'Vereinigtes Königreich'),
    (r'Luxemb', 'Luxemburg'),
    (r'Rußland|Russland|Russ\. Polen', 'Russland'),
]


def load_ausland(path: Path) -> dict:
    """Bekannte Auslandsorte: Name -> Staat 1909 (data/reference/orte/ausland.csv)."""
    if not path.exists():
        return {}
    df = pd.read_csv(path, sep='\t')
    return dict(zip(df['name'], df['staat_1909']))


def ausland_staat(ort, ausland: dict) -> tuple:
    """
    Erkennt Auslandsorte.

    Returns:
        tuple: (staat_1909 oder None, per_markierung)
        per_markierung = True, wenn der Name selbst das Land nennt ('Enschede (Holl.)')
    """
    if pd.isna(ort):
        return None, False
    ort = str(ort).strip()
    for muster, staat in AUSLAND_MARKER:
        if re.search(muster, ort):
            return staat, True
    basis, _, _, _ = zusatz_trennen(ort)
    for name in (ort, basis):
        if name in ausland:
            return ausland[name], False
    return None, False


def _groesste(entries: list) -> dict:
    return max(entries, key=lambda e: e['einwohner'] if pd.notna(e['einwohner']) else 0)


def _im_gebiet_waehlen(treffer: list, ort: str, kreis_norm: str):
    """Aus Treffern im Gebiet: bester Zusatz, dann Kreisangabe, dann größte Gemeinde."""
    staerke = {id(e): zusatz_staerke(e['name'], ort) for e in treffer}
    beste = max(staerke.values(), default=0)
    treffer = [e for e in treffer if beste > 0 and staerke[id(e)] == beste]
    if not treffer:
        return None
    _, entry = _kreis_kontext(treffer, kreis_aus_zusatz(ort) or kreis_norm)
    return entry or _groesste(treffer)


def match_gv(ort, kreis_norm: str, gebiet, gv_index: dict, namen_im_gebiet: list = None) -> tuple:
    """
    Sucht einen Ort im Gemeindeverzeichnis, bevorzugt im Hoheitsgebiet des Kennzeichens.

    Args:
        namen_im_gebiet: alle Index-Namen im Gebiet; nur nötig für die Ähnlichkeitssuche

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
        schreibvariante    erst über andere Schreibweise oder ohne Zusatz im Gebiet gefunden
                           ('Köthen' -> 'Cöthen', 'Winsen a. L' -> 'Winsen an der Luhe')
        aehnlich_im_gebiet ähnlicher Name im Gebiet, vermutlich Erfassungsfehler (unsicher)
                           ('Frankenthai' -> 'Frankenthal')
        stadtteil          Stadt mit Zusatz, setzt preprocess_orte ('Küstrin-Altst' -> 'Küstrin')
        ausserhalb_gebiet  Name existiert, aber nicht im Gebiet (Wohnort außerhalb,
                           Namensvariante oder Fehler) - Wahl wie bisher reichsweit

    Auslandsorte erkennt preprocess_orte zusätzlich (Stufe 'ausland', siehe ausland_staat).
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

    if gebiet is not None:
        # Im Gebiet nichts gefunden: andere Schreibweise oder Name ohne Zusatz - nur im Gebiet
        for variante in namensvarianten(ort):
            treffer = [e for e in gv_index.get(variante, []) if im_gebiet(e, gebiet)]
            entry = _im_gebiet_waehlen(treffer, ort, kreis_norm)
            if entry:
                return 'schreibvariante', entry

        # Letzter Versuch: ähnlicher Name im Gebiet
        if namen_im_gebiet and not entries:
            basis, _, _, _ = zusatz_trennen(ort)
            name = aehnlicher_name(basis or ort, namen_im_gebiet)
            if name:
                treffer = [e for e in gv_index[name] if im_gebiet(e, gebiet)]
                _, entry = _kreis_kontext(treffer, kreis_norm)
                return 'aehnlich_im_gebiet', entry or _groesste(treffer)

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
    'Ausland_1909',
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
                    schreibfehler: dict, ausland: dict = None) -> pd.DataFrame:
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

    richtig = [ort_aus_abschnitt(o, k) for o, k in zip(df['Wohnort_korrigiert'], df['Kreis_Stadt'])]
    aus_abschnitt = df['Wohnort_korrigiert'] != richtig
    df['Wohnort_korrigiert'] = richtig
    df.loc[aus_abschnitt, '_Ort_Adaption'] = True
    df.loc[aus_abschnitt, '_Ort_Korrektur_Typ'] = 'abschnitt'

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
    namen = {kz: [name for name, es in gv_index.items() if any(im_gebiet(e, g) for e in es)]
             for kz, g in gebiete.iterrows() if kz in set(combos['_Gebiet_Kennzeichen'])}
    results = {}
    for ort, kreis_norm, kz in combos.itertuples(index=False):
        gebiet = gebiete.loc[kz] if kz in gebiete.index else None
        staat, markiert = ausland_staat(ort, ausland or {})
        if markiert:
            results[(ort, kreis_norm, kz)] = ('ausland', None, staat, None)
            continue
        q, entry = match_gv(ort, kreis_norm, gebiet, gv_index, namen.get(kz))
        if staat and q in ('nicht_gefunden', 'ausserhalb_gebiet'):
            q, entry = 'ausland', None
        teil = None
        if q == 'nicht_gefunden' and gebiet is not None:
            gefunden = stadtteil_finden(str(ort), kreis_norm, gebiet, gv_index)
            if gefunden:
                q, (entry, teil) = 'stadtteil', gefunden
        results[(ort, kreis_norm, kz)] = (q, entry, staat if q == 'ausland' else None, teil)
    matched = [results[k] for k in zip(*(df[c] for c in keys))]
    df['_GV_Match_Qualitaet'] = [q for q, _, _, _ in matched]
    df['Ausland_1909'] = [staat for _, _, staat, _ in matched]
    aufgeloest = pd.Series([q == 'stadtteil' for q, _, _, _ in matched], index=df.index)
    df.loc[aufgeloest, 'Wohnort_korrigiert'] = [e['name'] for q, e, _, _ in matched if q == 'stadtteil']
    df.loc[aufgeloest, '_Ortsteil'] = [t for q, _, _, t in matched if q == 'stadtteil']
    df.loc[aufgeloest, '_Ort_Adaption'] = True
    df.loc[aufgeloest, '_Ort_Korrektur_Typ'] = 'eingemeindung'
    for col, field in [('_GV_Land', 'land'), ('_GV_Provinz', 'provinz'), ('_GV_Bezirk', 'bezirk'),
                       ('_GV_Kreisname', 'kreisname'), ('_GV_Gemeindename', 'name'),
                       ('_GV_Gemeindeart', 'gemeindeart'),
                       ('_GV_Einwohner', 'einwohner')]:
        df[col] = [e[field] if e else None for _, e, _, _ in matched]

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
    ausland = load_ausland(root / "data/reference/orte/ausland.csv")

    result = preprocess_orte(df, df_gv, gebiete, schreibfehler, ausland)
    result.to_csv(get_path(config, "processed", "aab_orte"), sep=sep, index=False)

    print(f"      Seitenkorrekturen Kennzeichen: {result['_Gebiet_Seitenkorrektur'].sum()}")
    for quality, n in result['_GV_Match_Qualitaet'].value_counts().items():
        print(f"      {quality:20} {n:6,}")
    return result
