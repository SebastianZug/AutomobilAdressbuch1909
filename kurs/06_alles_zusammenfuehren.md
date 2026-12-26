<!--
author:   Sebastian Zug
email:    sebastian.zug@informatik.tu-freiberg.de
version:  0.1.0
language: de
narrator: Deutsch Female

comment:  Neun Dateien werden zu einer Tabelle. Warum ein merge hier 12.582 Fahrzeuge erfindet, warum gleiche Länge nichts beweist und warum Abbrechen besser ist als Warnen.
-->

# Alles zusammenführen

--{{0}}--
Am Ende der Bereinigung liegen neun Dateien vor. Für die Auswertung brauchen wir eine einzige Tabelle.

Jeder Schritt der Bereinigung hat seine Ergebnisse in eine eigene Datei geschrieben:

```ascii
 AAB_reindexed      Fahrzeuge         ---+
 AAB_titel          Titel                |
 AAB_haltertyp      Haltertyp            |
 AAB_vornamen       Vornamen             |
 AAB_familiennamen  Familiennamen        +--->  AAB_final
 AAB_orte           Orte                 |      46.934 Zeilen
 AAB_gov            Gemeinde 1910        |      59 Spalten
 AAB_heute          heutige Gemeinde     |
 AAB_berufe         Berufe            ---+
```

Das klingt nach einem Einzeiler. Es ist aber die Stelle, an der Fehler am leisesten entstehen: Eine falsch zugeordnete
Zeile sieht aus wie jede andere.

**In diesem Kapitel lernst du,**

- woran man einen brauchbaren Schlüssel erkennt,
- warum eine Prüfung der Länge nichts beweist,
- warum ein Programm besser abbricht, als unvollständig weiterzulaufen,
- wie man festhält, was für eine ganze Tabelle gelten muss.

# Der naheliegende Schlüssel

Zwei Tabellen verbindet man mit `merge`. Die Spalte `id_original` ist die Nummer aus den Rohdaten, also versuchen wir das:

```python
basis.merge(titel, on="id_original")
```

| | Zeilen |
|:--|--:|
| vorher | 46.934 |
| nachher | 59.516 |

12.582 Fahrzeuge sind dazugekommen, ohne Fehlermeldung.

Warum? Erinnere dich an Kapitel 2: Eine Zeile im Buch kann mehrere Fahrzeuge meinen. Alle behalten beim Ausrollen ihre
`id_original`. Die Hamburger Elektr. Droschk.-Automobil-Gesellschaft steht mit 56 Fahrzeugen in einer Zeile.

Wie viele Zeilen macht `merge` allein aus diesen 56 Fahrzeugen?

[[3136]]
[[?]] `merge` kombiniert jeden Treffer links mit jedem Treffer rechts.
***
56 × 56 = 3.136. Mit `validate="one_to_one"` hätte `merge` abgebrochen, statt das stillschweigend zu tun.
***

{{1}}
****
Und das Kennzeichen? Es scheint der natürliche Schlüssel eines Fahrzeugs zu sein. Aber 299 Kennzeichen stehen mehrfach in
der Tabelle, und 374 Zeilen haben gar keine Nummer. Der Blick ins Buch zeigt verschiedene Ursachen:

| In der Tabelle | Im Buch |
|:---------------|:--------|
| `HH-368` bei Alwert (Lxw.) und Lüders & Schulze (TW.) | wirklich zweimal gedruckt |
| `IE-1203` fünfmal bei Rochow | eine Zeile, beim Erfassen vervielfacht |
| `I-323` bei Schwiening und Zschabran | Zschabran hat die 523, die Nummer wurde falsch gelesen |
| `HB--` bei Ottens (LW.) | Nummernspalte leer |

Das wird in Kapitel 10 wichtig: Ein Kennzeichen auf einem Foto kann zu mehreren Haltern führen, und eine gelesene Nummer
kann falsch sein.

Eindeutig ist nur `idx`, die Nummer, die wir in Kapitel 2 selbst vergeben haben.
****

# Gleich lang beweist nichts

Alle Dateien haben dieselben Zeilen in derselben Reihenfolge. Deshalb können wir Spalten direkt übernehmen. Die alte
Fassung prüfte dafür nur die Länge:

```python
assert len(df_titel) == len(df)
df["Titel_Adel"] = df_titel["_Titel_Adel"].values
```

Angenommen, in `AAB_titel` fehlt Zeile 100, und am Ende steht eine Zeile doppelt. Was passiert?

[( )] Das `assert` schlägt an.
[( )] pandas meldet einen Fehler bei `.values`.
[(X)] Nichts: Ab Zeile 100 hängt jeder Titel am falschen Fahrzeug.
***
Die Länge stimmt, also läuft alles durch. 46.833 von 46.934 Zeilen wären falsch zugeordnet, und keine davon sähe falsch aus.
***

{{1}}
****
Vier der Dateien hatten keine Spalte, an der man das hätte erkennen können. Der Abgleich mit den Originalnamen zeigt:
Sie waren korrekt, aber nur, weil bisher nichts schiefgegangen war. Jetzt schreibt jeder Schritt `idx` mit, und vor dem
Anfügen wird jede Zeile verglichen:

```python
if len(quelle) != len(df) or (quelle["idx"].values != df["idx"].values).any():
    raise ValueError(f"{name}: Die Zeilen passen nicht zur Basis")
```
****

# Was still verschwindet

Die alte Fassung wollte robust sein. Fehlte eine Datei, gab es eine Warnung, und es lief weiter. Fehlte eine Spalte, wurde
sie aus der Liste genommen:

```python
vorhandene = [spalte for spalte in gewuenscht if spalte in df.columns]
```

Sieh dir das Ergebnis an:

| Die Liste verlangte | Die Tabelle enthielt |
|:--------------------|:---------------------|
| `Geschlecht` | `_Geschlecht` |
| `Geschlecht_Quelle` | `_Geschlecht_Quelle` |

Was fällt bei diesem Zustand wann auf?

[( )] Sofort beim Zusammenführen.
[( )] Beim Speichern der Tabelle.
[(X)] Erst in einer Auswertung, die nach `Geschlecht` fragt.
***
Beide Analyse-Notebooks des Projekts fragen nach `Geschlecht` und wären abgebrochen. Das ist noch der gute Fall. Fehlt
eine Spalte, die nur gezählt wird, fällt womöglich gar nichts auf.
***

{{1}}
****
Solche Robustheit verschiebt den Fehler nur: von hier, wo er billig ist, in eine Auswertung, wo er teuer ist. Deshalb gilt:

> Fehlt etwas, das fehlen darf, ist das ein Wert. Fehlt etwas, das da sein muss, ist das ein Abbruch.

`src/zusammenfuehren.py` nennt jede Spalte der Endtabelle und bricht in beide Richtungen ab: wenn eine fehlt und wenn eine
unbekannte dazukommt.
****

# Regeln für die ganze Tabelle

Manche Aussagen müssen für jede Zeile gelten. Solche Regeln heißen **Invarianten**:

- `idx` ist eindeutig.
- Jede Zeile hat ein Kennzeichen.
- Der Haltertyp ist einer von fünf bekannten Werten.
- Genau die Nicht-Personen haben das Geschlecht `nicht_anwendbar`.
- `Lat` und `Lon` sind entweder beide gefüllt oder beide leer.

Was leistet eine Invariante?

[[ ]] Sie beweist, dass die Daten richtig sind.
[[X]] Sie schließt Zustände aus, die nie vorkommen dürfen.
[[X]] Sie läuft bei jedem Durchlauf mit, ohne dass jemand daran denken muss.
[[ ]] Sie ersetzt das Lesen von Stichproben.
***
Ein falscher, aber gültiger Wert kommt an jeder Invariante vorbei: „Herr Schmidt“ wäre auch dann eine Person, wenn er
zum falschen Fahrzeug gehörte. Stichproben bleiben nötig.
***

# Was die Tabelle kann

Die Endtabelle ist fertig. Bevor wir sie auswerten, schauen wir, wie vollständig sie ist:

| Angabe | vorhanden |
|:-------|---------:|
| Koordinaten | 94,5 % |
| Gemeinde 1910 | 94,6 % |
| heutige Gemeinde | 94,5 % |
| Beruf | 85,4 % |
| Geschlecht (nur Personen) | 86,6 % |

Die Lücken sind sichtbar, und die Zeilen sind nicht fehlerfrei: Einige wurden beim Erfassen vervielfacht, andere tragen eine
falsch gelesene Nummer. Das hat Folgen für Teil 2: Jede Auswertung muss sagen, wie viele Einträge sie überhaupt erfasst. Die Originalspalten bleiben erhalten, damit sich jede Änderung zurückverfolgen lässt.

Alle 59 Spalten mit Bedeutung und Füllstand stehen in
[docs/spalten.md](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/docs/spalten.md). Die Datei entsteht
aus derselben Liste, gegen die das Programm prüft. Deshalb kann sie nicht veralten.

# Jetzt du

Im Notebook provozierst du die Fehler aus diesem Kapitel selbst und schreibst eine eigene Invariante.

**Notebook:** [notebooks/A_PreprocessData/A05_Alles_zusammenfuehren.ipynb](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/notebooks/A_PreprocessData/A05_Alles_zusammenfuehren.ipynb)

**Code:** [src/zusammenfuehren.py](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/src/zusammenfuehren.py)

Das Wichtigste aus diesem Kapitel:

- [ ] Ich prüfe, ob ein Schlüssel eindeutig ist, bevor ich ihn benutze.
- [ ] Ich nutze `validate` bei `merge`.
- [ ] Ich vergleiche Zeilen und nicht nur Längen.
- [ ] Ich lasse Programme abbrechen, wenn Pflichtangaben fehlen.
- [ ] Ich schreibe auf, was für die ganze Tabelle gelten muss.
- [ ] Ich sage bei jeder Auswertung, wie viele Einträge sie erfasst.

[Zurück zur Startseite](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/README.md)
