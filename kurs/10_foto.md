<!--
author:   Sebastian Zug
email:    sebastian.zug@informatik.tu-freiberg.de
version:  0.1.0
language: de
narrator: Deutsch Female

comment:  Ein Kennzeichen auf einem Foto führt ins Buch. Aber was beweist ein Treffer? Warum die meisten Verlesungen unbemerkt bleiben, und wie ein Foto von 1911 die Tabelle prüft.
-->

# Was verrät ein Kennzeichen auf einem alten Foto?

--{{0}}--
Dieses Bild stammt von der Prinz-Heinrich-Fahrt 1911. Es zeigt einen Mann, der an seinem Auto arbeitet, und hinten am Wagen ein Kennzeichen.

![Prinz Heinrich von Preußen arbeitet an seinem Auto, hinten am Wagen das Kennzeichen IP 1035](https://upload.wikimedia.org/wikipedia/commons/1/14/Prinz_Heinrich-Fahrt_1911_-_Prinz_Heinrich_repariert_sein_Auto.jpg "Prinz-Heinrich-Fahrt 1911")

Foto: Prinz-Heinrich-Fahrt 1911, Fotograf unbekannt, Public Domain laut [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Prinz_Heinrich-Fahrt_1911_-_Prinz_Heinrich_repariert_sein_Auto.jpg).

Das Schild zeigt `IP 1035`. Im Buch steht dazu genau ein Eintrag. Die Suche dauert eine Zeile Code, sie ist nicht das Thema dieses Kapitels.
Das Thema ist die Frage danach: **Was beweist ein Treffer?**

**In diesem Kapitel lernst du,**

- wie viel ein Kennzeichen schon ohne Suche verrät,
- warum eine Suche nach Text mehr als genaue Gleichheit braucht,
- warum ein Treffer allein kein Beleg ist,
- wie zwei unabhängige Wege einen Beleg ergeben.

# Was ein Kennzeichen sagt

Am 1. Oktober 1906 wurde eine einheitliche Regelung erlassen, die ab dem 1. Oktober 1907 in den 26 Bundesstaaten galt
([Wikipedia](https://de.wikipedia.org/wiki/Kfz-Kennzeichen_(Deutschland))). Das Kennzeichen besteht aus zwei Teilen:

```ascii
  II A  1541
  | |    |
  | |    +---- laufende Nummer im Bezirk
  | +--------- Bezirk (München)
  +----------- Land (Bayern)
```

Die römische Zahl steht für das Land, der Buchstabe für den Bezirk. Sachsen zählt nur römisch von `I` bis `V`, kleinere Staaten haben Buchstaben wie `HH`
oder `A`. Das Buch nennt 71 Bezirke. Auch wenn die Nummer unlesbar ist, sagt der Bezirk, woher ein Fahrzeug kommt.

Ordne zu:

[ [Preußen] [Bayern] [Sachsen] ]
[   (X)       ( )      ( )     ] I A
[   ( )       (X)      ( )     ] II A
[   ( )       ( )      (X)     ] II
[   (X)       ( )      ( )     ] I Z
***
Vorsicht bei `II`: Ohne Buchstaben ist das nicht Bayern, sondern der Regierungsbezirk Dresden. Ein unscheinbares Zeichen entscheidet über das Land.
***

# Von der Lesung zur Suche

Die Tabelle enthält `IIA-1541`. Wer von einem Foto abliest, schreibt vielleicht `II A 1541`, `ii-a 1541` oder `11A 1541`, weil eine römische `I` wie eine `1` aussieht.
`foto.lesen` macht daraus immer dasselbe.

Wie viele Zeichen sind sicher? Oft nicht alle. Ein `?` steht deshalb für ein unlesbares Zeichen, ein `*` für einen Rest:

| Unlesbare Ziffern | Passende Kennzeichen (Median) |
|:------------------|-----------------------------:|
| 1 | 6 |
| 2 | 43 |
| 3 | 282 |

Sechs Kandidaten kann man von Hand durchgehen, 282 nicht. Hier hilft eine weitere Spalte: Ein Kraftrad oder ein Wagen ist auf dem Foto zu erkennen.

{{1}}
****
Dazu kommt: 299 Kennzeichen stehen mehrfach im Buch, 272 davon bei verschiedenen Haltern. Das sind Druck- oder Lesefehler oder tatsächliche Dopplungen,
die Tabelle kann das nicht entscheiden. Die Suche muss deshalb **alle** Treffer zeigen, niemals nur den ersten.
****

# Was beweist ein Treffer?

Angenommen, du liest eine 3 als 8. Bemerkst du das?

Du bemerkst es nur, wenn es das falsche Kennzeichen nicht gibt. Sonst liefert die Suche einen Namen, und nichts daran sieht falsch aus. Wir können das
vollständig durchrechnen: alle Kennzeichen, jede Ziffer, jede Verwechslung.

Schätze zuerst: Wie viel Prozent der Verlesungen treffen ein anderes echtes Kennzeichen?

[( )] etwa 5 %
[( )] etwa 20 %
[(X)] etwa 60 %
***
59,1 % bei Ziffern, die sich ähneln, 58,1 % bei allen Ziffern. Die Nummern eines Bezirks sind dicht belegt.
***

{{1}}
****
| Nummer mit | Verlesung trifft ein echtes Kennzeichen |
|:-----------|---------------------------------------:|
| 1 Stelle | 85 % |
| 2 Stellen | 76 % |
| 3 Stellen | 64 % |
| 4 Stellen | 55 % |

93 % aller Kennzeichen haben mindestens einen echten Nachbarn, von dem sie nur eine ähnliche Ziffer trennt.

> Ein Treffer zeigt nur, dass es dieses Kennzeichen gibt. Er zeigt nicht, dass du richtig gelesen hast.
****

Welche Prüfung hilft bei einer Verlesung am meisten?

[( )] Die Suche ein zweites Mal ausführen
[(X)] Etwas vergleichen, das nicht aus dem Kennzeichen stammt
[( )] Nur Kennzeichen mit vier Stellen zulassen
***
Ein zweiter Blick auf dieselbe Quelle prüft nichts. Die Fahrzeugart zum Beispiel senkt die unbemerkten Verlesungen von 59 % auf 39 %, der Wohnort, wenn man den
Aufnahmeort kennt und das Fahrzeug zu Hause war, auf 21 %. Am stärksten ist ein Name im Bildtext.
***

# Kein Treffer

Auch die leere Antwort muss man lesen können.

| Antwort | Bedeutet |
|:--------|:---------|
| unbekannter Bezirk | Lesefehler, oder gar kein deutsches Kennzeichen |
| kein Treffer | Das Kennzeichen kann trotzdem echt sein |

Warum kann ein Kennzeichen ohne Treffer echt sein? Kapitel 8 hat die Antworten: Das Buch enthält rund 94 % der amtlich gezählten Fahrzeuge, und aus `I M`
fehlt die Liste von Erfurt, die Nummern springen von 2543 auf 2704. Außerdem zeigt das Buch nur den Stand von 1909, und 374 Zeilen haben keine Nummer.

Ob ein Kennzeichen beim Verkauf mitging, sagt das Buch nicht. Je weiter ein Foto von 1909 entfernt ist, desto vorsichtiger muss man sein.

# Die Probe an echten Fotos

Ein KI-Agent hat auf Wikimedia Commons nach Fotos von 1906 bis 1914 gesucht und Kennzeichen abgelesen, ohne die Tabelle zu kennen. Das ist
wichtig: Wer die Antwort kennt, liest sie hinein. Von 26 geladenen Bildern war genau eines vollständig lesbar.

Nennt der Bildtext eine Person, führen zwei unabhängige Wege ins Buch, von der Nummer und vom Namen:

```ascii
 Schild "IP 1035"  ----> Zeile im Buch <---- Bildtext "Prinz Heinrich"
```

| Foto | Gelesen | Ergebnis |
|:-----|:--------|:---------|
| Prinz Heinrich, 1911 | `IP 1035` | Beide Wege treffen sich |
| Brennabor, Motorfahrertag | `E 268`, linker Rand unsicher | Führt nur zu `IE-268`, Brennaborwerke; der Bildtext nennt einen Brennabor |
| Arthur Henney, 1910 | `IT`, Nummer nicht sichtbar | Bezirk passt zu `IT-1473`, Nummer offen |
| Ankunft Bad Homburg, 1910 | `?P-10?5` | Passt, zählt aber nicht: Lesung beeinflusst |
| Herkomer-Konkurrenz, 1907 | `IZ 1??5` | Bildtext nennt einen bayerischen Herzog, `I Z` ist die Rheinprovinz |
| Marc Sorel, 1906 | `HK 42` | Vermutlich Startnummer, kein Kennzeichen |
| Ferdinand Porsche, 1910 | `AB 50…` | Österreichisch |

Das Foto von 1911 ist zwei Jahre jünger als das Buch, und das Kennzeichen gehört noch demselben Halter. Das Buch nennt vier Kennzeichen für Prinz Heinrich unter
1.401 im Bezirk `I P`: Ein Zufall ist das kaum.

Beim Brennabor ist sogar das Schild unvollständig. Trotzdem bleibt nur ein Eintrag übrig, und die Firma hat nur 13 der 2.185 Kennzeichen im Bezirk `I E`.
Auch unsichere Lesungen können also belastbar sein, wenn eine zweite Quelle sie stützt.

{{1}}
****
Der Fall Herkomer ist genauso lehrreich. Das Kennzeichen widerspricht dem Bildtext. Wer hat recht? Das bleibt offen: Das Foto ist älter als das Buch, die Ziffern sind
kaum lesbar, und vor allem:

> Das Buch nennt den Halter, nicht den Fahrer.

Sieben Fotos sind außerdem keine Messung. Sie zeigen, dass das Verfahren funktionieren kann, nicht wie oft.
****

# Jetzt du

Im Notebook durchsuchst du das Buch selbst, misst die Verlesungen und veränderst die Annahmen.

**Notebook:** [notebooks/C_Analyse/C10_Foto.ipynb](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/notebooks/C_Analyse/C10_Foto.ipynb)

**Code:** [src/foto.py](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/src/foto.py)

Ohne Python geht es auf der [öffentlichen Seite](https://sebastianzug.github.io/AutomobilAdressbuch1909/): Sie sucht genauso wie `src/foto.py`, ein Test bindet beide aneinander.

Das Wichtigste aus diesem Kapitel:

- [ ] Ich kann ein Kennzeichen von 1909 grob verorten.
- [ ] Ich weiß, warum die Suche alle Treffer zeigen muss.
- [ ] Ich verwechsle einen Treffer nicht mit einem Beleg.
- [ ] Ich suche nach einer Prüfung, die nicht aus derselben Quelle stammt.

[Zurück zur Startseite](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/README.md)
