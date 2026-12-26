"""Tests für src/zusammenfuehren.py - wann die Endtabelle abgelehnt wird."""

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import zusammenfuehren as zf  # noqa: E402


def basis():
    neu = set(zf.BASIS.values()) | {s for spalten in zf.QUELLEN.values() for s in spalten.values()}
    spalten = [s for s in zf.SPALTENFOLGE if s not in neu | {"Geschlecht", "Geschlecht_Quelle"}]
    df = pd.DataFrame({s: ["x", "y"] for s in spalten + list(zf.BASIS)})
    df["idx"] = [0, 1]
    return df


def quellen():
    erg = {}
    for name, spalten in zf.QUELLEN.items():
        erg[name] = pd.DataFrame({"idx": [0, 1], **{s: [None, None] for s in spalten}})
    erg["aab_haltertyp"]["_Haltertyp"] = ["firma", "firma"]
    return erg


def endtabelle(**aenderungen):
    df = pd.DataFrame({
        "idx": [0, 1], "Kfz_Kennzeichen": ["IA-1", "IA-2"], "Haltertyp": ["person", "firma"],
        "Geschlecht": ["male", "nicht_anwendbar"], "Lat": [52.5, None], "Lon": [13.4, None]})
    return df.assign(**aenderungen)


def test_jede_spalte_der_quellen_ist_beschrieben():
    ziele = {s for spalten in zf.QUELLEN.values() for s in spalten.values()}
    assert ziele <= set(zf.SPALTENFOLGE)
    assert len(zf.SPALTENFOLGE) == len(set(zf.SPALTENFOLGE))


def test_endtabelle_hat_alle_spalten_in_reihenfolge():
    df = zf.zusammenfuehren(basis(), quellen())
    assert list(df.columns) == zf.SPALTENFOLGE
    assert df["Geschlecht"].tolist() == ["nicht_anwendbar", "nicht_anwendbar"]


def test_originalwerte_bleiben_erhalten():
    b = basis().assign(Vorname=["Wilh.", "Otto"])
    q = quellen()
    q["aab_vornamen"]["_Vorname"] = ["Wilhelm", "Otto"]
    df = zf.zusammenfuehren(b, q)
    assert df["Vorname_Original"].tolist() == ["Wilh.", "Otto"]
    assert df["Vorname"].tolist() == ["Wilhelm", "Otto"]


def test_verschobene_zeilen_fallen_auf():
    # gleich lang, aber falsch sortiert: Eine Prüfung der Länge allein sähe das nicht
    q = quellen()
    q["aab_titel"]["idx"] = [1, 0]
    with pytest.raises(ValueError, match="aab_titel"):
        zf.zusammenfuehren(basis(), q)


def test_fehlende_zeile_faellt_auf():
    q = quellen()
    q["aab_orte"] = q["aab_orte"].iloc[:1]
    with pytest.raises(ValueError, match="aab_orte"):
        zf.zusammenfuehren(basis(), q)


def test_fehlende_quelle_faellt_auf():
    q = quellen()
    del q["aab_gov"]
    with pytest.raises(KeyError):
        zf.zusammenfuehren(basis(), q)


def test_fehlende_spalte_in_der_quelle_faellt_auf():
    q = quellen()
    q["aab_gov"] = q["aab_gov"].drop(columns="Lat")
    with pytest.raises(KeyError):
        zf.zusammenfuehren(basis(), q)


def test_unbekannte_spalte_faellt_auf():
    with pytest.raises(ValueError, match="Neu"):
        zf.zusammenfuehren(basis().assign(Neu=1), quellen())


def test_saubere_tabelle_besteht_die_pruefung():
    zf.pruefen(endtabelle())


@pytest.mark.parametrize("aenderung, meldung", [
    ({"idx": [1, 1]}, "idx"),
    ({"Kfz_Kennzeichen": ["IA-1", None]}, "Kennzeichen"),
    ({"Haltertyp": ["person", "verein"]}, "Haltertyp"),
    ({"Geschlecht": ["male", "male"]}, "Nicht-Person"),
    ({"Lon": [None, None]}, "Lat"),
])
def test_pruefung_lehnt_ab(aenderung, meldung):
    with pytest.raises(ValueError, match=meldung):
        zf.pruefen(endtabelle(**aenderung))


def test_spaltenbeschreibung_nennt_jede_spalte():
    text = zf.spalten_markdown(zf.zusammenfuehren(basis(), quellen()))
    assert all(f"| `{spalte}` |" in text for spalte in zf.SPALTENFOLGE)
    assert "2 Zeilen" in text
