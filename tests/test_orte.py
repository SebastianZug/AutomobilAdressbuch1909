"""Tests für src/orte.py - die Fälle stammen aus echten Einträgen des Adressbuchs."""

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import orte  # noqa: E402


@pytest.fixture(scope="module")
def gebiete():
    return orte.load_gebiete(ROOT / "data/reference/kennzeichen/kennzeichen_1909.csv")


def gv_row(name, land, kreis, einwohner, staatsform="Königreich", provinz=None, bezirk=None,
           kreisart="Kreis", gemeindeart="Landgemeinde"):
    return dict(Staatsform=staatsform, Land=land, Provinzart=None, Provinz=provinz, Bezirksart=None,
                Bezirk=bezirk, Kreisart=kreisart, Kreisname=kreis, Gemeindeart=gemeindeart,
                Gemeindename=name, **{"Einwohner 1910": einwohner}, Zusatz=None)


@pytest.fixture(scope="module")
def gv_index():
    df = pd.DataFrame([
        gv_row("Linden in Hannover", "Preußen", "Linden", 73379, provinz="Hannover", bezirk="Hannover",
               kreisart="Stadtkreis", gemeindeart="Stadt"),
        gv_row("Linden", "Preußen", "Uelzen", 222, provinz="Hannover", bezirk="Lüneburg"),
        gv_row("Linden", "Preußen", "Hattingen", 5000, provinz="Westfalen", bezirk="Arnsberg"),
        gv_row("Münster", "Preußen", "Münster", 90254, provinz="Westfalen", bezirk="Münster", gemeindeart="Stadt"),
        gv_row("Münster", "Elsaß-Lothringen", "Colmar", 6000, staatsform="Reichsland", bezirk="Oberelsaß"),
        gv_row("Ostrowo", "Preußen", "Ostrowo", 15000, provinz="Posen", bezirk="Posen", gemeindeart="Stadt"),
        gv_row("Ostrowo bei Gostyn", "Preußen", "Gostyn", 300, provinz="Posen", bezirk="Posen"),
        gv_row("Basel", "Baden", "Lörrach", 100, staatsform="Großherzogtum"),
        gv_row("Arnstadt", "Schwarzburg-Sondershausen", "Arnstadt", 17830, staatsform="Fürstentum"),
        gv_row("Cöthen", "Anhalt", "Cöthen", 23000, staatsform="Herzogtum", gemeindeart="Stadt"),
        gv_row("Küstrin", "Preußen", "Königsberg (Neumark)", 17600, provinz="Brandenburg", bezirk="Frankfurt",
               gemeindeart="Stadt"),
        gv_row("Werdau", "Sachsen", "Zwickau", 20000, bezirk="Zwickau", gemeindeart="Stadt"),
        gv_row("Leubnitz", "Sachsen", "Zwickau", 1000, bezirk="Zwickau"),
        gv_row("Auerbach", "Sachsen", "Auerbach", 12588, bezirk="Zwickau", gemeindeart="Stadt"),
        gv_row("Auerbach", "Sachsen", "Zwickau", 1285, bezirk="Zwickau"),
        gv_row("Feuerbach", "Württemberg", "Stuttgart", 14244, bezirk="Neckarkreis", gemeindeart="Stadt"),
    ])
    return orte.build_gv_index(df)


# --- Schritt 1: Gebiet aus Kennzeichen --------------------------------------

def test_kennzeichen_passt_zur_seite(gebiete):
    assert orte.gebiet_bestimmen("I K", 420, gebiete) == ("I K", False)


def test_vertauschtes_kennzeichen_wird_ueber_seite_korrigiert(gebiete):
    # Buchseite 1058 ist Baden (IV B); erfasst wurde "VI B" (Ober-Elsaß)
    assert orte.gebiet_bestimmen("VI B", 1058, gebiete) == ("IV B", True)


def test_sachsen_ist_nicht_gleich_sachsen(gebiete):
    assert orte.staat_name(gebiete.loc["II"]) == "Königreich Sachsen"
    assert orte.staat_name(gebiete.loc["S"]) == "Großherzogtum Sachsen"
    assert orte.staat_name(gebiete.loc["I M"]) == "Königreich Preußen"
    assert gebiete.loc["I M", "gv_provinz"] == "Sachsen"


def test_seitenbereiche_luekenlos(gebiete):
    g = gebiete.sort_values(["seite_von", "seite_bis"])
    for (_, a), (_, b) in zip(g.iterrows(), g.iloc[1:].iterrows()):
        assert b["seite_von"] in (a["seite_bis"], a["seite_bis"] + 1)


def test_stadt_muenchen_ohne_bezirksamt(gebiete):
    stadt = dict(staatsform="Königreich", land="Bayern", provinz=None, bezirk="Oberbayern",
                 kreisname="München", kreisart="Unmittelbare Stadt")
    bezirksamt = dict(stadt, kreisart="Bezirksamt")
    assert orte.im_gebiet(stadt, gebiete.loc["II A"])
    assert not orte.im_gebiet(bezirksamt, gebiete.loc["II A"])
    assert orte.im_gebiet(bezirksamt, gebiete.loc["II B"])


# --- Schritt 2: Normalisierung ----------------------------------------------

@pytest.mark.parametrize("roh, erwartet, typ", [
    ("Cöln", "Köln", "historische_schreibweise"),
    ("Frankfurt a. M.", "Frankfurt am Main", "abkuerzung"),
    ("Berlin-Schöneberg", "Schöneberg", "stadtpraefix"),
    ("Stadt Dessau", "Dessau", "praefix_entfernt"),
    ("Altona.", "Altona", "trailing_bereinigt"),
])
def test_normalize_ortname(roh, erwartet, typ):
    assert orte.normalize_ortname(roh) == (erwartet, True, typ)


@pytest.mark.parametrize("ort, abschnitt, erwartet", [
    ("Berlin", "Stadt Charlottenburg", "Charlottenburg"),     # Seite 243: nur die Überschrift nennt die Stadt
    ("Berlin", "Stadt Berlin-Schöneberg", "Schöneberg"),
    ("Berlin", "Stadt Berlin-Rixdorf", "Rixdorf"),
    ("Berlin", "Stadt Berlin", "Berlin"),
    ("Wilmersdorf", "Stadt Berlin-Schöneberg", "Wilmersdorf"),
    ("Spandau", "Provinz Brandenburg", "Spandau"),
])
def test_abschnitt_nennt_die_stadt(ort, abschnitt, erwartet):
    assert orte.ort_aus_abschnitt(ort, abschnitt) == erwartet


def test_eingemeindung():
    assert orte.detect_eingemeindung("Kalk", "Köln") == ("Köln", "Kalk")
    assert orte.detect_eingemeindung("Kalk") == (None, None)


def test_feuerbach_blieb_1910_selbstaendig():
    assert orte.detect_eingemeindung("Feuerbach", "Stuttgart Amt") == (None, None)


@pytest.mark.parametrize("ort, stadt, teil", [
    ("Küstrin-Altst", "Küstrin", "Altst"),
    ("Küstrin - Neustadt", "Küstrin", "Neustadt"),
])
def test_stadtteil_gehoert_zur_stadt(gv_index, gebiete, ort, stadt, teil):
    entry, ortsteil = orte.stadtteil_finden(ort, "Brandenburg", gebiete.loc["I E"], gv_index)
    assert (entry["name"], ortsteil) == (stadt, teil)


def test_eigene_gemeinde_geht_vor_stadtteil(gv_index, gebiete):
    # Leubnitz steht als eigene Gemeinde im selben Kreis wie Werdau
    entry, ortsteil = orte.stadtteil_finden("Werdau-Leubnitz", "Zwickau", gebiete.loc["V"], gv_index)
    assert (entry["name"], ortsteil) == ("Leubnitz", None)


@pytest.mark.parametrize("ort, kennzeichen", [
    ("Küstrin-Altst", "I Z"),       # die Stadt liegt nicht im Gebiet des Kennzeichens
    ("Leubnitz-Dorf", "V"),         # vorn steht keine Stadt
    ("Küstrin", "I E"),             # kein Zusatz
])
def test_kein_stadtteil(gv_index, gebiete, ort, kennzeichen):
    assert orte.stadtteil_finden(ort, "", gebiete.loc[kennzeichen], gv_index) is None


def test_kreishauptmannschaft_ist_kein_kreis(gv_index, gebiete):
    # Die Überschrift nennt den ganzen Bezirk, sonst gewänne das Dorf im Kreis Zwickau gegen die Stadt
    for ueberschrift in ("Kreishauptmannschaft Zwickau", "Kreishauptmanschaft Zwickau"):
        assert orte.normalize_kreis(ueberschrift) == ""
    qualitaet, eintrag = orte.match_gv("Auerbach", "", gebiete.loc["V"], gv_index)
    assert (qualitaet, eintrag["kreisname"]) == ("groesste_gemeinde", "Auerbach")


def test_normalize_kreis():
    assert orte.normalize_kreis("Bezirk Adelsheim") == "Adelsheim"
    assert orte.normalize_kreis("Reg.-Bez. Schwaben und Neuburg") == "Schwaben und Neuburg"


@pytest.mark.parametrize("name, kurz", [
    ("Linden in Hannover", "Linden"),
    ("Frankfurt am Main", "Frankfurt"),
    ("Reichenbach (Oberlausitz)", "Reichenbach"),
    ("Syke, Flecken", "Syke"),
    ("Homburg vor der Höhe", "Homburg"),
    ("Rötha, Rittergut", None),
    ("Arnstadt", None),
])
def test_gv_kurzname(name, kurz):
    assert orte.gv_kurzname(name) == kurz


# --- Schritt 3: Gemeindeverzeichnis -----------------------------------------

def test_eindeutig_im_reich(gv_index, gebiete):
    q, e = orte.match_gv("Arnstadt", "Arnstadt", gebiete.loc["S S"], gv_index)
    assert q == "exakt" and e["kreisname"] == "Arnstadt"


def test_gebiet_loest_namensvettern(gv_index, gebiete):
    # Münster im Ober-Elsaß, nicht Münster in Westfalen
    q, e = orte.match_gv("Münster", "Kolmar", gebiete.loc["VI B"], gv_index)
    assert q == "gebiet_eindeutig" and e["kreisname"] == "Colmar"


def test_namenszusatz_stadt_vor_dorf(gv_index, gebiete):
    # "Linden" in der Provinz Hannover ist die Stadt Linden in Hannover, nicht das Dorf bei Uelzen
    q, e = orte.match_gv("Linden", "Hannover", gebiete.loc["I S"], gv_index)
    assert e["name"] == "Linden in Hannover"


def test_gleich_guter_kreiskontext_waehlt_groesste(gv_index, gebiete):
    q, e = orte.match_gv("Ostrowo", "Posen", gebiete.loc["I Y"], gv_index)
    assert q == "bezirk_match" and e["name"] == "Ostrowo"


def test_ausserhalb_gebiet(gv_index, gebiete):
    # Asch liegt in Böhmen, der Name existiert nur in anderen Staaten
    q, e = orte.match_gv("Arnstadt", "Oberfranken", gebiete.loc["II H"], gv_index)
    assert q == "ausserhalb_gebiet"


def test_c_k_schreibweise_im_gebiet(gv_index, gebiete):
    # "Köthen" steht im GV als "Cöthen"
    q, e = orte.match_gv("Köthen", "Köthen", gebiete.loc["A"], gv_index)
    assert q == "schreibvariante" and e["name"] == "Cöthen"


def test_leer_und_unbekannt(gv_index, gebiete):
    assert orte.match_gv("-", "", gebiete.loc["A"], gv_index) == ("leer", None)
    assert orte.match_gv("Gibtsnicht", "", gebiete.loc["A"], gv_index) == ("nicht_gefunden", None)


@pytest.mark.parametrize("ort, enthalten", [
    ("Köthen", "Cöthen"),
    ("Oederan", "Öderan"),
    ("Neu-Ruppin", "Neuruppin"),
    ("Winsen a. L", "Winsen"),
    ("Stolp i. Pomm", "Stolp"),
])
def test_namensvarianten(ort, enthalten):
    assert enthalten in orte.namensvarianten(ort)


def test_zusatz_waehlt_richtigen_ort(gebiete):
    df = pd.DataFrame([
        gv_row("Winsen an der Aller", "Preußen", "Celle", 900, provinz="Hannover", bezirk="Lüneburg"),
        gv_row("Winsen an der Luhe", "Preußen", "Winsen", 4000, provinz="Hannover", bezirk="Lüneburg"),
    ])
    q, e = orte.match_gv("Winsen a. L", "Hannover", gebiete.loc["I S"], orte.build_gv_index(df))
    assert e["name"] == "Winsen an der Luhe"


@pytest.mark.parametrize("gv_name, staerke", [
    ("Steinau an der Oder", 3),
    ("Steinau (Oder)", 2),
    ("Steinau (Oberschlesien)", 2),
    ("Steinau", 1),
    ("Steinau, Pfarrwiedemuth", 0),
])
def test_zusatz_staerke(gv_name, staerke):
    assert orte.zusatz_staerke(gv_name, "Steinau a. O") == staerke


def test_steinau_an_der_oder(gebiete):
    df = pd.DataFrame([
        gv_row("Steinau an der Oder", "Preußen", "Steinau", 5183, provinz="Schlesien", bezirk="Breslau"),
        gv_row("Steinau (Oberschlesien)", "Preußen", "Neustadt (Oberschlesien)", 1535,
               provinz="Schlesien", bezirk="Oppeln"),
    ])
    q, e = orte.match_gv("Steinau a. O", "Schlesien", gebiete.loc["I K"], orte.build_gv_index(df))
    assert e["name"] == "Steinau an der Oder"


@pytest.mark.parametrize("ort, erwartet", [
    ("Winsen a. L", ("Winsen", "praep", "a.", "L")),
    ("Werne a. d. L", ("Werne", "praep", "a.d.", "L")),
    ("Elze, Kreis Gronau", ("Elze", "kreis", None, "Gronau")),
    ("Limmer bei Hannover", ("Limmer", "bei", None, "Hannover")),
    ("Seelze (Hann.)", ("Seelze", "klammer", None, "Hann.")),
    ("Roßlau, Anh", ("Roßlau", "komma", None, "Anh")),
    ("Friedeberg Nm", ("Friedeberg", "kuerzel", None, "Nm")),
    ("Arnstadt", (None, None, None, None)),
])
def test_zusatz_trennen(ort, erwartet):
    assert orte.zusatz_trennen(ort) == erwartet


@pytest.mark.parametrize("ort, enthalten", [
    ("Dt. Eylau", "Deutsch Eylau"),
    ("Pr.-Holland", "Preußisch Holland"),
    ("St. Ludwig", "Sankt Ludwig"),
    ("Ütersen", "Uetersen"),
    ("Königs-Wusterhausen", "Königs Wusterhausen"),
    ("München Gladbach", "München-Gladbach"),
    ("Bad-Reichenhall", "Bad Reichenhall"),
    ("B.-Gladbach", "Bergisch Gladbach"),
    ("Hann.-Münden", "Münden"),
])
def test_schreibweisen(ort, enthalten):
    assert enthalten in orte.schreibweisen(ort)


@pytest.mark.parametrize("ort, erwartet", [
    ("Frankenthai", "Frankenthal"),
    ("Ludwigsh", "Ludwigshafen"),
    ("Arnstedt", None),  # zwei gleich ähnliche Kandidaten -> keine Wahl
    ("Ising", None),     # zu kurz für Ähnlichkeit
    ("Egern", None),     # zu kurz für Ergänzung
])
def test_aehnlicher_name(ort, erwartet):
    assert orte.aehnlicher_name(ort, ["Frankenthal", "Ludwigshafen", "Arnstadt", "Arnstedde", "Issing", "Egerndach"]) == erwartet


def test_aehnlich_ignoriert_verworfenen_gleichen_namen():
    assert orte.aehnlicher_name("Stetten", ["Stetten", "Stettin"]) is None


def test_nachbarort_als_kreisangabe():
    assert orte.kreis_aus_zusatz("Limmer bei Hannover") == "Hannover"


def test_stolp_ohne_zusatz_im_gv(gebiete):
    df = pd.DataFrame([gv_row("Stolp", "Preußen", "Stolp", 33000, provinz="Pommern", bezirk="Köslin")])
    q, e = orte.match_gv("Stolp i. Pomm", "Pommern", gebiete.loc["I H"], orte.build_gv_index(df))
    assert q == "schreibvariante" and e["name"] == "Stolp"


@pytest.mark.parametrize("ort, staat, markiert", [
    ("Enschede (Holl.)", "Niederlande", True),
    ("Troppau, Österr", "Österreich-Ungarn", True),
    ("Reichenberg i. Bö", "Österreich-Ungarn", True),
    ("Basel", "Schweiz", False),
    ("Nancy, Kreis Château-Salins", "Frankreich", False),
    ("Arnstadt", None, False),
])
def test_ausland_staat(ort, staat, markiert):
    assert orte.ausland_staat(ort, {"Basel": "Schweiz", "Nancy": "Frankreich"}) == (staat, markiert)


@pytest.mark.parametrize("ort, enthalten", [
    ("llmenau", "Ilmenau"),
    ("CelIe", "Celle"),
    ("Königsbriick", "Königsbrück"),
    ("Grunewalcl", "Grunewald"),
    ("Harnborn", "Hamborn"),
    ("Geldem", "Geldern"),
    ("Hoffnungsthai", "Hoffnungsthal"),
])
def test_ocr_korrekturen(ort, enthalten):
    assert enthalten in orte.schreibweisen(ort)


@pytest.mark.parametrize("ort, basis", [
    ("Berlin C. 2.", "Berlin"),
    ("Zabrze N", "Zabrze"),
    ("Danzig/Langfuhr", "Danzig"),
])
def test_postbezirk_und_ortsteil(ort, basis):
    assert orte.zusatz_trennen(ort)[0] == basis


@pytest.mark.parametrize("gv_name, ort, staerke", [
    ("Königsberg in der Neumark", "Königsberg Nm", 2),
    ("Königsberg", "Königsberg Nm", 1),
    ("Stolp in Pommern", "Stolp i. Pomm", 3),
])
def test_kuerzel_als_buchstabenfolge(gv_name, ort, staerke):
    assert orte.zusatz_staerke(gv_name, ort) == staerke
