<!--
author:   Sebastian Zug
email:    sebastian.zug@informatik.tu-freiberg.de
version:  0.1.0
language: de
narrator: Deutsch Female

comment:  Woher unsere Daten kommen: ein Buch aus 1.300 Behördenlisten, 67 Freiwillige und zehn Tage im März 2019. Und warum Rohdaten nicht das Original sind.
-->

# Die Quelle

--{{0}}--
Bevor wir etwas bereinigen, müssen wir wissen, was wir vor uns haben: was das Buch ist, wie es entstand und wie daraus
eine Tabelle wurde.

Im Dezember 1909 erschien in Stuttgart bei Greiner & Pfeiffer ein Buch mit dem Titel:

> **Die deutschen Kraftfahrzeug-Besitzer in der Reihenfolge der polizeilichen Kennzeichen**
>
> Deutsches Automobil-Adreßbuch

Es nennt auf 1.210 Seiten die Besitzer von Kraftfahrzeugen im Deutschen Reich. Du kannst es
[online lesen](http://www.digibib.tu-bs.de/?docid=00056298), die Digitale Bibliothek Braunschweig hat es gescannt.

**In diesem Kapitel lernst du,**

- wie man den Entstehungsweg einer Quelle nachzeichnet,
- wie man ein Kennzeichen von 1909 liest,
- warum Rohdaten nicht dasselbe sind wie das Original,
- wie die Ordnung einer Quelle beim Prüfen hilft.

# Wie das Buch entstand

Jedes Fahrzeug musste in einer behördlichen Liste stehen. Solche Listen gab es viele, schreibt der Verlag im Vorwort:

> „Wenn der Verlag die Aufgabe übernahm, mit fast 1300 Behörden gleichzeitig in Verbindung zu treten, so war er sich der
> Schwierigkeiten, die ihm erwachsen werden, wohl bewußt.“

Er erwähnt auch Hindernisse, die „schuld an der notwendigen öfteren Unterbrechung der Druckarbeiten waren“.

Was folgt daraus für die Aussage „1909 gab es so und so viele Fahrzeuge“?

[( )] Sie stimmt genau, das Buch ist eine amtliche Zählung.
[(X)] Sie ist eine Annäherung, denn die Listen stammen vermutlich nicht vom selben Stichtag.
[( )] Sie ist wertlos, weil ein Verlag das Buch gemacht hat.
***
Das Buch ist keine Momentaufnahme, sondern eine Sammlung von Listen, die nach und nach eintrafen. Einen gemeinsamen Stichtag
nennt das Vorwort nicht. Für uns heißt das: Das Buch taugt sehr gut für Vergleiche, aber eine exakte Zahl liefert es nicht.
***

## Was im Buch fehlt

Das Buch ist auch nicht vollständig. Am deutlichsten zeigt das **Erfurt**: Die Stadt hatte 1910 genau 111.463 Einwohner und gehörte
zum preußischen Kennzeichenbezirk `I M`, steht aber nirgends als Wohnort im Buch. Das Wort kommt nur in Adressen wie „Erfurter Str.
41a“ in Weimar und als Familienname vor.

Die Lücke ist schon gedruckt, sie entstand also nicht erst bei der Erfassung. Auf Seite 518 springen die Nummern von `I M` von 2726
auf 3001. Dass dort genau die Erfurter Fahrzeuge fehlen, liegt nahe, das Buch sagt es aber nicht. Warum sie fehlen, wissen wir
ebenfalls nicht. Naheliegend ist, dass die Liste der zuständigen Behörde fehlte.

> Eine Quelle zeigt, was erfasst wurde, nicht alles, was es gab.

Wie man so eine Lücke findet und wie groß sie insgesamt ist, zeigt [Kapitel 8](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/08_hochburgen.md).

# Ein Kennzeichen lesen

Um 1906 wurde die Vielfalt der Kennzeichen im Reich durch ein einheitliches System ersetzt. Die größeren Staaten bekamen
römische Ziffern, kleinere Staaten Buchstaben. Dahinter steht eine laufende Nummer.

| Kennzeichen | Gebiet |
|:------------|:-------|
| `A` | Anhalt |
| `H H` | Hamburg |
| `I` bis `V` | Regierungsbezirke im Königreich Sachsen |
| `I A` bis `I Z` | Preußen, zum Beispiel `I A` Berlin |
| `II A` bis `II Z` | Bayern, zum Beispiel `II A` München |
| `III A` bis `III Z` | Württemberg |
| `IV B` | Baden |
| `V O`, `V R`, `V S` | Hessen |
| `VI A`, `VI B`, `VI C` | Elsaß-Lothringen |

Lies genau hin. Wo fuhr dieses Fahrzeug?

[ [Preußen] [Sachsen] [Bayern] ]
[    ( )      (X)       ( )    ] `I 323`
[    (X)      ( )       ( )    ] `I A 323`
[    ( )      (X)       ( )    ] `II 323`
[    ( )      ( )       (X)    ] `II A 323`
***
Ein einziger Buchstabe verlegt das Fahrzeug in einen anderen Staat: `I` ist der Bezirk Bautzen, `I A` ist Berlin. Quellen nennen oft
kurz „I für Preußen“ und „II für Bayern“. Das Buch zeigt, dass es komplizierter war.
***

{{1}}
****
Insgesamt gibt es im Buch 70 Bezirke. In den Rohdaten stehen 71, weil dort die Droschken aus München als eigener Abschnitt
erfasst sind. Die Tabelle dazu haben wir aus der Inhaltsübersicht übernommen. Sie liegt in
`data/reference/kennzeichen/kennzeichen_1909.csv` und wird in Kapitel 4 wichtig: Das Kennzeichen sagt uns das Gebiet.
****

# Was für Fahrzeuge?

Das Buch erklärt seine Kürzel auf einer eigenen Seite:

| Kürzel | Bedeutung laut Buch | Zeilen |
|:-------|:--------------------|------:|
| KrR. | Kraftrad (beliebiger Zweck) | 21.034 |
| Lxw. | Wagen für Luxus-, Vergnügungs- und Sportszwecke | 10.483 |
| GW. | Wagen zu Geschäftszwecken | 3.412 |
| BW. | Wagen zu Berufszwecken (z. B. eines Arztes) | 2.392 |
| KrW. | Kraftwagen | 2.049 |
| PW. | Wagen der Fabriken und Händler für Probefahrten | 1.294 |
| LW. | Lastwagen | 1.055 |
| TW. | Taxameterdroschken und alle sonstigen im öffentlichen Fuhrverkehr verwendeten Wagen | 661 |

Drei Kürzel kommen in den Daten vor, stehen aber nicht auf dieser Seite:

| Kürzel | Erklärung | Zeilen |
|:-------|:----------|------:|
| DW. | laut GenWiki „Wagen im öffentlichen Dienst“, z. B. bei Landräten | 41 |
| KW. | keine; 7 der 17 Zeilen stammen von Buchseite 355 (Ostprignitz) | 17 |
| FW. | keine; einmal beim Magistrat der Stadt Magdeburg | 2 |

Dass `KW.` dort nicht falsch erfasst wurde, zeigt der Scan: Das Buch druckt `KW.` neben `KrR.`. Vermutlich hat eine Behörde
ihre eigenen Kürzel verwendet, und der Verlag hat sie übernommen. Belegt ist das nicht.

Welche Aussage trägt die Tabelle?

[[X]] Fast die Hälfte der Einträge sind Krafträder.
[[ ]] 10.483 Einträge sind besonders teure Autos.
[[X]] Die Kürzel beschreiben bei Wagen vor allem den Zweck.
[[ ]] Ein Arzt mit Auto ist immer ein `BW.`.
***
`Lxw.` heißt nicht Luxusauto, sondern Wagen für „Luxus-, Vergnügungs- und Sportszwecke“. Und ob ein Arzt als `BW.` geführt wurde,
hing davon ab, wie er den Wagen nutzte und wie die Behörde ihn eintrug.
***

Ein Eintrag sagt also nichts über die Marke. Die steht in diesem Buch nicht.

# Vom Buch zur Tabelle

Unsere Tabelle ist nicht das Buch. Dazwischen liegen mehrere Stufen, und jede kann etwas verändern:

```ascii
 rund 1300 Behörden   Listen der Fahrzeuge, jede für sich
        |
        v
 Verlag, Dezember 1909   gesetzt und gedruckt
        |
        v
 Digitale Bibliothek Braunschweig   Scan
        |
        v
 Verein für Computergenealogie, März 2019   von Hand erfasst
        |
        v
 CSV-Datei   45.455 Zeilen, 12 Spalten
```

Vom 16. bis 25. März 2019 gaben 67 Freiwillige des Vereins für Computergenealogie das Buch in das
Daten-Eingabe-System DES ein. Das Ergebnis ist als [Datenbank](https://des.genealogy.net/autos1909/search/index) durchsuchbar.

Die [Projektseite im GenWiki](https://wiki.genealogy.net/Deutsches_Automobil-Adre%C3%9Fbuch/Adressbuch_1909) nennt zum Abschluss
45.462 erfasste Zeilen, unsere CSV-Datei hat 45.455. Die 7 Zeilen Unterschied sind klein. Sie zeigen aber, dass unsere Datei
nicht genau dem Endstand der Datenbank entspricht. Wann sie exportiert wurde, wissen wir nicht.

Zehn Tage für ein Buch mit über 1.200 Seiten sind beeindruckend. Trotzdem gilt für jede Erfassung:

| Spur | In der Tabelle | Im Buch |
|:-----|:---------------|:--------|
| Ziffer falsch gelesen | Zschabran, Nummer 323 | 523 |
| Zeile mehrfach eingetragen | Rochow, fünf Zeilen | eine Zeile |
| Seitenzahl vertauscht | Seite 1014 leer, Seite 1016 mit 73 Zeilen | Seite 1014 hat Einträge |
| Name falsch gelesen | `Frankenthai` | Frankenthal |

Das ist keine Kritik an der Leistung der Freiwilligen. Ohne sie gäbe es diesen Kurs nicht. Aber:

> Rohdaten sind nicht das Original. Sie sind das Ergebnis von Menschen und Technik.

Ob Texterkennung beteiligt war, wissen wir nicht. Die Berichte nennen nur die Eingabe durch Freiwillige. Fehler wie `llmenau` statt
`Ilmenau` sehen allerdings nach Texterkennung aus. Wir sprechen deshalb allgemein von **Lesefehlern**.

# Die Ordnung als Werkzeug

Das Buch ist nach Bezirk und Nummer sortiert, unsere Tabelle nicht. Die Sortierung im Buch ist trotzdem ein Geschenk: Jede Zeile hat
dadurch Nachbarn, die ihr widersprechen können.

Auf Seite 115 steht der Bezirk `I`. Das sind die kleinsten Nummern dieser Seite:

| Nummer | Name |
|--:|:--|
| 323 | Zschabran |
| 342 | Zachmann |
| 521 | Schmidt |
| 522 | Käppel |
| 525 | Hähnel |

Was schließt du daraus?

[( )] Zschabran und Zachmann wurden nachträglich ins Buch gesetzt.
[(X)] Ihre Nummern sind wahrscheinlich falsch, die Seite beginnt erst bei 521.
[( )] Die Seite 115 ist falsch sortiert.
***
Der Scan bestätigt es: Dort stehen 523 und 542. An der einzelnen Zeile hätte das niemand gesehen.

Deshalb gilt: Nutze die Struktur der Quelle. Jede Sortierung, Summe oder Zwischenüberschrift ist eine kostenlose Prüfung.
***

# Jetzt du

Im Notebook verschaffst du dir selbst einen Überblick über die Rohdaten und spürst Lesefehler auf. Den Scan brauchst du dafür
nur für die Gegenprobe.

**Notebook:** [notebooks/A_PreprocessData/A00_Die_Quelle.ipynb](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/notebooks/A_PreprocessData/A00_Die_Quelle.ipynb)

**Quellen:**

- Das Buch: [Digitale Bibliothek Braunschweig](http://www.digibib.tu-bs.de/?docid=00056298)
- Die Erfassung: Verein für Computergenealogie, [Deutsche Autokennzeichen 1909 und ihre Besitzer](https://www.compgen.de/2019/03/deutsche-autokennzeichen-1909-und-ihre-besitzer/) und [Der NDR stöbert im „Deutschen Automobil-Adreßbuch“ von 1909](https://www.compgen.de/?p=67420)
- Das Erfassungsprojekt: [Projektseite im GenWiki](https://wiki.genealogy.net/Deutsches_Automobil-Adre%C3%9Fbuch/Adressbuch_1909) mit Bearbeitungsstand und Abkürzungen

Das Wichtigste aus diesem Kapitel:

- [ ] Ich kann den Weg meiner Daten von der Quelle bis zur Tabelle beschreiben.
- [ ] Ich schlage nach, was eine Quelle selbst über ihre Kürzel sagt.
- [ ] Ich unterscheide zwischen Rohdaten und Original.
- [ ] Ich nutze die Ordnung einer Quelle als Prüfung.

[Weiter zu Kapitel 2](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/02_zeile_und_fahrzeug.md)

[Zurück zur Startseite](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/README.md)
