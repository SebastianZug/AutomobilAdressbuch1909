# Was gegenüber dem Buch ergänzt wurde

Stand: 2. November 2026. Die Zahlen sind aus `data/raw/AutomobilAdressBuch1909.csv` und `data/final/AAB_final.csv` nachgezählt. Die Bedeutung
jeder Spalte steht in [spalten.md](spalten.md).

| | Rohdatei | Endtabelle |
|:--|--:|--:|
| Zeilen | 45.455 | 46.934 |
| Spalten | 12 | 59 |

Jede Zeile der Endtabelle führt über `id_original` zu ihrer Zeile in der Rohdatei zurück.

## Was unverändert blieb

Diese Spalten stimmen Zeile für Zeile mit der Rohdatei überein: `Seite`, `Familienname_Original`, `Vorname_Original`, `Adresse`,
`Wohnort_Original`, `Kfz_Bezirk_Original`, `Kfz_Nummer_Original`.

`Beruf_Stand` und `Firma` ebenfalls, mit einer Ausnahme: In 12 Zellen fehlen Anführungszeichen, zum Beispiel `"Ilse", Bergbau-Aktiengesellschaft`. Sie gehen beim
Einlesen verloren, weil `src/fahrzeuge.py` die Rohdatei mit Anführungszeichen als CSV-Syntax liest.

## Neue Zeilen

Die Rohdatei hat eine Zeile je Bucheintrag, die Endtabelle eine je Fahrzeug. Dadurch kommen 1.479 Zeilen hinzu. Kein Halter wurde neu aufgenommen.

| Herkunft | Bucheinträge | Zeilen danach | Beispiel |
|:---------|----------:|---------:|:---------|
| Nummernbereich oder Aufzählung | 742 | 2.172 | `155-56` wird zu `IA-155`, `IA-156` |
| Mengenangabe | 25 | 74 | `6LW.` wird zu sechs Zeilen |

Bei Mengenangaben nennt das Buch nur eine oder keine Nummer: 68 der 74 Zeilen haben keine Nummer, 6 teilen sich ein Kennzeichen.

## Zerlegt und korrigiert

Hier wurde nichts Neues hinzugefügt, sondern vorhandener Text getrennt oder vereinheitlicht. Das Original bleibt in einer eigenen Spalte erhalten, nur bei `Kreis_Stadt` ist es über `id_original` in der Rohdatei zu finden.

| Was | Geänderte Zeilen | Spalten |
|:----|--------------:|:--------|
| Titel aus dem Namen gelöst, Familienname | 5.186 | `Familienname`, `Hoheitliche_Anrede`, `Titel_Akademisch`, `Titel_Amt`, `Titel_Adel`, `Adelspraedikat`, `Titel_Gemeinschaft`, `Familienstand`, `Generation` |
| Vornamen bereinigt und ausgeschrieben | 5.214 | `Vorname`, Sicherheit in `Vorname_Konfidenz` |
| Wohnort korrigiert | 5.038 | `Wohnort`, `Ortsteil` |
| Kreis oder Stadt vereinheitlicht | 27.504 | `Kreis_Stadt`, ohne Originalspalte |
| Mengenangabe aus dem Typ entfernt | 74 | `Fzg_Typ`, `Fzg_Typ_Original` |
| Kennzeichen zusammengesetzt | alle | `Kfz_Kennzeichen`, `Kfz_Kennzeichen_Normalisiert`, `Kfz_Bezirk`, `Kfz_Nummer` |
| Berufe ausgeschrieben | 2.254 von 40.078 Zeilen mit Beruf | `Beruf_Bereinigt` |

## Durch Regeln abgeleitet

Das Buch sagt das nicht ausdrücklich. Diese Spalten sind Schlussfolgerungen und sollten als solche gelesen werden.

| Spalte | Ergebnis | Grundlage |
|:-------|:---------|:----------|
| `Haltertyp`, `Haltertyp_Grund` | 42.165 Personen, 4.339 Firmen, 193 gemeinschaftlich, 125 Institutionen, 112 unklar | Form des Eintrags, `src/haltertyp.py` |
| `Geschlecht`, `Geschlecht_Quelle` | 427 Frauen, davon 4 `mostly_female` | Titel, Beruf, Familienstand, Anrede und zuletzt Vorname, `src/geschlecht.py` |
| `Berufsgruppe` | 23 Gruppen | Wortregeln, siehe [berufsgruppen.md](berufsgruppen.md) |

## Aus dem Buch, aber nicht aus der Rohdatei

`Staat_1909` und `Provinz_1909` stammen aus der Inhaltsübersicht des Buchs, erfasst in `data/reference/kennzeichen/kennzeichen_1909.csv`. Sie folgen dem Kennzeichen, nicht
dem Wohnort. Die Bedeutung der Fahrzeugkürzel steht im Abkürzungsverzeichnis des Buchs.

## Aus externen Quellen

| Quelle | Ergänzt | Spalten | Abdeckung |
|:-------|:--------|:--------|--------:|
| Geschichtliches Ortsverzeichnis (GOV), per SOAP-API | Gemeinde und Kreis, Kennung, Koordinaten | `GOV_ID`, `GOV_Methode`, `Lat`, `Lon` | 44.353 Zeilen |
| Gemeindeverzeichnis 1910 | Verwaltung 1910 | `Gemeinde_1910`, `Kreis_1910` | 44.419 Zeilen |
| Verweise im GOV auf Wikidata | Kennung des Orts | `Ort_Wikidata` | 10.842 Zeilen |
| BKG VG250 | heutige Gemeinde in Deutschland | `Gemeinde_heute`, `ARS_heute`, `Kreis_heute`, `Land_heute` | 37.688 Zeilen |
| Eurostat GISCO LAU 2024 | heutige Gemeinde im Ausland | `Gemeinde_heute`, `LAU_ID`, `Staat_heute` | 6.380 Zeilen |
| OpenStreetMap | Kaliningrad | `Gemeinde_heute`, `Staat_heute` | 277 Zeilen |

Die heutige Gemeinde folgt aus den Koordinaten. `Ausland_1909` (717 Zeilen) stammt aus der eigenen Liste `orte/ausland.csv`. Von 2.515 Zeilen ohne Gemeinde 1910 liegen 717 im Ausland, die übrigen sind nicht aufgelöst.

## Eigene Tabellen außerhalb der Endtabelle

| Datei | Inhalt | Quelle |
|:------|:-------|:-------|
| `data/processed/AAB_persoenlichkeiten.csv` | 927 Zeilen, 670 Personen, davon 392 `belegt` | deutschsprachige Wikipedia und Wikidata, Abgleich `src/persoenlichkeiten.py` |
| `data/reference/wikidata/personen.tsv` | 22.210 Personen als Vergleichsbasis | wie oben; die Spalte `orte_im_artikel` ist aus Wikipedia-Texten abgeleitet (CC BY-SA) |
| `data/reference/fotos/fotos.tsv` | 7 Kennzeichen-Lesungen auf Fotos | Wikimedia Commons, Vorkriegs-Klassiker-Rundschau; Bilder nur verlinkt |
| `data/reference/amtlich/kraftfahrzeuge_1910.csv` | amtliche Zählung zum Vergleich | Statistisches Jahrbuch 1910, S. 121 |

Persönlichkeiten stehen bewusst nicht in der Endtabelle: Die Treffer sind Vermutungen mit gemessener Fehlerquote, siehe Kapitel 9.

## Von Hand gepflegt

Einzelne Einträge des Buchs wurden nicht von Hand geändert. Die Korrekturen laufen über Listen, die der Code anwendet:

| Liste | Einträge | Zweck |
|:------|--------:|:------|
| `orte/schreibfehler.csv` | 114 | Schreibweisen von Orten |
| `orte/ausland.csv` | 50 | Orte im Ausland |
| `gov/positionen_korrektur.csv` | 1 | Position von Berlin |
| `vornamen/abkuerzungen.csv` | 235 | Auflösung von Abkürzungen |
| `vornamen/typos.csv` | 26 | Schreibfehler in Vornamen |
| `familiennamen/*.csv` | 61 | Titel und Prädikate |

Abgeglichen mit Personen wird nur durch Code, ohne Einzelfallentscheidungen.

## Bewusst nicht ergänzt

- Fehlende Einträge: Das Buch hat Lücken, etwa Erfurt. Sie bleiben Lücken, nichts wurde aus anderen Quellen nachgetragen.
- Mehrfache Kennzeichen, 374 Zeilen ohne Nummer und vermutete Lesefehler bleiben stehen, bis sie am Scan geprüft sind.
- Die Rechte an den Rohdaten sind noch ungeklärt.
