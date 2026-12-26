"""
Was verrät ein Kennzeichen auf einem alten Foto?

Die Suche selbst ist einfach, die Frage danach ist die eigentliche: Was beweist ein Treffer? Ein Kennzeichen wird von einem Foto
abgelesen, und wer sich bei einer Ziffer irrt, landet oft bei einem anderen echten Kennzeichen, denn die Nummern eines Bezirks
liegen dicht. Deshalb nennt `auskunft` neben den Treffern immer die Kennzeichen, mit denen die Lesung verwechselt sein könnte,
und `fehllesungen` misst, wie oft das passiert.

Ablauf:
    1. Die Eingabe lesen: Schreibweisen vereinheitlichen, 1 als I verstehen (lesen)
    2. Im Buch suchen, ? steht für ein unlesbares Zeichen, * für den Rest (suchen)
    3. Treffer einordnen und gegen das Foto prüfen (auskunft, art_passt)
"""

import re
from collections import Counter
from dataclasses import dataclass
from itertools import combinations

import pandas as pd

TRENNER = re.compile(r"[\s\-.:/]+")
NUMMER = re.compile(r"(KRONE ?I+|[0-9?*]+[A-Z]?)$")
AUF_DEM_SCHILD = {"1": "I", "|": "I", "0": "O"}

# Annahme, keine Messung: Ziffern, die sich auf einem unscharfen Foto ähneln
PAARE = ["38", "35", "56", "68", "06", "08", "09", "89", "17"]
AEHNLICH = {ziffer: sorted({a if b == ziffer else b for a, b in PAARE if ziffer in (a, b)}) for ziffer in "0123456789"}
ALLE_ZIFFERN = {ziffer: [z for z in "0123456789" if z != ziffer] for ziffer in "0123456789"}

UNBEKANNTER_BEZIRK, KEIN_TREFFER, EIN_HALTER, MEHRERE_HALTER = ("unbekannter Bezirk", "kein Treffer", "ein Halter",
                                                               "mehrere Halter")
# Laut Abkürzungsverzeichnis des Buchs; was auf einem Foto sichtbar ist, ist gröber als die Kürzel
ARTEN = {"KrR.": "Kraftrad", "LW.": "Lastwagen"}
WAGEN = {"Lxw.", "GW.", "BW.", "KrW.", "PW.", "TW.", "DW."}


def lesen(text: str) -> tuple:
    """Zerlegt eine Lesung in Bezirk und Nummer: 'I A 4980', 'ia-4980' und '1A4980' ergeben alle ('IA', '4980')."""
    gross = TRENNER.sub(" ", str(text).upper()).strip()
    treffer = NUMMER.search(gross)
    if not treffer or treffer.start() == 0:
        raise ValueError(f"Kein Kennzeichen: {text!r}")
    bezirk = gross[:treffer.start()].replace(" ", "")
    return re.sub(r"[10|]", lambda z: AUF_DEM_SCHILD[z.group()], bezirk), treffer.group().replace(" ", "")


def gebiete_laden(pfad) -> dict:
    """Bezirk -> Bezeichnung im Buch, aus der Inhaltsübersicht."""
    gebiete = pd.read_csv(pfad, sep="\t", dtype=str)
    return dict(zip(gebiete["kennzeichen"].str.replace(" ", "").str.upper(), gebiete["bezeichnung_buch"]))


def _muster(lesung: tuple) -> re.Pattern:
    teile = {"?": "[0-9A-Z]", "*": "[0-9A-Z]*"}
    return re.compile("".join(teile.get(zeichen, re.escape(zeichen)) for zeichen in "".join(lesung)))


def suchen(df: pd.DataFrame, text: str) -> pd.DataFrame:
    """Alle Zeilen, deren Kennzeichen zur Lesung passt. Zeilen ohne Nummer im Buch können nicht gefunden werden."""
    return _finden(df, lesen(text))


def _finden(df: pd.DataFrame, lesung: tuple) -> pd.DataFrame:
    schluessel = df["Kfz_Kennzeichen_Normalisiert"].str.replace(" ", "", regex=False)
    return df[schluessel.str.fullmatch(_muster(lesung)) & (df["Kfz_Nummer"] != "-")]


def art(typ):
    """Was man auf einem Foto sehen kann: Kraftrad, Lastwagen oder Wagen. None, wenn das Buch es nicht sagt."""
    return ARTEN.get(typ) or ("Wagen" if typ in WAGEN else None)


def art_passt(typ, gesehen):
    """
    True oder False, wenn sich Buch und Foto vergleichen lassen, sonst None.

    Nur das Kraftrad ist eindeutig: Ein Geschäftswagen kann ein Lieferwagen sein, Wagen und Lastwagen trennt ein Foto nicht sicher.
    """
    im_buch = art(typ)
    if im_buch is None or gesehen is None:
        return None
    if "Kraftrad" in (im_buch, gesehen):
        return im_buch == gesehen
    return True if im_buch == gesehen else None


def varianten(lesung: tuple, gebiete: dict, ziffern: dict = AEHNLICH) -> list:
    """Die Lesungen, die sich um ein verwechselbares Zeichen unterscheiden: eine Ziffer oder ein I mehr oder weniger."""
    bezirk, nummer = lesung
    if not nummer.isdigit():
        return []
    aendern = [nummer[:i] + neu + nummer[i + 1:] for i, ziffer in enumerate(nummer) for neu in ziffern[ziffer]]
    werte = [(bezirk, n) for n in aendern if not n.startswith("0")]
    weniger = {bezirk[:i] + bezirk[i + 1:] for i, zeichen in enumerate(bezirk) if zeichen == "I"}
    mehr = {bezirk[:i] + "I" + bezirk[i:] for i in range(len(bezirk) + 1)}
    return werte + [(b, nummer) for b in sorted(weniger | mehr) if b in gebiete]


def _halter(zeilen: pd.DataFrame) -> pd.Series:
    return zeilen["Familienname_Original"].astype(str) + "|" + zeilen["Vorname_Original"].astype(str)


def _nicht_widerlegt(treffer: pd.DataFrame) -> pd.DataFrame:
    return treffer[treffer["Art_passt"].map(lambda passt: passt is not False).astype(bool)]


@dataclass
class Auskunft:
    lesung: tuple
    gebiet: str
    urteil: str
    treffer: pd.DataFrame
    aehnlich: pd.DataFrame


def auskunft(df: pd.DataFrame, text: str, gebiete: dict, fahrzeugart: str = None) -> Auskunft:
    """
    Sucht eine Lesung und ordnet das Ergebnis ein.

    Ist die Fahrzeugart des Fotos bekannt, bekommen die Treffer die Spalte Art_passt. Sie werden nicht gelöscht, denn auch die
    Spalte Fzg_Typ kann falsch sein, aber das Urteil zählt nur Halter, denen das Foto nicht widerspricht.
    """
    lesung = lesen(text)
    offen = any(zeichen in lesung[0] for zeichen in "?*") or lesung[1][0] in "?*"
    if not offen and lesung[0] not in gebiete:
        leer = df.iloc[0:0]
        return Auskunft(lesung, None, UNBEKANNTER_BEZIRK, leer.assign(Art_passt=None), leer)

    treffer = _finden(df, lesung).copy()
    treffer["Art_passt"] = treffer["Fzg_Typ"].map(lambda typ: art_passt(typ, fahrzeugart)).astype(object)
    halter = _halter(_nicht_widerlegt(treffer)).nunique()
    urteil = KEIN_TREFFER if halter == 0 else EIN_HALTER if halter == 1 else MEHRERE_HALTER

    andere = [_finden(df, v) for v in varianten(lesung, gebiete)]
    aehnlich = pd.concat(andere) if andere else df.iloc[0:0]
    return Auskunft(lesung, None if offen else gebiete[lesung[0]], urteil, treffer, aehnlich)


def mehrfach(df: pd.DataFrame) -> pd.DataFrame:
    """Kennzeichen, die mehrfach im Buch stehen, mit der Anzahl der Zeilen und der verschiedenen Halter."""
    mit_nummer = df[df["Kfz_Nummer"] != "-"].assign(_Halter=lambda d: _halter(d))
    gruppen = mit_nummer.groupby("Kfz_Kennzeichen").agg(Zeilen=("_Halter", "size"), Halter=("_Halter", "nunique"))
    return gruppen[gruppen["Zeilen"] > 1]


def nach_namen(df: pd.DataFrame, familienname: str, vorname: str = "") -> pd.DataFrame:
    """
    Der umgekehrte Weg: Welche Fahrzeuge stehen unter einem Namen, den der Bildtext nennt?

    Verglichen wird der Anfang der Vornamen, weil das Buch kürzt und schreibt, wie es will: Artur steht für Arthur.
    """
    teile = df["Familienname_Original"].str.contains(rf"\b{re.escape(familienname)}\b", regex=True)
    kurz = vorname.replace("th", "t")[:4]
    return df[teile & df["Vorname_Original"].str.replace("th", "t", regex=False).str.startswith(kurz) & (df["Kfz_Nummer"] != "-")]


def gegenprobe(df: pd.DataFrame, gebiete: dict, fotos: pd.DataFrame) -> pd.DataFrame:
    """
    Prüft Lesungen an dem, was das Foto sonst noch sagt: Führt das Kennzeichen zu der Person, die der Bildtext nennt?

    Das sind zwei unabhängige Wege zur selben Zeile. Treffen sie sich, ist das ein Beleg, den die Suche allein nicht liefert.
    """
    zeilen = []
    for foto in fotos.itertuples():
        antwort = auskunft(df, foto.lesung, gebiete, foto.art)
        person = nach_namen(df, foto.familienname, foto.vorname) if foto.familienname else df.iloc[0:0]
        muster = _muster(lesen(foto.lesung))
        passend = person[person["Kfz_Kennzeichen_Normalisiert"].str.fullmatch(muster)]
        zeilen.append((foto.titel, foto.jahr, foto.lesung, antwort.urteil,
                       _nicht_widerlegt(antwort.treffer)["Kfz_Kennzeichen"].nunique(), len(person),
                       ", ".join(passend["Kfz_Kennzeichen"])))
    return pd.DataFrame(zeilen, columns=["Foto", "Jahr", "Lesung", "Urteil", "Kennzeichen", "Fahrzeuge_der_Person", "Beide_Wege_treffen"])


def schilder(df: pd.DataFrame) -> pd.DataFrame:
    """Ein Eintrag je rein nummerischem Kennzeichen, die Grundlage der Messungen."""
    nummerisch = df[df["Kfz_Nummer"].astype(str).str.fullmatch(r"\d+")]
    return nummerisch.drop_duplicates(["Kfz_Bezirk", "Kfz_Nummer"])[["Kfz_Bezirk", "Kfz_Nummer", "Fzg_Typ", "Wohnort"]]


def fehllesungen(tafel: pd.DataFrame, ziffern: dict = AEHNLICH) -> pd.DataFrame:
    """
    Verliest man eine Ziffer: Wie oft trifft man trotzdem ein echtes Kennzeichen?

    Geht je Kennzeichen alle Verlesungen einer Ziffer durch und zählt, wie viele im Buch stehen. Art_passt zählt davon die, denen
    die sichtbare Fahrzeugart nicht widerspricht, gleicher_Ort die mit dem gleichen Wohnort. Beide fallen auf dem Foto nicht auf.
    """
    bekannt = {(b, n): (typ, ort) for b, n, typ, ort in tafel.itertuples(index=False)}
    zeilen = []
    for (bezirk, nummer), (eigener_typ, eigener_ort) in bekannt.items():
        versuche = [nummer[:i] + neu + nummer[i + 1:] for i, ziffer in enumerate(nummer) for neu in ziffern[ziffer]]
        versuche = [n for n in versuche if not n.startswith("0")]
        gefunden = [bekannt[(bezirk, n)] for n in versuche if (bezirk, n) in bekannt]
        zeilen.append((bezirk, nummer, len(versuche), len(gefunden),
                       sum(art_passt(typ, art(eigener_typ)) is not False for typ, _ in gefunden),
                       sum(ort == eigener_ort for _, ort in gefunden)))
    return pd.DataFrame(zeilen, columns=["Kfz_Bezirk", "Kfz_Nummer", "Versuche", "Treffer", "Art_passt", "gleicher_Ort"])


def kandidaten(tafel: pd.DataFrame, unlesbar: int = 1) -> pd.Series:
    """Wie viele Kennzeichen passen, wenn `unlesbar` Ziffern fehlen? Ein Wert je Kennzeichen und Lage der Lücke."""
    def masken():
        for bezirk, nummer in zip(tafel["Kfz_Bezirk"], tafel["Kfz_Nummer"]):
            for stellen in combinations(range(len(nummer)), unlesbar):
                yield bezirk, "".join("?" if i in stellen else z for i, z in enumerate(nummer))

    anzahl = Counter(masken())
    return pd.Series([anzahl[maske] for maske in masken()], dtype=int)
