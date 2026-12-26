<!--
author:   Sebastian Zug
email:    sebastian.zug@informatik.tu-freiberg.de
version:  0.1.0
language: de
narrator: Deutsch Female

comment:  5.263 Berufsbezeichnungen bereinigen und zu Gruppen zusammenfassen. Und warum eine Bereinigung lange lief, ohne dass ihr Ergebnis je ankam.
-->

# Was machte der Halter?

--{{0}}--
Wer konnte sich 1909 ein Kraftfahrzeug leisten, und wer brauchte eines beruflich? Die Antwort steckt in einer einzigen
Spalte, aber nicht in lesbarer Form.

Die Spalte `Beruf_Stand` enthält 5.263 verschiedene Texte. Viele davon meinen dasselbe:

| Im Buch | Gemeint |
|:--------|:--------|
| `pr. Arzt`, `prakt.Arzt` | prakt. Arzt |
| `Rittergutsbes.`, `Rittergutsbesitz.` | Rittergutsbesitzer |
| `Fahrradhdlr.`, `Fahrradhändl.` | Fahrradhändler |
| `Klempnermstr.`, `Klempnermst.` | Klempnermeister |
| `-` | keine Angabe |

**In diesem Kapitel lernst du,**

- wie sich Bezeichnungen in Texten verteilen und was daraus folgt,
- warum Suchmuster für Wortteile gefährlich sind,
- wie man vieles zu wenigen Gruppen zusammenfasst, ohne etwas zu verlieren,
- warum ein Schritt, der fehlerfrei läuft, trotzdem nutzlos sein kann.

# Wenige häufig, die meisten einmalig

Die 20 häufigsten Bezeichnungen decken 52 % aller Einträge ab. Gleichzeitig kommen 3.553 Bezeichnungen nur ein einziges
Mal vor.

Was folgt daraus für die Bereinigung?

[( )] Man korrigiert alle 5.263 Bezeichnungen von Hand.
[(X)] Eine Liste lohnt sich für die häufigen, für den langen Rest braucht es Regeln.
[( )] Seltene Bezeichnungen löscht man, weil sie nicht zählen.
***
3.553 einmalige Texte von Hand zu prüfen, lohnt sich nicht. Löschen wäre schlimmer: Gerade dort stehen die interessanten
Fälle, wie der Dampfstraßenwalzenbesitzer.
***

{{1}}
****
Die häufigste „Bezeichnung“ ist übrigens gar keine: `-` steht 6.839-mal im Buch und heißt, dass kein Beruf genannt ist.
Bleibt der Strich ein Text, zählt jede Auswertung ihn als Beruf. Deshalb wird er zu einem fehlenden Wert.
****

# Bereinigen in vier Stufen

`beruf_bereinigen` aus `src/berufe.py` arbeitet der Reihe nach:

| Stufe | Vorher | Nachher |
|:------|:-------|:--------|
| Trennzeichen entfernen | `Ober­leutnant` | `Oberleutnant` |
| fehlende Angaben leer machen | `-` | leer |
| ganze Bezeichnungen korrigieren | `Kaufm.` | `Kaufmann` |
| abgekürzte Wortenden ausschreiben | `Klempnermstr.` | `Klempnermeister` |

Die letzte Stufe kann man nicht mit einer Liste erledigen. Warum?

[( )] Listen sind in Python zu langsam.
[(X)] `mstr.` hängt an hunderten verschiedenen Wörtern.
[( )] Abkürzungen ändern sich von Seite zu Seite.
***
Vom `Bäckermstr.` bis zum `Weberei-Obermstr.`: Eine Regel für die Endung erfasst sie alle. Das gilt auch mitten im Text,
etwa bei `Fabrikbes. u. Stadtrat`.
***

So schrumpfen 5.263 Bezeichnungen auf 4.856. Das klingt nach wenig, denn vieles bleibt zu Recht einmalig.

## Die Falle mit der Großschreibung

Eine frühere Regel suchte `inh\.?$` ohne Rücksicht auf Groß- und Kleinschreibung und ersetzte den Treffer durch `inhaber`.
Was wurde damit aus `Inh.`?

[[inhaber]]
[[?]] Die Ersetzung ist immer derselbe Text.
***
Die Suche ignoriert die Schreibung, die Ersetzung nicht. Aus `Techn.-Bes.` wurde genauso `Techn.-besitzer`. Jetzt übernimmt
`_endung` die Schreibung des gefundenen Texts.
***

## Zu gierig

Suche und ersetze `techn` am Wortende durch `techniker`. Für `Elektrotechn.` passt das. Was geschieht hier?

[ [richtig] [falsch] ]
[    (X)      ( )   ] Elektrotechn. → Elektrotechniker
[    ( )      (X)   ] Bautechnik → Bautechniker
[    ( )      (X)   ] chem. techn. Fabrik → chem. techniker Fabrik
***
`techn.` heißt im Satz meist „technisch“. Deshalb verlangt die Regel den Punkt und gilt nur für `Elektrotechn.`.
Aufgefallen ist das beim Lesen der Änderungen, nicht beim Blick auf die Summen.
***

# Kommt das Ergebnis an?

Eine Berufsbereinigung gab es schon lange in diesem Projekt. Ein Notebook erzeugte eine Tabelle mit 362 Korrekturen und
lief fehlerfrei durch.

```ascii
 Notebook Berufe -----> Berufe_Korrekturen.csv -----> ??? (niemand liest sie)

 Zusammenführen  -----> AAB_final.csv mit dem Text aus dem Buch
```

Was hätte diesen Fehler am schnellsten aufgedeckt?

[( )] ein Test, ob das Notebook ohne Fehler durchläuft
[(X)] ein Blick, ob die Endtabelle die bereinigten Werte enthält
[( )] mehr Korrekturen in der Tabelle
***
Der Schritt lief ja. Prüfen muss man die Wirkung am Ende der Pipeline. Hinzu kam: Das Notebook las die Endtabelle, die erst
in einem späteren Schritt entsteht.
***

{{1}}
****
Jetzt läuft die Bereinigung als eigener Pipeline-Schritt vor dem Zusammenführen. Die Endtabelle hat drei Spalten:

| Spalte | Inhalt |
|:-------|:-------|
| `Beruf_Stand` | der Text aus dem Buch, unverändert |
| `Beruf_Bereinigt` | ausgeschrieben, ohne Platzhalter |
| `Berufsgruppe` | grobe Gruppe für Auswertungen |

> Wer bereinigt, sollte nichts wegwerfen. Die Geschlechtserkennung aus Kapitel 3 braucht den Originaltext.
****

# Von 4.856 zu 23

Für eine Statistik sind das immer noch zu viele Bezeichnungen. Wir fassen sie zu Gruppen zusammen. Die Analyse-Notebooks
suchten dafür nach Wortteilen:

```python
if "general" in beruf:
    return "Militär"
```

Welche Gruppe bekommt damit der `Generalvertreter`?

[[ (Militär) | Kaufmann/Händler | Sonstige ]]
***
Das gleiche Problem wie bei `Dr.` im `Friedr.` aus Kapitel 3. Jetzt prüft ein Muster mit Wortgrenzen auf das ganze Wort.
***

{{1}}
****
Und wieder ist die Reihenfolge Teil der Lösung, denn **das erste passende Muster gewinnt**. Deshalb ist die Liste so
geordnet:

| Eintrag | Soll sein | Darum zuerst |
|:--------|:----------|:-------------|
| `stud. med.` | Student | Student vor Arzt |
| `Fabrikdirektor` | Direktor/Manager | Direktor vor Fabrikant |
| `Bürgermeister` | Öffentlicher Dienst | Öffentlicher Dienst vor Handwerk |
| `Kommerzienrat, Fabrikant` | Fabrikant | Ehrentitel ganz zuletzt |
****

## Das Ergebnis

| Gruppe | Fahrzeuge |
|:-------|---------:|
| Kaufmann/Händler | 9.914 |
| Handwerk | 7.036 |
| Unbekannt | 6.856 |
| Sonstige | 5.465 |
| Fabrikant/Industrieller | 4.288 |
| Arzt/Mediziner | 2.674 |
| Ingenieur/Techniker | 1.823 |
| Gutsbesitzer/Landwirt | 1.165 |

Vorn stehen Kaufleute, Handwerk und Fabrikanten, nicht Adel und Militär. Die Gruppe `Militär` zählt 519 Fahrzeuge.

Das sind allerdings Fahrzeuge, nicht Personen. Warum kann das die Rangfolge verändern?

[( )] Weil Fahrzeuge keinen Beruf haben.
[(X)] Weil ein Halter mit zehn Fahrzeugen zehnmal zählt.
[( )] Weil Motorräder nicht mitzählen.
***
Wer nach Personen fragt, muss erst zusammenfassen. Das wird in den Analysekapiteln wichtig.
***

## Nachprüfbar machen

Summen zeigen keine Fehlgriffe. Deshalb erzeugt die Pipeline eine Übersicht: jede Bezeichnung mit ihrer Gruppe und dem Wort,
das die Gruppe ausgelöst hat.

**Übersicht:** [docs/berufsgruppen.md](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/docs/berufsgruppen.md)

Beim ersten Lesen fiel darin dieser Fehler auf:

| Bezeichnung | Gruppe | Treffer |
|:------------|:-------|:--------|
| General-Vertreter | Militär | general |
| Verleger des General-Anzeigers | Militär | general |

Warum traf das Muster `\bgeneral\b`, obwohl es den Generalvertreter ausschließen sollte?

[( )] Weil Groß- und Kleinschreibung unterschiedlich waren.
[(X)] Weil vor einem Bindestrich ebenfalls eine Wortgrenze liegt.
[( )] Weil das Muster zu lang war.
***
`Generalvertreter` wurde richtig erkannt, `General-Vertreter` nicht. Die Tests kannten nur die erste Schreibweise. Eine
Übersicht zeigt, was man nicht vorhergesehen hat.
***

## Was eine Gruppe nicht kann

609 Einträge nennen vermutlich zwei Berufe, wie `Uhrmacher und Fahrradhändler`. Die Liste macht daraus einen Händler. Das
ist keine Aussage über diesen Menschen, sondern eine Vereinfachung für die Statistik. Wer Einzelfälle betrachtet, nimmt
`Beruf_Bereinigt`.

# Jetzt du

Im Notebook vergleichst du alte und neue Regeln, und in den Übungen verkleinerst du selbst die Gruppe `Sonstige`.

**Notebook:** [notebooks/A_PreprocessData/A04_Was_machte_der_Halter.ipynb](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/notebooks/A_PreprocessData/A04_Was_machte_der_Halter.ipynb)

**Code:** [src/berufe.py](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/src/berufe.py)

Das Wichtigste aus diesem Kapitel:

- [ ] Ich unterscheide Kopf und langen Rest einer Verteilung.
- [ ] Ich behandle Platzhalter wie `-` als fehlende Werte.
- [ ] Ich schreibe Muster mit Wortgrenzen.
- [ ] Ich mache Regeln so sichtbar, dass man sie Zeile für Zeile prüfen kann.
- [ ] Ich behalte das Original neben der bereinigten Spalte.
- [ ] Ich prüfe, ob ein Ergebnis am Ende der Pipeline ankommt.

[Zurück zur Startseite](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/README.md)
