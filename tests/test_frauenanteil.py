"""Tests für src/frauenanteil.py."""

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import frauenanteil  # noqa: E402


def tabelle(*zeilen):
    spalten = ["Familienname", "Vorname", "Vorname_Original", "Wohnort", "Haltertyp", "Geschlecht", "Geschlecht_Quelle"]
    return pd.DataFrame(zeilen, columns=spalten)


FRAU = ("Burdow", "Emma", "Emma", "Berlin", "person", "female", "bereinigt")
MANN = ("Meyer", "Karl", "Karl", "Berlin", "person", "male", "bereinigt")
WITWE = ("Krupp", "-", "-", "Essen", "person", "female", "beruf")
INITIALE = ("Lehmann", "A.", "A.", "Köln", "person", "unknown", None)
FIRMA = ("-", "-", "-", "Köln", "firma", "nicht_anwendbar", None)


def test_personen_zaehlt_jeden_menschen_einmal():
    assert len(frauenanteil.personen(tabelle(FRAU, FRAU, FRAU, MANN, FIRMA))) == 2


def test_gleicher_name_an_anderem_ort_ist_eine_andere_person():
    anderswo = ("Burdow", "Emma", "Emma", "Köln", "person", "female", "bereinigt")
    assert len(frauenanteil.personen(tabelle(FRAU, anderswo))) == 2


def test_anteil():
    assert frauenanteil.anteil(1, 4) == {"Frauen": 1, "Nenner": 4, "Prozent": 25.0}


def test_zaehlweisen_haengen_vom_nenner_ab():
    erg = frauenanteil.zaehlweisen(tabelle(FRAU, FRAU, MANN, WITWE, INITIALE, FIRMA)).set_index("Zählweise")
    assert erg.loc["Nur Vorname", ["Frauen", "Nenner"]].tolist() == [2, 3]
    assert erg.loc["Fahrzeuge mit erkanntem Geschlecht", ["Frauen", "Nenner"]].tolist() == [3, 4]
    assert erg.loc["Personen mit erkanntem Geschlecht", ["Frauen", "Nenner"]].tolist() == [2, 3]
    assert erg.loc["Alle Personen", ["Frauen", "Nenner"]].tolist() == [2, 4]
    assert erg.loc["Alle Fahrzeuge", ["Frauen", "Nenner"]].tolist() == [3, 6]


def test_nach_gruppe_laesst_kleine_gruppen_weg():
    df = tabelle(FRAU, MANN, MANN, MANN, WITWE).assign(Stadt=["A", "A", "A", "A", "B"])
    erg = frauenanteil.nach_gruppe(df, "Stadt", mindestens=2)
    assert erg.index.tolist() == ["A"]
    assert erg.loc["A", "Frauen"] == 1
    assert erg.loc["A", "Prozent"] == 25.0


def test_dunkelziffer_rechnet_von_ausgeschriebenen_auf_initialen_hoch():
    hinweis_voll = ("Witt", "Anna", "Anna", "Ulm", "person", "female", "beruf")
    hinweis_initiale = ("Wulf", "M.", "M.", "Ulm", "person", "female", "beruf")
    df = tabelle(FRAU, MANN, hinweis_voll, hinweis_initiale, INITIALE)
    erg = frauenanteil.dunkelziffer(df)
    assert erg["Faktor"] == pytest.approx(2.0)                     # 2 Frauen, davon 1 mit Hinweis
    assert erg["Verborgen"] == pytest.approx(1.0)                  # 1 Hinweis bei den Initialen, also 1 weitere
