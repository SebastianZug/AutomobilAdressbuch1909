<!--
author:   Sebastian Zug
email:    sebastian.zug@informatik.tu-freiberg.de
version:  0.1.0
language: de
narrator: Deutsch Female

comment:  Wo das Automobil zu Hause war: Warum Erfurt keine Autos hat, wie man eine Quelle gegen die amtliche Statistik prüft und warum die Ebene über die Rangliste entscheidet.
-->

# Wo waren die Automobilhochburgen?

--{{0}}--
Wir suchen die Hochburgen und stoßen zuerst auf eine Stadt ohne ein einziges Auto.

Rechnet man Fahrzeuge je 10.000 Einwohner, steht am Ende der Liste der Großstädte:

| Stadt | Einwohner 1910 | Fahrzeuge in der Tabelle |
|:------|-------:|-------:|
| Gelsenkirchen | 169.513 | 71 |
| Halle an der Saale | 180.843 | 1 |
| Erfurt | 111.463 | 0 |

Was stimmt hier nicht?

[( )] 1909 gab es in Erfurt tatsächlich kein Automobil.
[( )] Unsere Ortsauflösung hat Erfurt falsch zugeordnet.
[(X)] Das lässt sich aus der Tabelle allein nicht sagen.
***
Beides klingt erst einmal möglich. Dass Erfurt im Buch fehlt, weißt du schon aus Kapitel 1. Wer nur die Tabelle sieht, weiß das nicht:
Bevor wir eine Null deuten, müssen wir herausfinden, woher sie kommt.
***

**In diesem Kapitel lernst du,**

- warum eine Null zweierlei bedeuten kann,
- wie man eine Quelle gegen eine unabhängige Quelle prüft,
- warum die Vergleichsebene die Rangliste bestimmt,
- warum man zur Spitze einer Liste die Zeilen lesen muss.

# Was fehlt?

Erfurt gehörte zum Königreich Preußen, Provinz Sachsen, Kennzeichen `I M`. Der erste Verdacht trifft die eigene Bereinigung. Das ist
schnell geprüft: In der Rohdatei steht Erfurt in keiner Zeile als Wohnort, und die Textebene des Scans kennt es nur aus Adressen wie `Erfurter Straße` und als Familiennamen.

Den Beleg liefern die Nummern, denn sie laufen im Buch sortiert durch. Auf Seite 518 steht:

| Nummer | Wohnort |
|-------:|:--------|
| 2543 | Nordhausen |
| 2704 | Langensalza |
| 2726 | Langensalza |
| 3001 | Mühlberg |

Hier fehlen 434 Nummern zwischen Kreisen des Regierungsbezirks Erfurt, und der Sprung ist gedruckt. Welche Behörde genau dahintersteckt,
sagt das Buch nicht. Sicher ist aber: **Die Lücke steckt im Buch selbst.** Erfurt hatte Automobile, sie stehen nur nicht hier.

Das Vorwort nennt den Weg, auf dem das Buch entstand: Der Verlag trat „mit fast 1300 Behörden gleichzeitig in Verbindung“.

Warum macht das Lücken wahrscheinlich?

[( )] Weil 1.300 Behörden zu viel Papier sind.
[(X)] Weil jede Behörde eine eigene Liste führte. Fehlt eine Liste, fehlt eine ganze Stadt.
[( )] Weil Behörden keine Automobile kannten.
***
Das Buch war keine amtliche Statistik, sondern eine Sammlung von Einzellisten. Fehler dieser Art treffen ganze Orte statt
einzelner Zeilen.
***

{{1}}
****
Ein Blick auf die Daten findet 27 Orte ab 15.000 Einwohnern mit weniger als einem Fahrzeug je 10.000 Einwohner. Darunter sind
Erfurt, Halle, Potsdam, Herne, Hamm, Iserlohn, Siegen und Soest, zusammen leben dort 1,06 Millionen Menschen.

Nicht alles auf einer solchen Liste ist eine Lücke des Buchs: Beim ersten Durchlauf stand hier auch `Küstrin`. Das Buch schreibt `Küstrin-Altst.` und `Küstrin-Neustadt`, unsere
Ortsauflösung hatte das nicht zugeordnet. Der Fehler ist behoben, jetzt hat Küstrin 18 Fahrzeuge. Die Liste bleibt ein Hinweis, kein Beweis.

> Eine Null kann bedeuten, dass etwas nicht da war, oder dass niemand es gemeldet hat. Das sieht man ihr nicht an.
****

# Die Gegenprobe

Eine Quelle prüft man mit einer anderen, die davon unabhängig ist. Das Statistische Jahrbuch für das Deutsche Reich nennt den
amtlich gezählten Bestand am 1. Januar 1910:

| Gebiet | amtlich | Buch | Anteil |
|:-------|-------:|---:|------:|
| Berlin und Brandenburg | 7.512 | 5.739 | 76 % |
| Westpreußen | 647 | 531 | 82 % |
| Provinz Sachsen | 2.021 | 1.813 | 90 % |
| Bayern | 6.017 | 5.770 | 96 % |
| Schlesien | 2.215 | 2.198 | 99 % |
| Ostpreußen | 488 | 491 | 101 % |
| Rheinland | 4.825 | 5.054 | 105 % |
| **Deutsches Reich** | **49.941** | **46.934** | **94 %** |

Stimmt der Satz „Das Buch enthält alle Fahrzeuge des Reichs“?

[( )] Ja, 94 % sind praktisch alles.
[(X)] Nein: Im Mittel ist es gut, aber die Lücken sind ungleich verteilt.
***
Für Schlesien kann man dem Buch fast aufs Fahrzeug trauen, für Brandenburg nicht. Eine Gesamtzahl verdeckt genau das, was für einen
regionalen Vergleich zählt.
***

{{1}}
****
Warum liegen manche Gebiete über 100 %? Der Vergleich ist keine exakte Prüfung: Die Stichtage unterscheiden sich, das Buch erschien
im Dezember 1909, abgemeldete Fahrzeuge können noch in einer Liste gestanden haben, und aus Kapitel 1 kennen wir vervielfachte Zeilen.
Für die Größenordnung reicht der Vergleich, für einzelne Fahrzeuge nicht.
****

# Die Bundesstaaten

Weil die Lücken ungleich verteilt sind, nehmen wir für die Bundesstaaten die amtliche Zahl und das Gemeindeverzeichnis 1910:

| Bundesstaat | Fahrzeuge je 10.000 Einwohner |
|:------------|--:|
| Elsaß-Lothringen | 15,3 |
| Sachsen (Königreich) | 10,7 |
| Baden | 10,0 |
| Hamburg | 9,7 |
| Württemberg | 9,5 |
| Bayern | 8,7 |
| Preußen | 6,6 |

Das Buch allein ergäbe für Preußen 5,8.

{{1}}
****
Preußen reicht von Berlin bis Ostpreußen, ein Durchschnitt sagt dort wenig. Wir brauchen kleinere Einheiten, und damit beginnt das
nächste Problem.
****

# Die Ebene entscheidet

Dieselben Daten, drei Ranglisten:

| Ebene | Spitze | je 10.000 Einwohner |
|:------|:-------|--:|
| Großstädte ab 100.000 | München | 24,5 |
| Kreise ab 20.000 | Neckarsulm | 27,8 |
| Orte ab 5.000 | Grunewald | 138,3 |

Ist Grunewald die größte Automobilhochburg des Reichs?

[( )] Ja, der Wert ist eindeutig.
[(X)] Nur für die Frage nach Villenvierteln: Der Ort hatte 6.147 Einwohner und war ein Vorort.
***
Je kleiner die Einheit, desto extremer die Spitze. Grunewald zählte als eigene Gemeinde, ein gleich reiches Viertel in Berlin
würde in der Stadt verschwinden.
***

{{1}}
****
Auch die Stadtgrenze ist nur eine Grenze auf dem Papier: Berlin hat 12,3 Fahrzeuge je 10.000 Einwohner, Charlottenburg 14,4,
Schöneberg 14,2 und Rixdorf 2,9. Eine Zahl für „Berlin“ sagt also wenig über die ganze Stadtregion.
****

{{2}}
****
Diese Zahlen waren erst falsch. Charlottenburg hatte zuerst 102 Fahrzeuge und sah aus wie eine weitere Lücke. Im Buch steht über dem
Abschnitt **Stadt Charlottenburg**, die Zeilen nennen nur die Straße, und beim Erfassen wurde daraus der Wohnort `Berlin`. Die Spalte
`Kreis/Stadt` hat die Überschrift bewahrt, 426 Zeilen wurden dadurch korrigiert. Die Rangliste hatte dabei ganz plausibel ausgesehen.
****

# Lies die Spitze

Eine Rangliste sagt, wer oben steht, aber nicht warum. Dafür muss man die Zeilen lesen:

| Ort oder Kreis | Auffällig | Was dahintersteckt |
|:---------------|:----------|:-------------------|
| Neckarsulm | 24 von 49 Fahrzeugen sind `PW.` | Probewagen der Neckarsulmer Fahrradwerke (NSU) |
| Rüsselsheim | 22 von 38 sind `PW.` | Probewagen bei Opel |
| Kreis Hadersleben | 94 % Krafträder | Kraftrad-Hochburg |
| Kreis Tettnang | 81 % Krafträder | Kraftrad-Hochburg am Bodensee |

Was bedeutet das für die Frage nach der Hochburg?

[[X]] Fabrikorte zeigen die Hersteller, nicht die Menschen vor Ort.
[[X]] Krafträder und Wagen sollte man getrennt ansehen.
[[ ]] Neckarsulm muss aus den Daten gelöscht werden.
***
Die Einträge sind echt, nur beantworten sie eine andere Frage. Daten löschen wir nicht, wir zeigen, was in der Zahl steckt.
***

{{1}}
****
Auch diese Spalte hat eine Grenze: Für Teile von Elsaß-Lothringen, Hessen-Nassau und Sachsen nennt das Buch oft keinen Typ. Straßburg
hat in der Tabelle ein einziges Kraftrad, aber 322 Fahrzeuge ohne Typ.
****

# Die Antwort

- **Bundesstaaten:** Elsaß-Lothringen führt deutlich, Preußen liegt weit hinten.
- **Große Städte:** München steht klar vorn, vor Straßburg, Stuttgart und Wiesbaden.
- **Regionen:** Der Südwesten vom Elsass bis zum Bodensee und das Königreich Sachsen sind dicht besetzt, der Osten Preußens dünn.
- **Kleine Orte:** Sie zeigen Villenviertel und Fabrikstandorte, keine Regionen.

Warum das so war, steht nicht in diesen Daten. Vermögen, Industrie und Straßen wären Kandidaten, geprüft haben wir sie nicht.

# Jetzt du

Im Notebook suchst du die Lücken selbst, siehst die Karte und veränderst die Schwellen.

**Notebook:** [notebooks/C_Analyse/C08_Hochburgen.ipynb](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/notebooks/C_Analyse/C08_Hochburgen.ipynb)

**Code:** [src/hochburgen.py](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/src/hochburgen.py)

**Quelle der amtlichen Zählung:** [Statistisches Jahrbuch für das Deutsche Reich 1910, S. 121](https://digi.bib.uni-mannheim.de/fileadmin/statjahrb/514401303_1910/pdf/514401303_0155.pdf)

Das Wichtigste aus diesem Kapitel:

- [ ] Ich frage bei einer Null, woher sie kommt.
- [ ] Ich prüfe eine Quelle gegen eine unabhängige Quelle.
- [ ] Ich nenne zu jeder Rangliste Bezug und Ebene.
- [ ] Ich lese die Zeilen hinter der Spitze einer Liste.

[Zurück zur Startseite](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/README.md)
