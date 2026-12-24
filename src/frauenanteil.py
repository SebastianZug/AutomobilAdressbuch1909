"""
Wie groß war der Frauenanteil unter den Autobesitzenden?

Eine Zahl gibt es dafür nicht, das Ergebnis hängt davon ab, was man zählt. Eine Zeile ist ein Fahrzeug, ein Mensch kann
mehrere haben. Deshalb liefert dieses Modul alle Zählweisen nebeneinander, und `dunkelziffer` schätzt, wie viele Frauen
sich hinter Initialen verbergen. Halterin heißt dabei nicht Fahrerin: Das Buch nennt nur, auf wen das Fahrzeug lief.
"""

import pandas as pd

from geschlecht import vornamen

FRAU = ("female", "mostly_female")
MANN = ("male", "mostly_male")
AUS_DEM_VORNAMEN = ("bereinigt", "original")


def personen(df: pd.DataFrame) -> pd.DataFrame:
    """Eine Zeile je Mensch. Gleicher Name am gleichen Ort gilt als dieselbe Person."""
    return df[df["Haltertyp"] == "person"].drop_duplicates(["Familienname", "Vorname", "Wohnort"])


def anteil(frauen: int, nenner: int) -> dict:
    return {"Frauen": frauen, "Nenner": nenner, "Prozent": 100 * frauen / nenner}


def _erkannt(df: pd.DataFrame) -> dict:
    frauen = df["Geschlecht"].isin(FRAU).sum()
    return anteil(frauen, frauen + df["Geschlecht"].isin(MANN).sum())


def zaehlweisen(df: pd.DataFrame) -> pd.DataFrame:
    """Derselbe Datensatz, fünf Antworten."""
    menschen = personen(df)
    erkannt = menschen["Geschlecht"].isin(FRAU + MANN)
    alle_frauen = df["Geschlecht"].isin(FRAU).sum()
    zeilen = {
        "Nur Vorname": _erkannt(df[df["Geschlecht_Quelle"].isin(AUS_DEM_VORNAMEN)]),
        "Fahrzeuge mit erkanntem Geschlecht": _erkannt(df),
        "Personen mit erkanntem Geschlecht": _erkannt(menschen[erkannt]),
        "Alle Personen": anteil(menschen["Geschlecht"].isin(FRAU).sum(), len(menschen)),
        "Alle Fahrzeuge": anteil(alle_frauen, len(df)),
    }
    return pd.DataFrame(zeilen).T.rename_axis("Zählweise").reset_index().astype({"Frauen": int, "Nenner": int})


def nach_gruppe(df: pd.DataFrame, spalte: str, mindestens: int = 300) -> pd.DataFrame:
    """Frauenanteil je Gruppe; kleine Gruppen fallen weg, weil dort eine Frau mehr den Anteil verdoppelt."""
    erkannt = df[df["Geschlecht"].isin(FRAU + MANN)]
    gruppen = erkannt.groupby(spalte)["Geschlecht"].agg(Nenner="size", Frauen=lambda g: g.isin(FRAU).sum())
    gruppen = gruppen[gruppen["Nenner"] >= mindestens]
    return gruppen.assign(Prozent=100 * gruppen["Frauen"] / gruppen["Nenner"]).sort_values("Prozent", ascending=False)


def dunkelziffer(df: pd.DataFrame) -> dict:
    """
    Wie viele Frauen stecken hinter Initialen?

    Bei 'Anna Witt' sehen wir die Frau am Vornamen oder an einem Hinweis, bei 'A. Witt' nur am Hinweis. Das Verhältnis
    aus allen Frauen und Frauen mit Hinweis bei den ausgeschriebenen Namen übertragen wir auf die Initialen. Das setzt
    voraus, dass beide Gruppen sich gleichen; es ist eine Schätzung, kein Befund.
    """
    menschen = personen(df)
    frau = menschen["Geschlecht"].isin(FRAU)
    hinweis = frau & ~menschen["Geschlecht_Quelle"].isin(AUS_DEM_VORNAMEN)
    ausgeschrieben = menschen["Vorname_Original"].map(lambda name: len(vornamen(name)) > 0)
    initialen = ~ausgeschrieben & ~menschen["Vorname_Original"].isin(["-", ""])
    faktor = (frau & ausgeschrieben).sum() / (hinweis & ausgeschrieben).sum()
    gesehen = (hinweis & initialen).sum()
    return {"Personen_Initialen": initialen.sum(), "Hinweise_Initialen": gesehen, "Faktor": faktor,
            "Verborgen": gesehen * (faktor - 1)}
