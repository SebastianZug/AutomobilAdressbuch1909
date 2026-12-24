# Öffentliche Seite: Kennzeichen vom Foto nachschlagen

Stand 24.12.2026. Gehört zum Lernprojekt ([Plan](2026-10-30-lernprojekt-design.md)), ist dort der Abschluss.

## Wozu

Wer ein altes Foto mit einem Kennzeichen vor sich hat, soll nachschlagen können, wem das Fahrzeug 1909 laut Buch gehörte, und
selbst prüfen können, wie sicher das ist. Kennzeichen auf Fotos sind oft falsch oder nur teilweise lesbar, deshalb ist die Suche
weich und kennt Platzhalter *(Nutzer)*. Familienforscher sollen ohne Foto über Name und Ort suchen können *(Vorschlag Claude,
bestätigt)*.

## Ziele

- Kennzeichensuche oben auf der Seite, Tabelle aller Einträge darunter *(bestätigt)*.
- Jeder Treffer verlinkt die Buchseite im Scan, damit man die Erfassung selbst prüfen kann *(Nutzer)*.
- Wikipedia-Links nur für die Stufe `belegt`, mit Hinweis, wie die Zuordnung entsteht *(Plan vom 01.11.)*.
- Platz für Fotos, gefüllt aus `data/reference/fotos/fotos.tsv`. Bildmaterial von Partnern kann später dazukommen *(Nutzer)*.
- Verweis auf den Kurs, auf `docs/spalten.md`, `docs/ergaenzungen.md` und auf die Lücken im Buch *(bestätigt)*.

## Nicht-Ziele

- Keine Bilderkennung auf der Seite *(Nutzer)*.
- Keine Analysen (Karte der Hochburgen, Frauenanteil); die bleiben im Kurs *(Nutzer)*.
- Kein Server, kein Login, keine Eingaben, die gespeichert werden *(Plan)*.
- Keine Bilder im Repository; Fotos werden auf Commons oder bei Partnern verlinkt *(Plan)*.

## Was die Seite falsch machen würde, auch wenn sie technisch läuft

- Ein Treffer wirkt wie ein Beleg. Der Hinweis „Ein Treffer ist kein Beleg“ steht deshalb bei jedem Ergebnis, nicht nur im Kleingedruckten:
  59 % der Verlesungen einer Ziffer treffen ein anderes echtes Kennzeichen (Kapitel 10).
- Ein leeres Ergebnis wirkt wie „gab es nicht“. Bei keinem Treffer nennt die Seite die Lücken im Buch (Erfurt, Halle, Potsdam,
  Teile von Arnsberg, `I E` ab 4183) und den Fall „Zeile ohne Nummer im Buch“.
- Die JavaScript-Suche liefert etwas anderes als `src/foto.py`. Das verhindert der Test unten.

## Ansätze

1. **Suchlogik in JavaScript nachbauen, Test gegen Python** *(gewählt)*: Antwort ohne Wartezeit, Logik doppelt, aber durch Prüffälle
   aus Python gebunden.
2. Python im Browser (Pyodide): Logik nur einmal, aber 20–30 MB Download und Sekunden bis zur ersten Suche. Zu träge für den Zweck.
3. Alles vorher berechnen: scheitert an Platzhaltern (`I? 49*`).

Tabelle: **Tabulator 6** *(gewählt)* statt DataTables 2. Kein jQuery, Spaltenfilter und Download eingebaut, zeichnet nur sichtbare
Zeilen. DataTables 1.13 der alten Seite ist veraltet.

## Aufbau

```
 ┌ Automobil-Adressbuch 1909 ─────────────────────────────── Kurs · Daten · Quelle ┐
 │ Kennzeichen vom Foto: [_________]  Fahrzeug: egal/Kraftrad/Wagen/Lastwagen        │
 │ 3 Treffer, 2 Halter                                                               │
 │   IP-1035  Heinrich, Prinz von Preußen  Kiel  Lxw.  [Buchseite 529 ↗] [Wikipedia] │
 │ Könnte auch sein (ein Zeichen anders):  IP-1036 …  IP-1085 …                      │
 │ ⚠ Ein Treffer ist kein Beleg …                                                    │
 ├───────────────────────────────────────────────────────────────────────────────────┤
 │ Alle Einträge   Suche: [______]  Filter: Staat ▾  Haltertyp ▾  Fahrzeugart ▾       │
 │ Kennzeichen | Name | Vorname | Beruf | Wohnort | heutige Gemeinde | Art | Seite    │
 └───────────────────────────────────────────────────────────────────────────────────┘
```

### Kennzeichensuche

Verhält sich wie `foto.auskunft` (Kapitel 10):

- Eingabe vereinheitlichen wie `foto.lesen`: `IA 4980`, `ia-4980`, `1A4980` sind gleich; 1, `|` und 0 im Bezirk werden I und O.
- `?` ein unlesbares Zeichen, `*` beliebiger Rest, im Bezirk wie in der Nummer.
- Urteil: unbekannter Bezirk, kein Treffer, ein Halter, mehrere Halter. Gezählt werden Halter, nicht Zeilen.
- Fahrzeugart optional (Kraftrad, Wagen, Lastwagen). Widersprechende Treffer werden markiert, nicht entfernt (`art_passt`).
- „Könnte auch sein“: die Varianten aus `foto.varianten` mit den ähnlichen Ziffern `AEHNLICH` und einem I mehr oder weniger im Bezirk.
- Bezirksname aus `data/reference/kennzeichen/kennzeichen_1909.csv` anzeigen (z. B. „IP – Provinz Schleswig-Holstein“).
- Zeilen ohne Nummer (`Kfz_Nummer == "-"`) werden nicht gefunden, wie in Python.

### Treffer

Kennzeichen, Name mit Titel, Beruf, Wohnort, heutige Gemeinde, Fahrzeugart, Buchseite als Link, Wikipedia-Link bei `belegt`
(aus `data/processed/AAB_persoenlichkeiten.csv`, Spalten `Stufe`, `artikel`, `qid`, über `idx`).

Fotos *(Entscheidung Claude)*: Viele Lesungen in `fotos.tsv` enthalten Platzhalter (`IT *` passt auf jeden IT-Eintrag). Ein Foto
hängt deshalb nur an Zeilen, bei denen beide Wege übereinstimmen, Kennzeichen und Name aus dem Bildtext (`foto.gegenprobe`, in
Python vorberechnet, `fotos.json` enthält die `idx`). Zusätzlich zeigt die Suche einen Block „Fotos mit dieser Lesung“, wenn die
Eingabe auf die Lesung eines Fotos passt, ohne es einer Zeile zuzuschreiben. `nach_namen` wird nicht nach JavaScript übertragen.

Scan-Link *(Nutzer hat die Adresse geliefert)*:

```
https://leopard.tu-braunschweig.de/rsc/viewer/dbbs_derivate_00034530/1417-7835.pdf?page={PDF-Seite}
```

PDF-Seite = Buchseite + 10, laut Projekt durchgängig; an einigen Seiten vorn, in der Mitte und hinten gegen
`data/raw/1417-7835.pdf` prüfen (Textebene: steht die Buchseitenzahl auf der PDF-Seite?). Leopard verlangt beim ersten Aufruf eine
Bot-Prüfung im Browser, für Menschen kein Hindernis.

### Tabelle

Etwa 12–15 Spalten aus `AAB_final.csv`, Vorschlag: Kennzeichen, Familienname, Vorname, Titel (zusammengesetzt), Beruf, Berufsgruppe,
Firma, Wohnort, Adresse, Gemeinde heute, Staat 1909, Haltertyp, Fahrzeugart, Seite. Filter je Spalte für Staat, Haltertyp,
Fahrzeugart. Die Suche nach Name und Ort ist die Freitextsuche und die Spaltenfilter der Tabelle, keine eigene weiche Namenssuche
*(Entscheidung Claude)*; Ort heißt Wohnort laut Buch und heutige Gemeinde, beide Spalten sind in der Tabelle. Download der angezeigten Zeilen als CSV, dazu ein Link auf die vollständige `AAB_final.csv` im Repository.

## Daten für die Seite

Neuer Pipeline-Schritt `src/seite.py` (Schritt 11, nach den Persönlichkeiten) schreibt nach `docs/`:

- `docs/daten/eintraege.json` (oder TSV): schlanker Auszug, nur die Spalten der Tabelle plus `Kfz_Kennzeichen_Normalisiert`,
  `Kfz_Nummer`, `Fzg_Typ`, Wikipedia-Artikel und QID für `belegt`. Ziel unter 10 MB unkomprimiert; GitHub Pages liefert gzip.
- `docs/daten/bezirke.json`: Bezirk → Bezeichnung im Buch.
- `docs/daten/fotos.json`: aus `fotos.tsv`.
- `docs/daten/pruefe_suche.json`: Prüffälle, siehe Test.

Die alte `docs/data.tsv` entfällt. Die Seite lädt nur Dateien aus `docs/`, Bibliotheken von einem CDN mit fester Version.

## Test gegen Python

`src/seite.py` erzeugt Prüffälle: Eingabe (+ Fahrzeugart) → Urteil, Menge der Treffer-`idx`, Menge der Varianten-`idx`. Auswahl:
alle Lesungen aus `fotos.tsv`, Fälle aus `tests/test_foto.py`, Platzhalter in Bezirk und Nummer, unbekannter Bezirk, Schreibvarianten
(`1A4980`), dazu eine feste Zufallsstichprobe von Kennzeichen. Ein Node-Test (`node --test`, Node 20 ist installiert) lädt die
JavaScript-Suche ohne Browser und vergleicht. Ein pytest ruft den Node-Test auf, damit `pytest` allein genügt; fehlt Node, wird er
übersprungen und sagt das.

Dafür liegt die Suchlogik in einer eigenen Datei (`docs/suche.js`) ohne Bezug auf die Seite.

## Rahmen

- Statisch auf GitHub Pages aus `main/docs` (Repository `SebastianZug/AutomobilAdressbuch1909`, heute live mit der alten Seite unter
  https://sebastianzug.github.io/AutomobilAdressbuch1909/). Auf `main` liegt nur der erste Commit, `lernprojekt` ist nie gepusht.
- **Der Plan reicht bis zur Veröffentlichung** *(Nutzer, 24.12.2026)*: `lernprojekt` pushen, Pull Request nach `main`, zusammenführen,
  danach die live geschaltete Seite prüfen (Suche, Scan-Link, Tabelle, Links). Damit wird der ganze Kurs mit Notebooks und Daten
  öffentlich. Alle Links zeigen auf `main`.
- Sprache der Seite Deutsch. Lesbar auf dem Handy, die Suche zuerst.
- Daten aus dem Buch sind gemeinfrei; die Lizenz der Erfassung durch CompGen ist ungeklärt. Die Seite nennt die Quelle und die
  Erfassung, wie die alte Seite. Commons-Lizenzen werden aus `fotos.tsv` übernommen, nicht geprüft.

## Dem Bauenden überlassen

- Genaue Spaltenauswahl und Reihenfolge der Tabelle, JSON oder TSV.
- Gestaltung, solange schlicht und ohne Build-Werkzeug (kein npm-Bundle nötig).
- Ob die Startadresse einen Suchparameter versteht (`?k=IP1035`), damit man Ergebnisse verlinken kann; wäre nützlich.
