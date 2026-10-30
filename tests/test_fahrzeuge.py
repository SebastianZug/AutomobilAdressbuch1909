"""Tests für src/fahrzeuge.py - mit Beispielen aus dem Adressbuch."""

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import fahrzeuge  # noqa: E402


@pytest.mark.parametrize("nummer, erwartet", [
    ("123", ["123"]),
    ("155-56", ["155", "156"]),          # verkürzt: 155 bis 156
    ("200-01", ["200", "201"]),
    ("1-6", ["1", "2", "3", "4", "5", "6"]),
    ("449 - 51", ["449", "450", "451"]),  # mit Leerzeichen (Kennzeichen III A)
    ("462--63", ["462", "463"]),          # doppelter Strich aus der Texterkennung
    ("502/03", ["502", "503"]),           # Schrägstrich
    ("728,730", ["728", "730"]),          # Aufzählung, keine Lücke füllen
])
def test_nummer_zerlegen(nummer, erwartet):
    assert fahrzeuge.nummer_zerlegen(nummer)[0] == erwartet


@pytest.mark.parametrize("nummer", ["117a", "Krone I", "-", "50-40"])
def test_nummer_zerlegen_bleibt_ganz(nummer):
    assert fahrzeuge.nummer_zerlegen(nummer) == ([nummer], None)


def test_nummer_zerlegen_merkt_sich_den_bereich():
    assert fahrzeuge.nummer_zerlegen("155-56")[1] == "155-56"


def test_nummer_fehlt():
    nummern, bereich = fahrzeuge.nummer_zerlegen(None)
    assert len(nummern) == 1 and bereich is None


@pytest.mark.parametrize("typ, erwartet", [
    ("LW.", ("LW.", 1)),
    ("6LW.", ("LW.", 6)),
    ("2Lxw.", ("Lxw.", 2)),
    ("-", ("-", 1)),
    ("(?)", ("(?)", 1)),
])
def test_typ_zerlegen(typ, erwartet):
    assert fahrzeuge.typ_zerlegen(typ) == erwartet


def eintraege():
    return pd.DataFrame({
        "Familienname": ["Runte", "Humbser", "Schulz"],
        "Kennzeichen": ["I X", "II S", "I A"],
        "Nummer": ["462--63", "-", "7"],
        "Fzg_Typ": ["PW.", "2LW.", "KrR."],
        "id": [10, 20, 30],
    })


def test_nummern_ausrollen():
    erg = fahrzeuge.nummern_ausrollen(eintraege())
    assert erg["Kfz_Kennzeichen"].tolist() == ["IX-462", "IX-463", "IIS--", "IA-7"]
    assert erg["_Kfz_Kennzeichen_Normalisiert"].tolist()[:2] == ["IX462", "IX463"]
    assert erg["_Kfz_Flotten_Groesse"].tolist() == [2, 2, 1, 1]
    assert erg["_Kfz_Nummer_Bereich"].tolist()[0] == "462--63"
    assert "Nummer" not in erg.columns


def test_typen_ausrollen():
    erg = fahrzeuge.typen_ausrollen(fahrzeuge.nummern_ausrollen(eintraege()))
    assert erg["Fzg_Typ"].tolist() == ["PW.", "PW.", "LW.", "LW.", "KrR."]
    assert erg["_Fzg_Anzahl"].tolist() == [1, 1, 2, 2, 1]
    assert erg["_Fzg_Typ_Original"].tolist()[2] == "2LW."


def test_neu_indizieren():
    erg = fahrzeuge.neu_indizieren(fahrzeuge.typen_ausrollen(fahrzeuge.nummern_ausrollen(eintraege())))
    assert erg.columns[0] == "idx"
    assert erg["idx"].tolist() == [0, 1, 2, 3, 4]
    assert erg["id_original"].tolist() == [10, 10, 20, 20, 30]


def test_spalten_bereinigen():
    roh = pd.DataFrame({"page": [3], "lastname": ["  Müller "], "firstname": [None],
                        "Beruf/Stand": ["Arzt"], "Kreis/Stadt": ["x"], "Art des Fahrzeugs": ["KrR."]})
    erg = fahrzeuge.spalten_bereinigen(roh)
    assert erg.columns.tolist() == ["Seite", "Familienname", "Vorname", "Beruf_Stand", "Kreis_Stadt", "Fzg_Typ"]
    assert erg.loc[0, "Familienname"] == "Müller"
    assert erg.loc[0, "Vorname"] == "-"
