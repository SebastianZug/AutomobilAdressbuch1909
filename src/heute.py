"""
Ortspunkte von 1909 der heutigen Gemeinde zuordnen.

Das GOV liefert für jeden Wohnort einen Punkt (Lat, Lon) und die Gemeinde von 1910.
Zu welcher Gemeinde dieser Punkt heute gehört, beantworten amtliche Gemeindegrenzen:

    Deutschland   VG250 des Bundesamts für Kartographie und Geodäsie (BKG), dl-de/by-2-0
    Europa        LAU 2024 von Eurostat/GISCO (© EuroGeographics), Gemeinden aller EU-
                  und EFTA-Staaten, dazu die Staatsgrenzen (CNTR 2024)
    Russland      nicht in LAU; die 22 Gemeinden des Gebiets Kaliningrad kommen mit einer
                  einzigen Abfrage aus OpenStreetMap (Overpass, ODbL) und zählen wie LAU

Ablauf (siehe punkte_zuordnen):
    1. Jeden Ortspunkt einmal nehmen (GOV-ID mit Lat/Lon), nicht jeden Eintrag.
    2. Liegt der Punkt in einer deutschen Gemeindefläche, gilt diese Gemeinde.
    3. Sonst die Gemeinde aus LAU, mit ihrem heutigen Namen (Wrocław, Strasbourg, Калининград).
    4. Sonst wenigstens den Staat bestimmen.
    Auf jeder Stufe gilt: Liegt der Punkt knapp neben einer Fläche (bis 250 m, etwa
    Inseln oder Orte an Grenzflüssen), zählt die nächste Fläche.

Die Zuordnung pro Ortspunkt liegt klein im Repository
(data/reference/heute/orte_heute.csv). Die Grenzdaten (zusammen rund 170 MB) werden
nur geladen, wenn neue Punkte dazukommen, und liegen in data/cache/grenzen/.
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

VG250_URL = ("https://daten.gdz.bkg.bund.de/produkte/vg/vg250_ebenen_0101/aktuell/"
             "vg250_01-01.utm32s.gpkg.ebenen.zip")
VG250_DATEI = "vg250_ebenen_0101/DE_VG250.gpkg"
GISCO_URL = "https://gisco-services.ec.europa.eu/distribution/v2/"
LAU_DATEI = "LAU_RG_01M_2024_4326.gpkg"
STAATEN_DATEI = "CNTR_RG_01M_2024_4326.gpkg"
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
USER_AGENT = "Automobile1909 (TU Bergakademie Freiberg, Lehrprojekt)"
TOLERANZ_M = 250
EUROPA_CRS = 3035  # flächentreu und in Metern, für Abstände in ganz Europa

SPALTEN = ["GOV_ID", "Lat", "Lon", "Gemeinde_heute", "ARS_heute", "LAU_ID", "Kreis_heute", "Land_heute",
           "Staat_heute", "Heute_Methode", "Heute_Quelle"]


def _laden(url: str, ziel: Path) -> Path:
    if not ziel.exists():
        ziel.parent.mkdir(parents=True, exist_ok=True)
        print(f"      Lade {url} ...")
        urllib.request.urlretrieve(url, ziel)
    return ziel


def grenzen_laden(zip_pfad: Path):
    """
    Liest die heutigen deutschen Gemeindeflächen aus VG250, mit Kreis- und Landesnamen.
    Fehlt die Datei, wird sie vom BKG geladen.

    Returns:
        GeoDataFrame mit ARS, GEN (Gemeindename), Kreis, Land, geometry
    """
    import geopandas as gpd

    quelle = f"/vsizip/{_laden(VG250_URL, Path(zip_pfad))}/{VG250_DATEI}"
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


def europa_laden(ordner: Path):
    """
    Liest Gemeinden (LAU, ergänzt um Kaliningrad) und Staaten aus GISCO, in Metern (EPSG:3035).

    Returns:
        (lau, staaten): GeoDataFrames mit GISCO_ID, CNTR_CODE, LAU_NAME bzw. CNTR_ID
    """
    import geopandas as gpd

    ordner = Path(ordner)
    lau = gpd.read_file(_laden(GISCO_URL + "lau/gpkg/" + LAU_DATEI, ordner / LAU_DATEI),
                        columns=["GISCO_ID", "CNTR_CODE", "LAU_NAME"])
    staaten = gpd.read_file(_laden(GISCO_URL + "countries/gpkg/" + STAATEN_DATEI, ordner / STAATEN_DATEI),
                            columns=["CNTR_ID"])
    lau = pd.concat([lau, kaliningrad_laden(ordner / "kaliningrad_osm.json")], ignore_index=True)
    return lau.to_crs(EUROPA_CRS), staaten.to_crs(EUROPA_CRS)


KALININGRAD_ABFRAGE = ('[out:json][timeout:180];area["ISO3166-2"="RU-KGD"]->.a;'
                       'rel(area.a)[boundary=administrative][admin_level=6];out geom;')


def kaliningrad_laden(ziel: Path):
    """
    Gemeinden (Stadt- und Munizipalkreise) des Gebiets Kaliningrad aus OpenStreetMap,
    in derselben Form wie LAU: GISCO_ID (OSM_<Relation>), CNTR_CODE, LAU_NAME.
    Eine einzige Overpass-Abfrage; die Antwort wird in ziel gespeichert.
    """
    import geopandas as gpd
    from shapely.geometry import LineString
    from shapely.ops import polygonize, unary_union

    ziel = Path(ziel)
    if not ziel.exists():
        print("      Lade Gemeindegrenzen Kaliningrad (OpenStreetMap) ...")
        anfrage = urllib.request.Request(
            OVERPASS_URL, data=urllib.parse.urlencode({"data": KALININGRAD_ABFRAGE}).encode(),
            headers={"User-Agent": USER_AGENT})
        # Der öffentliche Server ist oft ausgelastet (429, 502, 504): mit wachsender Pause wiederholen
        for pause in [10, 60, 180, None]:
            try:
                with urllib.request.urlopen(anfrage, timeout=300) as antwort:
                    daten = antwort.read()
                break
            except (urllib.error.URLError, TimeoutError):
                if pause is None:
                    raise
                time.sleep(pause)
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_bytes(daten)

    def flaeche(relation, rolle):
        linien = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]])
                  for m in relation["members"] if m["type"] == "way" and m.get("role") == rolle]
        return unary_union(list(polygonize(unary_union(linien)))) if linien else None

    zeilen = []
    for relation in json.loads(ziel.read_text())["elements"]:
        aussen, innen = flaeche(relation, "outer"), flaeche(relation, "inner")
        zeilen.append({"GISCO_ID": f"OSM_{relation['id']}", "CNTR_CODE": "RU", "LAU_NAME": relation["tags"]["name"],
                       "geometry": aussen.difference(innen) if innen else aussen})
    return gpd.GeoDataFrame(zeilen, crs=4326)


def _in_flaeche(geo, flaechen, toleranz_m: float) -> pd.DataFrame:
    """
    Fläche zu jedem Punkt: erst Punkt-in-Fläche, sonst die nächste bis toleranz_m.
    flaechen muss ein Koordinatensystem in Metern haben.

    Returns:
        Spalten der Flächen plus Heute_Methode (flaeche/naechste), nur für getroffene Punkte
    """
    import geopandas as gpd

    geo = geo[["geometry"]].to_crs(flaechen.crs)
    innen = gpd.sjoin(geo, flaechen, predicate="within", how="inner")
    innen = innen[~innen.index.duplicated()].assign(Heute_Methode="flaeche")
    offen = geo.drop(innen.index)
    if len(offen):
        nah = gpd.sjoin_nearest(offen, flaechen, how="inner", max_distance=toleranz_m)
        innen = pd.concat([innen, nah[~nah.index.duplicated()].assign(Heute_Methode="naechste")])
    return pd.DataFrame(innen.drop(columns=["geometry", "index_right"]))


def punkte_zuordnen(punkte: pd.DataFrame, gemeinden, lau=None, staaten=None,
                    toleranz_m: float = TOLERANZ_M) -> pd.DataFrame:
    """
    Ordnet jedem Punkt (Spalten GOV_ID, Lat, Lon) die heutige Gemeinde zu.

    Args:
        gemeinden: deutsche Gemeinden (grenzen_laden)
        lau, staaten: europäische Gemeinden und Staaten (europa_laden); None = nur Deutschland

    Heute_Methode:
        flaeche        Punkt liegt in der Gemeindefläche
        naechste       Punkt liegt bis zu toleranz_m neben der nächsten Fläche
        nur_staat      nur der Staat ist bekannt
        kein_treffer   Punkt liegt in keiner bekannten Fläche
    """
    import geopandas as gpd

    geo = gpd.GeoDataFrame(punkte[["GOV_ID"]], geometry=gpd.points_from_xy(punkte["Lon"], punkte["Lat"]),
                           crs=4326)
    ergebnis = punkte[["GOV_ID", "Lat", "Lon"]].copy()
    for spalte in SPALTEN[3:]:
        ergebnis[spalte] = None
    ergebnis["Heute_Methode"] = "kein_treffer"

    def eintragen(treffer, spalten: dict, quelle):
        for ziel, herkunft in spalten.items():
            ergebnis.loc[treffer.index, ziel] = treffer[herkunft] if herkunft in treffer else herkunft
        ergebnis.loc[treffer.index, "Heute_Methode"] = treffer["Heute_Methode"]
        ergebnis.loc[treffer.index, "Heute_Quelle"] = quelle

    # 1. Deutschland
    de = _in_flaeche(geo, gemeinden[["ARS", "GEN", "Kreis", "Land", "geometry"]], toleranz_m)
    eintragen(de, {"Gemeinde_heute": "GEN", "ARS_heute": "ARS", "Kreis_heute": "Kreis",
                   "Land_heute": "Land", "Staat_heute": "DE"}, "VG250")
    if lau is None:
        return ergebnis[SPALTEN]

    # 2. Europäische Gemeinde: für alle Punkte die LAU-Kennung, außerhalb Deutschlands auch Name und Staat
    europa = _in_flaeche(geo, lau, toleranz_m)
    ergebnis.loc[europa.index, "LAU_ID"] = europa["GISCO_ID"]
    ausland = europa.drop(de.index, errors="ignore")
    ausland = ausland[ausland["CNTR_CODE"] != "DE"]
    quelle = ausland["GISCO_ID"].str.startswith("OSM_").map({True: "OpenStreetMap", False: "GISCO LAU 2024"})
    eintragen(ausland, {"Gemeinde_heute": "LAU_NAME", "Staat_heute": "CNTR_CODE"}, quelle)

    # 3. Sonst wenigstens der Staat
    offen = geo.drop(de.index.union(ausland.index))
    staat = _in_flaeche(offen, staaten, toleranz_m) if len(offen) else pd.DataFrame(columns=["CNTR_ID"])
    eintragen(staat.assign(Heute_Methode="nur_staat"), {"Staat_heute": "CNTR_ID"}, "GISCO CNTR 2024")
    return ergebnis[SPALTEN]


def _punkt_schluessel(tabelle: pd.DataFrame) -> pd.Series:
    """GOV-ID mit auf 6 Stellen (etwa 10 cm) gerundeten Koordinaten - übersteht das Speichern als CSV."""
    return (tabelle["GOV_ID"].astype(str) + "|" + pd.to_numeric(tabelle["Lat"]).round(6).astype(str)
            + "|" + pd.to_numeric(tabelle["Lon"]).round(6).astype(str))


def run(config: dict) -> pd.DataFrame:
    """Pipeline-Schritt: liest aab_gov, schreibt aab_heute und die Referenz orte_heute."""
    from config_loader import get_csv_settings, get_path

    sep = get_csv_settings(config)["separator"]
    ordner = config["_project_root"] / "data/cache/grenzen"
    df = pd.read_csv(get_path(config, "processed", "aab_gov"), sep=sep)
    referenz_pfad = get_path(config, "reference", "orte_heute")

    punkte = df.dropna(subset=["Lat", "Lon"]).drop_duplicates(["GOV_ID", "Lat", "Lon"])[["GOV_ID", "Lat", "Lon"]]
    bekannt = (pd.read_csv(referenz_pfad, sep=sep, dtype={"ARS_heute": str})
               if referenz_pfad.exists() else pd.DataFrame(columns=SPALTEN))
    neu = punkte[~_punkt_schluessel(punkte).isin(_punkt_schluessel(bekannt))]
    if len(neu):
        print(f"      {len(neu):,} neue Ortspunkte, lade Gemeindegrenzen ...")
        gemeinden = grenzen_laden(ordner / VG250_URL.rsplit("/", 1)[1])
        lau, staaten = europa_laden(ordner)
        zugeordnet = punkte_zuordnen(neu, gemeinden, lau, staaten)
        bekannt = pd.concat([bekannt, zugeordnet], ignore_index=True) if len(bekannt) else zugeordnet
    zuordnung = bekannt.set_index(_punkt_schluessel(bekannt)).drop(columns=["GOV_ID", "Lat", "Lon"])

    def mit_zuordnung(tabelle):
        treffer = zuordnung.reindex(_punkt_schluessel(tabelle)).set_axis(tabelle.index)
        return pd.concat([tabelle, treffer], axis=1)

    # nur die Punkte behalten, die im Adressbuch noch vorkommen
    referenz = mit_zuordnung(punkte).sort_values(["Staat_heute", "ARS_heute", "LAU_ID", "GOV_ID"],
                                                 na_position="last")
    referenz_pfad.parent.mkdir(parents=True, exist_ok=True)
    referenz.to_csv(referenz_pfad, sep=sep, index=False)

    result = mit_zuordnung(df[["idx", "GOV_ID", "Lat", "Lon"]])
    assert len(result) == len(df)
    pfad = get_path(config, "processed", "aab_heute")
    result.to_csv(pfad, sep=sep, index=False)

    print(f"      Ortspunkte: {len(referenz):,}")
    for (staat, methode), n in result.groupby(["Staat_heute", "Heute_Methode"], dropna=False).size().items():
        print(f"      {str(staat):4} {str(methode):14} {n:6,}")
    return result
