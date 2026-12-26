"""
Titel und Standesangaben aus den Namensspalten lösen.

Das Adressbuch trennt nicht sauber: 'Sachsen-Altenburg, S. Hoh. Herzog von' steht als Familienname,
'Geh. Kommerzienrat' oft beim Vornamen. Damit Vornamen und Familiennamen später vergleichbar sind,
wandern diese Angaben in eigene Spalten:

    _Titel_Hoheitlich   S. K. Hoh.        _Adelspraedikat   von
    _Titel_Akademisch   Dr. med., Prof.   _Familienstand    Witwe, geb.
    _Titel_Amt          Geh., Kgl.        _Gemeinschaft     Gebr.
    _Titel_Adel         Graf, Freiherr    _Generation       jr., sen.

Die Reihenfolge in SCHRITTE ist wichtig: Jede Stufe arbeitet auf dem Rest der vorherigen. 'v.'
darf erst gesucht werden, wenn 'Graf v.' schon getrennt ist, und 'Gebr.' entscheidet später
über den Haltertyp. Die Listen der Titel stehen in data/reference/familiennamen/.

Bekannte Lücke: Mehrteilige Prädikate fehlen in der Liste. 'von der Recke' ergibt das Prädikat
'von' und den Familiennamen 'der Recke', 'Wehl, von der' den Familiennamen 'Wehl der'.
"""

import re

import pandas as pd

VORNAME, FAMILIENNAME = "_Vorname_Bereinigt", "_Familienname_Bereinigt"

# Wortende: \b allein passt nicht hinter einem Punkt, 'Gebr.' und 'v.' verlören sonst ihren Punkt
ENDE = r"(?:(?<=\.)|\b)"
AMTSTITEL = [r"Geh\.?\s*-?", r"K\.\s*", r"Kgl\.\s*", r"Kais\.\s*", r"Gr\.?\s*-?herzogl\.?"]
MUSTER_AMT = r"\b(" + "|".join(AMTSTITEL) + r")"
MUSTER_FAMILIENSTAND = r",?\s*\b(Wwe\.?|Witwe|geb\.)" + ENDE
# Nennt die Frau auch hinter dem Namen ihres Mannes: 'Fritz Meyer, Ww.'. Vorn nur klein: 'Verw.-Aktuar' ist die Verwaltung
WEIBLICHE_BEZEICHNUNG = (r"(?-i:^(?:verw\.(?:\s|$)|vereh))|\b(?:[a-zäöüß]*witwe|[a-zäöüß]+witw\.|Wwe\.?|Ww\.|Frl\.|Frau|"
                         r"Privatiere|Privatière|Rentiere|Rentière|Rentnerin|"
                         r"[a-zäöüß]+erin|[a-zäöüß]+rätin|[a-zäöüß]+frau|[a-zäöüß]+gattin|[a-zäöüß]+inhaberin)" + ENDE)
MUSTER_GEMEINSCHAFT = r"\b(Gebr\.?|Gebrüder)" + ENDE
MUSTER_GENERATION = r",?\s*\b(jr\.?|jun\.?|sr\.?|sen\.?)\s*$"

AUSGABE = [VORNAME, FAMILIENNAME, "_Titel_Hoheitlich", "_Titel_Akademisch", "_Titel_Amt", "_Titel_Adel",
           "_Adelspraedikat", "_Familienstand", "_Gemeinschaft", "_Generation"]


def _alternativen(werte: list) -> str:
    return "|".join(re.escape(w) for w in sorted(werte, key=len, reverse=True))


def muster_laden(ordner) -> dict:
    """Liest die Titellisten und baut daraus die Suchmuster und Normalformen."""
    akademisch = pd.read_csv(ordner / "akademische_titel.csv", sep="\t").sort_values("prioritaet", ascending=False)
    adel = pd.read_csv(ordner / "adelstitel.csv", sep="\t")
    praedikate = pd.read_csv(ordner / "adelspraedikate.csv", sep="\t")
    hoheitlich = pd.read_csv(ordner / "hoheitliche_anreden.csv", sep="\t")
    anreden = [re.escape(a).replace(r"\ ", r"\s*") for a in hoheitlich["abkuerzung"]]
    return {
        "akademisch": r"\b(" + "|".join(akademisch["regex_pattern"]) + ")",  # \b: sonst ist 'Friedr.' ein Doktor
        "akademisch_formen": dict(zip(akademisch["regex_pattern"], akademisch["titel"])),
        "adel": r"\b(" + _alternativen(adel["titel"].tolist()) + r")" + ENDE,
        "adel_formen": dict(zip(adel["titel"], adel["normalisiert"])),
        "praedikat": r",?\s*\b(" + _alternativen(praedikate["praedikat"].tolist()) + r")" + ENDE,
        "praedikat_formen": dict(zip(praedikate["praedikat"], praedikate["normalisiert"])),
        "hoheitlich": "(" + "|".join(anreden) + ")",
    }


def _heraus(name, muster: str, normalform, einmal: bool = False, kommas: str = "beide"):
    """
    Löst muster aus name.

    Args:
        normalform: Funktion Fundstelle -> Eintrag für die neue Spalte
        einmal: nur die erste Fundstelle entfernen
        kommas: übrig gebliebene Kommas entfernen ('beide' Ränder, nur 'ende', None)

    Returns:
        (Eintrag oder None, Rest des Namens; '-' wenn nichts übrig bleibt)
    """
    if pd.isna(name) or name == "-":
        return None, name
    treffer = re.search(muster, str(name), re.IGNORECASE)
    if not treffer:
        return None, name
    rest = re.sub(muster, "", str(name), count=1 if einmal else 0, flags=re.IGNORECASE)
    if kommas:
        rest = re.sub(r",\s*$", "", rest).strip()
    if kommas == "beide":
        rest = re.sub(r"^,\s*", "", rest).strip()
    rest = re.sub(r"\s+", " ", rest).strip()
    return normalform(treffer.group(1)), rest or "-"


def _adelstitel(name, m: dict) -> tuple:
    """Ein Titel braucht einen Namen: 'Graf' allein ist der Bäcker Graf, kein Graf ohne Namen."""
    fund, rest = _heraus(name, m["adel"], lambda f: m["adel_formen"].get(f, f), einmal=True)
    return (None, name) if rest == "-" and fund != "Großherzog" else (fund, rest)


def _akademisch_normalform(fund: str, formen: dict) -> str:
    fund = fund.strip()
    return next((titel for muster, titel in formen.items() if re.fullmatch(muster, fund, re.IGNORECASE)), fund)


def _amt_normalform(fund: str) -> str:
    fund = fund.strip().replace("-", "").strip()
    for anfang, form in (("geh", "Geh."), ("kgl", "Kgl."), ("kais", "Kais."), ("k.", "K.")):
        if fund.lower().startswith(anfang):
            return form
    return fund


def _familienstand_normalform(fund: str) -> str:
    return "Witwe" if fund.lower() in ("wwe.", "wwe", "witwe") else "geb." if fund.lower() == "geb." else fund


def _generation_normalform(fund: str) -> str:
    fund = fund.lower().rstrip(".")
    return "jr." if fund in ("jr", "jun") else "sen."


def schritte(m: dict) -> list:
    """(neue Spalte, Finder, Spalten in Suchreihenfolge) - die zweite Spalte nur, wenn die erste nichts hatte."""
    return [
        ("_Titel_Hoheitlich", lambda n: _heraus(n, m["hoheitlich"], str.__str__, kommas=None), [FAMILIENNAME]),
        ("_Gemeinschaft", lambda n: _heraus(n, MUSTER_GEMEINSCHAFT, lambda f: "Gebr." if f.lower().startswith("gebr") else f),
         [VORNAME, FAMILIENNAME]),
        ("_Titel_Akademisch", lambda n: _heraus(n, m["akademisch"], lambda f: _akademisch_normalform(f, m["akademisch_formen"]),
                                                einmal=True), [FAMILIENNAME, VORNAME]),
        ("_Titel_Amt", lambda n: _heraus(n, MUSTER_AMT, _amt_normalform, einmal=True, kommas=None), [VORNAME]),
        ("_Titel_Adel", lambda n: _adelstitel(n, m), [FAMILIENNAME]),
        ("_Adelspraedikat", lambda n: _heraus(n, m["praedikat"], lambda f: m["praedikat_formen"].get(f, f)), [FAMILIENNAME]),
        ("_Familienstand", lambda n: _heraus(n, MUSTER_FAMILIENSTAND, _familienstand_normalform, kommas="ende"),
         [VORNAME, FAMILIENNAME]),
        ("_Generation", lambda n: _heraus(n, MUSTER_GENERATION, _generation_normalform, kommas="ende"),
         [FAMILIENNAME, VORNAME]),
    ]


def name_aufraeumen(name):
    """Kommas und Leerzeichen am Rand und leere Klammern entfernen."""
    if pd.isna(name) or name == "-":
        return name
    name = re.sub(r"\s+", " ", re.sub(r"[,\s]+$", "", re.sub(r"^[,\s]+", "", str(name))))
    return re.sub(r"\(\s*\)", "", name).strip() or "-"


def titel_extrahieren(df: pd.DataFrame, muster: dict) -> pd.DataFrame:
    """Ergänzt die Spalten aus AUSGABE."""
    df = df.copy()
    df[VORNAME], df[FAMILIENNAME] = df["Vorname"], df["Familienname"]
    for spalte, finder, quellen in schritte(muster):
        df[spalte] = None
        for quelle in quellen:
            offen = df[spalte].isna()
            ergebnis = df.loc[offen, quelle].map(finder)
            df.loc[offen, spalte] = ergebnis.str[0]
            df.loc[offen, quelle] = ergebnis.str[1]
    df[VORNAME] = df[VORNAME].map(name_aufraeumen)
    df[FAMILIENNAME] = df[FAMILIENNAME].map(name_aufraeumen)
    return df


def run(config: dict) -> pd.DataFrame:
    """Pipeline-Schritt: liest aab_reindexed, schreibt aab_titel (nur die neuen Spalten, zeilengleich)."""
    from config_loader import get_csv_settings, get_path

    sep = get_csv_settings(config)["separator"]
    muster = muster_laden(config["_project_root"] / "data/reference/familiennamen")
    df = titel_extrahieren(pd.read_csv(get_path(config, "processed", "aab_reindexed"), sep=sep), muster)
    df[["idx"] + AUSGABE].to_csv(get_path(config, "processed", "aab_titel"), sep=sep, index=False)
    for spalte in AUSGABE[2:]:
        print(f"      {spalte:20} {df[spalte].notna().sum():6,}")
    return df
