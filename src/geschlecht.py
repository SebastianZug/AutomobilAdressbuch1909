"""
Das Geschlecht der Halter aus Namen, Titeln und Berufen ableiten.

Das Buch nennt kein Geschlecht. Am verlässlichsten sind ausdrückliche Hinweise, deshalb stehen
sie vor dem Vornamen: Bei 'Adam Opel, Wwe.' ist Adam der verstorbene Ehemann, die Halterin ist
die Witwe. Bei 'Frau Herzogin Karl Theodor' steht sogar nur der Name des Mannes.

    1. weiblicher Adelstitel       Gräfin, Fürstin
    2. Familienstand Witwe oder geb.
    3. 'Frau' im Vor- oder Familiennamen
    4. weibliche Berufsbezeichnung Rentiere, Fabrikbesitzerin
    5. bereinigter Vorname, dann Original-Vorname (gender-guesser)

Das Ergebnis gilt nur für Personen, alle anderen Halter bekommen 'nicht_anwendbar'.
Ergebnisse: female, mostly_female, male, mostly_male, andy (beides möglich), unknown.
"""

import re

import gender_guesser.detector as gender
import pandas as pd

ERKENNER = gender.Detector(case_sensitive=False)

WEIBLICHE_ADELSTITEL = {"Gräfin", "Baronin", "Prinzessin", "Fürstin", "Herzogin", "Freifrau", "Großherzogin"}
WEIBLICHE_BERUFE = re.compile(
    r"\b(Witwe|Wwe\.?|Ww\.|Frau|Privatiere|Privatière|Rentiere|Rentière|Rentnerin|Hausfrau|Ehefrau|"
    r"[A-ZÄÖÜ][a-zäöüß]+erin|[A-ZÄÖÜ][a-zäöüß]+rätin|[A-ZÄÖÜ][a-zäöüß]+frau|"
    r"[A-ZÄÖÜ][a-zäöüß]+gattin|[A-ZÄÖÜ][a-zäöüß]+besitzerin|[A-ZÄÖÜ][a-zäöüß]+inhaberin)\b",
    re.IGNORECASE)


def erster_vorname(name):
    """'Johann Wilhelm' -> 'Johann', 'A. Wilhelm' -> 'Wilhelm', 'H. W.' -> None."""
    if pd.isna(name) or name == "-" or name.strip() == "":
        return None
    name = re.sub(r"^(Dr\.|Prof\.|Ing\.|Dipl\.)\s*", "", str(name).strip(), flags=re.IGNORECASE)
    for teil in name.split("-")[0].split():
        ist_initiale = len(teil) <= 2 and (teil.endswith(".") or len(teil) == 1)
        ist_abkuerzung = teil.endswith(".") and len(teil) <= 4
        if not ist_initiale and not ist_abkuerzung:
            return teil
    return None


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
    if pd.notna(zeile["Beruf_Stand"]) and WEIBLICHE_BERUFE.search(str(zeile["Beruf_Stand"])):
        return "female", "beruf"
    for spalte, quelle in (("Vorname", "bereinigt"), ("Vorname_Original", "original")):
        name = erster_vorname(zeile[spalte])
        if name and (ergebnis := ERKENNER.get_gender(name, "germany")) != "unknown":
            return ergebnis, quelle
    return "unknown", None


def run(config: dict) -> pd.DataFrame:
    """Pipeline-Schritt: ergänzt aab_final um _Geschlecht und _Geschlecht_Quelle."""
    from config_loader import get_csv_settings, get_path

    sep = get_csv_settings(config)["separator"]
    pfad = get_path(config, "final", "aab_final")
    df = pd.read_csv(pfad, sep=sep, dtype={"ARS_heute": str})
    ergebnis = df.apply(geschlecht_bestimmen, axis=1)
    df["_Geschlecht"], df["_Geschlecht_Quelle"] = ergebnis.str[0], ergebnis.str[1]
    df.to_csv(pfad, sep=sep, index=False)
    for wert, n in df["_Geschlecht"].value_counts().items():
        print(f"      {wert:18} {n:6,}")
    return df
