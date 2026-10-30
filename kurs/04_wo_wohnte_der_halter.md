<!--
author:   Sebastian Zug
email:    sebastian.zug@informatik.tu-freiberg.de
version:  0.1.0
language: de
narrator: Deutsch Female

comment:  Ortsnamen von 1909 zuordnen, Koordinaten aus dem Geschichtlichen Ortsverzeichnis holen und die heutige Gemeinde bestimmen. Und warum Ulm zunächst auf der Alb lag.
-->

# Wo wohnte der Halter?

--{{0}}--
Ein Ortsname sieht harmlos aus. In diesem Kapitel zeigt sich, wie viel Wissen nötig ist, um ihn richtig zuzuordnen.

Für die Frage nach den Automobilhochburgen brauchen wir zu jedem Eintrag einen Ort auf der Karte. Im Buch steht
aber nur ein Name, und der genügt nicht:

| Kennzeichen | Wohnort | Gemeinde 1910 | Gemeinde heute |
|:------------|:--------|:--------------|:---------------|
| I T | Frankfurt | Frankfurt am Main | Frankfurt am Main |
| VI B | Münster | Münster, Kreis Colmar | Munster (Frankreich) |
| I S | Linden | Linden in Hannover | Hannover |
| I K | Neustadt | Neustadt (Oberschlesien) | Prudnik (Polen) |
| IV B | Adelsheim | Adelsheim | Adelsheim |

**In diesem Kapitel lernst du,**

- wie man Zusatzwissen aus der Quelle als Filter nutzt,
- wie man Daten über eine feste Kennung verbindet,
- wie man eine Zuordnung prüft, die plausibel aussieht,
- warum eine unsichere Zuordnung besser ist als eine geratene.

Der Weg führt über drei Stationen:

```ascii
 Name im Buch  -->  Gemeinde 1910  -->  Punkt auf der Karte  -->  Gemeinde heute
                    Gemeinde-          Geschichtliches           Grenzen von heute
                    verzeichnis 1910   Ortsverzeichnis (GOV)     (VG250, LAU, OSM)
```

# Ein Name ist kein Ort

Das **Gemeindeverzeichnis 1910** führt 79.086 Gemeinden mit Einwohnerzahl und Kreis. Der erste Versuch liegt nahe:
den Namen dort nachschlagen. Das ergibt:

| Name | Treffer | Problem |
|:-----|-------:|:--------|
| Frankfurt | 1 | Das ist ein Ort im Kreis Scheinfeld in Bayern. |
| Münster | 16 | Welches? |
| Neustadt | 15 | Welches? |
| Linden | 15 | Die Stadt bei Hannover ist nicht unter diesem Namen dabei. |

Warum findet die Suche nach „Frankfurt“ nicht die Großstadt?

[( )] Weil Frankfurt 1910 noch keine eigene Gemeinde war.
[(X)] Weil sie im Verzeichnis „Frankfurt am Main“ heißt.
[( )] Weil das Verzeichnis nur Dörfer enthält.
***
Das Buch kürzt, das Verzeichnis schreibt aus. Der exakte Vergleich findet das Dorf und meldet einen scheinbar
sauberen, eindeutigen Treffer. Falsche Treffer dieser Art sind gefährlicher als gar keine.
***

{{1}}
****
Ein naheliegender Ausweg: bei mehreren Treffern die größte Gemeinde im Reich nehmen. Damit landen 1.712 Einträge
in einem anderen Kreis als mit dem Kennzeichen, darunter 145 Frankfurter in Bayern.
****

# Das Kennzeichen verrät das Gebiet

Die Lösung steckt im Buch selbst. Seit 1906 nennt das Kennzeichen die Region, und das Buch ist danach sortiert:

| Kennzeichen | Gebiet |
|:------------|:-------|
| I A bis I Z | Preußen, der Buchstabe nennt die Provinz |
| I bis V | Königreich Sachsen |
| II A bis II Z | Bayern |
| III A bis III Z | Württemberg |
| IV B | Baden |
| V O, V R, V S | Hessen |
| VI A bis VI C | Elsaß-Lothringen |

Wir suchen also nur noch im passenden Gebiet. Ein Fallstrick bleibt: Drei Gebiete heißen Sachsen.

Ordne die Kennzeichen zu:

[ [Königreich Sachsen] [Provinz Sachsen] [Großherzogtum Sachsen] ]
[         (X)                ( )                 ( )             ] II
[         ( )                (X)                 ( )             ] I M
[         ( )                ( )                 (X)             ] S
***
„Sachsen“ allein ist also kein brauchbarer Schlüssel. Das Kennzeichen ist es.
***

## Zwei Angaben kontrollieren sich

Jedes Kennzeichen belegt im Buch einen zusammenhängenden Seitenblock. Ein Eintrag mit `VI B` steht aber auf Seite
1058, mitten im Block von Baden. Was ist hier passiert?

[( )] Der Halter war aus dem Elsass nach Baden gezogen.
[(X)] Bei der Erfassung wurde aus `IV B` ein `VI B`.
[( )] Das Buch hat seine Seiten falsch sortiert.
***
Ein Blick in den Scan bestätigt es: Dort steht „IV B, Bezirk Adelsheim“. 16 Einträge sind so betroffen, und die
Pipeline korrigiert sie.
***

{{1}}
****
> Redundanz in einer Quelle ist wertvoll. Wenn zwei Angaben dasselbe aussagen und sich widersprechen, hast du einen
> Fehler gefunden, ohne das Original zu kennen.
****

# Schreibweisen angleichen

Selbst im richtigen Gebiet stimmen die Namen oft nicht überein. Drei Quellen von Abweichungen kommen zusammen:

| Ursache | Im Buch | Im Verzeichnis |
|:--------|:--------|:---------------|
| Schreibweise von 1909 | Köthen | Cöthen |
| Abkürzung | Winsen a. L | Winsen an der Luhe |
| Texterkennung (OCR) | Frankenthai | Frankenthal |
| Texterkennung (OCR) | llmenau | Ilmenau |

Welchen Fehler hat die Texterkennung in `llmenau` gemacht?

[[ (großes I als kleines l gelesen) | Buchstabe verdoppelt | Umlaut verloren ]]

{{1}}
****
Ein unscharfer Vergleich würde vieles davon finden, aber auch zu viel: **Kreuz** und **Kreutz** sind zwei
verschiedene Orte. Deshalb gilt die Ähnlichkeitssuche nur im Gebiet und erst ab 7 Buchstaben. Das Ergebnis wird
als unsicher markiert.
****

# Ehrlich bleiben

Nicht jede Zuordnung ist gleich gut. Die Spalte `_GV_Match_Qualitaet` hält fest, wie sie zustande kam:

| Stufe | Bedeutung | Einträge |
|:------|:----------|--------:|
| sicher | nur einmal im Reich oder im Gebiet | 36.205 |
| meist richtig | Kreisangabe oder Schreibweise half | 3.676 |
| unsicher | größte Gemeinde gewählt, ähnlicher Name, außerhalb des Gebiets | 3.698 |
| keine Gemeinde | nicht gefunden, Ausland, kein Ort angegeben | 3.355 |

Ein Beispiel für `ausserhalb_gebiet`: Das Gemeindeverzeichnis kennt Karlshorst nur in Westpreußen und Pommern.
Die Halter mit dem Kennzeichen `I E` stammen aber aus der Provinz Brandenburg: Sie wohnten bei Berlin.

Warum ist es besser, diesen Treffer zu markieren, als ihn zu übernehmen oder zu löschen?

[[X]] Wer rechnet, kann unsichere Fälle selbst ausschließen oder prüfen.
[[X]] Der Name bleibt erhalten und lässt sich später mit einer anderen Quelle klären.
[[ ]] Markierte Einträge sind automatisch richtig.
***
Das ist derselbe Grundsatz wie bei den Vornamen in Kapitel 3: Eine Vermutung darf in die Daten, aber nur als
Vermutung erkennbar.
***

# Die Brücke: das GOV

Das Gemeindeverzeichnis endet im Dezember 1910. Es hat keine Koordinaten und keine Kennung, die andere Daten
anschließt. Beides liefert das **Geschichtliche Ortsverzeichnis** (GOV), ein Gemeinschaftsprojekt des Vereins für
Computergenealogie: Jeder Ort hat dort eine feste Kennung und eine Geschichte.

Das hilft besonders bei Orten, die im Verzeichnis fehlen, wie Stötteritz:

```ascii
 STOITZJO61FH  Gemeinde Stötteritz       bis 31.12.1909
                        |
                  1.1.1910 eingemeindet
                        v
 STOIT1JO61FH  Teil von Leipzig          ab 1.1.1910
```

Warum findet sich Stötteritz nicht im Gemeindeverzeichnis, obwohl es 1909 eine eigene Gemeinde war?

[( )] Das Verzeichnis ist unvollständig.
[(X)] Das Verzeichnis zeigt den Stand von Dezember 1910, und da gehörte Stötteritz schon zu Leipzig.
[( )] Der Name ist falsch geschrieben.
***
Das ist kein Fehler, sondern Geschichte: Quelle und Referenz haben verschiedene Stichtage. Über solche Ortsteile
finden 1.342 Einträge doch noch ihren Ort, zum Beispiel Kalk (Köln) und Langfuhr (Danzig).
***

{{1}}
****
Wichtig ist auch, wie wir abfragen: nicht Ort für Ort, sondern **kreisweise**. Eine Anfrage liefert alle Gemeinden
eines Kreises zum Stichtag. Das schont den Dienst und verringert die Verwechslungsgefahr bei Namen wie Neustadt.
Am Ende haben 44.323 von 46.934 Einträgen Koordinaten, das sind **94,4 %**.
****

# Warum Ulm auf der Alb lag

Eine Koordinate ist eine Zahl, und Zahlen sehen immer gleich vertrauenswürdig aus. Der Punkt der Gemeinde Ulm lag im
GOV 15 km nördlich der Stadt, bei Lonsee. Der Punkt von Konstanz lag in Überlingen.

Der Grund: Für viele Gemeinden berechnet das GOV die Lage als Mittelpunkt aller Orte, die dazugehören.

| Objekt | Breite | Abstand zum Ulmer Münster |
|:-------|:-------|-------------------------:|
| Gemeinde Ulm | 48.51879291139241 | 15,2 km |
| Siedlung Ulm | 48.397 | 0,2 km |

Woran erkennt man in dieser Tabelle, welcher Wert berechnet ist?

[[ (an den vielen Nachkommastellen) | am Vorzeichen | an der Größe der Zahl ]]
***
Eingegebene Werte haben höchstens sieben Nachkommastellen. So lässt sich ein Rechenergebnis an seiner Form erkennen.
***

{{1}}
****
Die Pipeline ersetzt solche Punkte durch eine gleichnamige Siedlung im Umkreis von 30 km, aber nur, wenn eine zweite
Angabe passt: Die Siedlung gehört im GOV dazu, oder ihre Lage passt zum Kreis. Sonst würde aus Sulz am Neckar ein
Weiler bei Bad Rippoldsau. Das betrifft 18.107 Einträge in 2.846 Orten.

Aufgefallen ist das Problem erst durch den Abgleich mit einer unabhängigen Quelle, den Wikipedia-Koordinaten.
****

# Von 1910 nach heute

Barmen und Elberfeld heißen nicht anders als früher. Sie sind 1929 in Wuppertal aufgegangen. Eine Liste aller
Eingemeindungen zu pflegen, wäre bei rund 7.500 Orten nicht zu schaffen. Was sich nicht geändert hat, ist die Lage.
Deshalb fragen wir: **In welcher heutigen Gemeindefläche liegt der Punkt?**

| Gebiet | Grenzen aus |
|:-------|:------------|
| Deutschland | VG250 des Bundesamts für Kartographie und Geodäsie |
| übriges Europa | LAU 2024 von Eurostat/GISCO |
| Gebiet Kaliningrad | OpenStreetMap |

Bevor man Punkt und Fläche vergleicht, muss eines gleich sein. Was?

[[ (das Koordinatensystem) | die Dateigröße | die Sprache der Namen ]]
***
Die GOV-Punkte stehen in Grad, VG250 rechnet in Metern. `to_crs` rechnet um.
***

## Knapp daneben

Muskau liegt an der Neiße, und sein Punkt fällt knapp neben die Fläche. Deshalb gilt eine Toleranz von 250 m. Warum
nimmt man nicht einfach immer die nächste Gemeinde?

[(X)] Weil dann Orte im Ausland einer deutschen Grenzgemeinde zufielen.
[( )] Weil die Rechnung sonst zu lange dauert.
[( )] Weil der Punkt dann nicht mehr in Grad angegeben wäre.
***
Der Punkt von Straßburg liegt nur gut 4 km von der deutschen Grenze entfernt, ohne Toleranzgrenze käme die Stadt nach Kehl.
Eine Toleranz ist ein Kompromiss, den man begründen muss. Hier betrifft sie 11 Einträge.
***

## Das Reich von 1909 und das Europa von heute

Rund 15 % der Einträge mit Koordinaten liegen heute außerhalb Deutschlands. Die häufigsten Staaten:

| Staat heute | Einträge |
|:------------|--------:|
| Polen | 3.913 |
| Frankreich | 2.113 |
| Russland | 276 |
| Dänemark | 207 |
| Belgien | 50 |
| Tschechien | 31 |
| Litauen | 19 |
| Österreich | 13 |

Die Stadt Guben wurde 1945 durch die Grenze an der Neiße geteilt. Ihre 28 Einträge stehen bei uns im polnischen
Gubin, weil der eine Punkt dort liegt. Ist das richtig?

[( )] Ja, alle Halter wohnten im heutigen Polen.
[(X)] Das wissen wir nicht: Ein Punkt steht für die ganze Gemeinde von 1910.
[( )] Nein, sie wohnten alle im heutigen Deutschland.
***
Hier zeigt sich die Grenze der Methode. Ohne genaue Adresse lässt sich ein geteilter Ort nicht aufteilen. Für Karten
genügt das, eine Aussage über einzelne Halter trägt es nicht.
***

# Jetzt du

Zu diesem Kapitel gehören drei Notebooks, eines für jede Station.

**Notebooks:**

1. [A03a: Ortsnamen zuordnen](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/notebooks/A_PreprocessData/A03a_Ortsnamen_zuordnen.ipynb)
2. [A03b: Verknüpfung mit dem GOV](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/notebooks/A_PreprocessData/A03b_Orte_im_GOV.ipynb)
3. [A03c: Die heutige Gemeinde](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/notebooks/A_PreprocessData/A03c_Heutige_Gemeinde.ipynb)

**Code:** [src/orte.py](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/src/orte.py), [src/gov.py](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/src/gov.py), [src/heute.py](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/src/heute.py)

Das Wichtigste aus diesem Kapitel:

- [ ] Ich nutze Zusatzwissen aus der Quelle, um Mehrdeutigkeit aufzulösen.
- [ ] Ich prüfe, ob sich Angaben in den Daten widersprechen.
- [ ] Ich achte auf die Stichtage von Quelle und Referenz.
- [ ] Ich traue einer Koordinate erst nach einer Gegenprobe.
- [ ] Ich kenne die Grenzen einer Punkt-in-Fläche-Zuordnung.

[Zurück zur Startseite](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/README.md)
