"""Tests für src/hochburgen.py."""

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import hochburgen  # noqa: E402


def gv():
    return pd.DataFrame([
        ("Königreich Sachsen", "Löbau", "Löbau", 10000),
        ("Königreich Preußen", "Löbau", "Löbau", 4000),
        ("Königreich Bayern", "München", "München", 500000),
        ("Königreich Bayern", "München", "Pasing", 8000),
        ("Königreich Preußen", "Erfurt", "Erfurt", 100000),
    ], columns=["Staat", "Kreisname", "Gemeindename", "Einwohner"])


def fahrzeuge(*zeilen):
    return pd.DataFrame(zeilen, columns=["Staat_1909", "Kreis_1910", "Gemeinde_1910", "Fzg_Typ", "Kfz_Bezirk"])


LOEBAU = ("Königreich Sachsen", "Löbau", "Löbau", "KrR.", "I")
MUENCHEN = ("Königreich Bayern", "München", "München", "Lxw.", "IIA")
PASING = ("Königreich Bayern", "München", "Pasing", "KrR.", "IIB")


def test_wohnstaat_trennt_gleichnamige_kreise_ueber_das_kennzeichen():
    assert hochburgen.wohnstaat(fahrzeuge(LOEBAU), gv()).tolist() == ["Königreich Sachsen"]


def test_wohnstaat_folgt_dem_ort_nicht_dem_kennzeichen():
    zugezogen = ("Königreich Sachsen", "München", "München", "Lxw.", "II")     # sächsisches Kennzeichen, Wohnort München
    assert hochburgen.wohnstaat(fahrzeuge(zugezogen), gv()).tolist() == ["Königreich Bayern"]


def test_ort_ohne_zuordnung_hat_keinen_wohnstaat():
    ausland = ("Königreich Bayern", None, None, "Lxw.", "IIA")
    assert hochburgen.wohnstaat(fahrzeuge(ausland), gv()).isna().all()


def test_dichte_je_gemeinde():
    erg = hochburgen.dichte(fahrzeuge(LOEBAU, LOEBAU, MUENCHEN), gv(), ["Staat", "Kreisname", "Gemeindename"])
    zeile = erg.loc[("Königreich Sachsen", "Löbau", "Löbau")]
    assert zeile["Fahrzeuge"] == 2
    assert zeile["Einwohner"] == 10000
    assert zeile["je_10000"] == pytest.approx(2.0)
    assert zeile["Krafträder"] == 2


def test_dichte_je_kreis_summiert_alle_gemeinden():
    erg = hochburgen.dichte(fahrzeuge(MUENCHEN, PASING), gv(), ["Staat", "Kreisname"])
    assert erg.loc[("Königreich Bayern", "München"), "Einwohner"] == 508000


def test_gemeinde_ohne_fahrzeug_bleibt_sichtbar():
    erg = hochburgen.dichte(fahrzeuge(LOEBAU), gv(), ["Staat", "Kreisname", "Gemeindename"])
    assert erg.loc[("Königreich Preußen", "Erfurt", "Erfurt"), "Fahrzeuge"] == 0


def test_luecken_findet_grosse_orte_fast_ohne_fahrzeuge():
    tabelle = pd.DataFrame({"Einwohner": [100000, 100000, 3000], "je_10000": [0.0, 15.0, 0.0]}, index=["Erfurt", "Köln", "Dorf"])
    assert hochburgen.luecken(tabelle).index.tolist() == ["Erfurt"]


def test_abgleich_mit_der_amtlichen_zaehlung():
    amtlich = pd.DataFrame({"gebiet": ["Bayern", "Sachsen"], "bezirke": ["IIA IIB", "I"], "gesamt": [4, 2]})
    erg = hochburgen.abgleich(fahrzeuge(MUENCHEN, PASING, LOEBAU), amtlich).set_index("gebiet")
    assert erg.loc["Bayern", "Buch"] == 2
    assert erg.loc["Bayern", "Prozent"] == 50.0
    assert erg.loc["Sachsen", "Prozent"] == 50.0


def test_amtliche_dichte_faellt_auf_den_bundesstaat_zusammen():
    amtlich = pd.DataFrame({"staat": ["Königreich Preußen", "Königreich Preußen"], "gesamt": [30, 20]})
    erg = hochburgen.amtliche_dichte(amtlich, gv())
    assert erg.loc["Königreich Preußen", "Fahrzeuge"] == 50
    assert erg.loc["Königreich Preußen", "je_10000"] == pytest.approx(50 * 10000 / 104000)


def test_abgleich_bricht_bei_unbekanntem_bezirk_ab():
    amtlich = pd.DataFrame({"gebiet": ["Sachsen"], "bezirke": ["I"], "gesamt": [2]})
    with pytest.raises(ValueError, match="IIA"):
        hochburgen.abgleich(fahrzeuge(MUENCHEN), amtlich)
