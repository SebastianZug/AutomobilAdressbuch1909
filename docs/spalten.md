# Die Spalten der Endtabelle

Erzeugt von `src/zusammenfuehren.py`. Bitte nicht von Hand ändern.

`data/final/AAB_final.csv` hat 46.934 Zeilen und 59 Spalten, getrennt durch Tabulatoren.

## Identifikation

| Spalte | gefüllt | Bedeutung |
|:-------|--------:|:----------|
| `idx` | 100,0 % | eindeutige Nummer des Fahrzeugs |
| `id_original` | 100,0 % | Nummer der Zeile im Buch, bei mehreren Fahrzeugen in einer Zeile mehrfach vergeben |
| `Seite` | 100,0 % | Seite im Buch |

## Halter

| Spalte | gefüllt | Bedeutung |
|:-------|--------:|:----------|
| `Haltertyp` | 100,0 % | person, firma, gemeinschaftlich, institution oder unklar |
| `Haltertyp_Grund` | 100,0 % | Regel, die den Haltertyp festgelegt hat |
| `Familienname` | 100,0 % | bereinigter Familienname |
| `Vorname` | 99,9 % | bereinigter und, wenn möglich, ausgeschriebener Vorname |
| `Geschlecht` | 100,0 % | female, mostly_female, male, mostly_male, andy, unknown; bei Nicht-Personen nicht_anwendbar |
| `Geschlecht_Quelle` | 77,8 % | woraus das Geschlecht folgt: titel_adel, familienstand, anrede, beruf, bereinigt, original |
| `Familienname_Original` | 100,0 % | Familienname wie im Buch |
| `Vorname_Original` | 99,9 % | Vorname wie im Buch |
| `Vorname_Konfidenz` | 16,6 % | Sicherheit der Auflösung: sicher, wahrscheinlich, unsicher, unklar; leer ohne Auflösung |
| `Vorname_Adaption` | 100,0 % | True, wenn der Vorname verändert wurde |

## Titel und Stand

| Spalte | gefüllt | Bedeutung |
|:-------|--------:|:----------|
| `Hoheitliche_Anrede` | 0,0 % | zum Beispiel S. K. Hoh. |
| `Titel_Akademisch` | 7,5 % | zum Beispiel Dr. med., Prof. |
| `Titel_Amt` | 0,4 % | K. oder Geh. |
| `Titel_Adel` | 1,3 % | zum Beispiel Graf, Freiherr, Prinz |
| `Adelspraedikat` | 3,2 % | zum Beispiel v., von |
| `Titel_Gemeinschaft` | 0,2 % | Gebr. |
| `Familienstand` | 0,1 % | Witwe oder geb. |
| `Generation` | 0,5 % | jr. oder sen. |

## Fahrzeug

| Spalte | gefüllt | Bedeutung |
|:-------|--------:|:----------|
| `Kfz_Kennzeichen` | 100,0 % | Kennzeichen zur Anzeige, zum Beispiel IA-4320 |
| `Kfz_Kennzeichen_Normalisiert` | 100,0 % | Kennzeichen zum Suchen, zum Beispiel IA4320 |
| `Kfz_Bezirk` | 100,0 % | Kennbuchstaben ohne Leerzeichen |
| `Kfz_Nummer` | 100,0 % | Nummer dieses Fahrzeugs, - wenn die Daten keine nennen |
| `Kfz_Bezirk_Original` | 100,0 % | Kennbuchstaben wie im Buch |
| `Kfz_Nummer_Original` | 100,0 % | Nummer wie im Buch, zum Beispiel 155-56 |
| `Kfz_Nummer_Bereich` | 4,6 % | Nummernbereich, falls die Zeile einen nennt |
| `Kfz_Flotten_Groesse` | 100,0 % | Zahl der Fahrzeuge im Nummernbereich, sonst 1 |
| `Fzg_Typ` | 100,0 % | Fahrzeugtyp |
| `Fzg_Typ_Original` | 0,2 % | Typ mit Mengenangabe wie im Buch, zum Beispiel 6LW. |
| `Fzg_Anzahl` | 100,0 % | Menge laut Typangabe, sonst 1 |

## Beruf und Firma

| Spalte | gefüllt | Bedeutung |
|:-------|--------:|:----------|
| `Beruf_Stand` | 100,0 % | Beruf oder Stand wie im Buch |
| `Beruf_Bereinigt` | 85,4 % | Abkürzungen ausgeschrieben, leer ohne Angabe |
| `Berufsgruppe` | 100,0 % | Gruppe, siehe docs/berufsgruppen.md |
| `Firma` | 100,0 % | Firma wie im Buch |

## Ort im Buch

| Spalte | gefüllt | Bedeutung |
|:-------|--------:|:----------|
| `Wohnort` | 100,0 % | korrigierter Wohnort |
| `Wohnort_Original` | 100,0 % | Wohnort wie erfasst |
| `Ortsteil` | 1,1 % | eingemeindeter Ortsteil, in dem der Halter wohnte |
| `Adresse` | 99,9 % | Adresse wie im Buch |
| `Kreis_Stadt` | 100,0 % | bereinigte Angabe zu Kreis oder Stadt |

## Ort 1909/1910

| Spalte | gefüllt | Bedeutung |
|:-------|--------:|:----------|
| `Staat_1909` | 100,0 % | Bundesstaat laut Kennzeichen |
| `Provinz_1909` | 52,0 % | Provinz laut Kennzeichen |
| `Ausland_1909` | 1,5 % | Land, falls der Halter im Ausland wohnte |
| `Gemeinde_1910` | 94,6 % | Gemeinde nach dem Gemeindeverzeichnis 1910 |
| `Kreis_1910` | 94,6 % | Kreis nach dem Gemeindeverzeichnis 1910 |
| `GOV_ID` | 94,5 % | Kennung im Geschichtlichen Ortsverzeichnis |
| `GOV_Methode` | 94,5 % | wie der Ort im GOV gefunden wurde: kreis, suche, ortsteil, ortsteil_mehrdeutig |
| `Lat` | 94,5 % | geografische Breite |
| `Lon` | 94,5 % | geografische Länge |
| `Ort_Wikidata` | 23,1 % | Wikidata-Kennung des Ortes |

## Ort heute

| Spalte | gefüllt | Bedeutung |
|:-------|--------:|:----------|
| `Gemeinde_heute` | 94,5 % | heutige Gemeinde des Ortspunkts |
| `ARS_heute` | 80,3 % | Amtlicher Regionalschlüssel, nur Deutschland; beim Lesen als Text laden |
| `LAU_ID` | 94,5 % | europäische Gemeindekennung, in Kaliningrad OSM_<Relation> |
| `Kreis_heute` | 80,3 % | heutiger Kreis |
| `Land_heute` | 80,3 % | heutiges Bundesland oder Teilgebiet |
| `Staat_heute` | 94,5 % | heutiger Staat als Ländercode |
| `Heute_Methode` | 94,5 % | flaeche (Punkt liegt in der Gemeinde) oder naechste (nächste Gemeinde) |
| `Heute_Quelle` | 94,5 % | Quelle der Gemeindegrenzen: VG250, GISCO LAU 2024, OpenStreetMap |
