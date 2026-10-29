"""Tests für src/heute.py - mit kleinen, selbst gebauten Gemeindeflächen statt VG250."""

import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import heute  # noqa: E402

# zwei Gemeinden nebeneinander, je 10 x 10 km, in UTM 32 (Meter), östlich von Köln
X, Y = 380_000, 5_640_000
GEMEINDEN = gpd.GeoDataFrame({
    "ARS": ["145220140140", "145220150150"],
    "GEN": ["Freiberg", "Nachbarort"],
    "Kreis": ["Mittelsachsen", "Mittelsachsen"],
    "Land": ["Sachsen", "Sachsen"],
}, geometry=[box(X, Y, X + 10_000, Y + 10_000), box(X + 10_000, Y, X + 20_000, Y + 10_000)], crs=25832)


def punkte(*xy):
    """GOV-Punkte aus UTM-Koordinaten (Meter) erzeugen."""
    p = gpd.GeoSeries(gpd.points_from_xy([x for x, _ in xy], [y for _, y in xy]), crs=25832).to_crs(4326)
    return pd.DataFrame({"GOV_ID": [f"g{i}" for i in range(len(xy))], "Lat": p.y, "Lon": p.x})


def test_punkt_in_gemeinde():
    erg = heute.punkte_zuordnen(punkte((X + 5_000, Y + 5_000), (X + 15_000, Y + 5_000)), GEMEINDEN)
    assert erg["Gemeinde_heute"].tolist() == ["Freiberg", "Nachbarort"]
    assert erg["ARS_heute"].tolist() == ["145220140140", "145220150150"]
    assert erg["Kreis_heute"].tolist() == ["Mittelsachsen"] * 2
    assert erg["Staat_heute"].tolist() == ["DE", "DE"]
    assert erg["Heute_Methode"].tolist() == ["flaeche", "flaeche"]


def test_knapp_ausserhalb_naechste_gemeinde():
    # wie Muskau oder die Insel Reichenau: Punkt liegt 100 m neben der Fläche
    erg = heute.punkte_zuordnen(punkte((X - 100, Y + 5_000)), GEMEINDEN)
    assert erg.loc[0, "Gemeinde_heute"] == "Freiberg"
    assert erg.loc[0, "Heute_Methode"] == "naechste"


def test_weit_ausserhalb_kein_treffer():
    # wie Straßburg, 4 km von Kehl: nicht der nächsten deutschen Gemeinde zuordnen
    erg = heute.punkte_zuordnen(punkte((X - 4_000, Y + 5_000)), GEMEINDEN)
    assert pd.isna(erg.loc[0, "Gemeinde_heute"])
    assert pd.isna(erg.loc[0, "Staat_heute"])
    assert erg.loc[0, "Heute_Methode"] == "ausserhalb_de"


def test_reihenfolge_und_index_bleiben():
    p = punkte((X + 15_000, Y + 5_000), (X - 4_000, Y), (X + 5_000, Y + 5_000))
    p.index = [7, 3, 5]
    erg = heute.punkte_zuordnen(p, GEMEINDEN)
    assert erg.index.tolist() == [7, 3, 5]
    assert erg["GOV_ID"].tolist() == ["g0", "g1", "g2"]
