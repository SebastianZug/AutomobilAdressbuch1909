# Automobile1909 als Lernprojekt

Stand: 30.10.2026. Festgelegt von Sebastian Zug im Gespräch; Punkte mit *(Entscheidung Claude)* sind
Vorschläge, die er nicht ausdrücklich beschlossen hat.

## Ziel

Aus dem Projekt wird ein systematisches Lernprojekt: erst Datenbereinigung, dann Datenanalyse.
Die Zielgruppe hat bereits einen Kurs zu Python und pandas besucht. Grundlagen werden nicht erklärt,
es geht darum, warum diese Daten schwierig sind und wie man damit umgeht.

## Drei Ebenen

1. **LiaScript-Dokumente** sind die Hauptseite und der rote Faden. Sie erklären den Hintergrund und
   verlinken die Notebooks. Damit sie nicht zu groß werden, ist jedes Kapitel ein eigenes Dokument;
   eine Startseite verlinkt die Kapitel *(Entscheidung Claude)*.
2. **Notebooks** machen die Herausforderung in den Daten sichtbar und zeigen dann die Lösung in `src/`.
   Sie enthalten keine eigene Verarbeitung und laufen offline.
3. **GitHub Page** in `docs/`: öffentlich *(Entscheidung Claude)*, die fertige Tabelle ist durchsuchbar.
   Soweit vorhanden gibt es Links zu Personen auf Wikipedia und Bilder von Automobilen, die über das
   Kennzeichen identifiziert wurden. Die Seite bleibt statisch, ohne Server *(Entscheidung Claude)*.

`run_pipeline.py` erzeugt alle Daten ohne Notebooks.

## Kapitel *(Entscheidung Claude)*

Teil 1, Datenbereinigung:

1. Die Quelle: Adressbuch, Kennzeichen 1909, Erfassung durch Freiwillige
2. Eine Zeile ist nicht ein Fahrzeug (`src/fahrzeuge.py`)
3. Wer war der Halter? Titel, Haltertyp, Vornamen, Familiennamen, Geschlecht
4. Wo wohnte der Halter? (`src/orte.py`, `src/gov.py`, `src/heute.py`)
5. Was machte der Halter? Berufe
6. Alles zusammenführen

Teil 2, Datenanalyse, je eine Leitfrage:

7. Wie groß war der Frauenanteil unter den Autobesitzenden?
8. Wo waren die Automobilhochburgen?
9. Welche berühmten Persönlichkeiten tauchen auf?
10. Was verrät ein Kennzeichen auf einem alten Foto?

Abschluss ist die öffentliche Seite. Die Fotosuche ist dort die zentrale Funktion.

## Reihenfolge *(Entscheidung Claude)*

Es gibt keinen Termin. Kapitel 2 wird zuerst vollständig gebaut und ist das Muster für alle anderen:
`src`-Modul mit Tests, ein erklärendes Notebook, ein LiaScript-Dokument. Danach Kapitel 3 bis 6,
dann 1, dann der Analyseteil, zuletzt die Seite.

## Entscheidungen zu den Daten

Von Sebastian Zug bestätigt am 30.10.2026:

- **Person mit Firma zählt als Firma.** Fritz Mette mit „Mette & Co.“ im Feld `Firma` ist `firma`, weil das
  Fahrzeug vermutlich der Firma diente. Der Vorname bleibt in der Tabelle erhalten.
- **Im Feld Beruf entscheidet die Wortform.** Einträge ohne Vorname werden `person`, wenn der Beruf einen Menschen nennt
  (Tierarzt, Maurermeister, 1.125 Zeilen), und `firma`, wenn er einen Betrieb nennt (Motorenfabrik, Stickerei, 30 Zeilen). Das
  ersetzt am 31.10.2026 den früheren Beschluss „Beruf allein macht keine Person“. Plurale (Kaufleute) und Einträge wie
  „Röhler & Burkhardt“ gelten nicht als einzelner Mensch. 112 Einträge bleiben `unklar`, davon 104 ohne jede Berufsangabe.
- **Mehrteilige Adelsprädikate sind eine bekannte Lücke.** Aus „von der Recke“ wird das Prädikat „von“ und der
  Familienname „der Recke“, aus „Wehl, von der“ wird „Wehl der“, weil „von der“ nicht in
  `data/reference/familiennamen/adelspraedikate.csv` steht.

- **„Frau“ und „Witwe“ sind kein Beruf** *(Entscheidung Claude, 31.10.2026)*. Einträge ohne Vorname wie `Krupp, Geheimrätin, Frau`
  oder `Nacken, Kaufmannswitwe` sind `person`. Steht eine Firmenform im Eintrag, bleibt er `firma` (Fabrikbesitzerin der
  Kakao-Komp. G.m.b.H.).

## Berufe *(Entscheidung Claude)*

`Beruf_Stand` bleibt der Text aus dem Buch, dazu kommen `Beruf_Bereinigt` und `Berufsgruppe`. Die 23 Gruppen bauen auf der
Liste aus C01 und C02 auf. Neu sind Student, Tierarzt, Künstler, Öffentlicher Dienst, Handwerk (statt nur Handwerksmeister),
Fuhrunternehmer/Chauffeur und Bankier/Bankbeamter; Tierärzte zählen damit nicht mehr zu den Ärzten. Kapellmeister zählen als Künstler, Schornsteinbauer als Handwerk (Sebastian Zug, 31.10.2026). C01 und C02 nutzen
noch ihre eigene Funktion, das ändert sich mit den Analysekapiteln.

## Zusammenführen *(Entscheidung Claude)*

`src/zusammenfuehren.py` ersetzt das Notebook A10 und bricht bei jeder Abweichung ab. Das Notebook heißt jetzt
`A05_Alles_zusammenfuehren` und erklärt nur.

- Alle Eingaben tragen `idx`, jede Zeile wird verglichen. Vorher wurden vier Dateien nur über die Länge zugeordnet.
- Das Geschlecht entsteht im selben Schritt, die Pipeline hat dadurch einen Schritt weniger. Vorher schrieb ein eigener
  Schritt die fertige Tabelle um, und die Spalte hieß `_Geschlecht`, während `C01` und `C02` `Geschlecht` erwarten.
- In der Endtabelle beginnt keine Spalte mehr mit `_`: neu heißen `Geschlecht`, `Geschlecht_Quelle`, `Fzg_Typ_Original`
  und `Fzg_Anzahl`. Die Werte blieben gleich.
- `docs/spalten.md` entsteht aus derselben Liste, gegen die das Programm prüft.
- Das Kennzeichen ist kein Schlüssel: 299 Kennzeichen stehen mehrfach in der Tabelle, 374 Zeilen haben keine Nummer. Ursachen
  sind echte Doppelnummern im Buch, beim Erfassen vervielfachte Zeilen, falsch gelesene Nummern und leere Nummernspalten.
  Die Fotosuche muss damit umgehen.

## Frauenanteil *(Entscheidung Claude)*

`src/frauenanteil.py` liefert alle Zählweisen nebeneinander, das Notebook heißt `C07_Frauenanteil` nach der Kapitelnummer.
Hauptzahl sind Personen mit erkanntem Geschlecht (398 von 32.544, 1,2 %); gleicher Name am gleichen Ort gilt als eine Person.
Die Dunkelziffer wird nur für Initialen geschätzt (rund 16 Frauen). Die alten Notebooks `C01` und `C02` bleiben, bis
Kapitel 8 und 9 ihre übrigen Themen übernommen haben; `C01` läuft nicht mehr durch, weil `AAB_geocoding.csv` fehlt.

Beim Lesen der Zeilen fielen Fehler der Bereinigung auf, die jetzt behoben sind: 23 Einträge mit „Frau“, „Witwe“ oder „geb.“
galten nicht als Person, `Ww.` wurde nie erkannt, `-witwe`, `verw.` und `verehel.` fehlten, männliche Titel und Zweitnamen
wurden vom Vornamen überstimmt, und 85 Familiennamen wie Graf oder Ritter wurden zu Adelstiteln. Der Stand änderte sich von 403
auf 427 Frauen, die Adelstitel von 705 auf 620 Zeilen.

## Hochburgen *(Entscheidung Claude)*

`src/hochburgen.py` rechnet Fahrzeuge je 10.000 Einwohner nach dem Gemeindeverzeichnis 1910. Neu ist die Referenz
`data/reference/amtlich/kraftfahrzeuge_1910.csv` aus dem Statistischen Jahrbuch: amtlich 49.941 Fahrzeuge am 1.1.1910, das Buch hat
46.934 (94 %). Die Spanne reicht von 76 % (Berlin mit Brandenburg) bis über 100 %. 28 Orte ab 15.000 Einwohnern haben unter 1 Fahrzeug
je 10.000 Einwohner, zusammen 1,08 Mio. Einwohner. Erfurt, Siegen, Iserlohn und Soest stehen in keiner Zeile der Rohdatei, Halle und Potsdam praktisch nicht.
Für Erfurt ist das im Scan belegt: Auf Seite 518 springen die Nummern von `I M` von 2543 auf 2704 und von 2726 auf 3001, zwischen Kreisen
des Regierungsbezirks Erfurt. Die übrigen Orte der Liste sind nicht einzeln am Scan geprüft. Bundesstaaten werden deshalb amtlich verglichen. Der Kreis fasst gleichnamige Stadt-
und Landkreise zusammen; `Staat_1909` folgt dem Kennzeichen, `hochburgen.wohnstaat` dem Wohnort.

**Abschnittsüberschriften:** Die Spalte `Kreis/Stadt` hält die Überschrift des Buchs fest. In den Abschnitten Charlottenburg, Schöneberg und
Rixdorf nennt das Buch nur Straßen, beim Erfassen wurde daraus 426-mal `Berlin`. `orte.ort_aus_abschnitt` setzt die Überschrift durch.

## Persönlichkeiten *(Entscheidung Claude)*

`src/persoenlichkeiten.py` ersetzt die Einzelabfragen aus `B03` (Pipeline-Schritt 10), die Notebook-Datei bleibt liegen. Berühmt heißt:
Artikel in der deutschen Wikipedia. Die Kategorien „Geboren 1825“ bis „Geboren 1891“ liefern die Kandidaten, das Ergebnis liegt in
`data/reference/wikidata/personen.tsv`, der Abgleich läuft danach ohne Netz.

Der Abgleich ist rein algorithmisch *(Vorgabe des Nutzers)*: keine Handlisten, keine Einzelfallregeln. Fehler aus Stichproben werden
nur in allgemeine Regeln übersetzt. Vorname, Ort, Beruf, Alter, Geschlecht und Seltenheit sind getrennte Belege; `False` schließt aus,
`None` heißt, das Buch schweigt. Stufen: `belegt`, `moeglich`, `mehrdeutig`.

Qualität: Ein Hash der Kennung trennt Entwicklungs- und Prüfteil. Nach dem Einfrieren der Regeln hat ein KI-Agent ohne Kenntnis der
Regeln 60 zufällige Treffer beurteilt: `belegt` 24 von 30 richtig, 2 falsch, `moeglich` 19 von 30, 9 falsch. Die Regeln bleiben danach
unverändert, die Stufe `sicher` wurde wegen dieses Ergebnisses in `belegt` umbenannt. Die Seite zeigt nur `belegt`, mit Hinweis.
Die Grenzen der Regeln (Zeitbezug, Vater und Sohn, beiläufige Orte) erklärt Kapitel 9 zusammen mit RAG; gebaut wird RAG nicht
*(Vorgabe des Nutzers: als Erklärung)*. Wie viele Berühmte fehlen, ist nicht gemessen.

## Foto *(Entscheidung Claude)*

Die Suche ist einfach, Kapitel 10 fragt deshalb, was ein Treffer beweist. `src/foto.py` liest beliebige Schreibweisen (`1A 4980`),
kennt `?` und `*`, zeigt immer alle Treffer und zu jeder Lesung die verwechselbaren Kennzeichen. `fehllesungen` rechnet alle Kennzeichen
durch: 59,1 % der Verlesungen einer Ziffer treffen ein anderes echtes Kennzeichen (58,1 % mit allen statt ähnlichen Ziffern, die
Ähnlichkeit ist also eine unkritische Annahme). Die Fahrzeugart senkt das auf 38,7 %, gleiche Wohnorte auf 21,2 %.

Probe an echten Fotos: Lesungen in `data/reference/fotos/fotos.tsv`, von einem KI-Agenten ohne Kenntnis der Tabelle, eine vom Nutzer. `IP 1035` (1911) führt
über Nummer und Bildtext zu Prinz Heinrich, `*E 268` über Nummer und Bildtext zu den Brennaborwerken (Lesung des Nutzers), `IT` (1910) über den Namen zu `IT-1473`. Sieben Fotos sind keine Messung. Die Bilder liegen
nicht im Repository, der Kurs verlinkt Commons. Die Lizenzangaben sind übernommen, nicht geprüft.

## Öffentliche Seite *(erledigt 26.12.2026)*

Die Seite unter https://sebastianzug.github.io/AutomobilAdressbuch1909/ sucht Kennzeichen weich mit `?` und `*`, verlinkt jeden Treffer
auf die Buchseite im Scan und zeigt alle Einträge als Tabelle (Tabulator). Entwurf und Entscheidungen stehen in
`docs/superpowers/specs/2026-12-24-oeffentliche-seite-design.md`. Die Pipeline hat dafür einen elften Schritt, `src/seite.py`: Er schreibt
die Daten nach `docs/daten/` und Prüffälle, an denen ein Node-Test die JavaScript-Suche (`docs/suche.js`) mit `src/foto.py` vergleicht.
Analysen wie Karte und Frauenanteil bleiben im Kurs. Fotos von Partnern sind noch nicht da; die Seite zeigt nur die verlinkten Fotos aus
`fotos.tsv`.

## Offen

- **Einträge von Hand prüfen:** Mehrfache Kennzeichen (299 Kennzeichen in 622 Zeilen), Zeilen ohne Nummer (374) und Nummern,
  die nicht zu ihrer Buchseite passen (mindestens 113), müssen am Scan geprüft werden. Das Buch ist nach Nummern sortiert,
  PDF-Seite = Buchseite + 10. Betroffen sind die Fahrzeugzahl und die Fotosuche. Das blockiert die Analysekapitel nicht: Von
  den 1.063 offenen Zeilen betreffen nur 8 eine Frau. Korrekturen kommen später als eigene Liste in die Pipeline.
  Dazu gehören 45 inhaltsgleiche Zeilen in 20 Gruppen und die Einträge von Seite 1014, die als Seite 1016 erfasst sind.
- **Lücken im Buch:** Neben Erfurt fehlen ganze Einheiten: Halle (1 Fahrzeug), Potsdam (0 unter `I E`, der einzige Eintrag ist `IK-3480`), im Regierungsbezirk Arnsberg Dortmund-Land (5),
  Gelsenkirchen-Land, Hörde, Siegen, Soest, Brilon, Herne, Hamm und Iserlohn-Stadt (je 0), im Regierungsbezirk Erfurt fast alles außer Mühlhausen-Stadt, Nordhausen und
  Langensalza. Geprüft an Rohdatei und Textebene, am Scan nur Erfurt. Kapitel 1 und 8 nennen bisher nur einen Teil davon. Der Vergleich mit der amtlichen Zählung
  zeigt netto 94 %, aber 3.559 Fehlende und 552 Überzählige; warum einige Gebiete über 100 % liegen, ist ungeklärt.
  `I E` springt im Druck von 4182 auf 7541 (Buchseite 404, am Scan gesehen), das sind 3.358 Nummern und der wahrscheinliche Grund für die 1.773 Fehlenden in Berlin und
  Brandenburg. Ob Potsdam in diesem Bereich lag, ist nicht belegt.
- **Lesefehler in den Nummern:** Auf Buchseite 404 sind 4 von 23 Nummern in der Rohdatei falsch: 4165 als 4161, 4117 als 117, 7541 als 7141, 7543 als 7143. Eine Seite ist keine
  Messung, aber eine Stichprobe von Seiten gegen den Scan ist nötig. Das betrifft die Fotosuche.
- Lizenz der Rohdaten klären: Der Link zu Coding da Vinci im README ist tot (404), die Datenbank liegt beim Verein für
  Computergenealogie.
- Ortsauflösung: `Küstrin-Altst` und `Küstrin-Neustadt` haben keine Gemeinde, ebenso 1.832 weitere Fahrzeuge im Inland. Für die
  Kreisdichte zählt das, vor allem in Elsaß-Lothringen.
- Bilder von Automobilen: Quelle und Rechte sind noch zu klären (Wikimedia Commons, Archive).
- Lizenz und OER-Metadaten des Kurses.
