"""Tests für src/seite.py."""

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import foto  # noqa: E402
import seite  # noqa: E402

GEBIETE = {"IA": "Berlin", "IT": "Kreishauptmannschaft", "IP": "Preußen, Hofwagen", "IIA": "München"}


def buch(*zeilen):
    """Kleines Buch: (Bezirk, Nummer, Familienname, Vorname, Fzg_Typ) je Zeile, alle übrigen Spalten mit Beispielwerten."""
    df = pd.DataFrame(zeilen, columns=["Kfz_Bezirk", "Kfz_Nummer", "Familienname_Original", "Vorname_Original", "Fzg_Typ"])
    df.insert(0, "idx", [str(i) for i in range(len(df))])
    df["Kfz_Kennzeichen"] = df["Kfz_Bezirk"] + "-" + df["Kfz_Nummer"]
    df["Kfz_Kennzeichen_Normalisiert"] = (df["Kfz_Bezirk"] + " " + df["Kfz_Nummer"]).str.upper()
    df["Familienname"] = df["Familienname_Original"]
    df["Vorname"] = df["Vorname_Original"]
    for spalte in seite.TITELSPALTEN:
        df[spalte] = ""
    for spalte in ["Beruf_Stand", "Berufsgruppe", "Firma", "Adresse", "Gemeinde_heute", "Staat_1909", "Haltertyp"]:
        df[spalte] = "-"
    df["Wohnort"] = "Berlin"
    df["Seite"] = "103"
    return df


DF = buch(("IA", "4980", "Bothmann", "Fritz", "Lxw."), ("IA", "4990", "Bothmann", "Fritz", "KrR."),
          ("IT", "1473", "Henney", "Arthur", "Lxw."), ("IT", "1474", "Müller", "Paul", "Lxw."),
          ("IA", "-", "Ohne", "Nummer", "Lxw."))
PERSONEN = pd.DataFrame({"idx": [0, 1], "Stufe": ["belegt", "moeglich"], "artikel": ["Fritz Bothmann", "Fritz Bothmann"],
                         "qid": ["Q1465782", "Q1465782"]})
FOTO_HENNEY = {"titel": "Arthur Henney im Prinz-Heinrich-Benz", "jahr": "1910", "lesung": "IT *", "art": "Wagen",
               "familienname": "Henney", "vorname": "Arthur"}
FOTO_OHNE_NAMEN = dict(FOTO_HENNEY, titel="Ohne Namen", familienname="", vorname="")
FOTOS = pd.DataFrame([FOTO_HENNEY, FOTO_OHNE_NAMEN])


def test_titel_zusammensetzen():
    assert seite.titel_zusammensetzen({"Hoheitliche_Anrede": "", "Titel_Akademisch": "Dr.", "Titel_Amt": "-",
                                       "Titel_Adel": "Graf", "Adelspraedikat": "von"}) == "Dr. Graf von"
    assert seite.titel_zusammensetzen({k: "" for k in seite.TITELSPALTEN}) == ""


def test_auszug_spalten_halter_und_wikipedia():
    tabelle = seite.auszug(DF, PERSONEN)
    assert tabelle.columns.tolist() == seite.SPALTEN
    assert tabelle.loc[0, "artikel"] == "Fritz Bothmann" and tabelle.loc[1, "artikel"] == ""
    assert tabelle.loc[0, "qid"] == "Q1465782" and tabelle.loc[1, "qid"] == ""
    assert tabelle.loc[0, "schluessel"] == "IA4980"
    assert tabelle.loc[0, "halter"] == tabelle.loc[1, "halter"] != tabelle.loc[2, "halter"]
    assert tabelle.loc[0, "seite"] == 103 and tabelle.loc[0, "idx"] == 0


def test_foto_zeilen_braucht_beide_wege():
    assert seite.foto_zeilen(DF, FOTO_HENNEY) == [2]
    assert seite.foto_zeilen(DF, FOTO_OHNE_NAMEN) == []


def test_pruefall_wie_auskunft():
    fall = seite.pruefall(DF, GEBIETE, FOTOS, "IA 49?0", None)
    antwort = foto.auskunft(DF, "IA 49?0", GEBIETE)
    assert fall["treffer"] == sorted(antwort.treffer["idx"].astype(int))
    assert fall["urteil"] == antwort.urteil == foto.EIN_HALTER
    assert fall["fehler"] is False and fall["lesung"] == ["IA", "49?0"] and fall["gebiet"] == "Berlin"


def test_pruefall_widerspricht_und_aehnlich():
    fall = seite.pruefall(DF, GEBIETE, FOTOS, "IA 4980", "Kraftrad")
    assert fall["treffer"] == [0] and fall["widerspricht"] == [0] and fall["urteil"] == foto.KEIN_TREFFER
    assert fall["aehnlich"] == [1]         # 8 und 9 gelten als verwechselbar: IA 4990
    assert seite.pruefall(DF, GEBIETE, FOTOS, "IT 1473", None)["aehnlich"] == []
    assert seite.pruefall(DF, GEBIETE, FOTOS, "IT 1478", None)["aehnlich"] == [2]


def test_pruefall_fehler():
    assert seite.pruefall(DF, GEBIETE, FOTOS, "xyz", None) == {"eingabe": "xyz", "fahrzeugart": None, "fehler": True}


def test_pruefall_nennt_fotos_deren_lesung_auf_einen_treffer_passt():
    assert seite.pruefall(DF, GEBIETE, FOTOS, "IT 14*", None)["fotos"] == ["Arthur Henney im Prinz-Heinrich-Benz",
                                                                          "Ohne Namen"]
    assert seite.pruefall(DF, GEBIETE, FOTOS, "IA 4980", None)["fotos"] == []


def test_pruefaelle_decken_die_review_faelle_ab():
    faelle = seite.pruefaelle(DF, GEBIETE, FOTOS)
    eingaben = {f["eingabe"] for f in faelle}
    assert {"IA", "xyz", "IA (4980)", "I+ 49", "IT *", "1A4980", "HK 42"} <= eingaben
    assert {f["fahrzeugart"] for f in faelle} >= {None, "Kraftrad", "Wagen", "Lastwagen"}
