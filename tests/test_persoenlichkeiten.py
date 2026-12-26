"""Tests für src/persoenlichkeiten.py."""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import persoenlichkeiten as p


@pytest.mark.parametrize("titel, erwartet", [
    ("Robert Bosch", ("Robert", "Bosch")),
    ("Carl Duisberg", ("Carl", "Duisberg")),
    ("Heinrich von Preußen (1862–1929)", ("Heinrich", "Preußen")),
    ("Ferdinand von Zeppelin", ("Ferdinand", "Zeppelin")),
    ("Karl Friedrich Schmidt", ("Karl Friedrich", "Schmidt")),
    ("Paul Müller (Politiker)", ("Paul", "Müller")),
    ("Madonna", ("", "Madonna")),
])
def test_titel_zerlegen(titel, erwartet):
    assert p.titel_zerlegen(titel) == erwartet


def test_einfach_vereinheitlicht_schreibweisen():
    assert p.einfach("Preußen") == p.einfach("PREUSSEN".lower().replace("ss", "ß"))
    assert p.einfach("Müller") == "muller"


def test_erster_buchstabe_karl_und_carl_sind_gleich():
    assert p.erster_buchstabe("Karl") == p.erster_buchstabe("Carl")
    assert p.erster_buchstabe("Otto") == {"o"}


def test_kandidaten_filtern_prueft_familienname_und_anfangsbuchstaben():
    halter = pd.DataFrame({"Familienname": ["Bosch", "Krupp"], "Vorname": ["Robert", "-"]})
    titel = ["Robert Bosch", "Otto Bosch", "Friedrich Alfred Krupp", "Robert Meier"]
    assert p.kandidaten_filtern(titel, halter) == ["Robert Bosch", "Friedrich Alfred Krupp"]


def test_orte_im_text_nur_ganze_woerter():
    text = "Er zog nach Zwickau und später nach Neu-Ulm, nicht nach Ulmen."
    assert p.orte_im_text(text, {"Zwickau", "Ulm", "Berlin"}) == ["Zwickau"]


@pytest.mark.parametrize("person, erwartet", [
    ({"geboren": 1861, "gestorben": 1942}, True),
    ({"geboren": 1861, "gestorben": None}, True),
    ({"geboren": 1812, "gestorben": 1887}, False),
    ({"geboren": 1900, "gestorben": 1970}, False),
])
def test_lebte_1909(person, erwartet):
    assert p._lebte_1909(person) is erwartet


@pytest.mark.parametrize("buch, artikel, erwartet", [
    ("Robert", "Robert", "voll"),
    ("Karl", "Carl", "voll"),
    ("Fritz", "Friedrich Wilhelm", "voll"),
    ("Alfred", "Friedrich Alfred", "voll"),
    ("Franz Xaver", "Franz", "voll"),
    ("C.", "Carl", "initial"),
    ("K.", "Carl", "initial"),
    ("-", "Robert", "offen"),
    ("Robert", "Paul", None),
    ("M.", "Robert", None),
])
def test_vorname_passt(buch, artikel, erwartet):
    assert p.vorname_passt(buch, artikel) == erwartet


@pytest.mark.parametrize("gruppe, text, erwartet", [
    ("Fabrikant/Industrieller", "deutscher Industrieller", True),
    ("Kaufmann/Händler", "deutscher Chemiker", False),
    ("Unbekannt", "deutscher Chemiker", None),
    (None, "deutscher Chemiker", None),
])
def test_beruf_passt(gruppe, text, erwartet):
    assert p.beruf_passt(gruppe, "", text) is erwartet


@pytest.mark.parametrize("angabe, geboren, adel, erwartet", [
    ("Gymnasiast", 1863, False, False),
    ("Gymnasiast", 1892, False, True),
    ("Kaufmann", 1890, False, False),
    ("Kaufmann", 1860, False, True),
    ("-", 1890, True, True),
    ("Kaufmann", None, False, True),
])
def test_alter_passt(angabe, geboren, adel, erwartet):
    assert p.alter_passt(angabe, geboren, adel) is erwartet


def test_geschlecht_schliesst_nur_bei_widerspruch_aus():
    assert p.geschlecht_passt("female", "männlich") is False
    assert p.geschlecht_passt("male", "weiblich") is False
    assert p.geschlecht_passt("unknown", "weiblich") is True


def test_ort_ueber_kennung_namen_oder_artikel():
    assert p.ort_passt("Q1", ("Zwickau", None), "Q1; Q2", "", "") == "feld"
    assert p.ort_passt(None, ("Zwickau", None), "", "Zwickau", "") == "feld"
    assert p.ort_passt(None, ("Zwickau", None), "", "", "Berlin; Zwickau") == "artikel"
    assert p.ort_passt(None, ("Zwickau", None), "", "Berlin", "Leipzig") is None


@pytest.mark.parametrize("name, ort, beruf, selten, erwartet", [
    ("voll", "feld", True, True, p.BELEGT),
    ("voll", "artikel", True, True, p.BELEGT),
    ("voll", "feld", True, False, p.MOEGLICH),
    ("voll", "artikel", True, False, None),
    ("initial", "feld", True, True, p.MOEGLICH),
    ("initial", "feld", True, False, None),
    ("voll", "feld", None, True, p.MOEGLICH),
    ("voll", "feld", None, False, None),
    ("voll", None, True, True, None),
    ("voll", "feld", False, True, None),
    (None, "feld", True, True, None),
])
def test_stufe(name, ort, beruf, selten, erwartet):
    assert p.stufe(name, ort, beruf, selten) == erwartet


def _wiki(**werte):
    zeile = dict(vorname="Theodor", familienname="Fischer", geboren=1862, gestorben=1938, geschlecht="männlich",
                 beschreibung="deutscher Architekt", berufe="Architekt", orte="München", orte_qid="Q1",
                 orte_im_artikel="", qid="Q9", artikel="Theodor Fischer", sprachen=20, bild="")
    return {**zeile, **werte}


def _halter(**werte):
    zeile = dict(Familienname="Fischer", Vorname="Theodor", Wohnort="München", Gemeinde_1910="München", Ort_Wikidata="Q1",
                 Beruf_Stand="Architekt", Berufsgruppe="Architekt/Baumeister", Geschlecht="male", Titel_Adel=None,
                 Hoheitliche_Anrede=None)
    return {**zeile, **werte}


def test_vergleichen_findet_den_architekten_und_verwirft_den_kaufmann():
    wiki = pd.DataFrame([_wiki()])
    assert p.vergleichen(pd.DataFrame([_halter()]), wiki).iloc[0]["Stufe"] == p.BELEGT
    kaufmann = _halter(Beruf_Stand="Kaufmann", Berufsgruppe="Kaufmann/Händler")
    assert p.vergleichen(pd.DataFrame([kaufmann]), wiki).empty


def test_vergleichen_entscheidet_bei_zwei_gleich_guten_nicht():
    wiki = pd.DataFrame([_wiki(), _wiki(qid="Q8", artikel="Theodor Fischer (Baumeister)", vorname="Theodor")])
    treffer = p.vergleichen(pd.DataFrame([_halter()]), wiki)
    assert set(treffer["Stufe"]) == {p.MEHRDEUTIG}


def test_beruf_ohne_wortliste_muss_selbst_vorkommen():
    assert p.beruf_passt("Sonstige", "Buchhalter", "deutscher Jurist") is False
    assert p.beruf_passt("Handwerk", "Gastwirt", "deutscher Politiker, Glasmacher") is False
    assert p.beruf_passt("Handwerk", "Schlossermeister", "Schlosser und Erfinder") is True
    assert p.beruf_passt("Rentier/Privatier", "Rentier", "deutscher Komponist") is None


def test_vergleichen_trennt_den_fabrikanten_von_seiner_frau():
    wiki = pd.DataFrame([_wiki()])
    frau = _halter(Beruf_Stand="Frau Geheimrat", Berufsgruppe="Sonstige", Geschlecht="female")
    treffer = p.vergleichen(pd.DataFrame([_halter(), frau]), wiki)
    assert list(treffer["Geschlecht"]) == ["male"]
