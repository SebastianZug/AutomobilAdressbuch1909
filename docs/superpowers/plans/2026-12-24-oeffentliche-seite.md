# Öffentliche Seite Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Eine statische Seite in `docs/`, auf der man ein Kennzeichen vom Foto weich (mit `?` und `*`) nachschlägt, jeden Treffer am Scan prüfen kann und alle Einträge als Tabelle durchsucht; veröffentlicht über GitHub Pages.

**Architecture:** Pipeline-Schritt 11 (`src/seite.py`) schreibt einen schlanken Datenauszug und Prüffälle nach `docs/daten/`. Die Suchlogik von `src/foto.py` wird in `docs/suche.js` (ohne DOM) nach JavaScript übertragen; ein Node-Test vergleicht sie mit den Prüffällen aus Python. `docs/index.html` + `docs/seite.js` bauen die Oberfläche, die Tabelle ist Tabulator 6.

**Tech Stack:** Python 3.12 + pandas (Projekt-venv), Node 20 (`node --test`), Tabulator 6 per CDN, kein Build-Werkzeug.

**Spec:** `docs/superpowers/specs/2026-12-24-oeffentliche-seite-design.md`

## Global Constraints

- Python nur über `~/.local/share/virtualenvs/Automobile1909-Py9GCjmz/bin/python` (Abkürzung unten: `$PY`). Keine neuen Python-Pakete, kein `pipenv install`.
- Kein npm, kein Bundler. JavaScript läuft unverändert im Browser und in Node 20.
- Die Seite lädt nur Dateien aus `docs/` und Tabulator von einem CDN mit fester Version.
- Texte aus den Daten nur per `textContent` bzw. Tabulator-Formatter ohne HTML einsetzen, nie per `innerHTML` (Namen enthalten `&`, `<` kommt in Rohdaten vor).
- Scan-Link: `https://leopard.tu-braunschweig.de/rsc/viewer/dbbs_derivate_00034530/1417-7835.pdf?page={Seite + 10}` (Abstand an Buchseiten 1, 103, 355, 529, 800, 1014, 1100, 1205 gegen die Textebene geprüft; Seiten im Buch 1–1210).
- Wikipedia-Link nur bei `Stufe == "belegt"` aus `data/processed/AAB_persoenlichkeiten.csv`: `https://de.wikipedia.org/wiki/{artikel, Leerzeichen → _}`.
- Hinweis bei jedem Ergebnis, wörtlich: „Ein Treffer ist kein Beleg. 59 % der Verlesungen einer Ziffer treffen ein anderes echtes Kennzeichen. Vergleiche Ort, Zeit, Fahrzeugart und Bildtext des Fotos.“
- Hinweis bei keinem Treffer, wörtlich: „Kein Eintrag gefunden. Das heißt nicht, dass es das Fahrzeug nicht gab: Dem Buch fehlen ganze Gebiete, darunter Erfurt, Halle, Potsdam, Teile des Regierungsbezirks Arnsberg und in Brandenburg (I E) die Nummern 4183 bis 7540. 374 Einträge stehen ohne Nummer im Buch und sind über das Kennzeichen nicht zu finden.“
- Links zeigen auf `main`: Kurs `https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/README.md`, Dateien `https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/<pfad>`.
- Sprache der Seite Deutsch; auf dem Handy benutzbar, die Suche zuerst.

## Review Focus

- Eingabe ohne erkennbare Nummer (`IA`, `xyz`, `IA (4980)`): Meldung „Kein Kennzeichen erkannt“ statt Absturz oder leerer Liste → Prüffälle mit `fehler: true` in Task 1, Node-Test in Task 2.
- Sehr breite Suche (`IT *`, `I? *`): Seite bleibt bedienbar, zeigt Anzahl und höchstens 200 Treffer mit Hinweis „Bitte genauer eingeben“ → Prüffall `IT *` in Task 1, Smoke-Test in Task 3.
- Regex-Sonderzeichen in der Eingabe werden nicht als Muster ausgeführt (`I+ 49`) → Prüffall in Task 1.
- Direktlink `?k=IP%201035&art=Wagen` füllt das Formular und sucht sofort → Smoke-Test in Task 3.
- Foto mit Platzhalter-Lesung (`IT *`) hängt nur am Halter, den der Bildtext nennt, nicht an allen IT-Zeilen → Test `test_foto_zeilen_braucht_beide_wege` in Task 1.

---

### Task 1: Datenauszug und Prüffälle (`src/seite.py`, Pipeline-Schritt 11)

**Files:**
- Create: `src/seite.py`, `tests/test_seite.py`
- Modify: `run_pipeline.py` (Schritt 11 nach Schritt 10), `config.yaml` (neue Pfade unter `paths.docs`), `.gitignore` nicht nötig
- Output: `docs/daten/eintraege.json`, `docs/daten/bezirke.json`, `docs/daten/fotos.json`, `docs/daten/pruefe_suche.json`
- Delete: `docs/data.tsv`

**Interfaces:**
- Consumes: `foto.lesen`, `foto._muster`, `foto.auskunft`, `foto.nach_namen`, `foto.gebiete_laden`, `foto.Auskunft` (Felder `lesung, gebiet, urteil, treffer, aehnlich`), `config_loader.get_path`, `get_csv_settings`.
- Produces (für Task 2 und 3), alle JSON UTF-8, `ensure_ascii=False`:
  - `eintraege.json`: `{"spalten": [...], "zeilen": [[...], ...]}`; Spalten in dieser Reihenfolge: `idx` (int), `kennzeichen` (`Kfz_Kennzeichen`), `schluessel` (`Kfz_Kennzeichen_Normalisiert` ohne Leerzeichen), `nummer` (`Kfz_Nummer`), `halter` (int, gleiche Zahl = gleiche Kombination `Familienname_Original|Vorname_Original`), `familienname`, `vorname`, `titel`, `beruf` (`Beruf_Stand`), `berufsgruppe`, `firma`, `wohnort`, `adresse`, `gemeinde_heute`, `staat_1909`, `haltertyp`, `fzg_typ`, `seite` (int), `artikel` (leer, wenn nicht `belegt`), `qid`.
  - `bezirke.json`: `{"IA": "Berlin", ...}` = `foto.gebiete_laden(...)`.
  - `fotos.json`: Liste von `{"titel","jahr","lesung","art","seite","urheber","lizenz","sicherheit","anmerkung","idx": [int]}`; `seite` ist die Commons-URL aus `fotos.tsv`.
  - `pruefe_suche.json`: Liste von `{"eingabe": str, "fahrzeugart": str|null, "fehler": bool, "lesung": [bezirk, nummer], "gebiet": str|null, "urteil": str, "treffer": [idx sortiert], "widerspricht": [idx sortiert, Art_passt is False], "aehnlich": [idx sortiert, ohne Duplikate], "fotos": [titel sortiert]}`; bei `fehler: true` nur `eingabe`, `fahrzeugart`, `fehler`.

- [ ] **Step 1: Write the failing tests** in `tests/test_seite.py` (Aufbau wie `tests/test_foto.py`: `sys.path` auf `src`, kleines Buch per Hilfsfunktion mit allen Spalten, die `seite` liest):

```python
def test_titel_zusammensetzen():
    assert seite.titel_zusammensetzen({"Hoheitliche_Anrede": "", "Titel_Akademisch": "Dr.", "Titel_Amt": "",
                                       "Titel_Adel": "Graf", "Adelspraedikat": "von"}) == "Dr. Graf von"
    assert seite.titel_zusammensetzen({k: "" for k in seite.TITELSPALTEN}) == ""

def test_auszug_spalten_halter_und_wikipedia():
    tabelle = seite.auszug(buch_df, personen_df)   # personen: idx 0 belegt, idx 1 moeglich
    assert tabelle.columns.tolist() == seite.SPALTEN
    assert tabelle.loc[0, "artikel"] == "Fritz Bothmann" and tabelle.loc[1, "artikel"] == ""
    assert tabelle.loc[0, "schluessel"] == "IA4980"            # Leerzeichen entfernt
    assert tabelle["halter"].nunique() == 2                    # zwei Zeilen, gleicher Original-Name → gleiche Zahl

def test_foto_zeilen_braucht_beide_wege():
    # Buch: IT-1473 Henney Arthur, IT-1474 Müller Paul; Foto "IT *" mit Name Henney Arthur
    assert seite.foto_zeilen(df, foto_henney) == [idx_henney]
    assert seite.foto_zeilen(df, foto_ohne_namen) == []

def test_pruefall_wie_auskunft():
    fall = seite.pruefall(df, GEBIETE, fotos, "IA 49?0", None)
    antwort = foto.auskunft(df, "IA 49?0", GEBIETE)
    assert fall["treffer"] == sorted(antwort.treffer["idx"].astype(int))
    assert fall["urteil"] == antwort.urteil and fall["fehler"] is False

def test_pruefall_fehler():
    assert seite.pruefall(df, GEBIETE, fotos, "xyz", None) == {"eingabe": "xyz", "fahrzeugart": None, "fehler": True}

def test_pruefall_nennt_fotos_deren_lesung_auf_einen_treffer_passt():
    assert seite.pruefall(df, GEBIETE, fotos, "IT 14*", None)["fotos"] == ["Arthur Henney im Prinz-Heinrich-Benz"]

def test_pruefaelle_decken_die_review_faelle_ab():
    eingaben = {f["eingabe"] for f in seite.pruefaelle(df, GEBIETE, fotos)}
    assert {"IA", "xyz", "IA (4980)", "I+ 49", "IT *", "1A4980", "HK 42"} <= eingaben
```

- [ ] **Step 2: Run tests, verify they fail**

Run: `$PY -m pytest tests/test_seite.py -q`
Expected: FAIL, `ModuleNotFoundError: No module named 'seite'`

- [ ] **Step 3: Implement in `src/seite.py`** (Modul-Docstring im Stil der anderen `src`-Module, deutsch):
  - `TITELSPALTEN = ["Hoheitliche_Anrede", "Titel_Akademisch", "Titel_Amt", "Titel_Adel", "Adelspraedikat"]`, `SPALTEN` = Liste aus dem Interfaces-Block.
  - `titel_zusammensetzen(zeile) -> str`: nicht leere Werte (leer = `""` oder `"-"`) in Spaltenreihenfolge, mit Leerzeichen.
  - `auszug(df: pd.DataFrame, personen: pd.DataFrame) -> pd.DataFrame`: Spalten wie oben; `halter` per `pd.factorize` auf `Familienname_Original + "|" + Vorname_Original`; `artikel`/`qid` per `idx` aus `personen[personen.Stufe == "belegt"]`, sonst `""`.
  - `foto_zeilen(df, foto) -> list[int]`: `foto.nach_namen(df, familienname, vorname)` gefiltert auf `Kfz_Kennzeichen_Normalisiert` (ohne Leerzeichen), das `foto._muster(foto.lesen(lesung))` voll trifft; `[]` ohne Familienname. (Dasselbe wie `gegenprobe` → `Beide_Wege_treffen`, nur als `idx`.)
  - `pruefall(df, gebiete, fotos, eingabe, fahrzeugart) -> dict`: `foto.auskunft`; `ValueError` → Fehlerfall. `fotos` = Titel der Fotos, deren Lesung (`_muster(lesen(lesung))`) mindestens einen `schluessel` der Treffer voll trifft.
  - `pruefaelle(df, gebiete, fotos) -> list[dict]`: feste Liste (alle Lesungen aus `fotos.tsv` mit und ohne ihre `art`; die Eingaben aus `test_lesen` in `tests/test_foto.py`; `IA`, `xyz`, `IA (4980)`, `I+ 49`, `IT *`, `I? 4980`, `IA 49*`, `IP 10?5`, `HK 42`, `IA 3?`, `1A4980`, `S A Krone II`, `IC 117a`, `Droschke 295`; dazu je Fahrzeugart `Kraftrad`, `Wagen`, `Lastwagen` drei Fälle) plus 200 Kennzeichen aus `df[df.Kfz_Nummer != "-"]` per `sample(random_state=1909)`, bei jedem zweiten eine Ziffer der Nummer durch `?` ersetzt.
  - `run(config)`: liest `aab_final` mit `dtype=str, keep_default_na=False`, `aab_persoenlichkeiten`, `kennzeichen_1909.csv`, `fotos.tsv` (`dtype=str, keep_default_na=False`); schreibt die vier JSON-Dateien nach `docs/daten/` (Verzeichnis anlegen); druckt Zeilen, Dateigröße von `eintraege.json` in MB und Anzahl Prüffälle; bricht mit `ValueError` ab, wenn `eintraege.json` > 10 MB.
  - `run_pipeline.py`: Schritt 11 `{"step": 11, "function": "seite.run", "notebook": "C_Analyse/C10_Foto.ipynb", "description": "Daten für die öffentliche Seite schreiben", "output": "docs/daten/*.json"}`.

- [ ] **Step 4: Run tests, verify they pass**

Run: `$PY -m pytest tests/test_seite.py -q` → PASS. Dann `$PY run_pipeline.py --only 11` → „Erfolgreich“, `eintraege.json` < 10 MB, ≥ 230 Prüffälle.

- [ ] **Step 5: Commit**

```bash
git rm -q docs/data.tsv
git add src/seite.py tests/test_seite.py run_pipeline.py config.yaml docs/daten/
git commit -m "Seite: Datenauszug und Prüffälle für die Kennzeichensuche (Pipeline-Schritt 11)"
```

### Task 2: Suchlogik in JavaScript (`docs/suche.js`) mit Test gegen Python

**Files:**
- Create: `docs/suche.js`, `tests/suche.test.mjs`, `tests/test_suche_js.py`

**Interfaces:**
- Consumes: `docs/daten/*.json` aus Task 1.
- Produces (für Task 3): `docs/suche.js` setzt im Browser `window.Suche`, in Node `module.exports`, mit
  - `lesen(text: string) -> [bezirk, nummer]`, wirft `Error("Kein Kennzeichen: …")` wie Python.
  - `muster(lesung) -> RegExp` (voll verankert, `?` → `[0-9A-Z]`, `*` → `[0-9A-Z]*`, alles andere escaped).
  - `art(typ) -> "Kraftrad"|"Lastwagen"|"Wagen"|null`, `artPasst(typ, gesehen) -> true|false|null`.
  - `varianten(lesung, bezirke) -> Array<[bezirk, nummer]>`.
  - `auskunft(eintraege, bezirke, text, fahrzeugart|null) -> {lesung, gebiet, urteil, treffer: Array<{zeile, artPasst}>, aehnlich: Array<zeile>}`; `eintraege` ist ein Array von Objekten mit den Spaltennamen aus `eintraege.json`.
  - `fotosZurSuche(treffer, fotos) -> Array<foto>`.
  - `zeilenAusJson(json) -> Array<object>` (wandelt `{spalten, zeilen}` in Objekte).
  - Konstanten `URTEILE = {UNBEKANNTER_BEZIRK: "unbekannter Bezirk", KEIN_TREFFER: "kein Treffer", EIN_HALTER: "ein Halter", MEHRERE_HALTER: "mehrere Halter"}`, `AEHNLICH`, `ARTEN`, `WAGEN` mit denselben Werten wie `src/foto.py`.

- [ ] **Step 1: Write the failing test** `tests/suche.test.mjs` (`node:test`, `node:assert`, lädt `docs/suche.js` per `createRequire`, die JSON-Dateien per `fs`):

```js
for (const fall of pruefaelle) {
  test(`${fall.eingabe} / ${fall.fahrzeugart}`, () => {
    if (fall.fehler) return assert.throws(() => Suche.lesen(fall.eingabe));
    const a = Suche.auskunft(eintraege, bezirke, fall.eingabe, fall.fahrzeugart);
    assert.deepStrictEqual(a.lesung, fall.lesung);
    assert.strictEqual(a.gebiet, fall.gebiet);
    assert.strictEqual(a.urteil, fall.urteil);
    assert.deepStrictEqual(ids(a.treffer.map(t => t.zeile)), fall.treffer);
    assert.deepStrictEqual(ids(a.treffer.filter(t => t.artPasst === false).map(t => t.zeile)), fall.widerspricht);
    assert.deepStrictEqual(ids(a.aehnlich), fall.aehnlich);
    assert.deepStrictEqual(Suche.fotosZurSuche(a.treffer.map(t => t.zeile), fotos).map(f => f.titel).sort(), fall.fotos);
  });
}
```
(`ids` = eindeutige `idx`, aufsteigend sortiert.) Dazu `tests/test_suche_js.py`: ruft `node --test tests/suche.test.mjs` per `subprocess.run`, `assert returncode == 0` mit der Ausgabe als Meldung; `pytest.skip("node nicht installiert")`, wenn `shutil.which("node")` fehlt.

- [ ] **Step 2: Run, verify it fails**

Run: `node --test tests/suche.test.mjs` → FAIL (`Cannot find module …/docs/suche.js`)

- [ ] **Step 3: Implement `docs/suche.js`** als direkte Übertragung von `lesen`, `_muster`, `_finden`, `art`, `art_passt`, `varianten`, `_halter` (hier: Feld `halter`), `_nicht_widerlegt`, `auskunft` aus `src/foto.py`. Python-`re.search` mit `$` und JS-`RegExp.exec` mit `$` liefern dieselbe linkeste Fundstelle; `str.upper()` → `toUpperCase()`. Regeln wie in Python: `offen`, wenn der Bezirk `?`/`*` enthält oder die Nummer damit beginnt; Zeilen mit `nummer === "-"` nie finden; Urteil zählt verschiedene `halter` unter den nicht widerlegten Treffern. Datei-Kopf: ein Kommentar, dass die Logik `src/foto.py` folgt und `tests/suche.test.mjs` beide aneinander bindet.

- [ ] **Step 4: Run, verify it passes**

Run: `node --test tests/suche.test.mjs` → alle Fälle `ok`. Dann `$PY -m pytest -q` → alle Tests grün, inklusive `test_suche_js.py`.

- [ ] **Step 5: Commit**

```bash
git add docs/suche.js tests/suche.test.mjs tests/test_suche_js.py
git commit -m "Seite: Kennzeichensuche in JavaScript, gegen die Python-Fassung getestet"
```

### Task 3: Oberfläche (`docs/index.html`, `docs/seite.js`, `docs/seite.css`)

**Files:**
- Replace: `docs/index.html`
- Create: `docs/seite.js`, `docs/seite.css`, `tests/smoke_seite.py` (Playwright-Skript, nicht Teil von pytest)
- Modify: `kurs/README.md`, `kurs/10_foto.md`, `README.md` (Link auf `https://sebastianzug.github.io/AutomobilAdressbuch1909/`)

**Interfaces:**
- Consumes: `window.Suche` (Task 2), `docs/daten/*.json` (Task 1), Tabulator 6 (`https://unpkg.com/tabulator-tables@6.3.1/dist/js/tabulator.min.js` und `…/css/tabulator.min.css`; Version vor Einbau per `curl -sI` auf HTTP 200 prüfen, sonst die neueste 6.x).
- Produces: die fertige Seite.

Aufbau laut Spec, Abschnitt „Aufbau“:
- Kopf mit Titel und Links Kurs · Daten (`data/final/AAB_final.csv`, `docs/spalten.md`, `docs/ergaenzungen.md`) · Quelle (Scan auf Leopard, GenWiki-Projektseite, CompGen). Ein Satz zur Quelle und zur ungeklärten Lizenz der Erfassung wie in der alten Seite.
- Suche: Textfeld, Fahrzeugart (egal/Kraftrad/Wagen/Lastwagen), Erklärung von `?` und `*` in einer Zeile. Suche beim Absenden und beim Laden, wenn `?k=` gesetzt ist (`art=` optional); die URL wird nach jeder Suche per `history.replaceState` aktualisiert.
- Ergebnis: Lesung und Bezirksname, Urteil („3 Treffer, 2 Halter“), Treffer mit Kennzeichen, Titel + Vorname + Familienname, Beruf, Wohnort, Gemeinde heute, Fahrzeugart, „Buchseite N ↗“ (Scan-Link), „Wikipedia ↗“ wenn `artikel`, „Foto ↗“ wenn die Zeile in einem `fotos[].idx` steht; widersprechende Treffer grau mit „passt nicht zur Fahrzeugart“. Block „Könnte auch sein (ein Zeichen anders)“ aus `aehnlich`. Block „Fotos mit dieser Lesung“ aus `fotosZurSuche`, mit Titel, Jahr, Lizenz, Link. Höchstens 200 Treffer anzeigen, darüber Anzahl + „Bitte genauer eingeben“. Hinweistexte wörtlich aus Global Constraints. Fehler aus `lesen` → „Kein Kennzeichen erkannt. Beispiel: IA 4980, I? 49*“.
- Tabelle: Tabulator mit `layout: "fitDataStretch"`, Höhe ~70vh, Spalten Kennzeichen, Familienname, Vorname, Titel, Beruf, Berufsgruppe, Firma, Wohnort, Adresse, Gemeinde heute, Staat 1909, Haltertyp, Art, Seite (Link). Kopf-Filter: Textfeld je Spalte, Auswahl (`headerFilter: "list"`, Werte aus den Daten) für Staat 1909, Haltertyp, Art. Freitextsuche über alle Spalten oberhalb. Knopf „Angezeigte Zeilen als CSV“ (`table.download("csv", "automobile1909.csv", {}, "active")`).

- [ ] **Step 1: Smoke-Skript schreiben** `tests/smoke_seite.py` (Playwright für Python, falls im venv nicht vorhanden: mit dem Playwright-Werkzeug der Sitzung dieselben Schritte von Hand). Gegen `python -m http.server -d docs 8765`. Prüft:
  - `/?k=IP%201035` → Ergebnis enthält „Preußen“, einen Link mit `page=539`, einen Wikipedia-Link.
  - `/?k=IT%20*` → „Bitte genauer eingeben“, höchstens 200 Trefferzeilen, Seite reagiert in < 2 s.
  - `/?k=IA` → „Kein Kennzeichen erkannt“.
  - `/?k=HK%2042` → Urteil „unbekannter Bezirk“.
  - `/?k=IA%209999999` → Hinweis enthält „Erfurt“.
  - Tabelle zeigt nach dem Laden 46.934 Zeilen in der Zählung; Kopf-Filter Haltertyp = `firma` verringert die Zahl.
  - Browser-Konsole ohne Fehler.
  - Breite 390 px: Suchfeld sichtbar ohne Scrollen.

- [ ] **Step 2: Run, verify it fails** gegen die alte Seite (`IP 1035` ohne Scan-Link) → FAIL.

- [ ] **Step 3: Implement** `docs/index.html` (nur Gerüst, lädt `seite.css`, Tabulator, `suche.js`, `seite.js`), `docs/seite.js` (lädt die vier JSON per `fetch`, `Suche.zeilenAusJson`, baut Ergebnis per `document.createElement`/`textContent`, baut Tabulator), `docs/seite.css` (schlicht, eine Spalte auf schmalen Bildschirmen). Links in `kurs/README.md` (Abschnitt Abschluss), `kurs/10_foto.md` (am Ende) und `README.md` ergänzen.

- [ ] **Step 4: Run, verify it passes**

Run: `$PY -m http.server -d docs 8765 &` dann `$PY tests/smoke_seite.py` → alle Prüfungen bestanden; zusätzlich `$PY -m pytest -q` grün.

- [ ] **Step 5: Commit**

```bash
git add docs/index.html docs/seite.js docs/seite.css tests/smoke_seite.py kurs/README.md kurs/10_foto.md README.md
git commit -m "Seite: Kennzeichensuche mit Scan-Link und Tabelle aller Einträge (Tabulator)"
```

### Task 4: Plan nachführen und veröffentlichen

**Files:**
- Modify: `docs/superpowers/specs/2026-10-30-lernprojekt-design.md` (Abschnitt zur Seite: erledigt, Verweis auf den neuen Entwurf; Pipeline hat 11 Schritte)

Die Veröffentlichung hat der Nutzer für dieses Projekt freigegeben (24.12.2026). Vor jedem Schritt mit Wirkung nach außen kurz im Chat sagen, was jetzt passiert.

- [ ] **Step 1:** Volle Prüfung: `$PY run_pipeline.py` → 11 von 11 erfolgreich, danach `git status` ohne Änderungen außer den bekannten B03-Dateien; `$PY -m pytest -q` grün.
- [ ] **Step 2:** Plan-Datei nachführen, committen: `git commit -m "Plan: öffentliche Seite fertig"`.
- [ ] **Step 3:** `git push -u origin lernprojekt`. Erwartet: Branch auf GitHub.
- [ ] **Step 4:** Pull Request `lernprojekt` → `main` mit `gh pr create` (Titel „Lernprojekt: zehn Kapitel und öffentliche Seite“, Beschreibung: Kapitel, Pipeline, Seite, bekannte offene Punkte aus dem Plan; Schluss mit der Attribution-Zeile). Erwartet: PR-URL.
- [ ] **Step 5:** Zusammenführen mit `gh pr merge --merge`. Die B03-Dateien sind nicht Teil des Branches und bleiben lokal.
- [ ] **Step 6:** Warten, bis Pages gebaut hat (`gh api repos/SebastianZug/AutomobilAdressbuch1909/pages/builds/latest` → `status: built`), dann `tests/smoke_seite.py` gegen `https://sebastianzug.github.io/AutomobilAdressbuch1909/` laufen lassen und die Kurs-Links (`kurs/README.md` per LiaScript) einmal öffnen. Ergebnis dem Nutzer berichten.
