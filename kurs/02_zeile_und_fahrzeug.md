<!--
author:   Sebastian Zug
email:    sebastian.zug@informatik.tu-freiberg.de
version:  0.1.0
language: de
narrator: Deutsch Female

comment:  Was bedeutet eine Zeile in unserer Tabelle? Nummernbereiche und Mengenangaben im Adressbuch von 1909 ausrollen.
-->

# Eine Zeile ist nicht ein Fahrzeug

--{{0}}--
Bevor wir irgendetwas zählen, müssen wir klären, was eine Zeile unserer Tabelle überhaupt bedeutet.

Das Adressbuch von 1909 ist ein Buch über **Halter**, nicht über Fahrzeuge. Wir wollen aber Fahrzeuge zählen
und zu einem Kennzeichen auf einem Foto den passenden Eintrag finden.

**In diesem Kapitel lernst du,**

- warum die Frage „Was ist eine Zeile?“ am Anfang jeder Datenbereinigung steht,
- warum man Muster zählt, bevor man eine Regel schreibt,
- woran man sieht, dass ein Ergebnis stimmt, ohne jede Zeile zu lesen.

| | |
|:--|--:|
| Einträge im Buch | 45.455 |
| Fahrzeuge | 46.934 |

Rund 1.500 Fahrzeuge haben also keine eigene Zeile. Wo stecken sie?

# Nummernbereiche

Ein Kennzeichen besteht aus einem Bezirk und einer Nummer, etwa `I A` für Berlin und `155`. Wer mehrere
Fahrzeuge hatte, stand trotzdem meist nur einmal im Buch:

| Firma | Wohnort | Bezirk | Nummer | Typ |
|:------|:--------|:-------|:-------|:----|
| Lastkraftwagen-Betriebsgesellschaft Braunschweig | Braunschweig | B | 155-56 | LW. |
| Prestowerke, A.-G. | Chemnitz | IV | 1022-1025 | PW. |
| Hamburger Elektr. Droschk.-Automobil-Gesellschaft m.b.H. | Hamburg | HH | 900-955 | TW. |

{{1}}
****
`155-56` bedeutet 155 und 156. Der Setzer sparte sich die Ziffern, die gleich bleiben. Das ist für Menschen
bequem und für Programme eine Falle: Wörtlich genommen läuft der Bereich rückwärts.

Wie viele Fahrzeuge stehen hinter `400-20`?

[[21]]
[[?]] Ergänze zuerst die fehlenden Ziffern der zweiten Zahl.
***
`400-20` bedeutet 400 bis 420. Das sind 21 Fahrzeuge, die Grenzen zählen mit. Es sind die Wagen der
Daimler-Motorengesellschaft in Untertürkheim.
***
****

## Erst zählen, dann Regeln schreiben

--{{0}}--
Die naheliegende Regel lautet: zwei Zahlen mit einem Strich dazwischen. Sehen wir uns an, was sie übersieht.

Ersetzt man jede Zahl durch `9`, schrumpfen Tausende Werte auf wenige Muster:

| Muster | Einträge |
|:-------|---------:|
| `9` | 44.380 |
| `9-9` | 736 |
| `-` | 328 |
| `9 - 9` | 5 |
| `9--9` | 1 |
| `9/9` | 1 |
| `9,9` | 1 |
| `9a` | 1 |
| `Krone I`, `Krone II` | 2 |

Die erste Fassung unserer Pipeline prüfte nur `9-9`. Acht Einträge rutschten durch, darunter der Großherzog
von Sachsen-Weimar mit `S 1 - 2`. Er hatte in unseren Daten lange ein Auto zu wenig.

{{1}}
****
Erfassung und Setzer erzeugen selten neue Bedeutungen, aber oft neue Schreibweisen. Deshalb gilt:
**Erst die Muster zählen, dann die Regel schreiben.**

Was steckt hinter den seltenen Formen? Ordne zu:

[ [ein Bereich] [zwei einzelne Nummern] [eine Nummer] ]
[     (X)             ( )                  ( )        ] `462--63`
[     (X)             ( )                  ( )        ] `502/03`
[     ( )             (X)                  ( )        ] `728,730`
[     ( )             ( )                  (X)        ] `117a`
***
`728,730` ist eine Aufzählung: Die 729 gehört jemand anderem. `117a` ist eine einzelne Nummer mit Zusatz.
***
****

# Mengenangaben

Mehrere Fahrzeuge verstecken sich noch an einer zweiten Stelle, im Fahrzeugtyp:

| Halter | Wohnort | Bezirk | Nummer | Typ |
|:-------|:--------|:-------|:-------|:----|
| Humbser, Johann | Fürth | II S | - | 6LW. |
| Leicht, Robert | Vaihingen a. F. | III E | - | 8LW. |
| Bresch, Johann Jakob | Markirch | VI B | 185 | 2Lxw. |

`6LW.` sind sechs Lastwagen. Das betrifft nur 25 Einträge, aber es zeigt ein zweites Problem: Die meisten
haben **keine Nummer**. Sie zählen als Fahrzeuge, über ein Kennzeichen findet man sie aber nie.

Was ist die Folge, wenn wir Mengenangaben ignorieren?

[[X]] Wir zählen zu wenige Lastwagen.
[[ ]] Wir finden Kennzeichen nicht mehr.
[[X]] Der Fahrzeugtyp `6LW.` erscheint als eigene Kategorie neben `LW.`.
***
Die Nummern ändern sich durch Mengenangaben nicht. Aber Zählungen je Typ wären doppelt falsch: zu wenige
Fahrzeuge und eine Kategorie, die es gar nicht gibt.
***

# Ausrollen und neu nummerieren

Unsere Regel lautet: **eine Zeile je Fahrzeug.** In pandas ist das kurz: Für jede Zeile entsteht eine Liste
der Nummern, `explode` macht daraus Zeilen.

```ascii
 id        Halter  Nummer            idx    id_original  Halter  Kennzeichen
 17109966  Runte   462--63   --->   22239  17109966     Runte   IX-462
                                    22240  17109966     Runte   IX-463
```

Dabei geht die Eindeutigkeit der `id` verloren. Das ist gefährlich, denn ein `merge` über eine nicht eindeutige
Spalte bildet jede Kombination, ohne Fehlermeldung:

| Zwei Teiltabellen verbunden über | Zeilen |
|:---------------------------------|-------:|
| `id_original` | 59.516 |
| `idx` | 46.934 |

Wir vergeben daher einen neuen Index `idx`. Die alte `id` bleibt als `id_original` erhalten, damit jede Zeile
bis ins Buch zurückverfolgt werden kann.

Warum wird die Tabelle beim `merge` über `id_original` größer?

[( )] Weil `merge` standardmäßig fehlende Zeilen ergänzt.
[(X)] Weil jede der n Zeilen einer Flotte mit allen n Zeilen derselben Flotte verbunden wird.
[( )] Weil `id_original` Lücken enthält.
***
Eine Flotte mit 56 Fahrzeugen ergibt 56 × 56 = 3.136 Zeilen. Prüfe nach einem `merge` immer die Zeilenzahl,
oder nutze das Argument `validate="one_to_one"`.
***

# Stimmt das Ergebnis?

46.934 Zeilen liest niemand durch. Aber wir können eine Kontrolle bauen, die nicht vom Ausrollen abhängt:
Aus dem Buch lässt sich vorab ausrechnen, wie viele Fahrzeuge entstehen müssen.

$$
\text{Fahrzeuge} = \sum_{\text{Einträge}} \text{Anzahl der Nummern} \times \text{Menge}
$$

Stimmt die Summe mit der Zeilenzahl überein, ist kein Fahrzeug verloren gegangen und keines doppelt
entstanden. Solche **Invarianten** sind das wichtigste Werkzeug der Datenbereinigung.

# Was offen bleibt

Ein Kennzeichen sollte zu genau einem Fahrzeug gehören. Tatsächlich stehen 296 Kennzeichen bei mehreren
Einträgen:

| Kennzeichen | Halter | Wohnort | Typ | Seite |
|:------------|:-------|:--------|:----|------:|
| B-33 | Hermann Neumann | Bornhausen | KrR. | 17 |
| B-33 | Willi Uhlenhaut | Braunschweig | GW. | 7 |

Was könnte dahinterstecken?

[[X]] Das Fahrzeug wechselte den Halter, und beide stehen im Buch.
[[X]] Bei der Erfassung wurde eine Ziffer falsch gelesen.
[[X]] Das Buch enthält einen Druckfehler.
[[X]] Derselbe Halter steht zweimal im Buch.
***
Alles kommt infrage, und die Daten allein entscheiden es nicht. Wir löschen deshalb nichts. Für die Fotosuche
heißt das: Sie muss alle Treffer zeigen.
***

# Jetzt du

Im Notebook siehst du all das an den echten Daten und probierst die Funktionen aus `src/fahrzeuge.py` aus.

**Notebook:** [notebooks/A_PreprocessData/A01_Zeile_und_Fahrzeug.ipynb](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/notebooks/A_PreprocessData/A01_Zeile_und_Fahrzeug.ipynb)

**Code:** [src/fahrzeuge.py](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/src/fahrzeuge.py) und die [Tests](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/tests/test_fahrzeuge.py)

Das Wichtigste aus diesem Kapitel:

- [ ] Ich kann sagen, was eine Zeile in meiner Tabelle bedeutet.
- [ ] Ich zähle Muster, bevor ich eine Regel schreibe.
- [ ] Ich prüfe nach jedem `merge` die Zeilenzahl.
- [ ] Ich kann eine Invariante formulieren, die mein Ergebnis absichert.

[Zurück zur Startseite](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/README.md)
