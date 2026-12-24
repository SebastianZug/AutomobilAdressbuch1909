"""Tests für src/foto.py."""

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import foto  # noqa: E402

GEBIETE = {"I": "Bautzen", "II": "Dresden", "III": "Leipzig", "IA": "Berlin", "IE": "Brandenburg", "IIA": "München",
           "SA": "Sachsen-Altenburg", "DROSCHKE": "München, Droschken"}


def buch(*zeilen):
    df = pd.DataFrame(zeilen, columns=["Kfz_Bezirk", "Kfz_Nummer", "Familienname_Original", "Vorname_Original", "Fzg_Typ"])
    df["Kfz_Kennzeichen"] = df["Kfz_Bezirk"] + "-" + df["Kfz_Nummer"]
    df["Kfz_Kennzeichen_Normalisiert"] = (df["Kfz_Bezirk"] + df["Kfz_Nummer"]).str.upper()
    df["Wohnort"] = "Berlin"
    return df


@pytest.mark.parametrize("text, erwartet", [
    ("IA-4980", ("IA", "4980")),
    ("I A 4980", ("IA", "4980")),
    ("i a 4980", ("IA", "4980")),
    ("IA4980", ("IA", "4980")),
    ("I.A. 4980", ("IA", "4980")),
    ("1A 4980", ("IA", "4980")),
    ("|A 4980", ("IA", "4980")),
    ("1 1234", ("I", "1234")),
    ("11 234", ("II", "234")),
    ("0 1 12", ("OI", "12")),
    ("H H 368", ("HH", "368")),
    ("Droschke 295", ("DROSCHKE", "295")),
    ("S A Krone II", ("SA", "KRONEII")),
    ("IC 117a", ("IC", "117A")),
    ("IA 49?0", ("IA", "49?0")),
    ("IA 49*", ("IA", "49*")),
    ("I? 4980", ("I?", "4980")),
])
def test_lesen(text, erwartet):
    assert foto.lesen(text) == erwartet


@pytest.mark.parametrize("text", ["", "4980", "IA", "IA Berlin"])
def test_lesen_lehnt_ab(text):
    with pytest.raises(ValueError):
        foto.lesen(text)


def test_bezirke_sind_ohne_leerzeichen_eindeutig():
    gebiete = foto.gebiete_laden(ROOT / "data/reference/kennzeichen/kennzeichen_1909.csv")
    roh = pd.read_csv(ROOT / "data/reference/kennzeichen/kennzeichen_1909.csv", sep="\t")
    assert len(gebiete) == len(roh)
    assert gebiete["IA"] == "Landespolizeibezirk Berlin"
    assert "DROSCHKE" in gebiete


def test_suchen_exakt_und_ohne_nummer():
    df = buch(("IA", "4980", "Müller", "Paul", "Lxw."), ("IA", "-", "Ohne", "Nummer", "LW."))
    assert list(foto.suchen(df, "I A 4980")["Familienname_Original"]) == ["Müller"]
    assert foto.suchen(df, "IA *")["Kfz_Nummer"].tolist() == ["4980"]


def test_suchen_mit_luecken():
    df = buch(("IA", "4980", "a", "", "KrR."), ("IA", "4990", "b", "", "KrR."), ("IIA", "4980", "c", "", "KrR."),
              ("IE", "4980", "d", "", "KrR."), ("IA", "49", "e", "", "KrR."))
    assert sorted(foto.suchen(df, "IA 49?0")["Familienname_Original"]) == ["a", "b"]
    assert sorted(foto.suchen(df, "I? 4980")["Familienname_Original"]) == ["a", "d"]
    assert sorted(foto.suchen(df, "IA 49*")["Familienname_Original"]) == ["a", "b", "e"]



@pytest.mark.parametrize("typ, art", [("KrR.", "Kraftrad"), ("LW.", "Lastwagen"), ("Lxw.", "Wagen"), ("TW.", "Wagen"),
                                      ("-", None), ("(?)", None)])
def test_art(typ, art):
    assert foto.art(typ) == art


def test_art_passt():
    assert foto.art_passt("KrR.", "Kraftrad") is True
    assert foto.art_passt("Lxw.", "Kraftrad") is False
    assert foto.art_passt("-", "Kraftrad") is None
    assert foto.art_passt("KrR.", None) is None
    # Ein GW. kann ein Lieferwagen sein: Wagen und Lastwagen sind auf einem Foto nicht sicher zu trennen
    assert foto.art_passt("GW.", "Lastwagen") is None
    assert foto.art_passt("LW.", "Wagen") is None


def test_varianten_ziffern_und_bezirk():
    werte = foto.varianten(("IA", "38"), GEBIETE)
    assert ("IA", "88") in werte
    assert ("IA", "33") in werte
    assert ("IIA", "38") in werte
    assert ("IA", "38") not in werte


def test_varianten_nur_gueltige_bezirke_und_keine_fuehrende_null():
    werte = foto.varianten(("II", "8"), GEBIETE)
    assert ("I", "8") in werte and ("III", "8") in werte
    assert all(not nummer.startswith("0") for _, nummer in foto.varianten(("IA", "68"), GEBIETE))
    assert foto.varianten(("IA", "4?"), GEBIETE) == []


def test_urteile():
    df = buch(("IA", "1", "Müller", "Paul", "Lxw."), ("IA", "1", "Müller", "Paul", "Lxw."),
              ("IA", "2", "Müller", "Paul", "Lxw."), ("IA", "2", "Lehmann", "Otto", "KrR."),
              ("IA", "3", "Schulz", "Eva", "KrR."))
    assert foto.auskunft(df, "IZ 1", GEBIETE).urteil == foto.UNBEKANNTER_BEZIRK
    assert foto.auskunft(df, "IA 9", GEBIETE).urteil == foto.KEIN_TREFFER
    assert foto.auskunft(df, "IA 3", GEBIETE).urteil == foto.EIN_HALTER
    assert foto.auskunft(df, "IA 1", GEBIETE).urteil == foto.EIN_HALTER
    assert foto.auskunft(df, "IA 2", GEBIETE).urteil == foto.MEHRERE_HALTER


def test_auskunft_nennt_gebiet_und_verwechslungen():
    df = buch(("IA", "38", "Müller", "Paul", "Lxw."), ("IA", "88", "Lehmann", "Otto", "KrR."))
    antwort = foto.auskunft(df, "IA 38", GEBIETE)
    assert antwort.gebiet == "Berlin"
    assert antwort.aehnlich["Kfz_Kennzeichen"].tolist() == ["IA-88"]


def test_auskunft_prueft_art_ohne_zu_loeschen():
    df = buch(("IA", "1", "Müller", "Paul", "Lxw."), ("IA", "1", "Lehmann", "Otto", "KrR."))
    antwort = foto.auskunft(df, "IA 1", GEBIETE, fahrzeugart="Kraftrad")
    assert antwort.treffer.set_index("Familienname_Original")["Art_passt"].to_dict() == {"Müller": False, "Lehmann": True}
    assert antwort.urteil == foto.EIN_HALTER
    assert len(antwort.treffer) == 2


def test_mehrfach():
    df = buch(("IA", "1", "a", "", "Lxw."), ("IA", "1", "a", "", "Lxw."), ("IA", "2", "a", "", "Lxw."),
              ("IA", "2", "b", "", "Lxw."), ("IA", "3", "c", "", "Lxw."), ("IA", "-", "d", "", "Lxw."), ("IA", "-", "e", "", "Lxw."))
    assert foto.mehrfach(df)["Halter"].to_dict() == {"IA-1": 1, "IA-2": 2}


def test_auskunft_kennt_den_bezirk_trotz_luecke_in_der_nummer():
    df = buch(("IA", "38", "a", "", "Lxw."))
    assert foto.auskunft(df, "HK 4?", GEBIETE).urteil == foto.UNBEKANNTER_BEZIRK
    assert foto.auskunft(df, "IA 3?", GEBIETE).gebiet == "Berlin"
    assert foto.auskunft(df, "I? 38", GEBIETE).gebiet is None
    assert foto.auskunft(df, "I?38", GEBIETE).gebiet is None


def test_nach_namen():
    df = buch(("IP", "1", "Preußen, Prinz von", "Heinrich", "Lxw."), ("IT", "2", "Henney", "Artur", "BW."),
              ("IA", "3", "Heinrich", "Otto", "Lxw."), ("IA", "-", "Henney", "Artur", "Lxw."))
    assert foto.nach_namen(df, "Preußen", "Heinrich")["Kfz_Nummer"].tolist() == ["1"]
    assert foto.nach_namen(df, "Henney", "Arthur")["Kfz_Nummer"].tolist() == ["2"]


def test_gegenprobe_braucht_beide_wege():
    df = buch(("IA", "38", "Müller", "Paul", "Lxw."), ("IA", "39", "Lehmann", "Otto", "Lxw."))
    fotos = pd.DataFrame([("a", "1910", "IA 38", "Wagen", "Müller", "Paul"), ("b", "1910", "IA 39", "Wagen", "Müller", "Paul"),
                          ("c", "1910", "IA *", "Wagen", "Müller", "Paul"), ("d", "1910", "HK 42", "Wagen", "", "")],
                         columns=["titel", "jahr", "lesung", "art", "familienname", "vorname"])
    ergebnis = foto.gegenprobe(df, GEBIETE, fotos).set_index("Foto")
    assert ergebnis.loc["a", "Beide_Wege_treffen"] == "IA-38"
    assert ergebnis.loc["b", "Beide_Wege_treffen"] == ""
    assert ergebnis.loc["c", "Kennzeichen"] == 2
    assert ergebnis.loc["d", "Urteil"] == foto.UNBEKANNTER_BEZIRK


def test_schilder_ein_eintrag_je_kennzeichen():
    df = buch(("IA", "1", "a", "", "Lxw."), ("IA", "1", "b", "", "KrR."), ("IA", "-", "c", "", "KrR."),
              ("SA", "Krone I", "d", "", "Lxw."), ("IC", "117a", "e", "", "-"))
    tafel = foto.schilder(df)
    assert list(zip(tafel["Kfz_Bezirk"], tafel["Kfz_Nummer"])) == [("IA", "1")]


def test_fehllesungen_zaehlt_echte_andere_kennzeichen():
    df = buch(("IA", "38", "a", "", "Lxw."), ("IA", "88", "b", "", "KrR."), ("IE", "33", "c", "", "Lxw."))
    df["Wohnort"] = ["Berlin", "Berlin", "Potsdam"]
    ergebnis = foto.fehllesungen(foto.schilder(df)).set_index(["Kfz_Bezirk", "Kfz_Nummer"])
    # 38 hat die Verlesungen 88, 58, 33, 36, 30, 39: nur 88 gibt es
    zeile = ergebnis.loc[("IA", "38")]
    assert zeile["Versuche"] == 6
    assert zeile["Treffer"] == 1
    assert zeile["Art_passt"] == 0
    assert zeile["gleicher_Ort"] == 1


def test_fehllesungen_mit_allen_ziffern():
    df = buch(("IA", "12", "a", "", "Lxw."), ("IA", "13", "b", "", "Lxw."))
    ergebnis = foto.fehllesungen(foto.schilder(df), ziffern=foto.ALLE_ZIFFERN).set_index("Kfz_Nummer")
    assert ergebnis.loc["12", "Versuche"] == 8 + 9
    assert ergebnis.loc["12", "Treffer"] == 1
    assert ergebnis.loc["12", "Art_passt"] == 1


def test_kandidaten_je_unlesbarer_stelle():
    df = buch(("IA", "12", "a", "", "Lxw."), ("IA", "13", "b", "", "Lxw."), ("IA", "22", "c", "", "Lxw."))
    anzahl = foto.kandidaten(foto.schilder(df), unlesbar=1)
    assert sorted(anzahl.tolist()) == [1, 1, 2, 2, 2, 2]


def test_kandidaten_ueberspringt_zu_kurze_nummern():
    df = buch(("IA", "1", "a", "", "Lxw."), ("IA", "12", "b", "", "Lxw."))
    assert foto.kandidaten(foto.schilder(df), unlesbar=2).tolist() == [1]
