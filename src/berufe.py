"""
Berufsbezeichnungen bereinigen und zu Berufsgruppen zusammenfassen.

Das Buch nennt rund 5.000 verschiedene Berufe, und viele davon sind derselbe in anderer
Schreibweise: 'pr. Arzt' und 'prakt. Arzt', 'Rittergutsbes.' und 'Rittergutsbesitzer'.
Die Spalte Beruf_Stand bleibt unverändert, denn src/geschlecht.py und die Suche auf der
Seite brauchen den Text aus dem Buch. Neu sind:

    Beruf_Bereinigt   Trennzeichen entfernt, Abkürzungen ausgeschrieben; '-' ist leer
    Berufsgruppe      grobe Gruppe für Auswertungen

Die Gruppen sind eine erste, geordnete Liste von Mustern: Das erste Muster gewinnt. So wird
'stud. med.' zum Studenten, nicht zum Arzt, und 'Fabrikdirektor' zum Direktor, nicht zum
Fabrikanten. Nennt ein Eintrag zwei Berufe ('Kaufmann und Fabrikant'), entscheidet die
Liste, nicht die Reihenfolge im Text. Eine Gruppe ist also eine Vereinfachung für
Statistiken, keine Aussage über eine einzelne Person.

Damit die Einteilung nachprüfbar bleibt, schreibt run() zu jeder Bezeichnung Gruppe und
auslösendes Wort in eine Tabelle und in die lesbare Übersicht docs/berufsgruppen.md.
"""

import re

import pandas as pd

# ganze Bezeichnungen, die keine Endungsregel trifft
KORREKTUREN = {
    "pr. Arzt": "prakt. Arzt", "prak. Arzt": "prakt. Arzt", "pract. Arzt": "prakt. Arzt",
    "Kaufm.": "Kaufmann", "Kfm.": "Kaufmann",
    "Ing.": "Ingenieur", "Ingen.": "Ingenieur",
    "Fabrikt.": "Fabrikant", "Fabriknt.": "Fabrikant",
    "Mechan.": "Mechaniker", "Mech.": "Mechaniker", "Mechanik.": "Mechaniker",
    "Schloss.": "Schlosser", "Schlosser.": "Schlosser",
    "Archit.": "Architekt", "Techn.": "Techniker", "Dir.": "Direktor", "Rent.": "Rentner",
    "Wwe.": "Witwe", "Technikumbes.": "Technikumbesucher", "Technikurnbes.": "Technikumbesucher",
    "Dampstraßenwalzenbesitzer": "Dampfstraßenwalzenbesitzer",
}

# abgekürzte Wortenden; längere zuerst, damit 'besitz.' nicht nur als 'bes' gelesen wird
ENDUNGEN = {
    "mstr": "meister", "mst": "meister",
    "besitz": "besitzer", "bes": "besitzer",
    "inh": "inhaber",
    "hdlr": "händler", "händl": "händler", "hdl": "händler", "hdlg": "handlung",
    "unternehm": "unternehmer", "untern": "unternehmer",
    "fabrikt": "fabrikant", "fabrkt": "fabrikant", "fbrkt": "fabrikant", "fbkt": "fabrikant",
    "direkt": "direktor",
    "führ": "führer",
    "vollzieh": "vollzieher",
    "elektrotechn": "elektrotechniker", "elektrotechnik": "elektrotechniker",
    "schloss": "schlosser",
}
# nur mit Punkt: 'Schloss' und 'Bautechnik' sind ganze Wörter, und 'techn.' allein heißt oft 'technisch'
ENDUNG = re.compile(r"(" + "|".join(sorted(ENDUNGEN, key=len, reverse=True)) + r")\.(?=$|[\s,;/)])", re.IGNORECASE)
# nur diese Wörter: 'm.' allein wäre zu vieldeutig
MEISTER_KURZ = re.compile(r"(schmiede|decker)m\.(?=$|[\s,;/)])", re.IGNORECASE)

# die erste passende Gruppe gewinnt; verglichen wird in Kleinschreibung
GRUPPEN = [
    ("Student", r"\bstud\b|student|\bcand\b|technikumbesuch"),
    ("Tierarzt", r"tierarzt|veterinär"),
    ("Arzt/Mediziner", r"arzt|\bmed\b|mediz|sanitätsrat|dentist|zahntechn|zahnkünstl"),
    ("Apotheker", r"apothek"),
    ("Jurist", r"rechtsanw|notar\b|justiz|\b(amts|land|handels|ober|bezirks)?richter\b|advokat|gerichtsassessor"),
    ("Militär", r"leutnant|hauptmann|hauptm\b|\bmajor\b|\boberst\b|\bgeneral(major|leutnant)?\b(?!-)|rittmeister|offizier"
                r"|\beinj"),
    ("Direktor/Manager", r"direktor|prokurist|disponent|geschäftsführer|betriebsleiter"),
    ("Fabrikant/Industrieller", r"fabrik(?!arbeiter)|industriell|(brauerei|ziegelei|druckerei|molkerei|sägewerks?"
                                r"|färberei|bergwerks?|brennerei|hütten|mühlen)-?besitzer"),
    ("Bankier/Bankbeamter", r"bankier|bankbeamte"),
    ("Ingenieur/Techniker", r"ingenieur|techniker|chemiker|konstrukteur"),
    ("Kaufmann/Händler", r"kaufm|kaufleute|händler|handlung|handelsmann|reisender|(?<!stell)vertreter|agent"),
    ("Rentier/Privatier", r"rentier|rentner|privatier|privatmann|pensionär|\bprivat\b"),
    ("Gutsbesitzer/Landwirt", r"guts-?\s?besitzer|gutspächter|gutsverwalter|landwirt|ökonom|domäne|\bhofbesitzer"
                              r"|(?<!-)\bbauer\b|landmann"),
    ("Hotelier/Gastwirt", r"hotel|gastwirt|gasthof|restaurat|\bwirt\b"),
    ("Architekt/Baumeister", r"architekt|baumeister|bauunternehmer|baugewerk"),
    ("Professor/Lehrer", r"professor|lehrer|rektor"),
    ("Künstler", r"kapellmeister|musiker|kunstmaler|akad\. maler|theatermaler|bildhauer|schauspiel|sänger|\bartist"
                 r"|komponist"),
    ("Öffentlicher Dienst", r"bürgermeister|(land|stadt|bau|regierungs|amts|post|forst|schul|reichs)rat\b|sekretär"
                            r"|inspektor|beamte|förster|amtmann|gemeindevorst|assessor|referendar|pfarrer"),
    ("Fuhrunternehmer/Chauffeur", r"chauffeur|fahrer|fuhr|droschke|kutsch|spediteur"),
    ("Handwerk", r"meister|schornst|schlosser|mechaniker|schmied|klempner|uhrmacher|maschinenbauer|schreiner|tischler|sattler"
                 r"|wagner|maler|schneider|bäcker|fleischer|metzger|photograph|optiker|monteur|installateur"
                 r"|maschinist|maurer|dachdecker|dreher|schuhmacher|büchsenmacher|friseur|konditor|müller"),
    ("Ehrentitel", r"kommerz|komm\.-rat|geheimrat|geh\.-rat|hofrat|kammerherr"),
]
GRUPPEN = [(name, re.compile(muster)) for name, muster in GRUPPEN]


def _endung(m: re.Match) -> str:
    """Abkürzung ausschreiben; 'Bes.' wird zu 'Besitzer', 'bes.' zu 'besitzer'."""
    lang = ENDUNGEN[m.group(1).lower()]
    return lang.capitalize() if m.group(1)[0].isupper() else lang


def beruf_bereinigen(beruf) -> str | None:
    """'Klempnermstr.' -> 'Klempnermeister'; fehlende Angaben ('-') werden zu None."""
    if pd.isna(beruf):
        return None
    text = re.sub(r"\s+", " ", str(beruf).replace("\xad", "")).strip()
    text = re.sub(r"\.(?=[A-ZÄÖÜ])", ". ", text)  # 'prakt.Arzt', 'a.D.'
    if text in ("", "-"):
        return None
    text = KORREKTUREN.get(text, text)
    text = ENDUNG.sub(_endung, text)
    return MEISTER_KURZ.sub(lambda m: m.group(1) + "meister", text)


def gruppe_finden(beruf) -> tuple[str, str | None]:
    """Gruppe zu einer bereinigten Bezeichnung und das Wort, das sie ausgelöst hat."""
    if pd.isna(beruf):
        return "Unbekannt", None
    text = beruf.lower()
    for name, muster in GRUPPEN:
        treffer = muster.search(text)
        if treffer:
            return name, treffer.group()
    return "Sonstige", None


def berufsgruppe(beruf) -> str:
    """Nur die Gruppe, siehe gruppe_finden."""
    return gruppe_finden(beruf)[0]


def uebersicht(ergebnis: pd.DataFrame) -> pd.DataFrame:
    """Jede Bezeichnung mit Gruppe, auslösendem Wort und Anzahl; große Gruppen zuerst."""
    tabelle = ergebnis.groupby(["Berufsgruppe", "Beruf_Bereinigt"]).size().rename("Eintraege").reset_index()
    tabelle["Treffer"] = tabelle["Beruf_Bereinigt"].map(lambda b: gruppe_finden(b)[1])
    groesse = tabelle.groupby("Berufsgruppe")["Eintraege"].transform("sum")
    return (tabelle.assign(_g=groesse).sort_values(["_g", "Berufsgruppe", "Eintraege", "Beruf_Bereinigt"],
                                                   ascending=[False, True, False, True])
            .drop(columns="_g").reset_index(drop=True))


def _zelle(text) -> str:
    """Zeichen maskieren, die in einer Markdown-Tabelle etwas bedeuten."""
    return "" if pd.isna(text) else re.sub(r"([\\|*_<>`\[\]])", r"\\\1", str(text))


def uebersicht_markdown(tabelle: pd.DataFrame) -> str:
    """Lesbare Übersicht: je Gruppe eine aufklappbare Tabelle aller Bezeichnungen."""
    zeilen = ["# Berufsgruppen und ihre Bezeichnungen", "",
              "Diese Datei erzeugt `src/berufe.py`, bitte nicht von Hand ändern. „Treffer“ ist das Wort, das die Gruppe",
              "ausgelöst hat. Die Gruppen sind eine Vereinfachung für Statistiken. Einträge ohne Berufsangabe fehlen hier.", "",
              "| Gruppe | Einträge | Bezeichnungen |", "|:-------|---------:|--------------:|"]
    gruppen = tabelle.groupby("Berufsgruppe", sort=False)
    zeilen += [f"| {name} | {g['Eintraege'].sum():,} | {len(g):,} |".replace(",", ".") for name, g in gruppen]
    for name, g in gruppen:
        zeilen += ["", f"## {name}", "", "<details>", f"<summary>{len(g):,} Bezeichnungen anzeigen</summary>".replace(",", "."),
                   "", "| Einträge | Bezeichnung | Treffer |", "|---------:|:------------|:--------|"]
        zeilen += [f"| {z.Eintraege} | {_zelle(z.Beruf_Bereinigt)} | {_zelle(z.Treffer)} |" for z in g.itertuples()]
        zeilen += ["", "</details>"]
    return "\n".join(zeilen) + "\n"


def run(config: dict) -> pd.DataFrame:
    """Pipeline-Schritt: liest aab_reindexed, schreibt aab_berufe, aab_berufsgruppen und die Übersicht."""
    from config_loader import get_csv_settings, get_path

    sep = get_csv_settings(config)["separator"]
    df = pd.read_csv(get_path(config, "processed", "aab_reindexed"), sep=sep)
    # jede Bezeichnung nur einmal rechnen, die meisten kommen vielfach vor
    bereinigt = {b: beruf_bereinigen(b) for b in df["Beruf_Stand"].dropna().unique()}
    ergebnis = pd.DataFrame({"idx": df["idx"], "Beruf_Bereinigt": df["Beruf_Stand"].map(bereinigt)})
    ergebnis["Berufsgruppe"] = ergebnis["Beruf_Bereinigt"].map(berufsgruppe, na_action=None)
    ergebnis.to_csv(get_path(config, "processed", "aab_berufe"), sep=sep, index=False)

    tabelle = uebersicht(ergebnis)
    tabelle.to_csv(get_path(config, "processed", "aab_berufsgruppen"), sep=sep, index=False)
    (config["_project_root"] / "docs/berufsgruppen.md").write_text(uebersicht_markdown(tabelle), encoding="utf-8")

    print(f"      Bezeichnungen {df['Beruf_Stand'].nunique():,} -> {ergebnis['Beruf_Bereinigt'].nunique():,}")
    for gruppe, n in ergebnis["Berufsgruppe"].value_counts().items():
        print(f"      {gruppe:26} {n:6,}")
    return ergebnis
