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

1. Die Quelle: Adressbuch, Kennzeichen 1909, Texterkennung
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
- **Beruf allein macht keine Person.** Einträge ohne Vorname, Titel und Firma bleiben `unklar`, auch wenn ein
  Beruf genannt ist (Kaufmann, Tierarzt, 1.243 Einträge). Eine Regel würde hier mehr raten als wissen.
- **Mehrteilige Adelsprädikate sind eine bekannte Lücke.** Aus „von der Recke“ wird das Prädikat „von“ und der
  Familienname „der Recke“, aus „Wehl, von der“ wird „Wehl der“, weil „von der“ nicht in
  `data/reference/familiennamen/adelspraedikate.csv` steht.

## Offen

- Bilder von Automobilen: Quelle und Rechte sind noch zu klären (Wikimedia Commons, Archive).
- 296 Kennzeichen (616 Zeilen) stehen bei mehreren Einträgen (Halterwechsel, Lese- oder Druckfehler,
  doppelte Einträge). Die Fotosuche muss alle Treffer zeigen.
- Lizenz und OER-Metadaten des Kurses.
