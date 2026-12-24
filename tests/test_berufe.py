"""Tests für src/berufe.py - jede Regel an einem Eintrag aus dem Buch."""

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import berufe  # noqa: E402


@pytest.mark.parametrize("roh, erwartet", [
    ("Kaufm.", "Kaufmann"),
    ("pr. Arzt", "prakt. Arzt"),
    ("prakt.Arzt", "prakt. Arzt"),
    ("Molkerei\xadbesitzer", "Molkereibesitzer"),
    ("Klempnermstr.", "Klempnermeister"),
    ("Dachdeckermst.", "Dachdeckermeister"),
    ("Rittergutsbes.", "Rittergutsbesitzer"),
    ("Fabrikbesitz.", "Fabrikbesitzer"),
    ("Fahrradhdlr.", "Fahrradhändler"),
    ("Fahrradhdlg.", "Fahrradhandlung"),
    ("Bauunternehm.", "Bauunternehmer"),
    ("Maschinenfabrkt.", "Maschinenfabrikant"),
    ("Schieferdeckerm.", "Schieferdeckermeister"),
    ("Hauptmann a.D.", "Hauptmann a. D."),
])
def test_abkuerzungen(roh, erwartet):
    assert berufe.beruf_bereinigen(roh) == erwartet


def test_abkuerzung_mitten_im_text():
    assert berufe.beruf_bereinigen("Fabrikbes. u. Stadtrat") == "Fabrikbesitzer u. Stadtrat"


def test_grossschreibung_bleibt():
    # der Fehler aus dem alten Notebook: 'Inh.' wurde zu 'inhaber'
    assert berufe.beruf_bereinigen("Inh.") == "Inhaber"
    assert berufe.beruf_bereinigen("Buchdr.-Bes.") == "Buchdr.-Besitzer"


@pytest.mark.parametrize("wort", ["Bautechnik", "Schloss", "chem. techn. Fabrik", "stud. med."])
def test_ganze_woerter_bleiben(wort):
    assert berufe.beruf_bereinigen(wort) == wort


def test_technikumbesucher_ist_kein_besitzer():
    assert berufe.beruf_bereinigen("Technikumbes.") == "Technikumbesucher"


@pytest.mark.parametrize("leer", [None, float("nan"), "-", "\xad", "  "])
def test_fehlende_angaben(leer):
    assert berufe.beruf_bereinigen(leer) is None


@pytest.mark.parametrize("beruf, gruppe", [
    ("stud. med.", "Student"),
    ("Kreistierarzt", "Tierarzt"),
    ("prakt. Arzt", "Arzt/Mediziner"),
    ("Sanitätsrat", "Arzt/Mediziner"),
    ("Fabrikdirektor", "Direktor/Manager"),
    ("Fabrikant", "Fabrikant/Industrieller"),
    ("Brauereibesitzer", "Fabrikant/Industrieller"),
    ("Fabrikarbeiter", "Sonstige"),
    ("Generalvertreter", "Kaufmann/Händler"),
    ("General-Vertreter", "Kaufmann/Händler"),
    ("General-Direktor", "Direktor/Manager"),
    ("General", "Militär"),
    ("bez.-ärztl. Stellvertreter", "Sonstige"),
    ("Schornst.-Bauer", "Handwerk"),
    ("Schornsteinfeger", "Handwerk"),
    ("Kapellmeister", "Künstler"),
    ("Stadtkapellmeister", "Künstler"),
    ("Kunstmaler", "Künstler"),
    ("Malermeister", "Handwerk"),
    ("Generalmajor", "Militär"),
    ("Rittmeister a. D.", "Militär"),
    ("Baumeister", "Architekt/Baumeister"),
    ("Bürgermeister", "Öffentlicher Dienst"),
    ("Schlossermeister", "Handwerk"),
    ("Lederzurichter", "Sonstige"),
    ("Amtsrichter", "Jurist"),
    ("Kommerzienrat", "Ehrentitel"),
    ("Kommerzienrat, Fabrikant", "Fabrikant/Industrieller"),
    ("Lohnkutscher", "Fuhrunternehmer/Chauffeur"),
    ("Gasthofbesitzer", "Hotelier/Gastwirt"),
])
def test_berufsgruppen(beruf, gruppe):
    assert berufe.berufsgruppe(beruf) == gruppe


def test_fehlender_beruf_ist_unbekannt():
    assert berufe.berufsgruppe(None) == "Unbekannt"


def test_gruppe_nennt_ausloesendes_wort():
    assert berufe.gruppe_finden("Klavierbaumeister") == ("Architekt/Baumeister", "baumeister")
    assert berufe.gruppe_finden("Buchhalter") == ("Sonstige", None)


def test_uebersicht_zaehlt_und_sortiert():
    ergebnis = pd.DataFrame({"Beruf_Bereinigt": ["Kaufmann", "Kaufmann", "Händler", "Arzt", None],
                             "Berufsgruppe": ["Kaufmann/Händler"] * 3 + ["Arzt/Mediziner", "Unbekannt"]})
    tabelle = berufe.uebersicht(ergebnis)
    assert tabelle["Beruf_Bereinigt"].tolist() == ["Kaufmann", "Händler", "Arzt"]
    assert tabelle["Eintraege"].tolist() == [2, 1, 1]
    assert tabelle.loc[0, "Treffer"] == "kaufm"


def test_markdown_maskiert_tabellenzeichen():
    tabelle = pd.DataFrame({"Berufsgruppe": ["Sonstige"], "Beruf_Bereinigt": ["Wirt | Koch"],
                            "Eintraege": [1], "Treffer": [None]})
    text = berufe.uebersicht_markdown(tabelle)
    assert "Wirt \\| Koch" in text
    assert "## Sonstige" in text
