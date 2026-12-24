<!--
author:   Sebastian Zug
email:    sebastian.zug@informatik.tu-freiberg.de
version:  0.1.0
language: de
narrator: Deutsch Female

comment:  Titel aus Namen lösen, Personen von Firmen trennen, Vornamen bewerten und das Geschlecht ableiten. Und warum eine fehlende Wortgrenze 451 Friedrichs zu Doktoren machte.
-->

# Wer war der Halter?

--{{0}}--
Bevor wir fragen können, wie viele Frauen ein Auto hatten, müssen wir wissen, wer in diesem Buch überhaupt
ein Mensch ist.

Für jede spätere Frage brauchen wir saubere Namen und die Antwort auf etwas Einfacheres: Ist der Halter
überhaupt eine Person? Das Buch trennt das nicht:

| Familienname | Vorname | Firma |
|:-------------|:--------|:------|
| Bourbon-Orleans, S. K. Hoh. Prinz v. | Alfons | |
| Bayern, Ihre Kgl. Hoheit Frau Herzogin in | Karl Theodor | |
| Opel | Gebr. | |
| Mette | Fritz | Mette & Co. |
| | | Kaiserl. Oberpostdirektion |

**In diesem Kapitel lernst du,**

- warum die Reihenfolge von Regeln Teil der Lösung ist,
- wie Muster still versagen und wie man das bemerkt,
- wie man Vermutungen in Daten als Vermutungen kennzeichnet.

# Titel aus Namen lösen

Acht Arten von Angaben stecken in den Namensspalten: hoheitliche Anreden, akademische Titel, Amtstitel,
Adelstitel, Adelsprädikate, Familienstand, „Gebr.“ und „jr.“. Sie wandern in eigene Spalten:

```ascii
 "Bourbon-Orleans, S. K. Hoh. Prinz v."
        |              |       |    |
   Familienname     Anrede   Adel  Prädikat
```

Das geschieht der Reihe nach, jede Stufe arbeitet auf dem Rest der vorherigen.

Warum sucht `src/titel.py` das Prädikat `v.` erst nach dem Adelstitel?

[( )] Weil es sonst schneller wäre.
[(X)] Weil der Rest des Namens dann einfacher ist und weniger falsche Treffer möglich sind.
[( )] Weil `v.` im Buch immer hinter dem Titel steht.
***
Die Reihenfolge der Stufen ist eine Designentscheidung: Jede entfernt etwas, und die nächste sieht nur noch
den Rest. „Knoop, v. Frhr.“ zeigt, dass `v.` auch vor dem Titel stehen kann.
***

## Die Falle mit dem Punkt

`\b` bedeutet Wortgrenze. Wer `v.` sucht, schreibt fast automatisch `\bv\.\b`. Prüfe das an diesem Namen:

Findet `\bv\.\b` etwas in „Arnim, v.“?

[( )] Ja
[(X)] Nein
***
Eine Wortgrenze liegt nur zwischen einem Wortzeichen und einem Nicht-Wortzeichen. Hinter dem Punkt kommt das
Textende, dort ist also keine. Das Muster findet nichts, und es gibt keine Fehlermeldung.
***

{{1}}
****
Dieser Fehler steckte lange im Projekt, und er betraf nicht nur `v.`:

| | vorher | nachher |
|:--|--:|--:|
| Adelsprädikate | 431 | 1.488 |
| Witwen und „geb.“ | 8 | 44 |

431 sah völlig vernünftig aus. Aufgefallen ist es erst, als ein Test mit einem echten Namen fehlschlug.
****

## Der Doktor Frie

Das Gegenstück: Hier fehlte die Wortgrenze. Das Muster lautete `Dr\.`, ohne Rücksicht auf Groß- und Kleinschreibung.

Was macht dieses Muster aus dem Vornamen `Friedr. Eduard`?

[[Frie Eduard]]
[[?]] Suche die Buchstabenfolge d, r und Punkt im Namen.
***
Das `dr.` am Ende von `Friedr.` passte. So wurden 451 Friedrichs zu Herren namens „Frie“ mit Doktortitel.
***

{{1}}
****
Aufgefallen ist das erst, als jemand die Ausgabe eines Notebooks gelesen hat. Daraus folgt eine Regel:

> Prüfe ein Muster nicht nur daran, dass es Treffer liefert, sondern an den **falschen** und den **fehlenden**
> Treffern. Lies Stichproben, nicht nur Summen.
****

# Ist der Halter ein Mensch?

Das Buch sagt es nicht. Wir schließen es aus der Form des Eintrags, mit einer geordneten Liste von Regeln.
**Die erste passende Regel gewinnt**, und die Spalte `Haltertyp_Grund` hält fest, welche es war.

| Regel | Haltertyp |
|:------|:----------|
| hoheitliche Anrede | person |
| Gebr., Gebrüder | gemeinschaftlich |
| „und“, „&“, „u.“ im Vornamen | gemeinschaftlich |
| Behörde, Verein, Kgl. am Anfang | institution |
| GmbH, A.-G., & Co., Fabrik | firma |
| nur das Feld Firma gefüllt | firma |
| weiblicher Adelstitel | person |
| Frau, Witwe, geb. ohne Vorname | person |
| Adelsname oder Dr. ohne Vorname | person |
| kein Vorname, Betrieb im Feld Beruf | firma |
| kein Vorname, Beruf für Menschen | person |
| kein Vorname, Name wie eine Firma | firma |
| Vorname vorhanden | person |
| sonst | unklar |

Ordne zu, was die Regeln ergeben:

[ [person] [firma] [institution] [gemeinschaftlich] ]
[   (X)      ( )       ( )             ( )          ] Hessen, S.K. Hoheit der Großherzog von
[   ( )      ( )       (X)             ( )          ] Kaiserl. Oberpostdirektion
[   ( )      (X)       ( )             ( )          ] Fritz Mette, Mette & Co.
[   ( )      ( )       ( )             (X)          ] Jakob u. Matth. Wagner
[   (X)      ( )       ( )             ( )          ] Jos. Pschorr, Pschorrbräu, Kgl. Preuß. Hoflieferant
***
Pschorr ist ein schöner Grenzfall: „Kgl.“ steht im Firmenfeld, aber nicht am Anfang, also keine Behörde. Und
„Pschorrbräu“ enthält kein Wort aus der Firmenliste, also entscheidet der Vorname. Jede Regel ist eine Abwägung
zwischen Fehlern in beide Richtungen.
***

{{1}}
****
Zwei Entscheidungen sind bewusst so getroffen:

- Eine Person mit gefülltem Feld `Firma` zählt als `firma`, wie Fritz Mette mit „Mette & Co.“. Das Fahrzeug
  diente vermutlich der Firma.
- Im Feld Beruf stehen Menschen und Betriebe, deshalb entscheidet die Wortform: `Zapf, Tierarzt` ist `person`,
  `Daimler, Motorenfabrik` ist `firma`. Plurale wie „Kaufleute“ bleiben offen, sie nennen keinen einzelnen Halter. Am Ende
  sind nur noch 112 Einträge `unklar`, meist ohne jede Angabe außer dem Namen.
****

# Vermutungen kennzeichnen

Das Buch kürzt Vornamen ab. `Wilh.` ist eindeutig, `Fr.` nicht. Wir lösen trotzdem auf, halten aber fest, wie
sicher das ist:

| Konfidenz | Beispiel | Personen |
|:----------|:---------|---------:|
| sicher | `Wilh.` → Wilhelm | 3.984 |
| wahrscheinlich | `Ad.` → Adolf | 284 |
| unsicher | `Fr.` → Friedrich | 308 |
| unklar | `J.` | 3.125 |

Der Grundsatz dahinter: **Eine Vermutung darf in die Daten, aber nur als Vermutung erkennbar.** Wer später
rechnet, entscheidet selbst, ob `unsicher` mitzählt.

Welche Stufe gilt für `Wilh. A.`?

[( )] sicher
[( )] wahrscheinlich
[(X)] unklar
***
Treffen mehrere Angaben zusammen, gilt die niedrigste Konfidenz.
***

# Das Geschlecht

Das Buch nennt kein Geschlecht. Eine Bibliothek kann Vornamen nachschlagen, aber sieh dir diesen Eintrag an:

| Familienname | Vorname |
|:-------------|:--------|
| Bayern, Ihre Kgl. Hoheit Frau Herzogin in | Karl Theodor |

1909 stand bei Frauen oft der Name des Mannes, auch bei Witwen. Deshalb prüfen wir ausdrückliche Hinweise
zuerst und den Vornamen zuletzt:

| Quelle | Frauen |
|:-------|------:|
| weibliche Bezeichnung im Feld Beruf (Rentiere, Witwe, Frau) | 227 |
| Vorname | 93 |
| Adelstitel (Gräfin, Fürstin) | 56 |
| Familienstand | 44 |
| Anrede | 7 |

Wie viele der 427 gefundenen Frauen hätte eine reine Vornamen-Erkennung gefunden?

[[93]]
***
Nur gut ein Fünftel. Die anderen wären übersehen oder als Männer gezählt worden.
***

{{1}}
****
427 von 35.816 Fahrzeugen mit erkanntem Geschlecht, das sind **1,2 %**. Dieser Wert ist eine Untergrenze: Eine Frau,
die als „A. Müller“ im Buch steht, bleibt unsichtbar. Wie viele das sein könnten, schätzen wir in Kapitel 7.
****

# Jetzt du

Im Notebook probierst du die Regeln selbst aus, und in den Übungen veränderst du sie.

**Notebook:** [notebooks/A_PreprocessData/A02_Wer_war_der_Halter.ipynb](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/notebooks/A_PreprocessData/A02_Wer_war_der_Halter.ipynb)

**Code:** [src/titel.py](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/src/titel.py), [src/haltertyp.py](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/src/haltertyp.py), [src/namen.py](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/src/namen.py), [src/geschlecht.py](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/src/geschlecht.py)

Das Wichtigste aus diesem Kapitel:

- [ ] Ich weiß, warum Regeln eine Reihenfolge brauchen.
- [ ] Ich kann erklären, warum `\b` hinter einem Punkt nicht passt.
- [ ] Ich lese Stichproben und nicht nur Summen.
- [ ] Ich kennzeichne Vermutungen in meinen Daten.

[Zurück zur Startseite](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/README.md)
