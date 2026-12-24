"""
Das Geschlecht der Halter aus Namen, Titeln und Berufen ableiten.

Das Buch nennt kein Geschlecht. Am verlässlichsten sind ausdrückliche Hinweise, deshalb stehen
sie vor dem Vornamen: Bei 'Adam Opel, Wwe.' ist Adam der verstorbene Ehemann, die Halterin ist
die Witwe. Bei 'Frau Herzogin Karl Theodor' steht sogar nur der Name des Mannes.

    1. weiblicher Adelstitel       Gräfin, Fürstin
    2. Familienstand Witwe oder geb.
    3. 'Frau' im Vor- oder Familiennamen
    4. weibliche Berufsbezeichnung Rentiere, Fabrikbesitzerin, Kaufmannswitwe, verw. Fabrikbes.
    5. männlicher Adelstitel       Prinz Nicola Gagarine
    6. bereinigter Vorname, dann Original-Vorname (gender-guesser)

Das Ergebnis gilt nur für Personen, alle anderen Halter bekommen 'nicht_anwendbar'.
Ergebnisse: female, mostly_female, male, mostly_male, andy (beides möglich), unknown.
"""

import re

import gender_guesser.detector as gender
import pandas as pd

from titel import WEIBLICHE_BEZEICHNUNG

ERKENNER = gender.Detector(case_sensitive=False)

WEIBLICHE_ADELSTITEL = {"Gräfin", "Baronin", "Prinzessin", "Fürstin", "Herzogin", "Freifrau", "Großherzogin"}
MAENNLICH = ("male", "mostly_male")
# Friesische Kurzform von Christian: beide Träger im Buch sind Handwerksmeister
ZWEIDEUTIGE_VORNAMEN = {"Christel"}


def vornamen(name) -> list:
    """Die ausgeschriebenen Vornamen: 'A. Wilhelm Karl' -> ['Wilhelm', 'Karl'], 'H. W.' -> []."""
    if pd.isna(name) or name == "-" or name.strip() == "":
        return []
    name = re.sub(r"^(Dr\.|Prof\.|Ing\.|Dipl\.)\s*", "", str(name).strip(), flags=re.IGNORECASE)
    namen = []
    for teil in name.split("-")[0].split():
        ist_initiale = len(teil) <= 2 and (teil.endswith(".") or len(teil) == 1)
        ist_abkuerzung = teil.endswith(".") and len(teil) <= 4
        if not ist_initiale and not ist_abkuerzung:
            namen.append(teil)
    return namen


def erster_vorname(name):
    """'Johann Wilhelm' -> 'Johann', 'A. Wilhelm' -> 'Wilhelm', 'H. W.' -> None."""
    namen = vornamen(name)
    return namen[0] if namen else None


def vornamen_bewerten(namen: list) -> str:
    """Der erste Vorname zählt, aber 'Marie' war auch zweiter Name von Männern: 'Marie August'."""
    if namen[0] in ZWEIDEUTIGE_VORNAMEN:
        return "andy"
    ergebnis = ERKENNER.get_gender(namen[0], "germany")
    if "female" in ergebnis and any(ERKENNER.get_gender(n, "germany") in MAENNLICH for n in namen[1:]):
        return "male"
    return ergebnis


def geschlecht_bestimmen(zeile) -> tuple:
    """(Geschlecht, Quelle) für eine Zeile der finalen Tabelle."""
    if zeile["Haltertyp"] != "person":
        return "nicht_anwendbar", None
    if pd.notna(zeile["Titel_Adel"]) and zeile["Titel_Adel"] in WEIBLICHE_ADELSTITEL:
        return "female", "titel_adel"
    if pd.notna(zeile["Familienstand"]) and zeile["Familienstand"] in ("Witwe", "geb."):
        return "female", "familienstand"
    for spalte in ("Vorname_Original", "Familienname_Original"):
        if pd.notna(zeile[spalte]) and re.search(r"\bFrau\b", str(zeile[spalte]), re.IGNORECASE):
            return "female", "anrede"
    if pd.notna(zeile["Beruf_Stand"]) and re.search(WEIBLICHE_BEZEICHNUNG, str(zeile["Beruf_Stand"]), re.IGNORECASE):
        return "female", "beruf"
    if pd.notna(zeile["Titel_Adel"]) and zeile["Titel_Adel"] not in ("", "-"):
        return "male", "titel_adel"
    for spalte, quelle in (("Vorname", "bereinigt"), ("Vorname_Original", "original")):
        namen = vornamen(zeile[spalte])
        if namen and (ergebnis := vornamen_bewerten(namen)) != "unknown":
            return ergebnis, quelle
    return "unknown", None


def ergaenzen(df: pd.DataFrame) -> pd.DataFrame:
    """Ergänzt die Spalten Geschlecht und Geschlecht_Quelle."""
    ergebnis = df.apply(geschlecht_bestimmen, axis=1)
    return df.assign(Geschlecht=ergebnis.str[0], Geschlecht_Quelle=ergebnis.str[1])
