"""Tests für src/namen.py."""

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import namen  # noqa: E402

TYPOS = {"^ß": "B"}
ABK = namen.abkuerzungen_laden(ROOT / "data/reference/vornamen/abkuerzungen.csv")


def vorname(wert, bereinigt=None):
    original = pd.Series([wert])
    return namen.vornamen_bereinigen(original, pd.Series([bereinigt or wert]), TYPOS, ABK).iloc[0]


def test_sichere_abkuerzung():
    e = vorname("Wilh.")
    assert e["_Vorname"] == "Wilhelm"
    assert e["_Vorname_Konfidenz"] == "sicher"
    assert e["_Vorname_Adaption"]


def test_initiale_bleibt_unklar():
    e = vorname("A.")
    assert e["_Vorname_Konfidenz"] == "unklar"
    assert e["_Vorname"] == "A."


def test_voller_name_bleibt():
    e = vorname("Robert")
    assert e["_Vorname"] == "Robert"
    assert e["_Vorname_Konfidenz"] is None
    assert not e["_Vorname_Adaption"]


def test_tippfehler():
    assert vorname("ßernhard")["_Vorname"] == "Bernhard"


def test_niedrigste_konfidenz_gilt():
    e = vorname("Wilh. A.")
    assert e["_Vorname"].startswith("Wilhelm")
    assert e["_Vorname_Konfidenz"] == "unklar"


def test_titel_bereits_geloest_zaehlt_als_geaendert():
    e = vorname("Geh. Robert", "Robert")
    assert e["_Vorname"] == "Robert"
    assert e["_Vorname_Adaption"]


@pytest.mark.parametrize("name, erwartet", [("Müller, .", "Müller"), (".", "-"), (" ,Müller", "Müller"), ("-", "-")])
def test_familienname_aufraeumen(name, erwartet):
    assert namen.familienname_aufraeumen(name) == erwartet
