"""
Alle Zwischenergebnisse zu einer Tabelle zusammenführen.

Jeder Schritt der Bereinigung hat eine eigene Datei geschrieben, mit genau den Zeilen von
aab_reindexed. Hier werden daraus die Spalten der Endtabelle:

    1. Basis laden und die Originalwerte als *_Original sichern
    2. Spalten aus den Quellen anfügen (QUELLEN), Zeile für Zeile über idx geprüft
    3. Geschlecht ableiten, es braucht Titel, Haltertyp und Namen zugleich
    4. Spalten ordnen und prüfen (SPALTEN, pruefen)

Ein merge über id_original wäre falsch: Sie ist nicht eindeutig, denn eine Zeile im Buch kann
mehrere Fahrzeuge meinen. Deshalb gilt idx, und jede Abweichung bricht ab. Eine unvollständige
Tabelle ist schlimmer als keine, weil ihr niemand ansieht, was fehlt.
"""

import pandas as pd

import geschlecht

# Neue Namen für die Spalten der Basis. Vorname, Familienname und Wohnort kommen aus den Quellen.
BASIS = {
    "Vorname": "Vorname_Original",
    "Familienname": "Familienname_Original",
    "Wohnort": "Wohnort_Original",
    "_Kfz_Kennzeichen_Normalisiert": "Kfz_Kennzeichen_Normalisiert",
    "_Kfz_Bezirk_Original": "Kfz_Bezirk_Original",
    "_Kfz_Nummer_Original": "Kfz_Nummer_Original",
    "_Kfz_Nummer_Bereich": "Kfz_Nummer_Bereich",
    "_Kfz_Flotten_Groesse": "Kfz_Flotten_Groesse",
    "_Fzg_Typ_Original": "Fzg_Typ_Original",
    "_Fzg_Anzahl": "Fzg_Anzahl",
}

# Datei -> {Spalte in der Datei: Spalte in der Endtabelle}
QUELLEN = {
    "aab_titel": {
        "_Titel_Hoheitlich": "Hoheitliche_Anrede",
        "_Titel_Akademisch": "Titel_Akademisch",
        "_Titel_Amt": "Titel_Amt",
        "_Titel_Adel": "Titel_Adel",
        "_Adelspraedikat": "Adelspraedikat",
        "_Familienstand": "Familienstand",
        "_Gemeinschaft": "Titel_Gemeinschaft",
        "_Generation": "Generation",
    },
    "aab_haltertyp": {"_Haltertyp": "Haltertyp", "_Haltertyp_Grund": "Haltertyp_Grund"},
    "aab_vornamen": {
        "_Vorname": "Vorname",
        "_Vorname_Konfidenz": "Vorname_Konfidenz",
        "_Vorname_Adaption": "Vorname_Adaption",
    },
    "aab_familiennamen": {"_Familienname": "Familienname"},
    "aab_orte": {
        "Wohnort_korrigiert": "Wohnort",
        "_Ortsteil": "Ortsteil",
        "Kreis_Stadt": "Kreis_Stadt",
        "Staat_1909": "Staat_1909",
        "Provinz_1909": "Provinz_1909",
        "Ausland_1909": "Ausland_1909",
    },
    "aab_gov": {
        "Gemeinde_1910": "Gemeinde_1910",
        "Kreis_1910": "Kreis_1910",
        "GOV_ID": "GOV_ID",
        "GOV_Methode": "GOV_Methode",
        "Lat": "Lat",
        "Lon": "Lon",
        "Wikidata": "Ort_Wikidata",
    },
    "aab_heute": {s: s for s in ("Gemeinde_heute", "ARS_heute", "LAU_ID", "Kreis_heute", "Land_heute",
                                 "Staat_heute", "Heute_Methode", "Heute_Quelle")},
    "aab_berufe": {"Beruf_Bereinigt": "Beruf_Bereinigt", "Berufsgruppe": "Berufsgruppe"},
}

# Alle Spalten der Endtabelle in ihrer Reihenfolge, nach Thema, mit Bedeutung
SPALTEN = {
    "Identifikation": {
        "idx": "eindeutige Nummer des Fahrzeugs",
        "id_original": "Nummer der Zeile im Buch, bei mehreren Fahrzeugen in einer Zeile mehrfach vergeben",
        "Seite": "Seite im Buch",
    },
    "Halter": {
        "Haltertyp": "person, firma, gemeinschaftlich, institution oder unklar",
        "Haltertyp_Grund": "Regel, die den Haltertyp festgelegt hat",
        "Familienname": "bereinigter Familienname",
        "Vorname": "bereinigter und, wenn möglich, ausgeschriebener Vorname",
        "Geschlecht": "female, mostly_female, male, mostly_male, andy, unknown; bei Nicht-Personen nicht_anwendbar",
        "Geschlecht_Quelle": "woraus das Geschlecht folgt: titel_adel, familienstand, anrede, beruf, bereinigt, original",
        "Familienname_Original": "Familienname wie im Buch",
        "Vorname_Original": "Vorname wie im Buch",
        "Vorname_Konfidenz": "Sicherheit der Auflösung: sicher, wahrscheinlich, unsicher, unklar; leer ohne Auflösung",
        "Vorname_Adaption": "True, wenn der Vorname verändert wurde",
    },
    "Titel und Stand": {
        "Hoheitliche_Anrede": "zum Beispiel S. K. Hoh.",
        "Titel_Akademisch": "zum Beispiel Dr. med., Prof.",
        "Titel_Amt": "K. oder Geh.",
        "Titel_Adel": "zum Beispiel Graf, Freiherr, Prinz",
        "Adelspraedikat": "zum Beispiel v., von",
        "Titel_Gemeinschaft": "Gebr.",
        "Familienstand": "Witwe oder geb.",
        "Generation": "jr. oder sen.",
    },
    "Fahrzeug": {
        "Kfz_Kennzeichen": "Kennzeichen zur Anzeige, zum Beispiel IA-4320",
        "Kfz_Kennzeichen_Normalisiert": "Kennzeichen zum Suchen, zum Beispiel IA4320",
        "Kfz_Bezirk": "Kennbuchstaben ohne Leerzeichen",
        "Kfz_Nummer": "Nummer dieses Fahrzeugs, - wenn die Daten keine nennen",
        "Kfz_Bezirk_Original": "Kennbuchstaben wie im Buch",
        "Kfz_Nummer_Original": "Nummer wie im Buch, zum Beispiel 155-56",
        "Kfz_Nummer_Bereich": "Nummernbereich, falls die Zeile einen nennt",
        "Kfz_Flotten_Groesse": "Zahl der Fahrzeuge im Nummernbereich, sonst 1",
        "Fzg_Typ": "Fahrzeugtyp",
        "Fzg_Typ_Original": "Typ mit Mengenangabe wie im Buch, zum Beispiel 6LW.",
        "Fzg_Anzahl": "Menge laut Typangabe, sonst 1",
    },
    "Beruf und Firma": {
        "Beruf_Stand": "Beruf oder Stand wie im Buch",
        "Beruf_Bereinigt": "Abkürzungen ausgeschrieben, leer ohne Angabe",
        "Berufsgruppe": "Gruppe, siehe docs/berufsgruppen.md",
        "Firma": "Firma wie im Buch",
    },
    "Ort im Buch": {
        "Wohnort": "korrigierter Wohnort",
        "Wohnort_Original": "Wohnort wie erfasst",
        "Ortsteil": "eingemeindeter Ortsteil, in dem der Halter wohnte",
        "Adresse": "Adresse wie im Buch",
        "Kreis_Stadt": "bereinigte Angabe zu Kreis oder Stadt",
    },
    "Ort 1909/1910": {
        "Staat_1909": "Bundesstaat laut Kennzeichen",
        "Provinz_1909": "Provinz laut Kennzeichen",
        "Ausland_1909": "Land, falls der Halter im Ausland wohnte",
        "Gemeinde_1910": "Gemeinde nach dem Gemeindeverzeichnis 1910",
        "Kreis_1910": "Kreis nach dem Gemeindeverzeichnis 1910",
        "GOV_ID": "Kennung im Geschichtlichen Ortsverzeichnis",
        "GOV_Methode": "wie der Ort im GOV gefunden wurde: kreis, suche, ortsteil, ortsteil_mehrdeutig",
        "Lat": "geografische Breite",
        "Lon": "geografische Länge",
        "Ort_Wikidata": "Wikidata-Kennung des Ortes",
    },
    "Ort heute": {
        "Gemeinde_heute": "heutige Gemeinde des Ortspunkts",
        "ARS_heute": "Amtlicher Regionalschlüssel, nur Deutschland; beim Lesen als Text laden",
        "LAU_ID": "europäische Gemeindekennung, in Kaliningrad OSM_<Relation>",
        "Kreis_heute": "heutiger Kreis",
        "Land_heute": "heutiges Bundesland oder Teilgebiet",
        "Staat_heute": "heutiger Staat als Ländercode",
        "Heute_Methode": "flaeche (Punkt liegt in der Gemeinde) oder naechste (nächste Gemeinde)",
        "Heute_Quelle": "Quelle der Gemeindegrenzen: VG250, GISCO LAU 2024, OpenStreetMap",
    },
}
SPALTENFOLGE = [spalte for gruppe in SPALTEN.values() for spalte in gruppe]
HALTERTYPEN = {"person", "firma", "gemeinschaftlich", "institution", "unklar"}


def anfuegen(df: pd.DataFrame, quelle: pd.DataFrame, spalten: dict, name: str) -> pd.DataFrame:
    """Hängt Spalten der Quelle an; die Zeilen müssen in derselben Reihenfolge stehen wie in df."""
    if len(quelle) != len(df) or (quelle["idx"].values != df["idx"].values).any():
        raise ValueError(f"{name}: Die Zeilen passen nicht zur Basis")
    for von, nach in spalten.items():
        df[nach] = quelle[von].values
    return df


def zusammenfuehren(basis: pd.DataFrame, quellen: dict) -> pd.DataFrame:
    """Baut die Endtabelle aus der Basis und den Quellen (Schlüssel wie in QUELLEN)."""
    df = basis.rename(columns=BASIS)
    for name, spalten in QUELLEN.items():
        df = anfuegen(df, quellen[name], spalten, name)
    df = geschlecht.ergaenzen(df)
    fehlt, zuviel = set(SPALTENFOLGE) - set(df.columns), set(df.columns) - set(SPALTENFOLGE)
    if fehlt or zuviel:
        raise ValueError(f"Spalten stimmen nicht: es fehlen {sorted(fehlt)}, unbekannt sind {sorted(zuviel)}")
    return df[SPALTENFOLGE]


def pruefen(df: pd.DataFrame) -> None:
    """Prüft, was für die ganze Tabelle gelten muss, und bricht bei Verstößen ab."""
    regeln = {
        "idx ist nicht eindeutig": df["idx"].is_unique,
        "Kennzeichen fehlen": df["Kfz_Kennzeichen"].notna().all(),
        "unbekannter Haltertyp": df["Haltertyp"].isin(HALTERTYPEN).all(),
        "Geschlecht bei einer Nicht-Person": ((df["Geschlecht"] == "nicht_anwendbar")
                                              == (df["Haltertyp"] != "person")).all(),
        "Lat ohne Lon oder umgekehrt": (df["Lat"].notna() == df["Lon"].notna()).all(),
    }
    verletzt = [text for text, gilt in regeln.items() if not gilt]
    if verletzt:
        raise ValueError(", ".join(verletzt))


def spalten_markdown(df: pd.DataFrame) -> str:
    """Beschreibung aller Spalten mit Füllstand, zum Nachschlagen."""
    teile = ["# Die Spalten der Endtabelle", "",
             "Erzeugt von `src/zusammenfuehren.py`. Bitte nicht von Hand ändern.", "",
             f"`data/final/AAB_final.csv` hat {f'{len(df):,}'.replace(',', '.')} Zeilen und "
             f"{len(df.columns)} Spalten, getrennt durch Tabulatoren.", ""]
    for gruppe, spalten in SPALTEN.items():
        teile += [f"## {gruppe}", "", "| Spalte | gefüllt | Bedeutung |", "|:-------|--------:|:----------|"]
        for spalte, text in spalten.items():
            gefuellt = f"{df[spalte].notna().mean() * 100:.1f}".replace(".", ",")
            teile.append(f"| `{spalte}` | {gefuellt} % | {text} |")
        teile.append("")
    return "\n".join(teile)


def run(config: dict) -> pd.DataFrame:
    """Pipeline-Schritt: liest alle Zwischenergebnisse, schreibt aab_final und docs/spalten.md."""
    from config_loader import get_csv_settings, get_path

    sep = get_csv_settings(config)["separator"]

    def laden(name):
        return pd.read_csv(get_path(config, "processed", name), sep=sep, low_memory=False,
                           dtype={"ARS_heute": str})

    df = zusammenfuehren(laden("aab_reindexed"), {name: laden(name) for name in QUELLEN})
    pruefen(df)
    df.to_csv(get_path(config, "final", "aab_final"), sep=sep, index=False)
    (config["_project_root"] / "docs/spalten.md").write_text(spalten_markdown(df), encoding="utf-8")
    print(f"      {len(df):,} Zeilen, {len(df.columns)} Spalten")
    for wert, n in df["Geschlecht"].value_counts().items():
        print(f"      {wert:18} {n:6,}")
    return df
