"""Tests für src/gov.py - ohne Netz, mit nachgebauten GOV-Objekten nach echten Vorbildern."""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import gov  # noqa: E402

J1900 = gov.julianisch(1900)
J1910_01 = gov.julianisch(1910, 1, 1)
J1910_04 = gov.julianisch(1910, 4, 1)


def obj(id, namen, typen, lat=None, lon=None, teil_von=(), wikidata=None):
    """Kompaktes GOV-Objekt; namen/typen/teil_von ohne Zeitraum gelten immer."""
    def mit_zeit(eintraege):
        return [list(e) + [None, None] if len(e) in (1, 2) and not isinstance(e[-1], (int, type(None)))
                else list(e) for e in eintraege]
    return {
        "id": id,
        "namen": [[n, "deu", None, None] if isinstance(n, str) else n for n in namen],
        "typen": [[t, None, None] if isinstance(t, int) else t for t in typen],
        "teil_von": [[t, None, None] if isinstance(t, str) else t for t in teil_von],
        "lat": lat, "lon": lon, "wikidata": wikidata, "gemeindeschluessel": [], "einwohner_1910": None,
    }


class FakeClient:
    """Antwortet aus Tabellen statt über das Netz."""

    def __init__(self, suche=None, suche_typ=None, nachfahren=None, objekte=None):
        self._suche, self._suche_typ = suche or {}, suche_typ or {}
        self._nachfahren, self._objekte = nachfahren or {}, objekte or {}
        self.anfragen = 0

    def suche(self, name):
        return self._suche.get(name, [])

    def suche_typ(self, name, typen):
        return self._suche_typ.get(name, [])

    def nachfahren(self, parent_id, typen, datum=gov.STICHTAG_1910):
        return self._nachfahren.get(parent_id, [])

    def abfrage(self, operation, **params):
        return [self._objekte[params["itemId"]]] if params.get("itemId") in self._objekte else []


# --- Grundlagen --------------------------------------------------------------

def test_julianisch():
    assert gov.STICHTAG_1910 == 2419007


@pytest.mark.parametrize("a, b", [
    ("Neustadt (Westpreußen)", "Neustadt in Westpreußen"),
    ("Neustadt a. d. Aisch", "Neustadt an der Aisch"),
    ("Neu-Ruppin", "Neu Ruppin"),
])
def test_voll_gleich(a, b):
    assert gov.voll(a) == gov.voll(b)


@pytest.mark.parametrize("name, erwartet", [
    ("Berthelsdorf/Erzgeb.", "berthelsdorf"),
    ("Osterode in Ostpreußen", "osterode"),
    ("Lichtenberg (Erzgeb.)", "lichtenberg"),
    ("Bräunsdorf, Rittergut", "braeunsdorf"),
    ("Wangen im Allgäu", "wangen"),
])
def test_kurz(name, erwartet):
    assert gov.kurz(name) == erwartet


def test_objekt_kompakt_mit_zeitraeumen():
    xml = (
        '<o xmlns:g="http://gov.genealogy.net/data"><g:object id="KALALKJO30LW">'
        '<g:position lon="6.99" lat="50.93" type="c"/>'
        '<g:external-reference value="wikidata:Q1234"/>'
        '<g:name lang="deu" value="Kalk"/>'
        f'<g:type value="18"><g:timespan><g:end jd="{J1910_04}" precision="2"/></g:timespan></g:type>'
        '<g:population value="26000" year="1910"/>'
        '<g:part-of ref="object_1284150" begin-year="1856"/>'
        '</g:object></o>')
    o = gov.objekt_kompakt(ET.fromstring(xml).find(gov.D + "object"))
    assert o["id"] == "KALALKJO30LW"
    assert (o["lat"], o["lon"], o["wikidata"], o["einwohner_1910"]) == (50.93, 6.99, "Q1234", 26000)
    assert o["typen"] == [[18, None, J1910_04]]
    assert o["teil_von"][0][1] == gov.julianisch(1856)
    # am 1.12.1910 war Kalk keine Gemeinde mehr
    assert gov.typen_am(o, gov.STICHTAG_1910) == set()
    assert gov.typen_am(o, J1900) == {18}


# --- Kreise und Gemeinden ----------------------------------------------------

def test_kreis_finden_waehlt_nach_gemeinden():
    """Zwei Kreise 'Neustadt' - gewählt wird der, unter dem die GV-Gemeinden liegen."""
    falsch = obj("k1", ["Neustadt an der Aisch"], [110])
    richtig = obj("k2", ["Neustadt in Westpreußen"], [36])
    client = FakeClient(
        suche_typ={"Neustadt": [falsch, richtig]},
        nachfahren={"k1": [obj("g1", ["Ipsheim"], [18])],
                    "k2": [obj("g2", ["Rheda"], [18]), obj("g3", ["Putzig"], [150])]})
    gefunden = gov.kreis_finden(client, "Neustadt (Westpreußen)", "Kreis", ["Rheda", "Putzig", "Gnewau"])
    assert gefunden["kreis"]["id"] == "k2"
    assert gefunden["treffer"] == 2


def test_kreis_finden_stadtkreis_vor_landkreis():
    """'Leipzig' als Stadt: die kreisfreie Stadt, nicht die Amtshauptmannschaft."""
    stadt = obj("s", ["Leipzig"], [95])
    land = obj("l", ["Leipzig"], [99])
    client = FakeClient(suche_typ={"Leipzig": [land, stadt]},
                        nachfahren={"l": [obj("g", ["Leipzig"], [18])], "s": []})
    assert gov.kreis_finden(client, "Leipzig", "Stadt", ["Leipzig"])["kreis"]["id"] == "s"
    assert gov.kreis_finden(client, "Leipzig", "Amtshauptmannschaft", ["Leipzig"])["kreis"]["id"] == "l"


def test_gemeinde_im_kreis_ohne_zusatz():
    gemeinden = [obj("b", ["Berthelsdorf/Erzgeb."], [18], 50.86, 13.36)]
    assert gov.gemeinde_im_kreis("Berthelsdorf", gemeinden, None)["id"] == "b"
    assert gov.gemeinde_im_kreis("Bräunsdorf, Rittergut", gemeinden, None) is None


def test_gemeinde_per_suche_nur_in_der_naehe():
    nah = obj("nah", ["Curslack"], [55], 53.45, 10.23)
    fern = obj("fern", ["Curslack"], [55], 48.0, 11.0)
    client = FakeClient(suche={"Curslack": [fern, nah]})
    assert gov.gemeinde_per_suche(client, "Curslack", (53.48, 10.21))["id"] == "nah"
    assert gov.gemeinde_per_suche(client, "Curslack", (50.0, 8.0)) is None


# --- Ortsteile ----------------------------------------------------------------

def test_gemeinde_1910_ueber_teil_von():
    """Stötteritz wurde am 1.1.1910 nach Leipzig eingemeindet."""
    leipzig = obj("LEIPZIG", ["Leipzig"], [95])
    stoetteritz = obj("STOE", ["Stötteritz"], [55, 40], 51.32, 12.43,
                      teil_von=[["AH_LEIPZIG", None, J1910_01 - 1], ["LEIPZIG", J1910_01, None]])
    assert gov.gemeinde_1910(FakeClient(), stoetteritz, {"LEIPZIG": 1}) == "LEIPZIG"


def test_gemeinde_1910_ueber_zwischenebene():
    koeln = obj("KOELN", ["Köln"], [95])
    bezirk = obj("BEZ", ["Kalk"], [280], teil_von=["KOELN"])
    kalk = obj("KALK", ["Kalk"], [54], 50.93, 6.98, teil_von=["BEZ"])
    client = FakeClient(objekte={"BEZ": bezirk})
    assert gov.gemeinde_1910(client, kalk, {"KOELN": 1}) == "KOELN"


def test_ortsteil_finden_nur_im_gebiet():
    """Kalk bei Köln, nicht das gleichnamige Kalk in Ostpreußen."""
    koeln = obj("KOELN", ["Köln"], [95], 50.94, 6.96)
    kalk_gemeinde = obj("KALK_G", ["Kalk"], [[18, None, J1910_04]], 50.937, 6.998,
                        teil_von=[["BGM", None, J1910_04]])
    kalk_teil = obj("KALK_T", ["Kalk"], [54], 50.93, 6.98, teil_von=[["KOELN", J1910_01, None]])
    kalk_ost = obj("KALK_O", ["Kalk"], [129], 54.80, 20.18)
    client = FakeClient(suche={"Kalk": [kalk_ost, kalk_gemeinde, kalk_teil]})
    rheinland = lambda lat, lon: lon < 10  # noqa: E731
    treffer = gov.ortsteil_finden(client, "Kalk", rheinland, {"KOELN": 1}, {"KOELN": 516527})
    assert treffer["objekt"]["id"] == "KALK_G"      # 1909 noch eigene Gemeinde
    assert treffer["gemeinde_1910"] == "KOELN"      # Ende 1910 Teil von Köln
    assert not treffer["mehrdeutig"]


def test_ortsteil_finden_groessere_gemeinde_bei_mehrdeutigkeit():
    a = obj("A", ["Heide"], [55], 51.0, 7.0, teil_von=["KLEIN"])
    b = obj("B", ["Heide"], [55], 51.5, 7.5, teil_von=["GROSS"])
    client = FakeClient(suche={"Heide": [a, b]})
    treffer = gov.ortsteil_finden(client, "Heide", lambda lat, lon: True,
                                  {"KLEIN": 1, "GROSS": 1}, {"KLEIN": 500, "GROSS": 90000})
    assert treffer["gemeinde_1910"] == "GROSS"
    assert treffer["mehrdeutig"]


def test_voll_umlaute():
    assert gov.voll("Ötzsch") == gov.voll("Oetzsch")


def test_gebiet_des_punkts_ausserhalb():
    import pandas as pd
    kreise = pd.DataFrame({"lat": [51.34, 50.92], "lon": [12.37, 13.34]})
    assert gov.gebiet_des_punkts((51.30, 12.40), kreise) == 0
    assert gov.gebiet_des_punkts((52.54, 11.39), kreise) is None  # Altmark, weit weg


def test_cache_gepackt(tmp_path):
    pfad = tmp_path / "cache.jsonl.gz"
    client = gov.GovClient(pfad)
    client.cache["b|{}"] = [obj("B", ["Bremen"], [24])]
    client.cache["a|{}"] = []
    client.packen()
    neu = gov.GovClient(pfad, offline=True)
    assert neu.cache == client.cache
    assert neu.abfrage("unbekannt") == []


def test_getobject_antwort_mit_out(tmp_path, monkeypatch):
    """getObject liefert <out id=...> statt <object> - beides muss gelesen werden."""
    xml = ('<e xmlns:g="http://gov.genealogy.net/data"><r><out id="TORGAUJO61MN">'
           '<g:name lang="deu" value="Torgau"/><g:type value="275"/></out></r></e>')
    monkeypatch.setattr(gov, "_soap_request", lambda operation, params: ET.fromstring(xml))
    client = gov.GovClient(tmp_path / "cache.jsonl")
    assert [o["id"] for o in client.abfrage("getObject", itemId="TORGAUJO61MN")] == ["TORGAUJO61MN"]


def test_kreis_ueber_kreisstadt():
    """Kreis Torgau findet die Namenssuche nicht, wohl aber die Stadt Torgau und ihr part-of."""
    stadt = obj("TORGAU", ["Torgau"], [275], teil_von=[["KR_TORGAU", None, J1910_04 + 9000]])
    kreis = obj("KR_TORGAU", ["Torgau"], [32])
    client = FakeClient(suche={"Torgau": [stadt]}, objekte={"KR_TORGAU": kreis},
                        nachfahren={"KR_TORGAU": [stadt, obj("B", ["Belgern"], [275])]})
    gefunden = gov.kreis_finden(client, "Torgau", "Kreis", ["Torgau", "Belgern"])
    assert gefunden["kreis"]["id"] == "KR_TORGAU"
    assert gefunden["treffer"] == 2


def test_gemeinde_1910_dublette_im_gov():
    """Friedrichsfelde steht zweimal im GOV; Karlshorst hängt an der Dublette."""
    dublette = obj("FF2", ["Friedrichsfelde"], [85], 52.50, 13.52)
    karlshorst = obj("KH", ["Karlshorst"], [121], 52.48, 13.53, teil_von=["FF2"])
    client = FakeClient(objekte={"FF2": dublette})
    gv_orte = {"friedrichsfelde": [("FF1", (52.505, 13.524)), ("FF_OSTPR", (54.3, 21.9))]}
    assert gov.gemeinde_1910(client, karlshorst, {"FF1": 1}) is None
    assert gov.gemeinde_1910(client, karlshorst, {"FF1": 1}, gv_orte=gv_orte) == "FF1"


def test_gemeinde_1910_ueber_stadtkreis_objekt():
    """Langfuhr hängt am Stadtkreis Danzig, das GV kennt die Stadtgemeinde Danzig."""
    stadtkreis = obj("SK_DANZIG", ["Danzig"], [53], 54.367, 18.625)
    langfuhr = obj("LANGFUHR", ["Langfuhr"], [54], 54.38, 18.60, teil_von=["SK_DANZIG"])
    client = FakeClient(objekte={"SK_DANZIG": stadtkreis})
    gv_orte = {"danzig": [("DANZIG", (54.35, 18.65))]}
    assert gov.gemeinde_1910(client, langfuhr, {"DANZIG": 1}, gv_orte=gv_orte) == "DANZIG"


@pytest.mark.parametrize("heute, gv", [("Schwäbisch Gmünd", "Gmünd"), ("Bad Mergentheim", "Mergentheim")])
def test_heutiger_vorsatz(heute, gv):
    assert gov.kurz(gv) in gov.schluessel(obj("x", [heute], [150]))


def test_kreis_finden_gleichnamige_stadt_nach_naehe():
    """Neustadt bei Coburg, nicht Bad Neustadt an der Saale."""
    saale = obj("NES", ["Bad Neustadt an der Saale"], [95], 50.33, 10.22)
    coburg = obj("NEC", ["Neustadt bei Coburg"], [95], 50.33, 11.12)
    client = FakeClient(suche_typ={"Neustadt": [saale, coburg]})
    gefunden = gov.kreis_finden(client, "Neustadt (Herzogtum Coburg)", "Unmittelbare Stadt",
                                ["Neustadt (Herzogtum Coburg)"], nahe=(50.27, 10.97))
    assert gefunden["kreis"]["id"] == "NEC"


def test_gemeinde_im_kreis_genauer_name_vor_vorsatz():
    gemeinden = [obj("BAD", ["Bad Brückenau"], [150]), obj("STADT", ["Brückenau"], [150])]
    assert gov.gemeinde_im_kreis("Brückenau (Stadt)", gemeinden, None)["id"] == "STADT"


def test_lage_pruefen_verwirft_ausreisser():
    import pandas as pd
    gv = pd.DataFrame({k: "x" for k in gov.KREIS_SCHLUESSEL}, index=range(4))
    gv["lat"], gv["lon"] = [55.25, 55.26, 55.24, 31.0], [9.49, 9.50, 9.48, 30.0]
    gv["gov_id"] = ["a", "b", "c", "JAEGERUP"]
    erg = gov.lage_pruefen(gv)
    assert erg["lat"].isna().tolist() == [False, False, False, True]
    assert erg["gov_id"].iloc[3] == "JAEGERUP"


def test_kreis_mit_art_im_namen():
    assert "berlin" in gov.schluessel(obj("x", ["Stadtkreis Berlin"], [53]))


def test_positionen_korrigieren():
    import pandas as pd
    gv = pd.DataFrame({"gov_id": ["object_268796", "andere", None], "lat": [52.43, 51.0, None],
                       "lon": [13.15, 7.0, None]})
    korrektur = pd.DataFrame({"gov_id": ["object_268796"], "lat": [52.5167], "lon": [13.3833]})
    erg = gov.positionen_korrigieren(gv, korrektur)
    assert erg["lat"].tolist()[:2] == [52.5167, 51.0]
    assert erg["lon"].tolist()[:2] == [13.3833, 7.0]
