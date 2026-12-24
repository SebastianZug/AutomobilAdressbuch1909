"""Tests für src/geschlecht.py."""

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import geschlecht  # noqa: E402


@pytest.mark.parametrize("name, erwartet", [
    ("Johann Wilhelm", "Johann"), ("Karl-Heinz", "Karl"), ("A. Wilhelm", "Wilhelm"), ("Dr. Franz", "Franz"),
    ("H. W.", None), ("-", None), (None, None),
])
def test_erster_vorname(name, erwartet):
    assert geschlecht.erster_vorname(name) == erwartet


def zeile(vorname="-", original=None, haltertyp="person", titel=None, stand=None, beruf="-", familie="Müller"):
    return pd.Series({"Vorname": vorname, "Vorname_Original": original or vorname, "Haltertyp": haltertyp,
                      "Titel_Adel": titel, "Familienstand": stand, "Beruf_Stand": beruf,
                      "Familienname_Original": familie})


@pytest.mark.parametrize("eintrag, erwartet", [
    (zeile("Robert"), ("male", "bereinigt")),
    (zeile("Anna"), ("female", "bereinigt")),
    (zeile("Adam", stand="Witwe"), ("female", "familienstand")),          # der Mann ist verstorben
    (zeile("Karl Theodor", titel="Herzogin"), ("female", "titel_adel")),  # nur der Name des Mannes
    (zeile("Frau Müller"), ("female", "anrede")),
    (zeile(familie="Steengracht, Frau Baron"), ("female", "anrede")),
    (zeile(stand="geb.", familie="Raynand geb. Boch, v."), ("female", "familienstand")),
    (zeile("A.", beruf="Rentiere"), ("female", "beruf")),
    (zeile("Robert", haltertyp="firma"), ("nicht_anwendbar", None)),
    (zeile("A."), ("unknown", None)),
    (zeile("Fritz", beruf="Ww."), ("female", "beruf")),                   # die Punkt-Falle: \b hinter 'Ww.'
    (zeile("A.", beruf="Kaufmannswitwe"), ("female", "beruf")),
    (zeile("E.", beruf="verw. Fabrikbes."), ("female", "beruf")),
    (zeile(beruf="verehel. Volksanwalt"), ("female", "beruf")),
    (zeile("Karl", beruf="Geheimrätin, Frau"), ("female", "beruf")),
    (zeile("Joseph", beruf="Verw.-Aktuar"), ("male", "bereinigt")),       # Verwaltung, nicht verwitwet
    (zeile("Alex", beruf="Frauenarzt"), ("male", "bereinigt")),
    (zeile("Nicola", titel="Prinz"), ("male", "titel_adel")),
    (zeile("A.", titel="Graf"), ("male", "titel_adel")),
    (zeile("Marie August"), ("male", "bereinigt")),
    (zeile("Marie Heinrich Andreas"), ("male", "bereinigt")),
    (zeile("Anna Maria"), ("female", "bereinigt")),
    (zeile("Christel", beruf="Dachdeckermeister"), ("andy", "bereinigt")),
])
def test_geschlecht_bestimmen(eintrag, erwartet):
    assert geschlecht.geschlecht_bestimmen(eintrag) == erwartet
