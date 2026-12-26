"""
Vornamen und Familiennamen bereinigen, nachdem die Titel gelöst sind (src/titel.py).

Vornamen sind im Buch oft abgekürzt. Eine Abkürzung aufzulösen ist eine Vermutung, deshalb
hält _Vorname_Konfidenz fest, wie sicher sie ist:

    sicher           Wilh. -> Wilhelm
    wahrscheinlich   Hch.  -> Heinrich (könnte Hinrich sein)
    unsicher         Fr.   -> Friedrich (könnte Franz sein)
    unklar           A., H. W. (nur Initialen)

Treffen mehrere Abkürzungen auf einen Eintrag, gilt die niedrigste Konfidenz. Die Listen
stehen in data/reference/vornamen/ (typos.csv, abkuerzungen.csv).
"""

import re

import pandas as pd

KONFIDENZ_RANG = {"sicher": 4, "wahrscheinlich": 3, "unsicher": 2, "unklar": 1}


def typos_laden(pfad) -> dict:
    """Suchmuster -> Korrektur; Einträge ohne ist_regex gelten wörtlich."""
    tabelle = pd.read_csv(pfad, sep="\t")
    return {(z.original if z.ist_regex else re.escape(z.original)): z.korrigiert for z in tabelle.itertuples()}


def abkuerzungen_laden(pfad) -> dict:
    """Abkürzung -> (Vollname, Konfidenz); längere zuerst, damit 'Friedr.' vor 'Fr.' greift."""
    tabelle = pd.read_csv(pfad, sep="\t")
    formen = {z.abkuerzung: (z.vollname, z.konfidenz) for z in tabelle.itertuples()}
    return dict(sorted(formen.items(), key=lambda x: len(x[0]), reverse=True))


def vornamen_bereinigen(original: pd.Series, bereinigt: pd.Series, typos: dict, abkuerzungen: dict) -> pd.DataFrame:
    """
    Args:
        original: Vornamen aus dem Buch
        bereinigt: Vornamen ohne Titel (src/titel.py)

    Returns:
        Tabelle mit _Vorname_Original, _Vorname, _Vorname_Adaption, _Vorname_Konfidenz
    """
    vorname, konfidenz = bereinigt.copy(), pd.Series(None, index=bereinigt.index, dtype=object)
    for muster, korrektur in typos.items():
        maske = vorname.str.contains(muster, na=False, regex=True)
        vorname[maske] = vorname[maske].str.replace(muster, korrektur, regex=True)
        konfidenz[maske & konfidenz.isna()] = "sicher"

    for abkuerzung, (vollname, stufe) in abkuerzungen.items():
        muster = r"\b" + re.escape(abkuerzung)
        maske = vorname.str.contains(muster, na=False, regex=True)
        if not maske.any():
            continue
        if pd.notna(vollname) and str(vollname).strip():
            vorname[maske] = vorname[maske].str.replace(muster, vollname, regex=True)
        niedriger = konfidenz.isna() | (KONFIDENZ_RANG.get(stufe, 0) < konfidenz.map(KONFIDENZ_RANG))
        konfidenz[maske & niedriger] = stufe

    vorname = vorname.str.strip().str.replace(r"\s+", " ", regex=True)
    geaendert = original != vorname
    konfidenz[~geaendert] = None
    konfidenz[vorname.str.contains(r"\.", na=False, regex=True) & konfidenz.isna()] = "unklar"
    return pd.DataFrame({"_Vorname_Original": original, "_Vorname": vorname, "_Vorname_Adaption": geaendert,
                         "_Vorname_Konfidenz": konfidenz})


def familienname_aufraeumen(name):
    """Reste nach dem Lösen der Titel entfernen: Kommas, leere Klammern, allein stehende Punkte."""
    if pd.isna(name) or name == "-":
        return name
    name = re.sub(r"\s+", " ", re.sub(r"[,\s]+$", "", re.sub(r"^[,\s]+", "", str(name))))
    name = re.sub(r"\(\s*\)", "", name)
    name = re.sub(r",\s*\.\s*$", "", re.sub(r"^\s*\.\s*$", "-", name))
    return name.strip() or "-"


def run(config: dict):
    """Pipeline-Schritt: liest aab_reindexed und aab_titel, schreibt aab_vornamen und aab_familiennamen."""
    from config_loader import get_csv_settings, get_path

    sep = get_csv_settings(config)["separator"]
    root = config["_project_root"]
    df = pd.read_csv(get_path(config, "processed", "aab_reindexed"), sep=sep)
    titel = pd.read_csv(get_path(config, "processed", "aab_titel"), sep=sep)

    vornamen = vornamen_bereinigen(df["Vorname"], titel["_Vorname_Bereinigt"],
                                   typos_laden(root / "data/reference/vornamen/typos.csv"),
                                   abkuerzungen_laden(root / "data/reference/vornamen/abkuerzungen.csv"))
    vornamen.insert(0, "idx", df["idx"].values)
    vornamen.to_csv(get_path(config, "processed", "aab_vornamen"), sep=sep, index=False)

    familiennamen = pd.DataFrame({"idx": df["idx"],
                                  "_Familienname_Original": df["Familienname"],
                                  "_Familienname": titel["_Familienname_Bereinigt"].map(familienname_aufraeumen)})
    familiennamen.to_csv(get_path(config, "processed", "aab_familiennamen"), sep=sep, index=False)

    for stufe, n in vornamen["_Vorname_Konfidenz"].value_counts().items():
        print(f"      Vorname {stufe:16} {n:6,}")
    return vornamen, familiennamen
