"""
Wo waren die Automobilhochburgen?

Eine Rangliste braucht einen Bezug. Berlin hat die meisten Fahrzeuge, aber auch die meisten Menschen, deshalb zählen
wir Fahrzeuge je 10.000 Einwohner nach dem Gemeindeverzeichnis 1910. Zwei Prüfungen gehören dazu: `abgleich` vergleicht das
Buch mit der amtlichen Zählung, `luecken` findet große Orte fast ohne Fahrzeuge. Der Verlag sammelte die Listen bei rund
1.300 Behörden ein, fehlt eine, fehlt ihre ganze Stadt. Solche Orte sind keine Automobilwüsten, sondern Lücken im Buch.
"""

import pandas as pd

JE = 10_000
KREIS = ["Staat", "Kreisname"]
GEMEINDE = ["Staat", "Kreisname", "Gemeindename"]


def gv_laden(pfad) -> pd.DataFrame:
    """Das Gemeindeverzeichnis 1910, eine Zeile je Gemeinde."""
    gv = pd.read_csv(pfad, sep=None, engine="python", dtype=str)
    return gv.assign(Staat=gv["Staatsform"] + " " + gv["Land"], Einwohner=gv["Einwohner 1910"].astype(int))


def wohnstaat(df: pd.DataFrame, gv: pd.DataFrame) -> pd.Series:
    """
    Der Bundesstaat des Wohnorts. `Staat_1909` folgt dem Kennzeichen, das kann ein anderer sein.

    Kreis und Gemeinde sind nicht eindeutig, Löbau liegt in Sachsen und in Westpreußen. Bei mehreren Treffern entscheidet der
    Staat des Kennzeichens.
    """
    staaten = gv.groupby(["Kreisname", "Gemeindename"])["Staat"].agg(list).to_dict()

    def finden(kennzeichen_staat, kreis, gemeinde):
        kandidaten = staaten.get((kreis, gemeinde))
        if kandidaten is None:
            return None
        return kennzeichen_staat if kennzeichen_staat in kandidaten else kandidaten[0]

    return pd.Series([finden(*z) for z in zip(df["Staat_1909"], df["Kreis_1910"], df["Gemeinde_1910"])], index=df.index,
                     dtype=object)


def dichte(df: pd.DataFrame, gv: pd.DataFrame, ebene: list) -> pd.DataFrame:
    """Fahrzeuge je 10.000 Einwohner. Orte ohne Fahrzeug bleiben mit 0 stehen, denn auch das ist ein Befund."""
    orte = df.assign(Staat=wohnstaat(df, gv), Kreisname=df["Kreis_1910"], Gemeindename=df["Gemeinde_1910"]).dropna(subset=ebene)
    gruppen = orte.groupby(ebene)["Fzg_Typ"].agg(Fahrzeuge="size", Krafträder=lambda typ: (typ == "KrR.").sum())
    einwohner = gv.groupby(ebene)["Einwohner"].sum()
    tabelle = pd.concat([einwohner, gruppen], axis=1).dropna(subset=["Einwohner"]).fillna(0)
    tabelle = tabelle.astype({"Einwohner": int, "Fahrzeuge": int, "Krafträder": int})
    return tabelle.assign(je_10000=JE * tabelle["Fahrzeuge"] / tabelle["Einwohner"]).sort_values("je_10000", ascending=False)


def amtliche_dichte(amtlich: pd.DataFrame, gv: pd.DataFrame) -> pd.DataFrame:
    """Dichte je Bundesstaat aus der amtlichen Zählung, frei von den Lücken des Buchs."""
    tabelle = pd.concat([gv.groupby("Staat")["Einwohner"].sum(), amtlich.groupby("staat")["gesamt"].sum().rename("Fahrzeuge")],
                        axis=1)
    return tabelle.assign(je_10000=JE * tabelle["Fahrzeuge"] / tabelle["Einwohner"]).sort_values("je_10000", ascending=False)


def luecken(tabelle: pd.DataFrame, mindestens: int = 15_000, hoechstens: float = 1.0) -> pd.DataFrame:
    """Orte, die zu groß sind, um fast keine Fahrzeuge zu haben."""
    return tabelle[(tabelle["Einwohner"] >= mindestens) & (tabelle["je_10000"] < hoechstens)]


def abgleich(df: pd.DataFrame, amtlich: pd.DataFrame) -> pd.DataFrame:
    """Fahrzeuge im Buch je Gebiet der amtlichen Zählung. Ein Kennzeichen ohne Gebiet ist ein Fehler, keine Lücke."""
    gebiete = {bezirk: z.gebiet for z in amtlich.itertuples() for bezirk in z.bezirke.split()}
    gebiet = df["Kfz_Bezirk"].map(gebiete)
    if gebiet.isna().any():
        raise ValueError(f"Bezirke ohne Gebiet: {sorted(df.loc[gebiet.isna(), 'Kfz_Bezirk'].unique())}")
    tabelle = amtlich[["gebiet", "gesamt"]].assign(Buch=amtlich["gebiet"].map(gebiet.value_counts()).fillna(0).astype(int))
    return tabelle.assign(Prozent=100 * tabelle["Buch"] / tabelle["gesamt"])
