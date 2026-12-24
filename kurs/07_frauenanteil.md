<!--
author:   Sebastian Zug
email:    sebastian.zug@informatik.tu-freiberg.de
version:  0.1.0
language: de
narrator: Deutsch Female

comment:  Eine Frage, fünf richtige Antworten: Warum der Nenner zur Antwort gehört, wie man eine Dunkelziffer schätzt und warum die Analyse Fehler der Bereinigung aufdeckt.
-->

# Wie groß war der Frauenanteil?

--{{0}}--
Eine einfache Frage. In diesem Kapitel entstehen daraus mehrere Antworten, und alle sind richtig gerechnet.

Wie viele Autobesitzende waren 1909 Frauen? Die Tabelle ist fertig, ein `groupby` genügt. Oder?

Der schnelle Weg über die Vornamen ergibt **0,27 %**. Am Ende dieses Kapitels wirst du wissen, warum diese Zahl das Vierfache
daneben liegt und warum auch die bessere Zahl nur mit einem Satz dahinter stimmt.

**In diesem Kapitel lernst du,**

- warum eine Auswertung auch die Bereinigung prüft,
- warum der Nenner Teil der Antwort ist,
- wie man eine Dunkelziffer schätzt, statt sie zu verschweigen,
- was Daten nicht sagen können.

# Erst lesen, dann rechnen

Bevor wir rechnen, lesen wir die Einträge, die als Frauen gelten und die es nicht tun. Alle Tests waren grün, trotzdem fanden
sich Fehler in beide Richtungen:

| Eintrag im Buch | Stand vorher | Problem |
|:----------------|:-------------|:--------|
| Krupp, Geheimrätin, Frau | `unklar` | „Frau“ im Feld Beruf sah keine Regel |
| Wentzel-Heckmann, Frau Baurat | `firma` | der Bindestrich wirkte wie eine Firma |
| Meyer, Fritz, Ww. | Mann | das Muster für `Ww.` passte nie |
| Gagarine, Prinz, Nicola | Frau | der Vorname überstimmte den Titel |
| François, Marie August, Notar | Frau | `Marie` war auch ein Zweitname von Männern |

Warum wurde `Ww.` nie erkannt? Das Muster endete mit `Ww\.\b`.

[( )] Das Buch schreibt `Ww.` immer klein.
[(X)] Hinter dem Punkt am Textende liegt keine Wortgrenze.
[( )] `Ww.` steht im falschen Feld.
***
Das ist die Falle aus Kapitel 3. Sie steckte in einem anderen Modul noch einmal, und auch hier gab es keine Fehlermeldung.
***

{{1}}
****
Elise Wentzel-Heckmann war die Witwe des Baurats Hermann Wentzel und stiftete der Preußischen Akademie der Wissenschaften
1,5 Millionen Mark. Der Eintrag `Krupp` steht in Bredeney, dem Stadtteil der Villa Hügel, und meint vermutlich Margarethe
Krupp. Sie wären beide aus der Auswertung gefallen.

> Eine Analyse ist die beste Prüfung der Bereinigung: Hier liest jemand die Zeilen mit einer Frage im Kopf. Korrigiert wird
> aber nie im Notebook, sondern in `src/`, mit einem Test, und dann läuft die Pipeline neu.
****

# Was zählen wir?

Nach den Korrekturen stehen dieselben Daten für fünf Antworten:

| Zählweise | Frauen | Nenner | Anteil |
|:----------|------:|-------:|-------:|
| Nur Vorname | 93 | 34.921 | 0,27 % |
| Fahrzeuge mit erkanntem Geschlecht | 427 | 35.816 | 1,19 % |
| Personen mit erkanntem Geschlecht | 398 | 32.544 | 1,22 % |
| Alle Personen | 398 | 38.225 | 1,04 % |
| Alle Fahrzeuge | 427 | 46.934 | 0,91 % |

Welche Zählweise passt zur Frage „Wie viele Autobesitzende waren Frauen?“

[( )] Alle Fahrzeuge
[(X)] Personen mit erkanntem Geschlecht
[( )] Nur Vorname
***
Gefragt ist nach Menschen, also zählt jeder einmal, auch mit drei Fahrzeugen. Firmen gehören nicht in den Nenner, und wen wir
nicht einordnen können, sagt nichts über das Verhältnis.
***

{{1}}
****
Auch diese Wahl enthält eine Annahme: Gleicher Name am gleichen Ort gilt als eine Person. Zwei `A. Müller` in Berlin fallen so
zusammen. Schreibe solche Annahmen zur Zahl dazu.
****

# Die Dunkelziffer

Wer als `A. Müller` im Buch steht, hat kein erkennbares Geschlecht. Es gibt 3.873 Personen nur mit Initialen. Theoretisch
könnten alle Frauen sein. Das ist als Grenze wahr und als Antwort nutzlos.

Besser ist eine Schätzung mit offengelegter Annahme:

```ascii
 ausgeschriebener Vorname            nur Initialen
 +-----------------------+           +-----------------------+
 | Frau am Hinweis       |           | Frau am Hinweis       |  39 gesehen
 +-----------------------+           +-----------------------+
 | Frau am Vornamen      |           | ??? unsichtbar        |  wie viele?
 +-----------------------+           +-----------------------+
   Verhältnis 1,40 : 1                 gleiches Verhältnis?
```

Bei den ausgeschriebenen Namen kommen auf eine Frau mit Hinweis insgesamt 1,40 Frauen. Wie viele verborgene Frauen ergibt das bei
39 Hinweisen?

[[16]]
[[?]] 39 mal 1,40, abzüglich der 39, die wir schon kennen.
***
39 × 0,40 sind rund 16 Frauen. Zählt man Initialen in den Nenner, steigt der Anteil von 1,09 % auf 1,14 %. Die Initialen
verschieben das Bild also kaum, wenn sich beide Gruppen gleichen.
***

{{1}}
****
Die Einträge ganz ohne Vornamen rechnen wir nicht hoch. Ein Teil von ihnen gilt gerade deshalb als Person, weil dort ein
Hinweis steht. Ihr Anteil wäre also verzerrt.
****

# Wer waren diese Frauen?

Halterinnen sehen anders aus als Halter:

| | Frauen | Männer |
|:--|--:|--:|
| Krafträder unter den Fahrzeugen | 11,7 % | 50,8 % |
| Luxus- und Sportwagen (`Lxw.`) unter den Fahrzeugen | 63,2 % | 22,5 % |
| Mit Adelstitel | 13,3 % | 1,5 % |

Mindestens 98 der 398 Frauen, also ein Viertel, sind als Witwe oder verwitwet erkennbar.

Das Kraftrad erklärt viel: Es ist mit 18.016 Fahrzeugen die häufigste Art, und dort liegt der Frauenanteil bei 0,28 %. Bei `Lxw.`
sind es 3,27 %.

Darf man daraus schließen, dass Frauen das Motorradfahren mieden?

[( )] Ja, die Zahlen zeigen es.
[(X)] Nein, die Zahlen zeigen nur, auf wen die Fahrzeuge liefen.
***
Der Unterschied ist groß, die Ursache steht aber nicht in den Daten. Vermögen und Stand der Halter erklären womöglich
mehr als die Art des Fahrzeugs.
***

# Wo lebten sie?

In den Städten mit mindestens 300 Fahrzeugen liegt der Anteil bei 2,58 %, an den übrigen Orten bei 0,90 %.

| Stadt | Frauen | Fahrzeuge | Anteil |
|:------|------:|---------:|-------:|
| München | 50 | 1.184 | 4,22 % |
| Frankfurt am Main | 18 | 431 | 4,18 % |
| Hamburg | 16 | 506 | 3,16 % |
| Köln | 12 | 461 | 2,60 % |
| Berlin | 37 | 1.457 | 2,54 % |
| Dresden | 8 | 472 | 1,69 % |
| Leipzig | 10 | 596 | 1,68 % |
| Stuttgart | 4 | 384 | 1,04 % |
| Nürnberg | 3 | 366 | 0,82 % |
| Düsseldorf | 3 | 390 | 0,77 % |

{{1}}
****
Lies diese Tabelle vorsichtig. In Stuttgart ändern zwei Frauen den Anteil um rund einen halben Prozentpunkt. Eine Rangfolge
zwischen Stuttgart, Nürnberg und Düsseldorf gibt es nicht. Der Abstand zwischen den großen Städten und dem Rest ist dagegen
deutlich, die Ursache bleibt offen.
****

# Was die Zahl nicht sagt

Die Antwort auf die Leitfrage ist ein Satz, keine Zahl:

> **Rund 1,2 % der Menschen, deren Geschlecht wir im Buch erkennen, sind Frauen. Die Initialen ändern das kaum, und über
> Fahrerinnen sagt der Wert nichts.**

Drei Grenzen gehören dazu:

- **Halterin heißt nicht Fahrerin.** Das Buch nennt, auf wen ein Fahrzeug lief. Ein Auto auf den Namen des Mannes kann die Frau
  gefahren haben, und eine Halterin kann einen Chauffeur gehabt haben.
- **Firmen verdecken Menschen.** 4.339 Fahrzeuge gehören Firmen, Inhaberinnen sind nur in Ausnahmen sichtbar.
- **Noch offene Einträge.** 1.063 Zeilen stehen auf unserer Liste für die Prüfung am Scan, 8 davon betreffen Frauen. Das ändert
  höchstens die zweite Nachkommastelle.

# Jetzt du

Im Notebook wiederholst du jeden Schritt an den Daten und veränderst in den Übungen die Annahmen.

**Notebook:** [notebooks/C_Analyse/C07_Frauenanteil.ipynb](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/notebooks/C_Analyse/C07_Frauenanteil.ipynb)

**Code:** [src/frauenanteil.py](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/src/frauenanteil.py), [src/geschlecht.py](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/src/geschlecht.py)

Das Wichtigste aus diesem Kapitel:

- [ ] Ich lese Zeilen, bevor ich Zahlen berichte.
- [ ] Ich nenne zu jedem Anteil den Nenner.
- [ ] Ich schätze Dunkelziffern mit offengelegter Annahme.
- [ ] Ich trenne, was die Daten zeigen, von dem, was ich vermute.

[Zurück zur Startseite](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/README.md)
