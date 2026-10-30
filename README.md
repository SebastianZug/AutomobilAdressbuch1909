# Automobile Adressbuch 1909 - Datenbereinigung und Analyse

------------------------------

## Ausgangspunkt

### Automobiles Adressbuch 1909

https://codingdavinci.de/de/daten/autobesitzer-1909

### Verzeichnis der Einwohner anhand der Volkszählung 1910

Datengrundlage für die Evaluation des Datensatzes und der Verknüpfung mit Einwohnerdaten ist die Webseite [https://www.gemeindeverzeichnis.de/gem1900/gem1900.htm?gem1900_2.htm](https://www.gemeindeverzeichnis.de/gem1900/gem1900.htm?gem1900_2.htm).

|    | Staatsform   | Land    | Provinzart   | Provinz    | Bezirksart       | Bezirk     | Kreisart   | Kreisname   | Gemeindeart   | Gemeindename               |   Einwohner 1910 |   Zusatz |
|---:|:-------------|:--------|:-------------|:-----------|:-----------------|:-----------|:-----------|:------------|:--------------|:---------------------------|-----------------:|---------:|
|  0 | Königreich   | Preußen | Provinz      | Ostpreußen | Regierungsbezirk | Allenstein | Landkreis  | Allenstein  | Landgemeinde  | Abstich                    |              451 |      nan |
|  1 | Königreich   | Preußen | Provinz      | Ostpreußen | Regierungsbezirk | Allenstein | Stadtkreis | Allenstein  | Stadt         | Allenstein                 |            33077 |      nan |
|  2 | Königreich   | Preußen | Provinz      | Ostpreußen | Regierungsbezirk | Allenstein | Landkreis  | Allenstein  | Gutsbezirk    | Allenstein, Schloßfreiheit |              101 |      nan |

Die zugehörige Datei findet sich `Gemeindeverzeichnis1910 mit EW.xlsx` im Ordner `data` des Projektes.

> Vielen Dank an Herrn Ulli Schubert (info@ulischubert.de) für die Bereitstellung der Daten!

------------------------------

## Datensatz-Übersicht

| Kennzahl | Wert |
|----------|------|
| Anzahl Datensätze | ~45.455 |
| Zeitraum | 1909 |
| Geografische Abdeckung | Deutsches Kaiserreich (inkl. Gebiete in heutigem Polen, Frankreich, Belgien) |
| Identifizierte männliche Halter | 29.659 |
| Identifizierte weibliche Halter | 271 |
| Geschlecht unbekannt | ~15.500 |

### Fahrzeugtypen im Datensatz

| Kürzel | Bedeutung | Beschreibung |
|--------|-----------|--------------|
| Lxw. | Luxuswagen | Personenkraftwagen der gehobenen Klasse |
| KrR. | Kraftrad | Motorrad |
| KrW. | Kraftwagen | Allgemeiner Kraftwagen/Automobil |
| GW. | Geschäftswagen | Nutzfahrzeug für gewerbliche Zwecke |
| LW. | Lastwagen | Lastkraftwagen |
| ? | ? | *weitere Typen zu dokumentieren* |

### Top 5 Städte nach Fahrzeuganzahl

| Stadt | Anzahl Fahrzeuge |
|-------|------------------|
| Berlin | 2.752 |
| München | 1.419 |
| Hamburg | 776 |
| Dresden | 631 |
| Köln | 605 |

### Top 5 Berufsgruppen

| Beruf | Anzahl |
|-------|--------|
| Kaufmann | 6.428 |
| Fabrikant | 1.635 |
| praktischer Arzt | 1.282 |
| Mechaniker | 1.179 |
| Fahrradhändler | 1.050 |

------------------------------

## Installation der Entwicklungsumgebung

```bash
# Mit pipenv
pipenv install
pipenv shell

# Jupyter starten
jupyter lab
```

**Abhängigkeiten:** pandas, openpyxl, gender-guesser, wikipedia, papermill, jupyterlab

------------------------------

## Projektstruktur

```
Automobile1909/
├── config.yaml                     # Zentrale Konfiguration
├── src/                            # Python-Module
│   ├── __init__.py
│   ├── config_loader.py            # Config-Loader für Notebooks
│   ├── fahrzeuge.py                # Eine Zeile je Fahrzeug: Bereiche und Mengen ausrollen (erklärt in A01)
│   ├── titel.py                    # Titel aus den Namensspalten lösen (erklärt in A02)
│   ├── haltertyp.py                # Person, Firma, Gemeinschaft oder Institution (erklärt in A02)
│   ├── namen.py                    # Vornamen mit Konfidenz, Familiennamen (erklärt in A02)
│   ├── geschlecht.py               # Geschlecht aus Titel, Familienstand, Beruf, Vorname (erklärt in A02)
│   ├── orte.py                     # Pipeline-Schritt Orte (erklärt in A03a)
│   ├── gov.py                      # Abgleich mit dem Geschichtlichen Ortsverzeichnis GOV (erklärt in A03b)
│   ├── heute.py                    # Heutige Gemeinde per Punkt-in-Fläche: VG250, GISCO LAU, OSM (erklärt in A03c)
│   └── orte_sequencer.py           # Ortsnamen-Ähnlichkeitsanalyse (optional)
├── tests/                          # pytest, z.B. tests/test_orte.py
├── data/
│   ├── raw/                        # Rohdaten (unveränderlich)
│   │   ├── 1417-7835.pdf           # Scan des Originalbuchs (Digitale Bibliothek Braunschweig)
│   │   ├── AutomobilAdressBuch1909.csv
│   │   ├── Einwohner1905.csv
│   │   └── Gemeindeverzeichnis1910 mit EW.xlsx
│   ├── cache/gov/gov_cache.jsonl.gz # Antworten der GOV-SOAP-API (gepackt, im Repo; Notebooks laufen offline)
│   ├── cache/grenzen/              # Gemeindegrenzen VG250, GISCO LAU/CNTR, OSM Kaliningrad (~170 MB, nicht im Repo, werden bei Bedarf geladen)
│   ├── reference/
│   │   ├── kennzeichen/kennzeichen_1909.csv  # Kennzeichen -> Staat/Provinz/Bezirk, Seitenbereiche
│   │   ├── gov/gv1910_gov.csv      # Gemeindeverzeichnis 1910 -> GOV-ID, Koordinaten, Wikidata
│   │   ├── gov/positionen_korrektur.csv # falsche GOV-Positionen ohne Regel (Stadtkreis Berlin)
│   │   └── heute/orte_heute.csv    # Ortspunkt -> heutige Gemeinde, ARS, LAU-ID, Kreis, Land, Staat
│   ├── processed/                  # Zwischen-Ergebnisse
│   │   ├── AAB_cleaned.csv
│   │   ├── AAB_haltertyp_preprocessed.csv
│   │   ├── AAB_vornamen_preprocessed.csv
│   │   ├── AAB_geschlecht_preprocessed.csv
│   │   ├── AAB_familiennamen_preprocessed.csv
│   │   ├── AAB_orte_preprocessed.csv
│   │   ├── AAB_gov.csv             # Orte mit GOV-ID, Gemeinde 1910, Koordinaten, Wikidata
│   │   └── AAB_heute.csv           # heutige Gemeinde je Eintrag
│   └── final/                      # Finale Ausgabe
│       └── AAB_final.csv
├── kurs/                           # LiaScript-Kurs, Einstieg: kurs/README.md
├── notebooks/
│   ├── A_PreprocessData/           # Datenbereinigung
│   │   ├── A01_Zeile_und_Fahrzeug.ipynb
│   │   ├── A02_Wer_war_der_Halter.ipynb
│   │   ├── A03a_Ortsnamen_zuordnen.ipynb, A03b_Orte_im_GOV.ipynb, A03c_Heutige_Gemeinde.ipynb
│   │   ├── A09_preprocess_Berufe.ipynb
│   │   └── A10_aggregate_AlleDaten.ipynb
│   ├── B_AggregateFeatures/        # Geschlecht, Wikidata
│   └── C_Analyse/                  # Analysen
└── README.md
```

------------------------------

## Projektfortschritt

### Phase 1: Fehlerprüfung im Datensatz

- [x] Evaluation der Ortsnamen (Check mit Wikipedia)
- [x] Evaluation der Kommunalen Zuordnungen (Analyse von Dopplungen im Datensatz)
- [x] Applikation von `gender_guesser`

### Phase 2: Ergänzung der Daten

- [x] Vereinheitlichung der Namensgebung der Fahrzeughalter, insb. Eliminierung von Abkürzungen
- [ ] Vereinheitlichung der Berufsbezeichnungen
- [x] Ergänzung der heutigen Gemeinde für alle Orte mit Koordinaten, auch in Polen, Frankreich, Russland, Litauen, Dänemark (`src/heute.py`)
- [x] Evaluation des Geschlechtes des Fahrzeughalters (python paket `gender_guesser`)
- [ ] Ergänzung von Wikipedialinks sofern vorhanden

### Phase 3: Analyse zur Beantwortung der Forschungsfragen

- [x] Lassen sich räumliche Besonderheiten bei der PKW-Dichte im Jahr 1909 feststellen?
    + Welche Orte waren "Vorreiter" in Sachen Automobilität?
    + Gab es Provinzen mit einer höheren Fahrzeugdichte?
- [ ] In welche Kategorien lassen sich die Fahrzeughalter einteilen? (Clusteranalyse)

### Phase 4: Implementierung eines Dashboards / Website

- [ ] Datenexport für Web (JSON/GeoJSON)
- [ ] Suchbare Website auf GitHub Pages
- [ ] Interaktive Kartenvisualisierung

------------------------------

## Bekannte Datenqualitätsprobleme

### 1. Inkonsistente Kreis-/Bezirkszuordnungen

**Problem:** 407 Ortsnamen sind mehreren unterschiedlichen Kreisen/Bezirken zugeordnet.

| Beispiel | Zuordnungen |
|----------|-------------|
| Zwickau | "Kreishauptmanschaft Zwickau", "Kreishauptmannschaft Zwickau", "Kreishauptmannschaft Dresden" |
| Altenburg | "Stadt Altenburg", "Provinz Oberhessen", "Reg.-Bez. Merseburg" |

**Ursachen:**
- Schreibfehler im Original ("Kreishauptmanschaft" vs. "Kreishauptmannschaft")
- Gleichnamige Orte in verschiedenen Regionen
- Fehlerhafte Zuordnungen bei der Digitalisierung

**TODO:** Mapping-Tabelle erstellen, Schreibfehler korrigieren

### 2. Duplikate beim Einwohner-Merge

**Problem:** Join von 45.455 Fahrzeugdatensätzen mit Einwohnerdaten erzeugt 89.432 Zeilen.

**Ursache:** Mehrere Gemeinden mit gleichem Namen im Gemeindeverzeichnis (z.B. "Arnstadt" als Stadt und als Waldbezirk).

**TODO:** Join-Strategie verbessern - zusätzliche Schlüssel wie Kreis + Gemeinde nutzen

### 3. Abkürzungen in Berufsbezeichnungen

**Beispiele:**
- "pr. Arzt" → "praktischer Arzt"
- "Molk.-Techniker" → "Molkerei-Techniker"
- "Kfm." → "Kaufmann"

**TODO:** Abkürzungswörterbuch erstellen und anwenden

### 4. Fehlende Vornamen

Ca. 915 Datensätze enthalten noch abgekürzte Vornamen (z.B. "Wilh.", "Frz.").
Einige Einträge sind Firmen ohne Personennamen.

### 5. Mehrfachhalter (eine Person, mehrere Fahrzeuge)

**Problem:** Einige Personen besaßen mehrere Fahrzeuge und erscheinen daher mehrfach im Datensatz.

**Auswirkung:**
- Verzerrung bei der Zählung "Anzahl Fahrzeughalter" vs. "Anzahl Fahrzeuge"
- Bei Analysen muss unterschieden werden: Zählen wir Personen oder Fahrzeuge?

**Beispiele:** *zu ermitteln*

**TODO:**
- Identifikation von Mehrfachhaltern anhand von Name + Wohnort + Adresse
- Neues Feld `halter_id` zur eindeutigen Personenidentifikation
- Statistik: Wie viele Personen besaßen mehr als ein Fahrzeug?

### 6. Gemeinschaftliche Fahrzeugzulassungen

**Problem:** 78 Fahrzeuge sind auf mehrere Personen gemeinsam zugelassen (z.B. "Müller und Schmidt", "Gebr. Meyer").

**Erkennungsmerkmale im Datensatz:**
- "und" oder "&" im Namen
- "Gebr." (Gebrüder)
- Firmeneinträge mit mehreren Inhabern

**TODO:** Diese Fälle gesondert kennzeichnen und bei Personenzählungen berücksichtigen

------------------------------

## Offene Aufgaben / Ideen

### Datenanreicherung

| Aufgabe | Priorität | Beschreibung |
|---------|-----------|--------------|
| **Geokoordinaten ergänzen** | erledigt | Über GOV (`src/gov.py`, Schritt 6): Koordinaten, GOV-ID und Gemeinde 1910 für alle Wohnorte. Gemittelte GOV-Lagen (Ulm lag bei Lonsee) werden durch die gleichnamige Siedlung ersetzt, Einzelfälle über `positionen_korrektur.csv`. Spalten `Lat`, `Lon`, `Ort_Wikidata` in AAB_final ersetzen das frühere Geocoding über Wikidata/Nominatim (B02, stillgelegt, siehe Git-Historie) |
| **Heutige Ortsnamen** | erledigt | Punkt-in-Fläche (`src/heute.py`, Schritt 7): Deutschland mit VG250 (BKG), übriges Europa mit LAU 2024 (Eurostat/GISCO, © EuroGeographics), Gebiet Kaliningrad mit OpenStreetMap (ODbL). Spalten `Gemeinde_heute`, `ARS_heute`, `LAU_ID`, `Kreis_heute`, `Land_heute`, `Staat_heute` |
| **Wikidata-IDs** | teilweise | Aus den externen Verweisen im GOV, soweit dort vorhanden |
| **Berufsklassifikation** | Mittel | Berufe in Kategorien einteilen (Handwerk, Handel, Medizin, Adel, ...) |
| **Adelstitel extrahieren** | Niedrig | "v.", "von", "Freiherr", "Graf" etc. als eigenes Feld |

### Analysen

| Analyse | Beschreibung |
|---------|--------------|
| **Regionale Clusteranalyse** | Welche Regionen haben ähnliche Halterprofile? |
| **Soziale Netzwerkanalyse** | Gibt es Verbindungen zwischen Haltern (gleiche Adresse, Firma)? |
| **Zeitliche Einordnung** | Vergleich mit späteren Adressbüchern (falls verfügbar) |
| **Wirtschaftskorrelation** | Zusammenhang Fahrzeugdichte ↔ Industrialisierungsgrad |

### Für die GitHub Pages Website

| Feature | Technologie | Beschreibung |
|---------|-------------|--------------|
| **Volltextsuche** | Lunr.js | Clientseitige Suche über Namen, Orte, Berufe |
| **Interaktive Karte** | Leaflet.js | Fahrzeugdichte visualisieren, ggf. mit historischer Karte |
| **Filterbare Tabelle** | DataTables | Nach Ort, Beruf, Fahrzeugtyp, Geschlecht filtern |
| **Statistik-Dashboard** | Chart.js | Visualisierung der Top-Städte, Berufsverteilung |
| **Detailansicht** | - | Einzelansicht pro Halter mit Quellenangabe (Seitenzahl) |
| **Export** | - | CSV/JSON-Download der gefilterten Daten |

### Vorgeschlagenes Datenformat für Website (JSON)

```json
{
  "id": "17091280",
  "familienname": "Trautmann",
  "vorname": "Robert",
  "geschlecht": "männlich",
  "beruf": "Privatmann",
  "beruf_kategorie": "Privatier",
  "wohnort": "Arnstadt",
  "wohnort_heute": "Arnstadt",
  "koordinaten": [50.8333, 10.9500],
  "adresse": "Lindenallee 11",
  "kennzeichen": "S S",
  "nummer": "80",
  "fahrzeugtyp": "Lxw.",
  "fahrzeugtyp_lang": "Luxuswagen",
  "kreis": "Arnstadt",
  "quelle_seite": 103,
  "wikidata_ort": "Q16062"
}
```

------------------------------

## Datenverarbeitungsprozess

### Preprocessing-Pipeline

| Schritt | Umsetzung | Output |
|---------|-----------|--------|
| 1 | `src/fahrzeuge.py` (erklärt in A01) | AAB_reindexed.csv |
| 2 | `src/titel.py` (erklärt in A02) | AAB_titel_preprocessed.csv |
| 3 | `src/haltertyp.py` (erklärt in A02) | AAB_haltertyp_preprocessed.csv |
| 4 | `src/namen.py` (erklärt in A02) | AAB_vornamen_preprocessed.csv, AAB_familiennamen_preprocessed.csv |
| 5 | `src/orte.py` (erklärt in A03a) | AAB_orte_preprocessed.csv |
| 6 | `src/gov.py` (erklärt in A03b) | AAB_gov.csv |
| 7 | `src/heute.py` (erklärt in A03c) | AAB_heute.csv |
| 8 | `A09_preprocess_Berufe.ipynb` | Berufe_Korrekturen.csv |
| 9 | `A10_aggregate_AlleDaten.ipynb` | AAB_final.csv |
| 10 | `src/geschlecht.py` (erklärt in A02) | ergänzt AAB_final.csv |
| 11 | `B03_wikidata_halter_abgleich.ipynb` | AAB_wikidata_matches.csv |

**Pipeline ausführen:** `pipenv run python run_pipeline.py`

### Optionale Werkzeuge

#### Ortsnamen-Sequenzer

Der Sequenzer findet ähnliche Ortsnamen innerhalb desselben Kreises, die möglicherweise Schreibfehler oder OCR-Fehler sind. Diese Analyse ist **nicht Teil der regulären Pipeline** und muss bei Bedarf separat ausgeführt werden.

```bash
# Sequenzer-Analyse ausführen
python src/orte_sequencer.py

# Mit strengerem Schwellenwert (Standard: 0.85)
python src/orte_sequencer.py --threshold 0.9

# Nur Vorschau ohne Speichern
python src/orte_sequencer.py --dry-run
```

**Hinweis:** Die Analyse ist rechenintensiv (O(n²)) und kann mehrere Minuten dauern. Das Ergebnis wird in `data/reference/orte/sequencer_analyse.csv` gespeichert und kann dann in `notebooks/A_PreprocessData/A00_review_Ortskorrekturen.ipynb` manuell geprüft werden.

**TODO: Manuelle Prüfung der Ortsliste**
- [ ] Die Datei `data/reference/orte/sequencer_analyse.csv` manuell durchgehen
- [ ] Für jeden Eintrag entscheiden: Ist dies ein echter Schreibfehler oder ein legitimer unterschiedlicher Ort?
- [ ] Spalte `korrektur_bestaetigt` auf `ja` oder `nein` setzen
- [ ] Bestätigte Korrekturen in die Pipeline übernehmen

### Extrahierte Felder in der Pipeline

**Aus Haltertyp (Schritt 2):**
- `Haltertyp` - Klassifikation: person, firma, gemeinschaftlich, institution, unklar
- `Haltertyp_Grund` - Begründung der Klassifikation

**Aus Vornamen (Schritt 3):**
- `Vorname` - Bereinigter Vorname (Abkürzungen aufgelöst)
- `Vorname_Original` - Originalwert zur Nachvollziehbarkeit
- `Vorname_Konfidenz` - Konfidenz: sicher, wahrscheinlich, unsicher, nicht_aufgeloest
- `Vorname_Generation` - jr./sen. falls im Vornamen

**Aus Geschlecht (Schritt 4):**
- `Geschlecht` - male, female, mostly_male, mostly_female, andy, unknown, nicht_anwendbar
- `Geschlecht_Quelle` - Ob bereinigter oder original Vorname verwendet wurde

**Aus Familiennamen (Schritt 5):**
- `Familienname` - Bereinigter Familienname
- `Familienname_Original` - Originalwert
- `Titel_Akademisch` - Dr. med., Prof., etc.
- `Titel_Adel` - Graf, Freiherr, Prinz, etc.
- `Adelspraedikat` - v., von, zu, etc.
- `Generation` - jr./sen. falls im Familiennamen
- `Familienstand` - Wwe. (Witwe)
- `Hoheitliche_Anrede` - S. K. Hoh., etc.

### Weitere geplante Schritte

| Schritt | Beschreibung | Status |
|---------|--------------|--------|
| 8 | Ergänzung Geokoordinaten | TODO |
| 9 | Berufsbezeichnungen standardisieren | TODO |
| 10 | Export für Website (JSON/GeoJSON) | TODO |

------------------------------

## Lizenz

Die Originaldaten stammen vom Coding da Vinci Hackathon und unterliegen den dort angegebenen Lizenzbedingungen.

## Mitwirkende

- Datenbereitstellung Gemeindeverzeichnis: Ulli Schubert
- Originaldaten: Coding da Vinci / Autobesitzer 1909
