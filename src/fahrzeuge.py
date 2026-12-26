"""
Vom Adressbuch zur Fahrzeugtabelle: Eine Zeile ist nicht ein Fahrzeug.

Das Adressbuch nennt Halter, nicht Fahrzeuge. Wer mehrere Fahrzeuge hatte, steht meist nur
einmal da, und zwar auf zwei Arten:

    Nummernbereich     I A  155-56  zwei Kennzeichen, IA-155 und IA-156 (verkürzte Schreibweise)
    Mengenangabe       II S  -  6LW.  sechs Lastwagen, oft ohne Kennzeichen

Ablauf:
    1. Spalten umbenennen, Lücken füllen, Leerzeichen entfernen (spalten_bereinigen)
    2. Nummernbereiche ausrollen und Kennzeichen zusammensetzen (nummern_ausrollen)
    3. Mengenangaben im Fahrzeugtyp ausrollen (typen_ausrollen)
    4. Neuen eindeutigen Index vergeben, id bleibt als id_original erhalten (neu_indizieren)

Die Spalten mit Unterstrich halten die Originalwerte fest, damit jede Zeile bis ins Buch
zurückverfolgt werden kann.
"""

import re

import pandas as pd

SPALTEN = {"page": "Seite", "lastname": "Familienname", "firstname": "Vorname", "Beruf/Stand": "Beruf_Stand",
           "Kreis/Stadt": "Kreis_Stadt", "Art des Fahrzeugs": "Fzg_Typ"}

# 155-56, 449 - 51, 462--63 (Texterkennung), 502/03
BEREICH = re.compile(r"^(\d+)\s*(?:-+|/)\s*(\d+)$")
# 728,730: Aufzählung, die Nummern dazwischen gehörten jemand anderem
AUFZAEHLUNG = re.compile(r"^\d+(?:\s*,\s*\d+)+$")
MENGE = re.compile(r"^(\d+)([A-Za-z]+\.)$")


def spalten_bereinigen(df: pd.DataFrame) -> pd.DataFrame:
    """Spaltennamen vereinheitlichen; in Textspalten Lücken zu '-' und Leerzeichen am Rand entfernen."""
    df = df.rename(columns=SPALTEN)
    for spalte in df.select_dtypes(include="object"):
        df[spalte] = df[spalte].fillna("-").astype("string").str.strip()
    return df


def nummer_zerlegen(nummer):
    """
    Zerlegt eine Nummer in die einzelnen Kennzeichen-Nummern.

    Returns:
        (Liste der Nummern, Originaltext falls mehrere Fahrzeuge, sonst None)
    """
    if pd.isna(nummer) or str(nummer).strip() in ("", "-"):
        return [nummer], None
    text = str(nummer).strip()
    if AUFZAEHLUNG.match(text):
        return [teil.strip() for teil in text.split(",")], text
    treffer = BEREICH.match(text)
    if not treffer:
        return [text], None
    anfang, ende = treffer.groups()
    if len(ende) < len(anfang):  # 155-56 meint 155 bis 156
        ende = anfang[:len(anfang) - len(ende)] + ende
    if int(ende) < int(anfang):  # kein Bereich, sondern ein Lesefehler
        return [text], None
    return [str(n) for n in range(int(anfang), int(ende) + 1)], text


def typ_zerlegen(typ):
    """'6LW.' -> ('LW.', 6), 'LW.' -> ('LW.', 1)."""
    treffer = MENGE.match(str(typ).strip())
    return (treffer.group(2), int(treffer.group(1))) if treffer else (typ, 1)


def nummern_ausrollen(df: pd.DataFrame) -> pd.DataFrame:
    """
    Eine Zeile je Kennzeichen-Nummer. Ersetzt Kennzeichen und Nummer durch:

        Kfz_Bezirk, Kfz_Nummer, Kfz_Kennzeichen   IA, 155, IA-155
        _Kfz_Kennzeichen_Normalisiert             IA155 (zum Suchen)
        _Kfz_Bezirk_Original, _Kfz_Nummer_Original
        _Kfz_Nummer_Bereich                       155-56, wenn mehrere Fahrzeuge
        _Kfz_Flotten_Groesse                      Anzahl der Nummern im Bereich
    """
    df = df.copy()
    zerlegt = df["Nummer"].map(nummer_zerlegen)
    df["Kfz_Nummer"] = zerlegt.str[0]
    df["_Kfz_Nummer_Bereich"] = zerlegt.str[1]
    df["_Kfz_Flotten_Groesse"] = zerlegt.str[0].str.len()
    df = df.explode("Kfz_Nummer").reset_index(drop=True)

    df["_Kfz_Bezirk_Original"] = df["Kennzeichen"].fillna("")
    df["Kfz_Bezirk"] = df["_Kfz_Bezirk_Original"].str.replace(" ", "", regex=False).str.replace("-", "", regex=False)
    df["_Kfz_Nummer_Original"] = df["Nummer"]
    df["Kfz_Kennzeichen"] = df["Kfz_Bezirk"] + "-" + df["Kfz_Nummer"].astype(str)
    df["_Kfz_Kennzeichen_Normalisiert"] = (df["Kfz_Bezirk"] + df["Kfz_Nummer"].astype(str)).str.upper()
    leer = (df["Kfz_Bezirk"] == "") | df["Kfz_Nummer"].isna()
    df.loc[leer, ["Kfz_Kennzeichen", "_Kfz_Kennzeichen_Normalisiert"]] = ""

    eigene = [s for s in df.columns if s not in ("Kennzeichen", "Nummer") and not s.startswith(("_", "Kfz_"))]
    return df[eigene + ["Kfz_Bezirk", "Kfz_Nummer", "Kfz_Kennzeichen", "_Kfz_Kennzeichen_Normalisiert",
                        "_Kfz_Bezirk_Original", "_Kfz_Nummer_Original", "_Kfz_Nummer_Bereich",
                        "_Kfz_Flotten_Groesse"]]


def typen_ausrollen(df: pd.DataFrame) -> pd.DataFrame:
    """Eine Zeile je Fahrzeug bei Mengenangaben; ergänzt _Fzg_Typ_Original und _Fzg_Anzahl."""
    df = df.copy()
    zerlegt = df["Fzg_Typ"].map(typ_zerlegen)
    df["_Fzg_Anzahl"] = zerlegt.str[1]
    df["_Fzg_Typ_Original"] = df["Fzg_Typ"].where(df["_Fzg_Anzahl"] > 1)
    df["Fzg_Typ"] = zerlegt.str[0]
    df = df.loc[df.index.repeat(df["_Fzg_Anzahl"])].reset_index(drop=True)
    return df[[s for s in df.columns if s != "_Fzg_Anzahl"] + ["_Fzg_Anzahl"]]


def neu_indizieren(df: pd.DataFrame) -> pd.DataFrame:
    """Vergibt idx (eindeutig je Fahrzeug); id heißt id_original und zeigt auf die Zeile im Buch."""
    df = df.rename(columns={"id": "id_original"})
    df.insert(0, "idx", range(len(df)))
    return df


def run(config: dict) -> pd.DataFrame:
    """Pipeline-Schritt: liest das Rohdaten-CSV, schreibt aab_cleaned, aab_kennzeichen, aab_reindexed."""
    from config_loader import get_csv_settings, get_path

    sep = get_csv_settings(config)["separator"]
    bereinigt_pfad = get_path(config, "processed", "aab_cleaned")
    spalten_bereinigen(pd.read_csv(get_path(config, "raw", "automobil_adressbuch"), sep=sep)).to_csv(
        bereinigt_pfad, sep=sep, index=False)

    bereinigt = pd.read_csv(bereinigt_pfad, sep=sep, dtype={"Nummer": str})
    ausgerollt = typen_ausrollen(nummern_ausrollen(bereinigt))
    ausgerollt.to_csv(get_path(config, "processed", "aab_kennzeichen"), sep=sep, index=False)
    fertig = neu_indizieren(ausgerollt)
    fertig.to_csv(get_path(config, "processed", "aab_reindexed"), sep=sep, index=False)

    print(f"      Zeilen im Buch:    {len(bereinigt):6,}")
    print(f"      aus Bereichen:     {(fertig['_Kfz_Flotten_Groesse'] > 1).sum():6,} Fahrzeuge")
    print(f"      aus Mengenangaben: {(fertig['_Fzg_Anzahl'] > 1).sum():6,} Fahrzeuge")
    print(f"      Fahrzeuge gesamt:  {len(fertig):6,}")
    return fertig
