"""Tests für src/haltertyp.py - mit Einträgen aus dem Adressbuch."""

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import haltertyp  # noqa: E402


@pytest.mark.parametrize("familienname, vorname, firma, erwartet", [
    ("Trautmann", "Robert", "-", "person"),
    ("Schaeffer", "Gebr.", "-", "gemeinschaftlich"),
    ("Langel, Gebr.", "-", "-", "gemeinschaftlich"),
    ("Wagner", "Jakob u. Matth.", "-", "gemeinschaftlich"),
    ("Wahl", "Joseph & Adam", "-", "gemeinschaftlich"),
    ("Vinnen", "G. U.", "-", "person"),                         # Initialen, kein 'und'
    ("Mette", "Fritz", "Mette & Co.", "firma"),
    ("-", "-", "Neue Automobil-Zentrale G. m. b. H.", "firma"),
    ("Kullack", "F. C.", "K.-G.", "firma"),
    ("-", "-", "Prestowerke, A.-G.", "firma"),
    ("-", "-", "Kaiserl. Oberpostdirektion", "institution"),
    ("-", "-", "K. B. Eisenbahn-Bataillon Münch.", "institution"),
    ("K. Fortifikation", "-", "-", "institution"),
    ("Pschorr", "Jos.", "Pschorrbräu, Kgl. Preuß. u. K. Österr. Hoflieferant", "person"),
    ("Bourbon-Orleans, S. K. Hoh. Prinz v.", "Alfons", "-", "person"),
    ("Hessen, S.K. Hoheit der Großherzog von", "-", "-", "person"),
    ("Hauff, Frhr. v.", "-", "-", "person"),
    ("Schmidt, Dr. med.", "-", "-", "person"),
    ("Humboldt-Dachroeden", "-", "-", "firma"),
    ("Hauff", "-", "-", "unklar"),
])
def test_haltertyp(familienname, vorname, firma, erwartet):
    df = pd.DataFrame({"Familienname": [familienname], "Vorname": [vorname], "Firma": [firma]})
    assert haltertyp.haltertyp_bestimmen(df).loc[0, "_Haltertyp"] == erwartet


def test_erste_regel_gewinnt():
    df = pd.DataFrame({"Familienname": ["Meyer"], "Vorname": ["Gebr."], "Firma": ["Meyer & Co."]})
    erg = haltertyp.haltertyp_bestimmen(df).iloc[0]
    assert erg["_Haltertyp"] == "gemeinschaftlich"
    assert erg["_Haltertyp_Grund"] == "Gebr./Gebrüder"
