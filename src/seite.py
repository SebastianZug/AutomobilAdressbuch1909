"""
Die Daten für die öffentliche Seite.

Die Seite unter docs/ sucht Kennzeichen im Browser, ohne Server. Sie braucht dafür einen schlanken Auszug der Endtabelle, die
Bezirke und die Fotos. Die Suche selbst steht dort ein zweites Mal, in JavaScript (docs/suche.js). Damit beide Fassungen nicht
auseinanderlaufen, schreibt dieser Schritt auch Prüffälle: Eingaben mit dem Ergebnis, das src/foto.py liefert. Der Test
tests/suche.test.mjs verlangt von der JavaScript-Fassung dasselbe Ergebnis.

Ablauf:
    1. Auszug der Endtabelle mit Wikipedia-Artikeln (auszug)
    2. Fotos den Zeilen zuordnen, nur wo Kennzeichen und Bildtext dieselbe Zeile treffen (foto_zeilen)
    3. Prüffälle für die JavaScript-Fassung (pruefaelle)
"""

import json
import random

import pandas as pd

import foto

TITELSPALTEN = ["Hoheitliche_Anrede", "Titel_Akademisch", "Titel_Amt", "Titel_Adel", "Adelspraedikat"]
SPALTEN = ["idx", "kennzeichen", "schluessel", "nummer", "halter", "familienname", "vorname", "titel", "beruf",
           "berufsgruppe", "firma", "wohnort", "adresse", "gemeinde_heute", "staat_1909", "haltertyp", "fzg_typ", "seite",
           "artikel", "qid"]
UEBERNOMMEN = {"Kfz_Kennzeichen": "kennzeichen", "Kfz_Nummer": "nummer", "Familienname": "familienname",
               "Vorname": "vorname", "Beruf_Stand": "beruf", "Berufsgruppe": "berufsgruppe", "Firma": "firma",
               "Wohnort": "wohnort", "Adresse": "adresse", "Gemeinde_heute": "gemeinde_heute", "Staat_1909": "staat_1909",
               "Haltertyp": "haltertyp", "Fzg_Typ": "fzg_typ"}
GROESSTE_DATEI_MB = 10

# Eingaben, an denen sich Python und JavaScript am ehesten unterscheiden: Fehler, Sonderzeichen, Platzhalter, Schreibweisen
FESTE_EINGABEN = ["IA-4980", "I A 4980", "i a 4980", "IA4980", "I.A. 4980", "1A 4980", "|A 4980", "1 1234", "11 234",
                  "0 1 12", "H H 368", "Droschke 295", "S A Krone II", "IC 117a", "IA 49?0", "IA 49*", "I? 4980",
                  "IA", "xyz", "IA (4980)", "I+ 49", "IT *", "IP 10?5", "HK 42", "IA 3?", "1A4980", "IA 9999999", "", "4980"]
JE_ART = ["IA 4980", "IP 1035", "IA 49*"]
ZUFAELLIGE = 200


def _gesetzt(wert) -> bool:
    return isinstance(wert, str) and wert not in ("", "-")


def titel_zusammensetzen(zeile) -> str:
    """Anrede, akademischer Titel, Amt, Adelstitel und Prädikat in dieser Reihenfolge, z. B. 'Dr. Graf von'."""
    return " ".join(zeile[spalte] for spalte in TITELSPALTEN if _gesetzt(zeile[spalte]))


def auszug(df: pd.DataFrame, personen: pd.DataFrame) -> pd.DataFrame:
    """Die Spalten, die die Seite zeigt oder zum Suchen braucht. Wikipedia nur für belegte Personen."""
    tabelle = df[list(UEBERNOMMEN)].rename(columns=UEBERNOMMEN)
    tabelle.insert(0, "idx", df["idx"].astype(int))
    tabelle["schluessel"] = df["Kfz_Kennzeichen_Normalisiert"].str.replace(" ", "", regex=False)
    tabelle["halter"] = pd.factorize(df["Familienname_Original"].astype(str) + "|" + df["Vorname_Original"].astype(str))[0]
    tabelle["titel"] = df.apply(titel_zusammensetzen, axis=1)
    tabelle["seite"] = df["Seite"].astype(int)

    belegt = personen[personen["Stufe"] == "belegt"].assign(idx=lambda p: p["idx"].astype(int))
    belegt = belegt.drop_duplicates("idx").set_index("idx")
    tabelle["artikel"] = tabelle["idx"].map(belegt["artikel"]).fillna("")
    tabelle["qid"] = tabelle["idx"].map(belegt["qid"]).fillna("")
    return tabelle[SPALTEN].reset_index(drop=True)


def foto_zeilen(df: pd.DataFrame, bild) -> list:
    """Die Zeilen, zu denen beide Wege führen: das gelesene Kennzeichen und der Name im Bildtext (wie foto.gegenprobe)."""
    if not bild["familienname"]:
        return []
    person = foto.nach_namen(df, bild["familienname"], bild["vorname"])
    schluessel = person["Kfz_Kennzeichen_Normalisiert"].str.replace(" ", "", regex=False)
    passend = person[schluessel.str.fullmatch(foto._muster(foto.lesen(bild["lesung"])))]
    return sorted(passend["idx"].astype(int).tolist())


def _ids(zeilen: pd.DataFrame) -> list:
    return sorted(set(zeilen["idx"].astype(int)))


def pruefall(df: pd.DataFrame, gebiete: dict, fotos: pd.DataFrame, eingabe: str, fahrzeugart) -> dict:
    """Eine Eingabe mit dem Ergebnis von foto.auskunft, in der Form, die tests/suche.test.mjs vergleicht."""
    try:
        antwort = foto.auskunft(df, eingabe, gebiete, fahrzeugart)
    except ValueError:
        return {"eingabe": eingabe, "fahrzeugart": fahrzeugart, "fehler": True}
    schluessel = antwort.treffer["Kfz_Kennzeichen_Normalisiert"].str.replace(" ", "", regex=False)
    passende_fotos = [bild.titel for bild in fotos.itertuples()
                      if schluessel.str.fullmatch(foto._muster(foto.lesen(bild.lesung))).any()]
    return {"eingabe": eingabe, "fahrzeugart": fahrzeugart, "fehler": False, "lesung": list(antwort.lesung),
            "gebiet": antwort.gebiet, "urteil": antwort.urteil, "treffer": _ids(antwort.treffer),
            "widerspricht": _ids(antwort.treffer[antwort.treffer["Art_passt"].map(lambda p: p is False).astype(bool)]),
            "aehnlich": _ids(antwort.aehnlich), "fotos": sorted(passende_fotos)}


def pruefaelle(df: pd.DataFrame, gebiete: dict, fotos: pd.DataFrame) -> list:
    """Feste Fälle, die Lesungen der Fotos und eine Zufallsauswahl echter Kennzeichen, jedes zweite mit einem '?'."""
    faelle = [(e, None) for e in FESTE_EINGABEN]
    for bild in fotos.itertuples():
        faelle += [(bild.lesung, None), (bild.lesung, bild.art or None)]
    faelle += [(e, a) for a in ["Kraftrad", "Wagen", "Lastwagen"] for e in JE_ART]

    zufall = random.Random(1909)
    mit_nummer = df[df["Kfz_Nummer"] != "-"]
    for i, kennzeichen in enumerate(mit_nummer.sample(min(ZUFAELLIGE, len(mit_nummer)), random_state=1909)
                                    ["Kfz_Kennzeichen_Normalisiert"]):
        bezirk, _, nummer = kennzeichen.rpartition(" ")
        stellen = [j for j, z in enumerate(nummer) if z.isdigit()]
        if i % 2 and stellen:
            j = zufall.choice(stellen)
            nummer = nummer[:j] + "?" + nummer[j + 1:]
        faelle.append((f"{bezirk} {nummer}", None))

    eindeutig = list(dict.fromkeys(faelle))
    return [pruefall(df, gebiete, fotos, eingabe, art) for eingabe, art in eindeutig]


def _schreiben(pfad, daten) -> None:
    pfad.write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":"), default=int), encoding="utf-8")


def run(config: dict) -> pd.DataFrame:
    """Pipeline-Schritt: schreibt eintraege.json, bezirke.json, fotos.json und pruefe_suche.json nach docs/daten/."""
    from config_loader import get_csv_settings, get_path

    sep = get_csv_settings(config)["separator"]
    root = config["_project_root"]
    df = pd.read_csv(get_path(config, "final", "aab_final"), sep=sep, dtype=str, keep_default_na=False)
    personen = pd.read_csv(get_path(config, "processed", "aab_persoenlichkeiten"), sep=sep, dtype=str,
                           keep_default_na=False)
    gebiete = foto.gebiete_laden(get_path(config, "reference", "kennzeichen_gebiete"))
    fotos = pd.read_csv(root / "data/reference/fotos/fotos.tsv", sep="\t", dtype=str, keep_default_na=False)

    tabelle = auszug(df, personen)
    ziel = root / "docs/daten"
    ziel.mkdir(parents=True, exist_ok=True)
    eintraege = ziel / "eintraege.json"
    _schreiben(eintraege, {"spalten": SPALTEN, "zeilen": tabelle.values.tolist()})
    groesse = eintraege.stat().st_size / 1e6
    if groesse > GROESSTE_DATEI_MB:
        raise ValueError(f"eintraege.json ist {groesse:.1f} MB groß, erlaubt sind {GROESSTE_DATEI_MB} MB")

    _schreiben(ziel / "bezirke.json", gebiete)
    spalten = ["titel", "jahr", "lesung", "art", "seite", "urheber", "lizenz", "sicherheit", "anmerkung"]
    _schreiben(ziel / "fotos.json", [dict({k: bild[k] for k in spalten}, idx=foto_zeilen(df, bild))
                                     for bild in fotos.to_dict("records")])
    faelle = pruefaelle(df, gebiete, fotos)
    _schreiben(ziel / "pruefe_suche.json", faelle)

    print(f"      {len(tabelle):,} Zeilen, eintraege.json {groesse:.1f} MB, {len(faelle)} Prüffälle")
    return tabelle
