"""
Kapitel 9: Welche berühmten Persönlichkeiten stehen im Buch?

Berühmt heißt hier: Die Person hat einen Artikel in der deutschen Wikipedia. Wir fragen nicht 36.000 Namen
einzeln ab, sondern drehen die Suche um: Die Kategorien „Geboren 1825“ bis „Geboren 1891“ liefern alle Artikel
auf einmal, und nur Namen, die auch im Buch stehen, gehen weiter an Wikidata. Das Ergebnis liegt in
data/reference/wikidata/personen.tsv, der Abgleich selbst läuft danach ohne Netz.

Ein gleicher Name ist noch kein Treffer. personen_laden() und vergleichen() trennen deshalb den Schritt, der
Kandidaten sammelt, von dem, der sie bewertet.
"""

import gzip
import hashlib
import json
import re
import time
import unicodedata
from pathlib import Path

import pandas as pd
import requests

USER_AGENT = "AutomobilAdressbuch1909/1.0 (Lernprojekt TU Freiberg)"
WIKIPEDIA_API = "https://de.wikipedia.org/w/api.php"
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
PAUSE_SEKUNDEN = 0.5

# Wer 1909 ein Fahrzeug hielt, war wohl erwachsen und lebte noch. Listen konnten älter sein, deshalb 1908.
GEBOREN_AB, GEBOREN_BIS = 1825, 1891
GESTORBEN_AB = 1908

PERSONEN_SPALTEN = ["qid", "artikel", "vorname", "familienname", "geboren", "gestorben", "geschlecht", "beschreibung",
                    "sprachen", "berufe", "orte", "orte_qid", "orte_im_artikel", "bild"]

VORSATZ = {"von", "van", "zu", "zur", "vom", "der", "den", "de", "und", "freiherr", "graf", "prinz", "fürst", "baron"}

# Das Buch schreibt Carl, Wikipedia Karl, und aus Friedrich wird Fritz
GLEICHE_VORNAMEN = [{"karl", "carl"}, {"friedrich", "fritz", "friedr"}, {"johann", "johannes", "hans"},
                    {"wilhelm", "willy", "willi"}, {"josef", "joseph"}, {"heinrich", "heinz"}, {"ernst", "ernest"},
                    {"rudolf", "rudolph"}, {"adolf", "adolph"}, {"gustav", "gustaf"}, {"konrad", "conrad"},
                    {"kurt", "curt"}, {"klemens", "clemens"}, {"claus", "klaus"}, {"georg", "george"}]


def einfach(text) -> str:
    """Kleinschreibung ohne Akzente, ß und Umlaute, damit Schreibweisen vergleichbar werden."""
    text = str(text).lower().replace("ß", "ss")
    text = unicodedata.normalize("NFKD", text)
    return "".join(z for z in text if not unicodedata.combining(z)).strip()


def titel_zerlegen(titel: str) -> tuple:
    """'Heinrich von Preußen (1862–1929)' wird zu ('Heinrich', 'Preußen'), der Vorsatz fällt weg."""
    name = re.sub(r"\s*\(.*\)$", "", titel).strip()
    teile = name.split()
    if len(teile) < 2:
        return "", name
    for i, teil in enumerate(teile[1:], start=1):
        if teil.lower() in VORSATZ:
            return " ".join(teile[:i]), teile[-1]
    return " ".join(teile[:-1]), teile[-1]


def erster_buchstabe(vorname: str) -> set:
    """Anfangsbuchstaben eines Vornamens, Karl und Carl zählen als dasselbe."""
    start = einfach(vorname)[:1]
    return {"k", "c"} if start in {"k", "c"} else {start}


def _holen(session, url, params, versuche=8) -> dict:
    """Eine API-Anfrage. Wikimedia bremst per 429, dann warten wir so lange wie verlangt. Netzfehler wiederholen wir."""
    for versuch in range(versuche):
        try:
            antwort = session.get(url, params={**params, "format": "json"}, timeout=(10, 60))
        except requests.RequestException as fehler:
            grund = repr(fehler)
            time.sleep(10 + 5 * versuch)
            continue
        if antwort.status_code == 200 and "error" not in (daten := antwort.json()):
            time.sleep(PAUSE_SEKUNDEN)
            return daten
        grund = f"{antwort.status_code} {antwort.text[:200]}"
        time.sleep(float(antwort.headers.get("Retry-After", 10)) + 5 * versuch)
    raise RuntimeError(f"Abfrage fehlgeschlagen: {grund}")


class Cache:
    """Jede Antwort wird sofort angehängt, ein abgebrochener Lauf setzt dort wieder auf (wie gov.GovClient)."""

    def __init__(self, pfad):
        self.pfad = Path(pfad)
        self.werte = {}
        if self.pfad.exists():
            with gzip.open(self.pfad, "rt", encoding="utf-8") as f:
                for zeile in f:
                    eintrag = json.loads(zeile)
                    self.werte[eintrag["key"]] = eintrag["wert"]

    def __contains__(self, key):
        return key in self.werte

    def __getitem__(self, key):
        return self.werte[key]

    def merken(self, key, wert):
        self.werte[key] = wert
        self.pfad.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(self.pfad, "at", encoding="utf-8") as f:
            f.write(json.dumps({"key": key, "wert": wert}, ensure_ascii=False) + "\n")


def artikel_der_kategorie(session, kategorie: str) -> list:
    """Titel aller Artikel einer Kategorie, zum Beispiel „Geboren 1861“."""
    titel, weiter = [], {}
    while True:
        daten = _holen(session, WIKIPEDIA_API, {"action": "query", "list": "categorymembers", "cmnamespace": 0,
                                                "cmtitle": f"Kategorie:{kategorie}", "cmlimit": 500, **weiter})
        titel += [m["title"] for m in daten["query"]["categorymembers"]]
        if "continue" not in daten:
            return titel
        weiter = daten["continue"]


def kandidaten_filtern(titel: list, halter: pd.DataFrame) -> list:
    """Nur Artikel, deren Familienname im Buch steht, und nur, wenn auch der erste Buchstabe des Vornamens passt."""
    buchstaben = {}
    for familienname, vorname in zip(halter["Familienname"].map(einfach), halter["Vorname"]):
        buchstaben.setdefault(familienname, set()).update(erster_buchstabe(vorname) if vorname != "-" else {"*"})
    bleibt = []
    for t in titel:
        vorname, familienname = titel_zerlegen(t)
        passend = buchstaben.get(einfach(familienname), set())
        if "*" in passend or erster_buchstabe(vorname) & passend:
            bleibt.append(t)
    return bleibt


def _pakete(liste: list, groesse: int):
    for i in range(0, len(liste), groesse):
        yield liste[i:i + groesse]


def _ids(claims: dict, eigenschaft: str) -> list:
    werte = []
    for c in claims.get(eigenschaft, []):
        wert = c["mainsnak"].get("datavalue", {}).get("value")
        if isinstance(wert, dict) and "id" in wert:
            werte.append(wert["id"])
    return werte


def _jahr(claims: dict, eigenschaft: str):
    for c in claims.get(eigenschaft, []):
        zeit = c["mainsnak"].get("datavalue", {}).get("value", {})
        if isinstance(zeit, dict) and "time" in zeit:
            return int(zeit["time"][1:5])
    return None


def entitaeten_laden(session, titel: list) -> list:
    """Wikidata zu höchstens 50 Artikeltiteln."""
    daten = _holen(session, WIKIDATA_API, {"action": "wbgetentities", "sites": "dewiki", "titles": "|".join(titel),
                                           "props": "labels|descriptions|claims|sitelinks", "languages": "de"})
    personen = []
    for qid, e in daten.get("entities", {}).items():
        if "missing" in e or "claims" not in e:
            continue
        claims = e["claims"]
        bilder = claims.get("P18", [])
        personen.append({
            "qid": qid, "artikel": e["sitelinks"].get("dewiki", {}).get("title", ""),
            "geboren": _jahr(claims, "P569"), "gestorben": _jahr(claims, "P570"),
            "geschlecht_qid": (_ids(claims, "P21") or [""])[0],
            "bild": bilder[0]["mainsnak"].get("datavalue", {}).get("value", "") if bilder else "",
            "beschreibung": e.get("descriptions", {}).get("de", {}).get("value", ""),
            "sprachen": len(e["sitelinks"]),
            "berufe_qid": _ids(claims, "P106"),
            "orte_qid": [q for p in ("P551", "P937", "P20", "P19") for q in _ids(claims, p)],
        })
    return personen


def namen_laden(session, qids: list) -> dict:
    """Deutsche Bezeichnungen für höchstens 50 Orte und Berufe."""
    daten = _holen(session, WIKIDATA_API, {"action": "wbgetentities", "ids": "|".join(qids),
                                           "props": "labels", "languages": "de"})
    return {q: e["labels"]["de"]["value"] for q, e in daten.get("entities", {}).items() if "de" in e.get("labels", {})}


def artikeltexte_laden(session, titel: list) -> dict:
    """
    Quelltext von höchstens 50 Artikeln. Passt nicht alles in eine Antwort, liefert die API den Rest
    über „continue“; ohne diese Schleife fehlen lange Artikel still.
    """
    texte, weiter = {}, {}
    while True:
        daten = _holen(session, WIKIPEDIA_API, {"action": "query", "prop": "revisions", "rvprop": "content",
                                                "rvslots": "main", "titles": "|".join(titel), **weiter})
        for seite in daten["query"]["pages"].values():
            if "revisions" in seite:
                texte[seite["title"]] = seite["revisions"][0]["slots"]["main"].get("*", "")
        if "continue" not in daten:
            return texte
        weiter = daten["continue"]


def orte_im_text(text: str, orte: set) -> list:
    """Welche dieser Ortsnamen kommen als ganzes Wort im Artikel vor?"""
    return sorted(o for o in orte if re.search(rf"(?<![\w-]){re.escape(o)}(?![\w-])", text))


def _lebte_1909(person: dict) -> bool:
    return (person["gestorben"] is None or person["gestorben"] >= GESTORBEN_AB) and \
        (person["geboren"] is None or person["geboren"] <= GEBOREN_BIS)


def personen_laden(halter: pd.DataFrame, cache_ordner) -> pd.DataFrame:
    """Sammelt die Kandidaten aus Wikipedia und Wikidata. Braucht Netz, ein Abbruch verliert nichts."""
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    cache_ordner = Path(cache_ordner)

    kategorien = Cache(cache_ordner / "kategorien.jsonl.gz")
    for kategorie in [f"Geboren {j}" for j in range(GEBOREN_AB, GEBOREN_BIS + 1)] + \
                     [f"Gestorben {j}" for j in range(GEBOREN_AB, GESTORBEN_AB)]:
        if kategorie not in kategorien:
            kategorien.merken(kategorie, artikel_der_kategorie(session, kategorie))
    geboren = {t for k, titel in kategorien.werte.items() if k.startswith("Geboren") for t in titel}
    frueh_gestorben = {t for k, titel in kategorien.werte.items() if k.startswith("Gestorben") for t in titel}
    kandidaten = kandidaten_filtern(sorted(geboren - frueh_gestorben), halter)
    print(f"{len(geboren):,} Artikel, {len(frueh_gestorben):,} vor {GESTORBEN_AB} gestorben, "
          f"{len(kandidaten):,} Kandidaten nach dem Namensfilter", flush=True)

    pakete = Cache(cache_ordner / "entitaeten.jsonl.gz")
    for i, paket in enumerate(_pakete(kandidaten, 50)):
        schluessel = "|".join(paket)
        if schluessel not in pakete:
            pakete.merken(schluessel, entitaeten_laden(session, paket))
        if i % 50 == 0:
            print(f"Wikidata: Paket {i}", flush=True)
    personen = [p for paket in pakete.werte.values() for p in paket if _lebte_1909(p)]
    personen = list({p["qid"]: p for p in personen}.values())
    print(f"{len(personen):,} lebten 1909 vermutlich noch", flush=True)

    namen = Cache(cache_ordner / "namen.jsonl.gz")
    offen = sorted({q for p in personen for q in p["berufe_qid"] + p["orte_qid"] + [p["geschlecht_qid"]] if q} - set(namen.werte))
    for paket in _pakete(offen, 50):
        gefunden = namen_laden(session, paket)
        for q in paket:
            namen.merken(q, gefunden.get(q, ""))

    orte_je_name = {}
    for familienname, gemeinde, wohnort in zip(halter["Familienname"].map(einfach), halter["Gemeinde_1910"], halter["Wohnort"]):
        orte_je_name.setdefault(familienname, set()).update(o for o in (gemeinde, wohnort) if isinstance(o, str) and len(o) > 2)

    # Vom Artikeltext behalten wir nur, welche Wohnorte des Buchs darin vorkommen
    im_artikel = Cache(cache_ordner / "orte_im_artikel.jsonl.gz")
    offen = [p["artikel"] for p in personen if p["artikel"] not in im_artikel]
    for i, paket in enumerate(_pakete(offen, 50)):
        texte = artikeltexte_laden(session, paket)
        for artikel in paket:
            orte = orte_je_name.get(einfach(titel_zerlegen(artikel)[1]), set())
            im_artikel.merken(artikel, orte_im_text(texte.get(artikel, ""), orte))
        if i % 50 == 0:
            print(f"Artikel: Paket {i} von {len(offen) // 50}", flush=True)

    zeilen = []
    for p in personen:
        vorname, familienname = titel_zerlegen(p["artikel"])
        zeilen.append({
            **{s: p.get(s) for s in ("qid", "artikel", "geboren", "gestorben", "beschreibung", "sprachen", "bild")},
            "vorname": vorname, "familienname": familienname,
            "geschlecht": namen.werte.get(p["geschlecht_qid"], ""),
            "berufe": "; ".join(n for q in p["berufe_qid"] if (n := namen.werte.get(q))),
            "orte": "; ".join(dict.fromkeys(n for q in p["orte_qid"] if (n := namen.werte.get(q)))),
            "orte_qid": "; ".join(dict.fromkeys(p["orte_qid"])),
            "orte_im_artikel": "; ".join(im_artikel[p["artikel"]]),
        })
    return pd.DataFrame(zeilen, columns=PERSONEN_SPALTEN)


def personen_lesen(pfad) -> pd.DataFrame:
    """Liest personen.tsv. Leere Felder bleiben leere Texte, nur die Zahlen werden zu Zahlen."""
    wiki = pd.read_csv(pfad, sep="\t", dtype=str, keep_default_na=False)
    for spalte in ("geboren", "gestorben", "sprachen"):
        wiki[spalte] = pd.to_numeric(wiki[spalte])
    return wiki


# Passt der Beruf im Buch zu dem, was Wikidata über die Person sagt?
BERUF_BELEG = {
    "Fabrikant/Industrieller": r"unternehmer|industriell|fabrik|ingenieur|erfinder|konstrukteur|brauer|automobil",
    "Kaufmann/Händler": r"kaufmann|unternehmer|händler|verleger|industriell|bankier",
    "Direktor/Manager": r"unternehmer|industriell|manager|direktor|ingenieur|verleger|bankier",
    "Ingenieur/Techniker": r"ingenieur|konstrukteur|techniker|erfinder|luftfahrt|flug|pilot|unternehmer|physiker",
    "Arzt/Mediziner": r"arzt|ärztin|mediziner|internist|chirurg|dermatolog|orthopäd|gynäkolog|psychiater|pathologe|hygieniker",
    "Tierarzt": r"tierarzt|veterinär",
    "Apotheker": r"apotheker|pharma",
    "Architekt/Baumeister": r"architekt|baumeister|bauunternehmer|stadtplaner|bauingenieur",
    "Künstler": r"maler|bildhauer|künstler|musiker|sänger|schauspieler|komponist|dirigent|schriftsteller|grafiker|autor",
    "Professor/Lehrer": r"hochschullehrer|professor|lehrer|wissenschaftler|forscher|mathematiker|physiker|chemiker|historiker"
                        r"|mediziner|arzt|architekt|künstler|maler|ingenieur",
    "Jurist": r"jurist|rechtsanwalt|richter|notar|politiker",
    "Militär": r"offizier|general|militär|admiral|oberst|major",
    "Bankier/Bankbeamter": r"bankier|bankkaufmann|bank",
    "Öffentlicher Dienst": r"politiker|beamter|bürgermeister|landrat|verwaltungsjurist|diplomat|jurist",
    "Gutsbesitzer/Landwirt": r"gutsbesitzer|landwirt|politiker|agrar|rittergut|adlig",
    "Hotelier/Gastwirt": r"hotelier|gastronom|gastwirt|unternehmer",
    "Ehrentitel": r"unternehmer|industriell|kaufmann|bankier|verleger|politiker|brauer|fabrik",
}
OHNE_BERUF = {"Unbekannt", "Rentier/Privatier"}  # Rentier ist ein Stand, kein Beruf: kein Beleg, aber auch kein Widerspruch
ADEL_BELEG = r"prinz|herzog|fürst|graf|könig|adlig|freiherr|markgraf"

# Lernende kommen im Buch vor. Wer 1909 zur Schule ging oder studierte, kann nicht vor 1875 geboren sein.
FRUEHESTE_GEBURT_LERNENDE = 1875
SPAETESTE_GEBURT = 1886  # Alle anderen waren mit 23 berufstätig
LERNEND = r"schüler|gymnasiast|student|studierend|stud\.|primaner|lehrling|eleve"

# Selten heißt: höchstens 10 verschiedene Halter dieses Namens im Buch, das gilt für 98 % aller Familiennamen
SELTEN_HOECHSTENS = 10

BELEGT, MOEGLICH, MEHRDEUTIG = "belegt", "moeglich", "mehrdeutig"

# Name und Ort reichen nicht: Die Frau eines Fabrikanten steht im Buch oft unter seinem Vornamen
SCHLUESSEL = ["Familienname", "Vorname", "Wohnort", "Beruf_Stand", "Geschlecht"]


def vorname_passt(buch: str, artikel: str):
    """'voll' bei gleichem Vornamen, 'initial' bei „C.“ zu Carl, 'offen' ohne Vorname, sonst None."""
    if buch in ("-", "", None):
        return "offen"
    tokens = [einfach(t) for t in artikel.replace("-", " ").split()]
    gleich = set(tokens)
    for gruppe in GLEICHE_VORNAMEN:
        if gleich & gruppe:
            gleich |= gruppe
    erste = {t[:1] for t in tokens} | ({"k", "c"} if {t[:1] for t in tokens} & {"k", "c"} else set())
    worte = [einfach(t).rstrip(".") for t in buch.replace("-", " ").split()]
    if any(len(w) > 1 and not t.endswith(".") and w in gleich for w, t in zip(worte, buch.replace("-", " ").split())):
        return "voll"
    if all(t.endswith(".") or len(t) == 1 for t in buch.split()) and worte[0][:1] in erste:
        return "initial"
    return None


def beruf_passt(gruppe, angabe, wikitext: str):
    """
    True oder False, wenn das Buch etwas zum Beruf sagt, None, wenn es schweigt.

    Für die großen Gruppen gibt es Listen verwandter Wörter. Für alle anderen Berufe, etwa Buchhalter oder Gastwirt,
    muss die Bezeichnung selbst bei Wikidata stehen. Ohne diese Regel galt ein klarer Beruf als „keine Angabe“.
    """
    if pd.isna(gruppe) or gruppe in OHNE_BERUF:
        return None
    if gruppe in BERUF_BELEG:
        return re.search(BERUF_BELEG[gruppe], wikitext.lower()) is not None
    worte = re.findall(r"[a-zäöüß]{5,}", str(angabe).lower())
    return any(wort[:6] in wikitext.lower() for wort in worte)


def alter_passt(angabe, geboren, adel: bool = False) -> bool:
    """Schüler und Studenten dürfen nicht zu alt sein, alle anderen nicht zu jung. Prinzen stehen früh in den Listen."""
    if pd.isna(geboren):
        return True
    if isinstance(angabe, str) and re.search(LERNEND, angabe.lower()):
        return geboren >= FRUEHESTE_GEBURT_LERNENDE
    return adel or geboren <= SPAETESTE_GEBURT


def geschlecht_passt(buch, wikidata) -> bool:
    """Nur ein klarer Widerspruch schließt aus."""
    if buch == "w" or buch == "female":
        return wikidata != "männlich"
    if buch == "m" or buch == "male":
        return wikidata != "weiblich"
    return True


def ort_passt(ort_qid, namen: tuple, orte_qid, orte, im_artikel):
    """'feld', wenn der Ort in den Wikidata-Angaben steht, 'artikel' bei bloßer Erwähnung im Text, sonst None."""
    if isinstance(ort_qid, str) and ort_qid in str(orte_qid).split("; "):
        return "feld"
    gesucht = [n for n in namen if isinstance(n, str)]
    if set(gesucht) & set(str(orte).split("; ")):
        return "feld"
    return "artikel" if set(gesucht) & set(str(im_artikel).split("; ")) else None


def stufe(name, ort: bool, beruf, selten: bool):
    """
    Die Regel des Kapitels: Der Name schlägt nur vor, erst unabhängige Belege machen einen Treffer.

    Ohne Ort gibt es keinen Treffer, denn von allen Belegen unterscheidet er am besten. Ein Widerspruch beim
    Beruf schließt aus. „belegt“ kann nur sein, was auch einen seltenen Namen trägt. Bei häufigen Namen reicht
    es nicht, dass der Ort irgendwo im Artikel steht.
    """
    if name is None or beruf is False or not ort or (not selten and ort != "feld"):
        return None
    if name == "voll" and beruf and selten:
        return BELEGT
    if beruf and (name == "voll" or selten):
        return MOEGLICH
    if selten and name == "voll":
        return MOEGLICH
    return None


def vergleichen(df: pd.DataFrame, wiki: pd.DataFrame) -> pd.DataFrame:
    """Je Halter und Ort die Person aus Wikipedia, falls die Belege reichen. Das Buch zählt 42.000 Personen, also lokal."""
    spalten = ["Familienname", "Vorname", "Wohnort", "Gemeinde_1910", "Ort_Wikidata", "Beruf_Stand", "Berufsgruppe",
               "Geschlecht", "Titel_Adel", "Hoheitliche_Anrede"]
    halter = df[df["Familienname"].notna() & (df["Familienname"] != "-")].copy()
    halter["Vorname"] = halter["Vorname"].fillna("-")
    halter["fk"] = halter["Familienname"].map(einfach)
    einzeln = halter[spalten + ["fk"]].drop_duplicates()
    je_name = halter.groupby("fk")[["Vorname", "Wohnort"]].apply(lambda g: len(g.drop_duplicates())).to_dict()

    wiki = wiki.copy()
    wiki["fk"] = wiki["familienname"].map(einfach)
    paare = einzeln.merge(wiki, on="fk")

    ergebnis = []
    for z in paare.itertuples(index=False):
        name = vorname_passt(z.Vorname, z.vorname)
        adel = pd.notna(z.Titel_Adel) or pd.notna(z.Hoheitliche_Anrede)
        if name is None or not alter_passt(z.Beruf_Stand, z.geboren, adel) or not geschlecht_passt(z.Geschlecht, z.geschlecht):
            continue
        wikitext = f"{z.berufe} {z.beschreibung}"
        ort = ort_passt(z.Ort_Wikidata, (z.Wohnort, z.Gemeinde_1910), z.orte_qid, z.orte, z.orte_im_artikel)
        beruf = beruf_passt(z.Berufsgruppe, z.Beruf_Stand, wikitext)
        if adel and re.search(ADEL_BELEG, wikitext.lower()):
            beruf = True
        ergebnis_stufe = stufe(name, ort, beruf, je_name.get(z.fk, 0) <= SELTEN_HOECHSTENS)
        if ergebnis_stufe:
            ergebnis.append({"Familienname": z.Familienname, "Vorname": z.Vorname, "Wohnort": z.Wohnort,
                             "Beruf_Stand": z.Beruf_Stand, "Geschlecht": z.Geschlecht,
                             "Stufe": ergebnis_stufe, "Name_Beleg": name, "Ort_Beleg": ort, "Beruf_Beleg": bool(beruf),
                             "qid": z.qid, "artikel": z.artikel, "geboren": z.geboren, "gestorben": z.gestorben,
                             "beschreibung": z.beschreibung, "sprachen": z.sprachen, "bild": z.bild})
    treffer = pd.DataFrame(ergebnis)
    if treffer.empty:
        return treffer
    # Passen zwei Personen gleich gut, entscheiden wir nicht
    treffer["rang"] = treffer["Stufe"].map({BELEGT: 2, MOEGLICH: 1})
    treffer = treffer[treffer["rang"] == treffer.groupby(SCHLUESSEL, dropna=False)["rang"].transform("max")].drop(columns="rang")
    treffer = treffer.drop_duplicates(SCHLUESSEL + ["qid"])
    treffer.loc[treffer.duplicated(SCHLUESSEL, keep=False), "Stufe"] = MEHRDEUTIG
    return treffer.reset_index(drop=True)


def pruefteil(qid: str) -> bool:
    """Teilt Personen fest auf: An der einen Hälfte entwickeln wir Regeln, an der anderen messen wir nur."""
    return int(hashlib.sha1(qid.encode()).hexdigest(), 16) % 2 == 1


def stichprobe(treffer: pd.DataFrame, je_stufe: int, pruefen: bool, seed: int = 1909) -> pd.DataFrame:
    """Zufällig je Stufe, jede Person nur einmal, nur aus einem der beiden Teile."""
    eindeutig = treffer[treffer["Stufe"].isin([BELEGT, MOEGLICH])].drop_duplicates("qid")
    eindeutig = eindeutig[eindeutig["qid"].map(pruefteil) == pruefen]
    return eindeutig.groupby("Stufe").sample(n=je_stufe, random_state=seed).reset_index(drop=True)


def run(config: dict) -> pd.DataFrame:
    """Pipeline-Schritt: gleicht die Endtabelle mit personen.tsv ab. Fehlt die Datei, wird sie geladen."""
    from config_loader import get_csv_settings, get_path

    sep = get_csv_settings(config)["separator"]
    df = pd.read_csv(get_path(config, "final", "aab_final"), sep=sep, low_memory=False)
    pfad = config["_project_root"] / config["paths"]["reference"]["wikidata_personen"]
    if not pfad.exists():
        pfad.parent.mkdir(parents=True, exist_ok=True)
        halter = df[df["Familienname"].notna() & (df["Familienname"] != "-")].copy()
        halter["Vorname"] = halter["Vorname"].fillna("-")
        personen_laden(halter, config["_project_root"] / "data/cache/wikidata").to_csv(pfad, sep="\t", index=False)

    treffer = vergleichen(df, personen_lesen(pfad))
    zeilen = df[["idx", "Kfz_Kennzeichen"] + SCHLUESSEL].copy()
    zeilen["Vorname"] = zeilen["Vorname"].fillna("-")
    ergebnis = zeilen.merge(treffer, on=SCHLUESSEL)
    ergebnis.to_csv(get_path(config, "processed", "aab_persoenlichkeiten"), sep=sep, index=False)
    print(f"      {treffer['qid'].nunique():,} Personen in {len(ergebnis):,} Zeilen")
    for wert, n in treffer["Stufe"].value_counts().items():
        print(f"      {wert:18} {n:6,}")
    return ergebnis
