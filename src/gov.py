"""
Orte mit dem Geschichtlichen Ortsverzeichnis (GOV, gov.genealogy.net) verknüpfen.

Das Gemeindeverzeichnis 1910 (GV) beschreibt den Stand von 1910, das GOV verbindet
diesen Stand mit heute: feste Kennung (GOV-ID), Koordinaten, Wikidata, heutiger
Gemeindeschlüssel.

Ablauf (siehe run):
    1. Für jedes Land bzw. jede preußische Provinz das GOV-Objekt nehmen
       (data/reference/gov/gebiete_gov.csv).
    2. Alle Kreise dieses Gebiets im Jahr 1910 abfragen und den GV-Kreisen zuordnen.
    3. Alle Gemeinden jedes Kreises im Jahr 1910 abfragen und den GV-Gemeinden
       zuordnen - ein Aufruf pro Kreis statt einer Suche pro Ort.
    4. Für Wohnorte ohne GV-Treffer (meist eingemeindete Ortsteile) nach dem Namen
       suchen und die Gemeinde bestimmen, zu der der Ort 1910 gehörte.

Nur die offizielle SOAP-Schnittstelle wird benutzt, mit Pause zwischen den Anfragen.
Alle Antworten landen kompakt im Cache (data/cache/gov/gov_cache.jsonl.gz, im Repository); ein zweiter
Lauf braucht keine Verbindung.
"""

import datetime
import gzip
import html
import json
import math
import re
import statistics
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

from orte import im_gebiet, normalize_kreis, schreibweisen, zusatz_trennen

SOAP_URL = "https://gov.genealogy.net/services/ComplexService"
USER_AGENT = "Automobile1909 (TU Bergakademie Freiberg, Lehrprojekt)"
PAUSE_SEKUNDEN = 1.0
D = "{http://gov.genealogy.net/data}"


def julianisch(jahr: int, monat: int = 1, tag: int = 1) -> int:
    """Julianisches Datum, wie es das GOV erwartet: julianisch(1910, 12, 1) -> 2419007."""
    return datetime.date(jahr, monat, tag).toordinal() + 1721425


STICHTAG_1910 = julianisch(1910, 12, 1)  # Volkszählung, Grundlage des GV 1910

# GOV-Typen (https://gov.genealogy.net/types.owl)
KREIS_TYPEN = [32, 36, 37, 53, 78, 95, 99, 110, 149, 161, 185, 203, 204, 211, 212]
GEMEINDE_TYPEN = [14, 18, 51, 85, 95, 108, 109, 136, 145, 150, 163, 180, 275]


# ---------------------------------------------------------------------------
# Zugriff auf die SOAP-Schnittstelle
# ---------------------------------------------------------------------------

STEUERZEICHEN = re.compile(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def _xml_lesen(daten: bytes) -> ET.Element:
    """XML parsen; Steuerzeichen, die das GOV vereinzelt in Notizen hat (Ragnit), vorher entfernen."""
    return ET.fromstring(STEUERZEICHEN.sub(b"", daten))


def _soap_request(operation: str, params: dict) -> ET.Element:
    body = "".join(f"<{k}>{html.escape(str(v))}</{k}>" for k, v in params.items())
    envelope = (
        '<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" '
        'xmlns:ws="http://gov.genealogy.net/ws"><soapenv:Body>'
        f'<ws:{operation}>{body}</ws:{operation}></soapenv:Body></soapenv:Envelope>'
    )
    request = urllib.request.Request(SOAP_URL, data=envelope.encode("utf-8"), headers={
        "Content-Type": "text/xml; charset=utf-8", "SOAPAction": '""', "User-Agent": USER_AGENT})
    for versuch in range(4):
        time.sleep(PAUSE_SEKUNDEN * (1 + 5 * versuch))
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                return _xml_lesen(response.read())
        except urllib.error.HTTPError as e:
            if e.code == 500:  # SOAP-Fehler, z.B. NoSuchObject - Wiederholen hilft nicht
                return _xml_lesen(e.read())
            if versuch == 3:
                raise
        except (urllib.error.URLError, TimeoutError):
            if versuch == 3:
                raise


def _zeitraum(element: ET.Element) -> tuple:
    """(Beginn, Ende) als julianisches Datum; None = offen."""
    beginn = ende = None
    if element.get("begin-year"):
        beginn = julianisch(int(element.get("begin-year")))
    if element.get("end-year"):
        ende = julianisch(int(element.get("end-year")), 12, 31)
    span = element.find(D + "timespan")
    if span is not None:
        if span.find(D + "begin") is not None:
            beginn = int(span.find(D + "begin").get("jd"))
        if span.find(D + "end") is not None:
            ende = int(span.find(D + "end").get("jd"))
    return beginn, ende


def objekt_kompakt(obj: ET.Element) -> dict:
    """
    Das Nötigste aus einem GOV-Objekt; Zeiträume als [Beginn, Ende] (julianisch, None = offen).
    """
    pos = obj.find(D + "position")
    externe = [e.get("value") for e in obj.findall(D + "external-reference")]
    einwohner = {p.get("year"): int(p.get("value")) for p in obj.findall(D + "population")
                 if p.get("value", "").isdigit()}
    return {
        "id": obj.get("id"),
        "namen": [[n.get("value"), n.get("lang"), *_zeitraum(n)] for n in obj.findall(D + "name")],
        "typen": [[int(t.get("value")), *_zeitraum(t)] for t in obj.findall(D + "type")],
        "teil_von": [[p.get("ref"), *_zeitraum(p)] for p in obj.findall(D + "part-of")],
        "lat": float(pos.get("lat")) if pos is not None else None,
        "lon": float(pos.get("lon")) if pos is not None else None,
        "wikidata": next((e.split(":", 1)[1] for e in externe if e.startswith("wikidata:")), None),
        "gemeindeschluessel": [[m.get("value"), *_zeitraum(m)] for m in obj.findall(D + "municipal-id")],
        "einwohner_1910": einwohner.get("1910"),
    }


class GovClient:
    """
    GOV-Abfragen mit Cache. Jede Antwort wird als eine Zeile im Cache angehängt:
    {"key": "searchByName|{...}", "objekte": [...]}
    Endet der Pfad auf .gz, ist der Cache gepackt; packen() schreibt ihn kompakt neu.
    """

    def __init__(self, cache_path, offline: bool = False):
        self.cache_path = Path(cache_path)
        self.offline = offline
        self.cache = {}
        self.anfragen = 0
        if self.cache_path.exists():
            with self._oeffnen("rt") as f:
                for zeile in f:
                    eintrag = json.loads(zeile)
                    self.cache[eintrag["key"]] = eintrag["objekte"]

    def abfrage(self, operation: str, **params) -> list:
        """Liste kompakter Objekte; im Offline-Modus [] für alles, was nicht im Cache liegt."""
        key = operation + "|" + json.dumps(params, ensure_ascii=False, sort_keys=True)
        if key not in self.cache:
            if self.offline:
                return []
            antwort = _soap_request(operation, params)
            self.anfragen += 1
            # getObject antwortet mit <out id=...>, die Suchen mit <object>
            objekte = [objekt_kompakt(o) for o in antwort.iter()
                       if o.tag == D + "object" or (o.tag == "out" and o.get("id"))]
            self.cache[key] = objekte
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            with self._oeffnen("at") as f:
                f.write(json.dumps({"key": key, "objekte": objekte}, ensure_ascii=False) + "\n")
        return self.cache[key]

    def _oeffnen(self, modus: str):
        if self.cache_path.suffix == ".gz":
            return gzip.open(self.cache_path, modus, encoding="utf-8")
        return open(self.cache_path, modus, encoding="utf-8")

    def packen(self):
        """
        Schreibt den Cache neu, sortiert und am Stück gepackt. Angehängte Einträge
        sind einzeln gepackt (größer); sortiert bleiben die Änderungen im Git klein.
        """
        neu = self.cache_path.with_name("neu_" + self.cache_path.name)
        ziel, self.cache_path = self.cache_path, neu
        with self._oeffnen("wt") as f:
            for key in sorted(self.cache):
                f.write(json.dumps({"key": key, "objekte": self.cache[key]}, ensure_ascii=False) + "\n")
        self.cache_path = ziel
        neu.replace(ziel)

    def nachfahren(self, parent_id: str, typen: list, datum: int = STICHTAG_1910) -> list:
        """Alle Objekte der Typen unterhalb von parent_id zum Datum (auch über Zwischenebenen)."""
        return self.abfrage("searchDescendantsByTypeAtDate", parentId=parent_id,
                            childTypes=",".join(map(str, typen)), julianDate=datum)

    def suche(self, name: str) -> list:
        """Teilstring-Suche nach Namen im ganzen GOV."""
        return self.abfrage("searchByName", placename=name)

    def suche_typ(self, name: str, typen: list) -> list:
        return self.abfrage("searchByNameAndType", placename=name, types=",".join(map(str, typen)))

    def elternobjekt(self, child_id: str, typen: list, datum: int = STICHTAG_1910) -> list:
        """Übergeordnetes Objekt eines der Typen zum Datum, z.B. die Gemeinde eines Ortsteils."""
        return self.abfrage("getParentObjectWithTypeAtDate", childId=child_id,
                            interestingTypes=",".join(map(str, typen)), julianDate=datum)


# ---------------------------------------------------------------------------
# Hilfen für kompakte Objekte
# ---------------------------------------------------------------------------

def gilt(zeitraum: list, datum: int) -> bool:
    beginn, ende = zeitraum[-2], zeitraum[-1]
    return (beginn is None or beginn <= datum) and (ende is None or datum <= ende)


def namen_am(obj: dict, datum: int = STICHTAG_1910, sprache: str = "deu") -> list:
    """Namen, die zum Datum galten (bevorzugt deutsch); ohne Datum gelten alle."""
    namen = [n for n in obj["namen"] if gilt(n, datum)] or obj["namen"]
    deutsch = [n[0] for n in namen if n[1] == sprache]
    return deutsch + [n[0] for n in namen if n[1] != sprache]


def typen_am(obj: dict, datum: int = STICHTAG_1910) -> set:
    return {t[0] for t in obj["typen"] if gilt(t, datum)}


# ---------------------------------------------------------------------------
# Namen vergleichen
# ---------------------------------------------------------------------------

SIEDLUNG_TYPEN = [39, 40, 51, 54, 55, 65, 66, 68, 69, 120, 121, 129, 158, 229, 233, 238, 280]
STADT_KREISARTEN = {"Stadtkreis", "Stadt", "Unmittelbare Stadt"}
STADT_TYPEN = {51, 53, 95, 150, 218, 275}


def voll(name) -> str:
    """
    Vergleichsform des ganzen Namens, unabhängig von der Schreibweise des Zusatzes:
    'Neustadt (Westpreußen)' und 'Neustadt in Westpreußen' -> 'neustadt westpreußen',
    'Neu-Ruppin' -> 'neu ruppin', 'Ötzsch' -> 'oetzsch'.
    """
    n = str(name).lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
    n = re.sub(r"[()\-/,.]", " ", n)
    return " ".join(w for w in n.split() if w not in {"in", "an", "der", "am", "im", "i", "a", "d", "bei", "b"})


def ohne_zusatz(name) -> str:
    """
    'Berthelsdorf/Erzgeb.' -> 'Berthelsdorf', 'Osterode in Ostpreußen' -> 'Osterode',
    'Lichtenberg (Erzgeb.)' -> 'Lichtenberg', 'Bräunsdorf, Rittergut' -> 'Bräunsdorf'.
    """
    return re.split(r"\s*[/(,]|\s+(?:in|im|an der|am|bei|vor der|ob der|i\.|a\.|b\.)\s+", str(name), maxsplit=1)[0].strip()


def kurz(name) -> str:
    """Vergleichsform ohne Zusatz: 'Osterode in Ostpreußen' -> 'osterode'."""
    return voll(ohne_zusatz(name))


VORSAETZE = re.compile(r"^(?:bad|schwaebisch|ostseebad|nordseebad|seebad|solbad|lutherstadt|hansestadt"
                       r"|stadtkreis|landkreis|kreis) ")


def ohne_vorsatz(name) -> str:
    """
    Heutige Namen tragen oft einen Vorsatz, den es 1910 nicht gab: 'Bad Mergentheim' -> 'mergentheim'.
    Kreise heißen im GOV manchmal mit ihrer Art: 'Stadtkreis Berlin' -> 'berlin'.
    """
    return VORSAETZE.sub("", kurz(name))


def schluessel(obj: dict, formen=None) -> set:
    """Alle Vergleichsformen aller Namen eines GOV-Objekts (zu jeder Zeit)."""
    return {f(n[0]) for n in obj["namen"] for f in (formen or (voll, kurz, ohne_vorsatz))}


def km(a: tuple, b: tuple) -> float:
    """Entfernung zweier (lat, lon)-Punkte in km (Näherung, genügt für Plausibilität)."""
    dlat = (a[0] - b[0]) * 111.2
    dlon = (a[1] - b[1]) * 111.2 * math.cos(math.radians((a[0] + b[0]) / 2))
    return math.hypot(dlat, dlon)


def position(obj: dict):
    return (obj["lat"], obj["lon"]) if obj.get("lat") is not None else None


def mittelpunkt(objekte: list):
    """Median der Positionen - robust gegen einzelne falsch eingeordnete Objekte."""
    punkte = [position(o) for o in objekte if position(o)]
    if not punkte:
        return None
    return statistics.median(p[0] for p in punkte), statistics.median(p[1] for p in punkte)


# ---------------------------------------------------------------------------
# Schritt 2: Kreise
# ---------------------------------------------------------------------------

def kreis_finden(client: GovClient, kreisname: str, kreisart: str, gv_gemeinden: list, nahe=None) -> dict:
    """
    Sucht den GOV-Kreis zu einem GV-Kreis. Bei mehreren gleichnamigen Kandidaten
    gewinnt der, unter dem 1910 die meisten GV-Gemeinden des Kreises liegen, bei
    Gleichstand der nächste zum Punkt nahe (etwa der Mitte des Regierungsbezirks).

    Returns:
        dict mit kreis (GOV-Objekt), gemeinden (GOV-Objekte 1910), treffer (Anzahl
        übereinstimmender Gemeindenamen) - oder None
    """
    stadtkreis = kreisart in STADT_KREISARTEN
    typen = KREIS_TYPEN + (GEMEINDE_TYPEN if stadtkreis else [])  # Berlin ist im GOV kein Kreis
    kandidaten = [o for o in client.suche_typ(ohne_zusatz(kreisname), typen)
                  if schluessel(o) & {voll(kreisname), kurz(kreisname)}]
    # Reihenfolge: ganzer Name gleich, Kreistyp um 1910 (bei Städten: Nähe) - höchstens 10 prüfen
    def rang(o):
        if stadtkreis and nahe:
            return voll(kreisname) not in schluessel(o), km(position(o), nahe) if position(o) else 9999
        return voll(kreisname) not in schluessel(o), not typen_am(o) & set(typen)
    kandidaten.sort(key=rang)
    if kandidaten and voll(kreisname) in schluessel(kandidaten[0]):
        kandidaten = [o for o in kandidaten if voll(kreisname) in schluessel(o)]
    kandidaten = kandidaten[:10]

    gv_schluessel = {f(n) for n in gv_gemeinden for f in (voll, kurz)}
    beste = _bester_kreis(client, kandidaten, gv_schluessel, stadtkreis, nahe)
    if beste is None and len(set(gv_gemeinden)) > 1:
        # Manche Kreise findet die Namenssuche nicht (Torgau, Neiße) - dann über die Kreisstadt
        beste = _bester_kreis(client, kreise_ueber_kreisstadt(client, kreisname), gv_schluessel, stadtkreis, nahe)
        # nur übernehmen, wenn der Kreis wirklich passt (sonst etwa Lauenburg statt Fürstentum Ratzeburg)
        if beste and beste["treffer"] < 0.3 * len(set(gv_gemeinden)):
            beste = None
    return beste


# Kreise, deren Name keinen Ort nennt: Sitz der Verwaltung
KREIS_SITZ = {
    "I. Verwaltungsbezirk": "Weimar",
    "II. Verwaltungsbezirk": "Apolda",
    "III. Verwaltungsbezirk": "Eisenach",
    "IV. Verwaltungsbezirk": "Dermbach",
    "V. Verwaltungsbezirk": "Neustadt an der Orla",
    "Untertaunuskreis": "Bad Schwalbach",
    "Mansfelder Gebirgskreis": "Mansfeld",
    "Kreis des Eisenberges": "Korbach",
    "Sankt Blasien": "St. Blasien",
}


def kreise_ueber_kreisstadt(client: GovClient, kreisname: str) -> list:
    """Übergeordnete Kreis-Objekte (Stand 1910) der Stadt, nach der der Kreis heißt."""
    stadt = KREIS_SITZ.get(kreisname, kreisname)
    kreise = {}
    for o in client.suche(ohne_zusatz(stadt)):
        if not (schluessel(o) & {voll(stadt), kurz(stadt)}) or not {t[0] for t in o["typen"]} & set(GEMEINDE_TYPEN):
            continue
        _kreise_darueber(client, o, kreise)
    return list(kreise.values())


def _kreise_darueber(client: GovClient, obj: dict, kreise: dict, tiefe: int = 2):
    """Sammelt die nächsten Kreis-Objekte oberhalb von obj (Stand 1910), höchstens tiefe Ebenen."""
    for ref in [t[0] for t in obj["teil_von"] if gilt(t, STICHTAG_1910)]:
        for eltern in client.abfrage("getObject", itemId=ref):
            # auch spätere Kreise: manchen Kreisen von 1910 fehlen im GOV die Gemeinden (Wittlich)
            if {t[0] for t in eltern["typen"]} & set(KREIS_TYPEN):
                kreise[eltern["id"]] = eltern
            # weiter nach oben, solange es 1910 noch kein Kreis war (Stadt Neiße -> Kreis Neiße)
            if not typen_am(eltern) & set(KREIS_TYPEN) and tiefe > 1:
                _kreise_darueber(client, eltern, kreise, tiefe - 1)


def _bester_kreis(client: GovClient, kandidaten: list, gv_schluessel: set, stadtkreis: bool, nahe=None):
    """Kandidat, unter dem die meisten GV-Gemeinden liegen (bei Gleichstand: passender Typ, dann Nähe)."""
    beste, beste_wertung = None, None
    for kandidat in kandidaten:
        # Eine reine Gemeinde (Stadt ohne Kreisrang) hat keine Gemeinden unter sich
        ist_kreis = bool({t[0] for t in kandidat["typen"]} & set(KREIS_TYPEN))
        gemeinden = client.nachfahren(kandidat["id"], GEMEINDE_TYPEN) if ist_kreis else []
        if typen_am(kandidat) & (set(GEMEINDE_TYPEN) | STADT_TYPEN):
            gemeinden = gemeinden + [kandidat]  # kreisfreie Stadt ist selbst die Gemeinde
        treffer = sum(1 for g in gemeinden if schluessel(g) & gv_schluessel)
        typ_passt = bool(typen_am(kandidat) & STADT_TYPEN) == stadtkreis
        entfernung = km(position(kandidat), nahe) if nahe and position(kandidat) else 9999
        wertung = (treffer, typ_passt, -entfernung)
        if treffer and (beste_wertung is None or wertung > beste_wertung):
            beste, beste_wertung = {"kreis": kandidat, "gemeinden": gemeinden, "treffer": treffer}, wertung
    return beste


# ---------------------------------------------------------------------------
# Schritt 3: Gemeinden
# ---------------------------------------------------------------------------

def _waehle(kandidaten: list, zentrum, datum: int = STICHTAG_1910):
    """Gemeinde-Objekte vor Siedlungen, dann das nächstgelegene."""
    def rang(o):
        ist_gemeinde = bool(typen_am(o, datum) & set(GEMEINDE_TYPEN))
        entfernung = km(position(o), zentrum) if zentrum and position(o) else 9999
        return (not ist_gemeinde, entfernung)
    return min(kandidaten, key=rang) if kandidaten else None


def gemeinde_im_kreis(gv_name: str, gemeinden: list, zentrum):
    """
    GV-Gemeinde unter den GOV-Gemeinden des Kreises suchen: erst ganzer Name, dann ohne Zusatz,
    zuletzt gegen heutige Namen ohne Vorsatz ('Brückenau' vor 'Bad Brückenau').
    """
    for f, formen in [(voll, (voll, kurz)), (kurz, (voll, kurz)), (kurz, None)]:
        treffer = [g for g in gemeinden if f(gv_name) in schluessel(g, formen)]
        if treffer:
            return _waehle(treffer, zentrum)
    return None


def gemeinde_per_suche(client: GovClient, gv_name: str, zentrum, max_km: float = 30):
    """Freie Namenssuche; nur Gemeinden/Siedlungen in der Nähe des Kreises zählen."""
    if not zentrum:
        return None
    erlaubt = set(GEMEINDE_TYPEN) | set(SIEDLUNG_TYPEN)
    for f, suchname in ((voll, gv_name), (kurz, ohne_zusatz(gv_name))):
        treffer = [o for o in client.suche(suchname)
                   if f(gv_name) in schluessel(o) and position(o)
                   and {t[0] for t in o["typen"]} & erlaubt
                   and km(position(o), zentrum) <= max_km]
        if treffer:
            return _waehle(treffer, zentrum)
    return None


KREIS_SCHLUESSEL = ["Staatsform", "Land", "Provinz", "Bezirk", "Kreisart", "Kreisname"]


def gv_abgleichen(client: GovClient, df_gv: pd.DataFrame, gesucht: set = None, fortschritt=print,
                  korrekturen: pd.DataFrame = None) -> pd.DataFrame:
    """
    Ordnet jeder Zeile des Gemeindeverzeichnisses ein GOV-Objekt zu.

    Args:
        gesucht: Gemeindenamen, für die bei fehlendem Treffer im Kreis frei gesucht
                 wird (z.B. nur die im Adressbuch vorkommenden); None = keine freie Suche
        korrekturen: Tabelle gov_id, lat, lon mit Positionen, die das GOV falsch hat

    Returns:
        Kopie des GV mit gov_kreis_id, gov_id, gov_methode, lat, lon, lage_id (GOV-Objekt,
        dessen Lage gilt), wikidata
    """
    ergebnis = df_gv.copy()
    for spalte in ["gov_kreis_id", "gov_kreis_treffer", "gov_id", "gov_name", "gov_methode", "lat", "lon",
                   "lage_id", "wikidata"]:
        ergebnis[spalte] = None
    objekte = {}
    gruppen = list(ergebnis.groupby(KREIS_SCHLUESSEL, dropna=False).groups.items())
    # Erst Landkreise, dann Städte: Eine Stadt ist ihr einziger Treffer, gleichnamige Städte
    # (Neustadt) unterscheidet nur die Lage nahe den schon gefundenen Gemeinden des Bezirks
    gruppen.sort(key=lambda g: ergebnis.at[g[1][0], "Kreisart"] in STADT_KREISARTEN)
    bezirk = ["Staatsform", "Land", "Provinz", "Bezirk"]
    for nr, (_, zeilen) in enumerate(gruppen, 1):
        kreis = ergebnis.loc[zeilen[0]]
        namen = ergebnis.loc[zeilen, "Gemeindename"].dropna().astype(str).tolist()
        nahe = None
        for ebene in (bezirk, bezirk[:3], bezirk[:2]):  # Bezirk, sonst Provinz, sonst Land (Berlin)
            nachbarn = ergebnis[(ergebnis[ebene].fillna("") == kreis[ebene].fillna("")).all(axis=1)
                                & ergebnis["lat"].notna()]
            if len(nachbarn):
                nahe = (pd.to_numeric(nachbarn["lat"]).median(), pd.to_numeric(nachbarn["lon"]).median())
                break
        gefunden = kreis_finden(client, kreis["Kreisname"], kreis["Kreisart"], namen, nahe)
        if nr % 50 == 0:
            fortschritt(f"      Kreise {nr}/{len(gruppen)}, GOV-Anfragen bisher {client.anfragen}")
        if not gefunden:
            continue
        # Mittelpunkt aus den Gemeinden; ist das GOV dort lückenhaft (Elsaß-Lothringen), die Kreisposition
        mit_position = [g for g in gefunden["gemeinden"] if position(g)]
        zentrum = mittelpunkt(mit_position) if len(mit_position) >= 3 else position(gefunden["kreis"])
        ergebnis.loc[zeilen, "gov_kreis_id"] = gefunden["kreis"]["id"]
        ergebnis.loc[zeilen, "gov_kreis_treffer"] = gefunden["treffer"]
        for i in zeilen:
            name = ergebnis.at[i, "Gemeindename"]
            if pd.isna(name):
                continue
            obj, methode = gemeinde_im_kreis(name, gefunden["gemeinden"], zentrum), "kreis"
            if obj is None and gesucht is not None and name in gesucht:
                obj, methode = gemeinde_per_suche(client, name, zentrum), "suche"
            if obj is not None:
                objekte[obj["id"]] = obj
                ergebnis.loc[i, ["gov_id", "gov_name", "gov_methode", "lat", "lon", "lage_id", "wikidata"]] = [
                    obj["id"], namen_am(obj)[0], methode, obj["lat"], obj["lon"],
                    obj["id"] if position(obj) else None, obj["wikidata"]]
    if gesucht is not None:
        ergebnis = gemittelte_ersetzen(client, ergebnis, objekte, gesucht, fortschritt)
    if korrekturen is not None:
        ergebnis = positionen_korrigieren(ergebnis, korrekturen)
    return lage_pruefen(ergebnis)


def lage_pruefen(gv_gov: pd.DataFrame, max_km: float = 60) -> pd.DataFrame:
    """
    Verwirft Koordinaten, die weit vom Mittelpunkt ihres Kreises liegen. Das GOV-Objekt
    stimmt dann meist (es gehört laut GOV zum Kreis), aber seine Position ist ein
    Eingabefehler im GOV (Jägerup bei Hadersleben liegt dort 2.000 km entfernt).
    """
    mitte = gv_gov.groupby(KREIS_SCHLUESSEL, dropna=False)[["lat", "lon"]].transform(
        lambda x: pd.to_numeric(x).median())
    lat, lon = pd.to_numeric(gv_gov["lat"]), pd.to_numeric(gv_gov["lon"])
    abstand = ((lat - mitte["lat"]) ** 2 + ((lon - mitte["lon"]) * (lat * math.pi / 180).map(math.cos)) ** 2) ** 0.5 * 111.2
    weit = abstand > max_km
    gv_gov.loc[weit, ["lat", "lon"]] = None
    return gv_gov


def positionen_korrigieren(tabelle: pd.DataFrame, korrekturen: pd.DataFrame,
                           id_spalte: str = "gov_id", lat: str = "lat", lon: str = "lon") -> pd.DataFrame:
    """
    Ersetzt GOV-Positionen, die nachweislich falsch sind, durch die Werte aus der
    Korrekturtabelle (data/reference/gov/positionen_korrektur.csv). Beim Stadtkreis
    Berlin hat das GOV den Punkt über das heutige Stadtgebiet gemittelt; er liegt am Wannsee.
    """
    tabelle = tabelle.copy()
    ersatz = korrekturen.set_index("gov_id")
    betroffen = tabelle[id_spalte].isin(ersatz.index)
    tabelle.loc[betroffen, lat] = tabelle.loc[betroffen, id_spalte].map(ersatz["lat"])
    tabelle.loc[betroffen, lon] = tabelle.loc[betroffen, id_spalte].map(ersatz["lon"])
    return tabelle


def gemittelt(lat, lon) -> bool:
    """
    Bei vielen Gemeinden ist die GOV-Lage der Mittelpunkt ihrer Teile, nicht der Ort selbst
    (Ulm liegt dann bei Lonsee, Konstanz bei Überlingen). Erkennbar an mehr als 7
    Nachkommastellen; das Runden fängt Gleitkomma-Reste wie 51.283455000000004 ab.
    """
    return any(len(f"{round(float(x), 10):.10f}".rstrip("0").split(".")[1]) > 7 for x in (lat, lon))


def siedlung_finden(client: GovClient, gv_name: str, obj: dict, kreis_passt, max_km: float = 30):
    """
    Gleichnamige Siedlung mit eigener Lage zum gemittelten Objekt obj. Damit kein Namensvetter
    gewinnt (Sulz bei Bad Rippoldsau statt Sulz am Neckar), muss sie im GOV mit obj verbunden
    sein (Teil davon oder gleiches übergeordnetes Objekt) oder kreis_passt(lat, lon) erfüllen.
    """
    punkt, eltern = position(obj), {t[0] for t in obj["teil_von"]}
    erlaubt = set(GEMEINDE_TYPEN) | set(SIEDLUNG_TYPEN)
    gutsbezirk = {108}  # liegt beim Gut, nicht im Ort (Bargteheide, 'Fulda, Oberförsterei')

    def passt(o):
        teile = {t[0] for t in o["teil_von"]}
        return obj["id"] in teile or bool(eltern & teile) or kreis_passt(*position(o))

    # Lagezusätze zählen nicht ('Weißwasser/O.L.', 'Fischbach bei Nürnberg'), ein Komma-Zusatz
    # meint aber eine eigene Einheit ('Fulda, Oberförsterei') - außer der GV-Name hat selbst einen
    def ohne_lagezusatz(name):
        return voll(name) if "," in str(name) else kurz(name)

    for f, formen in ((voll, (voll, ohne_lagezusatz)), (kurz, (voll, kurz))):
        if f is kurz and kurz(gv_name) == voll(gv_name):
            break
        treffer = [o for o in client.suche(ohne_zusatz(gv_name))
                   if f(gv_name) in schluessel(o, formen) and o["id"] != obj["id"] and position(o)
                   and not gemittelt(*position(o)) and {t[0] for t in o["typen"]} & erlaubt
                   and not {t[0] for t in o["typen"]} & gutsbezirk
                   and km(position(o), punkt) <= max_km]
        if treffer:
            treffer = [o for o in treffer if passt(o)]
            return min(treffer, key=lambda o: km(position(o), punkt)) if treffer else None
    return None


def gemittelte_ersetzen(client: GovClient, gv_gov: pd.DataFrame, objekte: dict, gesucht: set,
                        fortschritt=print) -> pd.DataFrame:
    """
    Ersetzt gemittelte Lagen der gesuchten Gemeinden durch die gleichnamige Siedlung
    (siedlung_finden) und trägt deren GOV-ID in lage_id ein. Für die Kreisprüfung zählen nur
    Kreismitten aus nicht gemittelten Punkten; der eigene Kreis muss unter den zwei nächsten
    sein. Hat er keine solche Mitte (Stadtkreise), genügt der Regierungsbezirk.
    """
    gv_gov = gv_gov.copy()
    hat = gv_gov["lat"].notna()
    mittel = pd.Series(False, index=gv_gov.index)
    mittel[hat] = [gemittelt(a, b) for a, b in zip(gv_gov.loc[hat, "lat"], gv_gov.loc[hat, "lon"])]
    kreise = kreis_mittelpunkte(gv_gov[~mittel])
    kreis_namen = [tuple(k) for k in kreise[KREIS_SCHLUESSEL].fillna("").itertuples(index=False)]
    zeilen = gv_gov.index[mittel & gv_gov["Gemeindename"].isin(gesucht)]
    for nr, i in enumerate(zeilen, 1):
        if nr % 500 == 0:
            fortschritt(f"      Gemittelte Lagen {nr}/{len(zeilen)}, GOV-Anfragen bisher {client.anfragen}")
        eigener = tuple(gv_gov.loc[i, KREIS_SCHLUESSEL].fillna(""))

        def kreis_passt(lat, lon, eigener=eigener):
            abstand = (kreise["lat"] - lat) ** 2 + ((kreise["lon"] - lon) * math.cos(math.radians(lat))) ** 2
            naechste = [kreis_namen[k] for k in abstand.nsmallest(2).index]
            if eigener in kreis_namen:
                return eigener in naechste
            return naechste[0][:4] == eigener[:4]

        siedlung = siedlung_finden(client, gv_gov.at[i, "Gemeindename"], objekte[gv_gov.at[i, "gov_id"]], kreis_passt)
        if siedlung is not None:
            gv_gov.loc[i, ["lat", "lon", "lage_id"]] = [siedlung["lat"], siedlung["lon"], siedlung["id"]]
    return gv_gov


# ---------------------------------------------------------------------------
# Schritt 4: Wohnorte ohne GV-Treffer (meist Ortsteile)
# ---------------------------------------------------------------------------

STICHTAG_1909 = julianisch(1909, 7, 1)  # Erscheinen des Adressbuchs


def kreis_mittelpunkte(gv_gov: pd.DataFrame) -> pd.DataFrame:
    """Ein Punkt pro GV-Kreis: Median der zugeordneten Gemeinden."""
    mit_position = gv_gov.dropna(subset=["lat", "lon"])
    punkte = mit_position.groupby(KREIS_SCHLUESSEL, dropna=False)[["lat", "lon"]].median().reset_index()
    return punkte.astype({"lat": float, "lon": float})


def gebiet_des_punkts(punkt: tuple, kreise: pd.DataFrame, max_km: float = 35):
    """
    Index des nächstgelegenen Kreismittelpunkts - eine grobe Landkarte der Kreise von 1910.
    None, wenn kein Kreis näher als max_km liegt (Punkt außerhalb des Reichs).
    """
    abstand = (kreise["lat"] - punkt[0]) ** 2 + ((kreise["lon"] - punkt[1]) * math.cos(math.radians(punkt[0]))) ** 2
    naechster = abstand.idxmin()
    return naechster if math.sqrt(abstand[naechster]) * 111.2 <= max_km else None


def gemeinde_1910(client: GovClient, obj: dict, bekannt: dict, tiefe: int = 3, gv_orte: dict = None):
    """
    GOV-ID der Gemeinde, zu der ein Ort am 1.12.1910 gehörte (dem Stand des GV).
    bekannt: GOV-IDs, die einer GV-Gemeinde zugeordnet sind.
    gv_orte: Name -> [(GOV-ID, Position)] der GV-Gemeinden, um Dubletten im GOV zu erkennen
    """
    if obj["id"] in bekannt:
        return obj["id"]
    dublette = gleiche_gemeinde(obj, gv_orte) if gv_orte else None
    if dublette:
        return dublette
    if tiefe == 0:
        return None
    for ref in [t[0] for t in obj["teil_von"] if gilt(t, STICHTAG_1910)]:
        if ref in bekannt:
            return ref
        for eltern in client.abfrage("getObject", itemId=ref):
            gefunden = gemeinde_1910(client, eltern, bekannt, tiefe - 1, gv_orte)
            if gefunden:
                return gefunden
    return None


def gleiche_gemeinde(obj: dict, gv_orte: dict, max_km: float = 5):
    """
    Das GOV führt manche Gemeinden doppelt (Friedrichsfelde bei Berlin), Städte oft zusätzlich
    als Stadtkreis (Danzig). Ein solches Objekt gilt als dieselbe Gemeinde wie im GV, wenn der
    Name passt und beide nah beieinander liegen.
    """
    if not (typen_am(obj) & (set(GEMEINDE_TYPEN) | STADT_TYPEN)) or not position(obj):
        return None
    for name in schluessel(obj):
        for gov_id, punkt in gv_orte.get(name, []):
            if km(position(obj), punkt) <= max_km:
                return gov_id
    return None


def _orte_gruppieren(objekte: list, max_km: float = 4) -> list:
    """Objekte am selben Ort zusammenfassen (Gemeinde, Dorf, Stadtteil gleichen Namens)."""
    gruppen = []
    for o in objekte:
        for gruppe in gruppen:
            if km(position(o), position(gruppe[0])) < max_km:
                gruppe.append(o)
                break
        else:
            gruppen.append([o])
    return gruppen


def ortsteil_finden(client: GovClient, ort: str, im_gebiet, bekannt: dict, einwohner: dict, kreis_passt=None,
                    gv_orte: dict = None):
    """
    Sucht einen Wohnort ohne GV-Treffer im GOV.

    Args:
        im_gebiet: Funktion (lat, lon) -> bool, liegt der Punkt im Gebiet des Kennzeichens?
        bekannt: GOV-ID -> GV-Zeile (für die Gemeinde 1910)
        einwohner: GOV-ID -> Einwohner 1910 (bei mehreren Orten gewinnt die größere Gemeinde)
        kreis_passt: optional Funktion (lat, lon) -> bool für die Kreisangabe im Adressbuch
        gv_orte: siehe gemeinde_1910

    Returns:
        dict(objekt, gemeinde_1910, mehrdeutig) oder None
    """
    basis = zusatz_trennen(ort)[0]
    erlaubt = set(GEMEINDE_TYPEN) | set(SIEDLUNG_TYPEN)
    for variante in dict.fromkeys([ort] + ([basis] if basis else []) + schreibweisen(basis or ort)[:3]):
        treffer = [o for o in client.suche(variante)
                   if voll(variante) in schluessel(o) and position(o)
                   and {t[0] for t in o["typen"]} & erlaubt and im_gebiet(*position(o))]
        if not treffer:
            continue
        gruppen = _orte_gruppieren(treffer)
        if kreis_passt and len(gruppen) > 1:
            gruppen = [g for g in gruppen if kreis_passt(*position(g[0]))] or gruppen

        def bewertung(gruppe):
            gemeinde = next((x for x in (gemeinde_1910(client, o, bekannt, gv_orte=gv_orte) for o in gruppe) if x), None)
            return einwohner.get(gemeinde, 0) if gemeinde else -1, gemeinde

        bewertet = sorted(((bewertung(g), g) for g in gruppen), key=lambda x: x[0][0], reverse=True)
        (_, gemeinde), gruppe = bewertet[0]
        return {
            "objekt": _waehle(gruppe, None, STICHTAG_1909),  # Gemeinde von 1909 vor Ortsteil
            "gemeinde_1910": gemeinde,
            "mehrdeutig": len(gruppen) > 1,
        }
    return None


# ---------------------------------------------------------------------------
# Adressbuch verknüpfen
# ---------------------------------------------------------------------------

GV_SCHLUESSEL = ["Land", "Provinz", "Bezirk", "Kreisname", "Gemeindename"]
AAB_GV_SCHLUESSEL = ["_GV_Land", "_GV_Provinz", "_GV_Bezirk", "_GV_Kreisname", "_GV_Gemeindename"]

OUTPUT_COLUMNS = [
    "idx", "Wohnort", "Wohnort_korrigiert", "_GV_Match_Qualitaet",
    "Gemeinde_1910", "Kreis_1910",
    "GOV_ID", "GOV_Name", "GOV_Methode", "GOV_Gemeinde_1910_ID",
    "Lat", "Lon", "GOV_Lage_ID", "Wikidata",
]


def _gebiet_pruefer(kreise: pd.DataFrame, gebiet: pd.Series):
    """(lat, lon) -> liegt der nächste Kreismittelpunkt im Gebiet?"""
    innen = [im_gebiet({"staatsform": k.Staatsform, "land": k.Land, "provinz": k.Provinz, "bezirk": k.Bezirk,
                        "kreisname": k.Kreisname, "kreisart": k.Kreisart}, gebiet)
             for k in kreise.itertuples()]
    def pruefen(lat, lon):
        kreis = gebiet_des_punkts((lat, lon), kreise)
        return kreis is not None and innen[kreise.index.get_loc(kreis)]
    return pruefen


def orte_verknuepfen(df: pd.DataFrame, gv_gov: pd.DataFrame, gebiete: pd.DataFrame,
                     client: GovClient, fortschritt=print) -> pd.DataFrame:
    """
    Ergänzt die Ortszuordnung (Ausgabe von orte.py) um GOV-Kennung, Koordinaten und
    die Gemeinde 1910.

    GOV_Methode:
        kreis                GV-Gemeinde unter den GOV-Gemeinden ihres Kreises gefunden
        suche                GV-Gemeinde per Namenssuche in der Nähe des Kreises gefunden
        ortsteil             Wohnort ohne GV-Treffer, im GOV im Gebiet gefunden
                             (meist 1909 noch selbständig oder Ortsteil)
        ortsteil_mehrdeutig  wie ortsteil, aber mehrere gleichnamige Orte im Gebiet

    GOV_Lage_ID: GOV-Objekt, dessen Lage in Lat/Lon steht - meist GOV_ID, bei gemittelter
    Lage die gleichnamige Siedlung (siehe gemittelte_ersetzen)
    """
    gv_gov = gv_gov.copy()
    gefunden = gv_gov.dropna(subset=["gov_id"]).drop_duplicates(GV_SCHLUESSEL)
    spalten = {"gov_id": "GOV_ID", "gov_name": "GOV_Name", "gov_methode": "GOV_Methode",
               "lat": "Lat", "lon": "Lon", "lage_id": "GOV_Lage_ID", "wikidata": "Wikidata"}
    result = df.merge(gefunden[GV_SCHLUESSEL + list(spalten)].rename(columns=spalten),
                      left_on=AAB_GV_SCHLUESSEL, right_on=GV_SCHLUESSEL, how="left")
    result["Gemeinde_1910"] = result["_GV_Gemeindename"]
    result["Kreis_1910"] = result["_GV_Kreisname"]
    result["GOV_Gemeinde_1910_ID"] = result["GOV_ID"]

    # Wohnorte ohne (passenden) GV-Treffer im GOV suchen
    # Teilen sich mehrere GV-Zeilen ein GOV-Objekt (Dorf und Rittergut), gilt die größte
    bekannt = {r.gov_id: r for r in gefunden.sort_values("Einwohner 1910").itertuples()}
    einwohner = dict(zip(gefunden["gov_id"], gefunden["Einwohner 1910"].fillna(0)))
    gv_orte = {}
    for r in gefunden.dropna(subset=["lat", "lon"]).itertuples():
        for name in {voll(r.Gemeindename), kurz(r.Gemeindename)}:
            gv_orte.setdefault(name, []).append((r.gov_id, (r.lat, r.lon)))
    kreise = kreis_mittelpunkte(gv_gov)
    offen = result["_GV_Match_Qualitaet"].isin(["nicht_gefunden", "ausserhalb_gebiet"]) & \
        result["_Gebiet_Kennzeichen"].isin(gebiete.index)
    faelle = result[offen].groupby(["Wohnort_korrigiert", "_Gebiet_Kennzeichen", "Kreis_Stadt"], dropna=False).groups
    pruefer = {}
    for nr, ((ort, kennzeichen, kreis_angabe), zeilen) in enumerate(faelle.items(), 1):
        if nr % 200 == 0:
            fortschritt(f"      Wohnorte {nr}/{len(faelle)}, GOV-Anfragen bisher {client.anfragen}")
        if kennzeichen not in pruefer:
            pruefer[kennzeichen] = _gebiet_pruefer(kreise, gebiete.loc[kennzeichen])
        kreis_passt = None
        if pd.notna(kreis_angabe) and normalize_kreis(kreis_angabe):
            k = normalize_kreis(kreis_angabe).lower()
            def kreis_passt(lat, lon, k=k):
                kreis = gebiet_des_punkts((lat, lon), kreise)
                return kreis is not None and k == normalize_kreis(kreise.loc[kreis, "Kreisname"]).lower()
        treffer = ortsteil_finden(client, str(ort), pruefer[kennzeichen], bekannt, einwohner, kreis_passt, gv_orte)
        if treffer is None:
            continue
        obj, gemeinde = treffer["objekt"], bekannt.get(treffer["gemeinde_1910"])
        lage = obj
        if gemittelt(*position(obj)):
            lage = siedlung_finden(client, str(ort), obj, pruefer[kennzeichen]) or obj
        result.loc[zeilen, ["GOV_ID", "GOV_Name", "GOV_Methode", "Lat", "Lon", "GOV_Lage_ID", "Wikidata"]] = [
            obj["id"], namen_am(obj, STICHTAG_1909)[0],
            "ortsteil_mehrdeutig" if treffer["mehrdeutig"] else "ortsteil",
            lage["lat"], lage["lon"], lage["id"], obj["wikidata"]]
        result.loc[zeilen, ["Gemeinde_1910", "Kreis_1910", "GOV_Gemeinde_1910_ID"]] = [
            gemeinde.Gemeindename if gemeinde else None,
            gemeinde.Kreisname if gemeinde else None,
            treffer["gemeinde_1910"]]
    return result


def run(config: dict) -> pd.DataFrame:
    """Pipeline-Schritt: liest aab_orte, schreibt aab_gov und die Referenz gv1910_gov."""
    from config_loader import get_csv_settings, get_path
    from orte import load_gebiete

    sep = get_csv_settings(config)["separator"]
    root = config["_project_root"]
    client = GovClient(root / "data/cache/gov/gov_cache.jsonl.gz")
    df = pd.read_csv(get_path(config, "processed", "aab_orte"), sep=sep)
    df_gv = pd.read_excel(get_path(config, "raw", "gemeindeverzeichnis_1910"))
    gebiete = load_gebiete(get_path(config, "reference", "kennzeichen_gebiete"))
    korrekturen = pd.read_csv(get_path(config, "reference", "gov_positionen"), sep="\t")

    try:
        gv_gov = gv_abgleichen(client, df_gv, gesucht=set(df["_GV_Gemeindename"].dropna()),
                               korrekturen=korrekturen)
        result = orte_verknuepfen(df, gv_gov, gebiete, client)
        # auch Ortsteile können direkt auf ein korrigiertes Objekt fallen
        result = positionen_korrigieren(result, korrekturen, "GOV_ID", "Lat", "Lon")
    finally:
        if client.anfragen:
            client.packen()
    for gruppe, name, tabelle in [("reference", "gv1910_gov", gv_gov),
                                  ("processed", "aab_gov", result[OUTPUT_COLUMNS])]:
        pfad = get_path(config, gruppe, name)
        pfad.parent.mkdir(parents=True, exist_ok=True)
        tabelle.to_csv(pfad, sep=sep, index=False)

    print(f"      GOV-Anfragen: {client.anfragen} (Rest aus dem Cache)")
    for methode, n in result["GOV_Methode"].value_counts(dropna=False).items():
        print(f"      {str(methode):20} {n:6,}")
    return result[OUTPUT_COLUMNS]
