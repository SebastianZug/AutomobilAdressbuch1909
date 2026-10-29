"""
Ortspunkte von 1909 der heutigen Gemeinde zuordnen.

Das GOV liefert für jeden Wohnort einen Punkt (Lat, Lon) und die Gemeinde von 1910.
Zu welcher Gemeinde dieser Punkt heute gehört, beantworten die amtlichen
Gemeindegrenzen: VG250 des Bundesamts für Kartographie und Geodäsie (BKG),
Stand 1.1., frei unter dl-de/by-2-0.

Ablauf (siehe run):
    1. Jeden Ortspunkt einmal nehmen (GOV-ID mit Lat/Lon), nicht jeden Eintrag.
    2. Liegt der Punkt in einer Gemeindefläche, gilt diese Gemeinde (Punkt-in-Fläche).
    3. Liegt er knapp daneben (Toleranz 250 m, etwa Inseln oder Orte an der Grenze),
       gilt die nächste Gemeinde.
    4. Alle anderen Punkte liegen heute nicht in Deutschland (Breslau, Straßburg).

Die Zuordnung pro Ortspunkt liegt klein im Repository
(data/reference/heute/orte_heute.csv). Die VG250-Daten (70 MB) werden nur geladen,
wenn neue Punkte dazukommen.
"""

import urllib.request
from pathlib import Path

import pandas as pd

VG250_URL = ("https://daten.gdz.bkg.bund.de/produkte/vg/vg250_ebenen_0101/aktuell/"
             "vg250_01-01.utm32s.gpkg.ebenen.zip")
VG250_DATEI = "vg250_ebenen_0101/DE_VG250.gpkg"
TOLERANZ_M = 250

SPALTEN = ["GOV_ID", "Lat", "Lon", "Gemeinde_heute", "ARS_heute", "Kreis_heute", "Land_heute",
           "Staat_heute", "Heute_Methode"]


def grenzen_laden(zip_pfad: Path):
    """
    Liest die heutigen Gemeindeflächen aus VG250, mit Kreis- und Landesnamen.
    Fehlt die Datei, wird sie vom BKG geladen.

    Returns:
        GeoDataFrame mit ARS, GEN (Gemeindename), Kreis, Land, geometry
    """
    import geopandas as gpd

    zip_pfad = Path(zip_pfad)
    if not zip_pfad.exists():
        zip_pfad.parent.mkdir(parents=True, exist_ok=True)
        print(f"      Lade VG250 vom BKG nach {zip_pfad} ...")
        urllib.request.urlretrieve(VG250_URL, zip_pfad)
    quelle = f"/vsizip/{zip_pfad}/{VG250_DATEI}"
    # GF 4 = Landfläche, GF 2 = Wasserfläche; beide gehören zu einer Gemeinde
    gemeinden = gpd.read_file(quelle, layer="vg250_gem", columns=["ARS", "GEN"])
    # Namen nur von Landflächen: Wasserflächen heißen etwa "Bayern (Bodensee)"
    kreise = gpd.read_file(quelle, layer="vg250_krs", columns=["ARS", "GEN", "GF"], ignore_geometry=True)
    laender = gpd.read_file(quelle, layer="vg250_lan", columns=["ARS", "GEN", "GF"], ignore_geometry=True)
    kreise, laender = kreise[kreise["GF"] == 4], laender[laender["GF"] == 4]
    # Der ARS beginnt mit Land (2 Stellen) und Kreis (5 Stellen)
    gemeinden["Kreis"] = gemeinden["ARS"].str[:5].map(dict(zip(kreise["ARS"].str[:5], kreise["GEN"])))
    gemeinden["Land"] = gemeinden["ARS"].str[:2].map(dict(zip(laender["ARS"].str[:2], laender["GEN"])))
    return gemeinden


def punkte_zuordnen(punkte: pd.DataFrame, gemeinden, toleranz_m: float = TOLERANZ_M) -> pd.DataFrame:
    """
    Ordnet jedem Punkt (Spalten GOV_ID, Lat, Lon) die heutige Gemeinde zu.

    Heute_Methode:
        flaeche        Punkt liegt in der Gemeindefläche
        naechste       Punkt liegt bis zu toleranz_m neben der nächsten Gemeinde
        ausserhalb_de  Punkt liegt heute nicht in Deutschland
    """
    import geopandas as gpd

    geo = gpd.GeoDataFrame(punkte[["GOV_ID", "Lat", "Lon"]].copy(),
                           geometry=gpd.points_from_xy(punkte["Lon"], punkte["Lat"]),
                           crs=4326).to_crs(gemeinden.crs)
    felder = gemeinden[["ARS", "GEN", "Kreis", "Land", "geometry"]]
    innen = gpd.sjoin(geo, felder, predicate="within", how="left")
    innen = innen[~innen.index.duplicated()]
    methode = pd.Series("flaeche", index=geo.index).where(innen["ARS"].notna(), "ausserhalb_de")

    offen = geo[innen["ARS"].isna()]
    if len(offen):
        nah = gpd.sjoin_nearest(offen, felder, how="left", max_distance=toleranz_m)
        nah = nah[~nah.index.duplicated()].dropna(subset=["ARS"])
        innen.loc[nah.index, ["ARS", "GEN", "Kreis", "Land"]] = nah[["ARS", "GEN", "Kreis", "Land"]]
        methode[nah.index] = "naechste"

    ergebnis = punkte[["GOV_ID", "Lat", "Lon"]].copy()
    ergebnis["Gemeinde_heute"] = innen["GEN"]
    ergebnis["ARS_heute"] = innen["ARS"]
    ergebnis["Kreis_heute"] = innen["Kreis"]
    ergebnis["Land_heute"] = innen["Land"]
    ergebnis["Staat_heute"] = innen["ARS"].notna().map({True: "DE", False: None})
    ergebnis["Heute_Methode"] = methode
    return ergebnis[SPALTEN]


def _punkt_schluessel(tabelle: pd.DataFrame) -> pd.Series:
    """GOV-ID mit auf 6 Stellen (etwa 10 cm) gerundeten Koordinaten - übersteht das Speichern als CSV."""
    return (tabelle["GOV_ID"].astype(str) + "|" + pd.to_numeric(tabelle["Lat"]).round(6).astype(str)
            + "|" + pd.to_numeric(tabelle["Lon"]).round(6).astype(str))


def run(config: dict) -> pd.DataFrame:
    """Pipeline-Schritt: liest aab_gov, schreibt aab_heute und die Referenz orte_heute."""
    from config_loader import get_csv_settings, get_path

    sep = get_csv_settings(config)["separator"]
    root = config["_project_root"]
    df = pd.read_csv(get_path(config, "processed", "aab_gov"), sep=sep)
    referenz_pfad = get_path(config, "reference", "orte_heute")

    punkte = df.dropna(subset=["Lat", "Lon"]).drop_duplicates(["GOV_ID", "Lat", "Lon"])[["GOV_ID", "Lat", "Lon"]]
    bekannt = (pd.read_csv(referenz_pfad, sep=sep, dtype={"ARS_heute": str})
               if referenz_pfad.exists() else pd.DataFrame(columns=SPALTEN))
    neu = punkte[~_punkt_schluessel(punkte).isin(_punkt_schluessel(bekannt))]
    if len(neu):
        print(f"      {len(neu):,} neue Ortspunkte, lade Gemeindegrenzen (VG250) ...")
        gemeinden = grenzen_laden(root / "data/cache/vg250" / VG250_URL.rsplit("/", 1)[1])
        zugeordnet = punkte_zuordnen(neu, gemeinden)
        bekannt = pd.concat([bekannt, zugeordnet], ignore_index=True) if len(bekannt) else zugeordnet
    zuordnung = bekannt.set_index(_punkt_schluessel(bekannt)).drop(columns=["GOV_ID", "Lat", "Lon"])

    def mit_zuordnung(tabelle):
        treffer = zuordnung.reindex(_punkt_schluessel(tabelle)).set_axis(tabelle.index)
        return pd.concat([tabelle, treffer], axis=1)

    # nur die Punkte behalten, die im Adressbuch noch vorkommen
    referenz = mit_zuordnung(punkte).sort_values(["Staat_heute", "ARS_heute", "GOV_ID"], na_position="last")
    referenz_pfad.parent.mkdir(parents=True, exist_ok=True)
    referenz.to_csv(referenz_pfad, sep=sep, index=False)

    result = mit_zuordnung(df[["idx", "GOV_ID", "Lat", "Lon"]])
    assert len(result) == len(df)
    pfad = get_path(config, "processed", "aab_heute")
    result.to_csv(pfad, sep=sep, index=False)

    print(f"      Ortspunkte: {len(referenz):,}")
    for methode, n in result["Heute_Methode"].value_counts(dropna=False).items():
        print(f"      {str(methode):20} {n:6,}")
    return result
