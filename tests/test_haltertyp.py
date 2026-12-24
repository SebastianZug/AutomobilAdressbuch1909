"""Tests für src/haltertyp.py - mit Einträgen aus dem Adressbuch."""

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import haltertyp  # noqa: E402


def tabelle(familienname, vorname="-", firma="-", beruf="-"):
    return pd.DataFrame({"Familienname": [familienname], "Vorname": [vorname], "Firma": [firma],
                         "Beruf_Stand": [beruf]})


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
    assert haltertyp.haltertyp_bestimmen(tabelle(familienname, vorname, firma)).loc[0, "_Haltertyp"] == erwartet


@pytest.mark.parametrize("familienname, firma, beruf, erwartet", [
    ("Krupp", "-", "Geheimrätin, Frau", "person"),
    ("Wentzel-Heckmann", "-", "Frau Baurat", "person"),          # der Bindestrich sah nach Firma aus
    ("Nacken", "-", "Kaufmannswitwe", "person"),
    ("Thelemann, Frau Hauptmann", "-", "Rent.", "person"),
    ("Lentzen, geb. Maschmann", "-", "-", "person"),
    ("-", "Kakao-Komp. Reichhard, G.m.b.H.", "Fabrikbesitzerin", "firma"),
])
def test_weibliche_bezeichnung(familienname, firma, beruf, erwartet):
    df = tabelle(familienname, firma=firma, beruf=beruf)
    assert haltertyp.haltertyp_bestimmen(df).loc[0, "_Haltertyp"] == erwartet


@pytest.mark.parametrize("familienname, beruf, erwartet", [
    ("Zapf", "Tierarzt", "person"),
    ("Wiegels", "Maurermeister", "person"),
    ("Habben", "Dr. med.", "person"),
    ("Keller", "Rechtsanwalt", "person"),
    ("Keller", "Photograph", "person"),
    ("Schultze-Naumburg", "Professor", "person"),
    ("Sarrazin", "Remontedepotsekretär", "person"),
    ("Heinemann", "Kgl. Oberförster", "person"),
    ("Krause", "Fabrikbesitz.", "person"),
    ("Humboldt-Dachroeden", "Rittergutsbesitzer", "person"),     # der Beruf sticht den Bindestrich
    ("Daimler", "Motorenfabrik", "firma"),
    ("Dobernecker", "Fahrradhandlung", "firma"),
    ("Feldmüller", "Stickerei", "firma"),
    ("Bauer", "Direktor der Falzziegelei", "person"),            # der Mensch, nicht der Betrieb
    ("Röhler & Burkhardt", "Kaufleute", "firma"),
    ("Vossen & Horn", "Fabrikant", "firma"),
    ("Hauff", "Kaufleute", "unklar"),                            # Plural: kein einzelner Mensch
    ("Hauff", "-", "unklar"),
    ("-", "Kaufmann", "unklar"),                                 # ohne Namen kein Halter
])
def test_beruf_entscheidet_ohne_vorname(familienname, beruf, erwartet):
    assert haltertyp.haltertyp_bestimmen(tabelle(familienname, beruf=beruf)).loc[0, "_Haltertyp"] == erwartet


def test_beruf_uebergeht_keinen_vornamen():
    df = tabelle("Greiderer", "Rosa", beruf="Geflügelhandlung")
    assert haltertyp.haltertyp_bestimmen(df).loc[0, "_Haltertyp"] == "person"


def test_erste_regel_gewinnt():
    df = tabelle("Meyer", "Gebr.", "Meyer & Co.")
    erg = haltertyp.haltertyp_bestimmen(df).iloc[0]
    assert erg["_Haltertyp"] == "gemeinschaftlich"
    assert erg["_Haltertyp_Grund"] == "Gebr./Gebrüder"
