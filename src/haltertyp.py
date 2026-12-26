"""
Wer ist der Halter: eine Person, eine Firma, mehrere Personen oder eine Institution?

Das Buch sagt es nicht ausdrücklich. Wir schließen es aus der Form des Eintrags und prüfen die
Regeln in fester Reihenfolge; die erste, die passt, entscheidet. Die Spalte _Haltertyp_Grund
nennt die Regel, damit jede Einordnung nachvollziehbar bleibt.

    person             Fürsten mit hoheitlicher Anrede (vor allem anderen)
    gemeinschaftlich   Gebr. Meyer, Karl und Wilhelm Müller
    institution        Kgl. Postamt, Automobilclub
    firma              Daimler-Motoren-Gesellschaft, oder nur das Feld Firma gefüllt
    firma              ohne Vornamen, aber ein Betrieb im Feld Beruf (Daimler, Motorenfabrik)
    person             hat einen Vornamen, einen Adelsnamen, einen akademischen Titel oder heißt 'Frau', 'Witwe',
                       oder nennt ohne Vornamen einen Beruf für Menschen (Zapf, Tierarzt)
    unklar             nichts davon

Bewusste Entscheidungen: Eine Person mit gefülltem Feld Firma zählt als firma (Fritz Mette, Mette & Co.),
weil das Fahrzeug vermutlich der Firma diente. Im Feld Beruf stehen Menschen und Betriebe, deshalb entscheidet
die Wortform: Tierarzt und Maurermeister sind Menschen, Motorenfabrik und Stickerei nicht. Plurale wie
'Kaufleute' und Einträge wie 'Röhler & Burkhardt' nennen mehrere Menschen, ein einzelner Halter ist das nicht.

Die Reihenfolge zählt: 'Kgl. Postamt' hätte keinen Vornamen und könnte sonst als Firma gelten.
Diese Einordnung muss vor der Bereinigung der Vornamen stehen, die nur für Personen Sinn hat.
"""

import re

import pandas as pd

from titel import ENDE, WEIBLICHE_BEZEICHNUNG

GEBRUEDER = r"\b(?:Gebr\.|Gebrüder|Geschwister)" + ENDE
# 'u.' nur klein: 'G. U.' sind Initialen
UND = r"(?:\bund\b|&|(?-i:\bu\.))"
# Adjektive nur am Anfang: 'Kgl. Eisenbahn-Direktion' ist eine Behörde, 'Pschorrbräu, Kgl. Hoflieferant' nicht
INSTITUTION = (r"^(?:Königl\.|Kgl\.|Kaiserl\.|K\.\s|Großherzogl\.|Herzogl\.)|"
               r"\b(?:Postamt|Post|Polizei|Militär|Regiment|Garnison|"
               r"Amt|Behörde|Verwaltung|Ministerium|Verein|Club|Klub|Automobil-Club|"
               r"Krankenhaus|Hospital|Anstalt|Stiftung)" + ENDE)
# Fürsten stehen als 'Bayern, Ihre Kgl. Hoheit Herzog von'
HOHEIT = r"\b(?:Hoheit|Hoh\.|Durchlaucht)" + ENDE
FIRMA = (r"\b(?:GmbH|K\.-G\.|G\.\s*m\.\s*b\.\s*H\.|AG|A\.\s*G\.|Akt\.\s*Ges\.|Aktiengesellschaft|"
         r"Co\.|Cie\.|Comp\.|Company|Fabrik|Werke|Werk|Maschinenbau|"
         r"Gesellschaft|Handlung|Manufaktur|Brauerei|Mühle|Druckerei|"
         r"Motorenwerke|Automobilwerk|Waggonfabrik|Eisenwerk)" + ENDE)
ADEL = (r"\b(?:v\.|von|zu|de|Graf|Gräfin|Freiherr|Freifrau|Baron|Baronin|Prinz|Prinzessin|Fürst|Fürstin|"
        r"Herzog|Herzogin|Großherzog|Großherzogin|Ritter|Edler)" + ENDE)
AKADEMISCH = r"\b(?:Dr\.|Prof\.)"
WEIBLICHER_ADEL = r"\b(?:Gräfin|Baronin|Prinzessin|Fürstin|Herzogin|Freifrau|Großherzogin)\b"
# Am Ende des Felds: 'Direktor der Falzziegelei' ist ein Mensch
BETRIEB = (r"(?:fabrik|fabr|handlung|hdlg\.|geschäft|gesellschaft|werkstätte|werke?|warenhaus|zentrale|vertrieb|"
           r"wagenbau|baumschulen|restauration|stickerei|metzgerei|seilerei)\.?$")
# Wortformen für Menschen, dazu die Abkürzungen im Buch; das '-e' der Plurale passt bewusst nicht
BERUF_MENSCH = (r"(?:\b[\w-]*(?:er|eur|or|ör|ist|ant|ent|ar|är|ier|mann|arzt|rat|wirt|rich|kapitän|major|konsul|"
                r"architekt|schmied|steward|feldwebel|kaplan|kommis|kuratus|diakonus|anwalt|graph|gehilfe|offizier|kastellan|"
                r"adjunkt|invalide)\b|"
                r"\b(?:Dr\.|Ing\.|Dir\.|stud\.|[\w-]*(?:bes|besitz|mstr|hdlr|lehr)\.))")
WEIBLICH_IM_NAMEN = r"\b(?:Frau|Wwe\.?|Witwe|geb\.)" + ENDE


def _enthaelt(spalte: pd.Series, muster: str) -> pd.Series:
    return spalte.str.contains(muster, na=False, regex=True, flags=re.IGNORECASE)


def _leer(spalte: pd.Series) -> pd.Series:
    return (spalte == "-") | spalte.isna()


def sieht_nach_firma_aus(familienname) -> bool:
    """Bindestrich oder mehr als zwei Wörter (Adelsnamen sind dann schon als Person erkannt)."""
    if pd.isna(familienname) or familienname == "-":
        return False
    return "-" in str(familienname) or len(str(familienname).split()) > 2


def regeln(df: pd.DataFrame) -> list:
    """(Maske, Haltertyp, Grund) in der Reihenfolge, in der sie gelten."""
    familie, vorname, firma, beruf = df["Familienname"], df["Vorname"], df["Firma"], df["Beruf_Stand"]
    ohne_vorname, ohne_familie, mit_firma = _leer(vorname), _leer(familie), ~_leer(firma)
    return [
        (_enthaelt(familie, HOHEIT), "person", "Hoheitliche Anrede"),
        (_enthaelt(vorname, GEBRUEDER) | _enthaelt(familie, GEBRUEDER), "gemeinschaftlich", "Gebr./Gebrüder"),
        (_enthaelt(vorname, UND), "gemeinschaftlich", "und/& im Vornamen"),
        (_enthaelt(familie, INSTITUTION) | _enthaelt(firma, INSTITUTION), "institution", "Institutions-Bezeichnung"),
        (_enthaelt(familie, FIRMA) | _enthaelt(firma, FIRMA), "firma", "Firmenform-Bezeichnung"),
        (ohne_vorname & ohne_familie & mit_firma, "firma", "Nur Firma-Feld"),
        (_enthaelt(familie, WEIBLICHER_ADEL), "person", "Weiblicher Adelstitel"),
        (ohne_vorname & (_enthaelt(familie, WEIBLICH_IM_NAMEN) | _enthaelt(beruf, WEIBLICHE_BEZEICHNUNG)),
         "person", "Weibliche Bezeichnung"),
        (ohne_vorname & _enthaelt(familie, ADEL), "person", "Adelsname ohne Vorname"),
        (ohne_vorname & _enthaelt(familie, AKADEMISCH), "person", "Akademischer Titel ohne Vorname"),
        (ohne_vorname & _enthaelt(beruf, BETRIEB), "firma", "Betrieb im Feld Beruf"),
        (ohne_vorname & ~ohne_familie & ~_enthaelt(familie, UND) & _enthaelt(beruf, BERUF_MENSCH),
         "person", "Beruf für Menschen"),
        (ohne_vorname & familie.map(sieht_nach_firma_aus), "firma", "Kein Vorname + Firmenname-Struktur"),
        (~ohne_vorname, "person", "Vorname vorhanden"),
    ]


def haltertyp_bestimmen(df: pd.DataFrame) -> pd.DataFrame:
    """Ergänzt _Haltertyp und _Haltertyp_Grund; es gilt die erste passende Regel."""
    df = df.copy()
    df["_Haltertyp"], df["_Haltertyp_Grund"] = None, None
    for maske, typ, grund in regeln(df):
        offen = maske & df["_Haltertyp"].isna()
        df.loc[offen, ["_Haltertyp", "_Haltertyp_Grund"]] = [typ, grund]
    offen = df["_Haltertyp"].isna()
    df.loc[offen, ["_Haltertyp", "_Haltertyp_Grund"]] = ["unklar", "Keine eindeutigen Merkmale"]
    return df


def run(config: dict) -> pd.DataFrame:
    """Pipeline-Schritt: liest aab_reindexed, schreibt aab_haltertyp."""
    from config_loader import get_csv_settings, get_path

    sep = get_csv_settings(config)["separator"]
    df = haltertyp_bestimmen(pd.read_csv(get_path(config, "processed", "aab_reindexed"), sep=sep))
    df[["idx"] + [s for s in df.columns if s.startswith("_")]].to_csv(get_path(config, "processed", "aab_haltertyp"),
                                                            sep=sep, index=False)
    for typ, n in df["_Haltertyp"].value_counts().items():
        print(f"      {typ:18} {n:6,}")
    return df
