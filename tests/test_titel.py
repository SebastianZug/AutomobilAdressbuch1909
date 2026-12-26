"""Tests für src/titel.py - mit Namen aus dem Adressbuch und den echten Titellisten."""

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import titel  # noqa: E402

MUSTER = titel.muster_laden(ROOT / "data/reference/familiennamen")


def eintrag(familienname, vorname="-"):
    df = pd.DataFrame({"Familienname": [familienname], "Vorname": [vorname]})
    return titel.titel_extrahieren(df, MUSTER).iloc[0]


def test_hoheit_prinz_von():
    e = eintrag("Bourbon-Orleans, S. K. Hoh. Prinz v.", "Alfons")
    assert e[titel.FAMILIENNAME] == "Bourbon-Orleans"
    assert e["_Titel_Hoheitlich"] is not None
    assert e["_Titel_Adel"] == "Prinz"
    assert e["_Adelspraedikat"] == "von"


@pytest.mark.parametrize("name", ["Graf", "Ritter", "Herzog", "Prinz"])
def test_titel_allein_ist_ein_familienname(name):
    z = eintrag(name, "Rich. Wilh.")
    assert z["_Familienname_Bereinigt"] == name
    assert pd.isna(z["_Titel_Adel"])


def test_grossherzog_allein_bleibt_titel():
    assert eintrag("Großherzog")["_Titel_Adel"] == "Großherzog"         # 'Se. Königl. Hoheit' im Feld Beruf


def test_doktor_im_familiennamen():
    e = eintrag("Jordan, Dr. med.", "M.")
    assert e[titel.FAMILIENNAME] == "Jordan"
    assert e["_Titel_Akademisch"].startswith("Dr")
    assert e[titel.VORNAME] == "M."


def test_friedrich_ist_kein_doktor():
    e = eintrag("Müller", "Friedr. Ed.")
    assert e["_Titel_Akademisch"] is None
    assert e[titel.VORNAME] == "Friedr. Ed."


def test_witwe_im_vornamen():
    e = eintrag("Müller", "Wwe. Anna")
    assert e["_Familienstand"] == "Witwe"
    assert e[titel.VORNAME] == "Anna"


def test_gebrueder():
    e = eintrag("Opel", "Gebr.")
    assert e["_Gemeinschaft"] == "Gebr."
    assert e[titel.VORNAME] == "-"


def test_generation_nur_am_ende():
    assert eintrag("Schmidt jr.")["_Generation"] == "jr."
    assert eintrag("Schmidt, sen.")["_Generation"] == "sen."
    assert eintrag("Schmidt")["_Generation"] is None


def test_amt_im_vornamen():
    e = eintrag("Krupp", "Geh. Friedrich")
    assert e["_Titel_Amt"] == "Geh."
    assert e[titel.VORNAME] == "Friedrich"


@pytest.mark.parametrize("name, erwartet", [(", Müller ,", "Müller"), ("A  B", "A B"), ("()", "-"), ("-", "-")])
def test_name_aufraeumen(name, erwartet):
    assert titel.name_aufraeumen(name) == erwartet


def test_ohne_titel_unveraendert():
    e = eintrag("Trautmann", "Robert")
    assert e[titel.FAMILIENNAME] == "Trautmann" and e[titel.VORNAME] == "Robert"
    assert all(e[s] is None for s in titel.AUSGABE[2:])
