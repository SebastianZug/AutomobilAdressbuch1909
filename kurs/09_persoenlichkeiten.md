<!--
author:   Sebastian Zug
email:    sebastian.zug@informatik.tu-freiberg.de
version:  0.1.0
language: de
narrator: Deutsch Female

comment:  Rudolf Diesel, Robert Bosch und August Horch stehen im Buch. Aber woran erkennt ein Programm, dass zwei Datensätze dieselbe Person meinen? Und wie misst man, ob es stimmt?
-->

# Welche berühmten Persönlichkeiten tauchen auf?

--{{0}}--
Im Buch stehen Rudolf Diesel und Robert Bosch. Das herauszufinden ist leicht. Schwer ist es, die falschen Treffer loszuwerden.

Sieh dir diese Zeile aus dem Buch an:

| Name | Beruf | Wohnort |
|:-----|:------|:--------|
| Alfred Krupp | Maschinenfabrikant | Bischofswerder |

Ist das der Stahlindustrielle aus Essen?

[( )] Ja, der Name und der Beruf passen.
[(X)] Nein, Alfred Krupp starb 1887.
[( )] Das lässt sich nicht entscheiden.
***
Der Name stimmt, das Fach passt ungefähr, und trotzdem ist es ein anderer Mensch. Ein Programm braucht also mehr als den Namen.
***

**In diesem Kapitel lernst du,**

- wie man zwei Datensätze ohne gemeinsamen Schlüssel verknüpft,
- warum unabhängige Belege mehr zählen als ein guter Name,
- warum Widerspruch und fehlende Angabe verschiedene Dinge sind,
- wie man die Qualität eines Abgleichs ehrlich misst,
- wo Regeln an ihre Grenze kommen.

# Was heißt berühmt?

Wir brauchen eine Definition, die ein Programm anwenden kann:

> Berühmt ist, wer einen Artikel in der deutschen Wikipedia hat.

Das ist eine Entscheidung und keine Tatsache. Wikipedia kennt mehr Männer als Frauen, mehr Politiker als Handwerker und mehr Großstädter als Dorfbewohner. Unser
Ergebnis erbt diese Verzerrung.

# Die Suche umdrehen

Der erste Versuch in diesem Projekt fragte jeden der 36.000 Namen einzeln bei Wikidata an. Das hätte viele Stunden gedauert und brach
regelmäßig ab. Dabei gibt es eine viel einfachere Frage. Was lohnt sich mehr?

[( )] 36.000 Namen einzeln nachschlagen.
[(X)] Einmal alle infrage kommenden Personen holen und lokal vergleichen.
***
Die deutsche Wikipedia ordnet Artikel in Kategorien wie „Geboren 1861“. Rund 150 Kategorien liefern alle Kandidaten, danach läuft der Vergleich ohne Netz in
Sekunden. Ein zweiter Lauf braucht gar keine Anfragen mehr.
***

{{1}}
****
So schrumpft die Menge:

| Schritt | Anzahl |
|:--------|------:|
| Artikel, geboren 1825 bis 1891 | 140.597 |
| Familienname und Anfangsbuchstabe stehen im Buch, nicht vor 1908 gestorben | 22.210 |
| gleicher Familienname und erster Vorname | 6.068 |
| nach allen Belegen | 670 |

Das Herunterladen war trotzdem kein Selbstläufer: Die API bremste unsere Anfragen, mit Kontaktangabe im User-Agent ging es schneller, ein Lauf hing eine Nacht lang, und erst ein
Cache nach jedem Paket machte Abbrüche harmlos. Auch das gehört zur Arbeit mit fremden Schnittstellen.
****

# Warum der Name nicht reicht

Gleicher Name liefert 6.068 Artikel. Das sind meist Namensvetter:

| Im Buch | In Wikipedia |
|:--------|:-------------|
| Theodor Fischer, Kaufmann, München | Theodor Fischer, Architekt, München |
| Martin Schmidt, Gymnasiast, Leipzig | Martin Benno Schmidt, Virologe, geboren 1863 |
| Hans Meyer, Schüler, Leipzig | Hans Meyer, Afrikaforscher, geboren 1858 |

In allen drei Zeilen stimmt sogar der Ort. Was verrät die zweite Zeile?

[( )] Der Ort ist falsch.
[(X)] Ein Gymnasiast kann 1909 nicht 46 Jahre alt gewesen sein.
[( )] Virologen fuhren keine Autos.
***
Das Alter ist ein Beleg, der nichts mit dem Namen zu tun hat. Genau solche Belege brauchen wir.
***

# Unabhängige Belege

Jede Prüfung beantwortet eine eigene Frage:

| Beleg | Frage |
|:------|:------|
| Vorname | Gleich, auch `Carl` und `Karl`, `Fritz` und `Friedrich`? Oder nur ein Anfangsbuchstabe? |
| Ort | Steht der Wohnort in den Angaben von Wikidata oder im Artikeltext? |
| Beruf | Passt die Berufsgruppe im Buch zu Wikidata? |
| Alter | Zu alt für einen Schüler, zu jung für einen Fabrikanten? |
| Geschlecht | Widersprechen sich Buch und Wikidata? |
| Seltenheit | Wie viele Halter dieses Namens gibt es im Buch? |

## Schweigen ist kein Widerspruch

Eine Prüfung kann drei Antworten geben:

```ascii
 True    der Beleg stützt den Treffer
 False   der Beleg widerspricht      --> Treffer verworfen
 None    das Buch sagt nichts dazu   --> kein Urteil
```

Bei `Rentier` wissen wir nicht, was jemand früher tat, also ist das `None`. Aus demselben Grund darf ein fehlendes Feld keinen Treffer zerstören.

Genau hier steckte ein Fehler: „Buchhalter“ gehörte zu keiner Gruppe mit Wortliste und zählte deshalb als `None`. So wurde ein Buchhalter in München zum
Reichsgerichtsrat Karl Hüfner. Jetzt muss eine solche Berufsbezeichnung selbst bei Wikidata stehen, sonst ist es ein Widerspruch.

## Von den Belegen zur Stufe

| Stufe | Bedingung |
|:------|:----------|
| `belegt` | voller Vorname, Ort, Beruf, seltener Name |
| `moeglich` | Ort, und dazu Beruf bei vollem Vornamen oder seltenem Namen, oder voller Vorname und seltener Name |
| `mehrdeutig` | zwei Personen passen gleich gut, wir entscheiden nicht |

Selten heißt: höchstens 10 Halter dieses Namens im Buch, das gilt für 98 % aller Familiennamen. Bei häufigen Namen muss der Ort außerdem in den Angaben von Wikidata stehen,
eine Erwähnung im Artikeltext reicht dort nicht.

Warum gibt es keinen Treffer ohne Ortsbeleg?

[( )] Weil Berühmte immer an ihrem Geburtsort wohnen.
[(X)] Weil Name und Beruf bei Namensvettern oft zusammenpassen, der Ort aber am besten unterscheidet.
[( )] Weil Wikidata immer einen Wohnort nennt.
***
Ohne diese Regel kamen Fälle wie „Karl Linde in Frankenberg“ durch. Der Preis: Wer im Artikel nicht mit seinem Wohnort steht, fällt heraus.
***

## Zwei Zeilen, ein Name

Das Buch führte Frauen oft unter dem Vornamen des Mannes. In Düren steht zweimal `Philipp Schoeller`: als Fabrikant und mit dem Zusatz `Frau Geheimrat`. Unser
erster Code übertrug Treffer nur über Name und Ort zurück auf die Zeilen, und so erbte auch die Frau den Artikel. 54 Zeilen hatten so einen Treffer zu Unrecht.

Der Abgleich war dabei richtig, der Fehler steckte im letzten `merge`. Aufgefallen ist er beim Lesen der Ergebnisliste.

# Wer steht im Buch?

670 Personen, davon 630 eindeutig zugeordnet und 392 in der Stufe `belegt`. Eine Auswahl daraus:

| Person | Eintrag im Buch | Kennzeichen |
|:-------|:----------------|:------------|
| Rudolf Diesel | Ingenieur, München | `IIA-1541` |
| Robert Bosch | Fabrikant, Stuttgart | `IIIA-149` |
| August Horch | Fabrikdirektor, Zwickau | `V-143` |
| Prinz Heinrich von Preußen | Kgl. Hoheit, Kiel | `IP-1004` |
| Emil Rathenau | Direktor, Berlin | `IA-2501` |
| Jules Cambon | Franz. Botschafter, Berlin | `IA-4945` |
| Julia Lanz | Wwe., Fabrikbesitz., Mannheim | `IVB-3710` |

Jules Cambon war französischer Botschafter in Berlin. Julia Lanz übernahm nach dem Tod ihres Mannes 1905 gemeinsam mit den Kindern die Verantwortung für die Mannheimer
Landmaschinenfabrik. Unter den Automobilpionieren steht Richard Benz in Ladenburg, in der Stufe `moeglich` auch Émile Mathis in Straßburg und Alfred Ley in Arnstadt. Karl Benz
selbst haben wir nicht gefunden. Ob er fehlt oder ob wir ihn übersehen, können wir hier nicht sagen.

Unter den 630 eindeutigen Treffern sind nur drei Frauen: die Sängerin Ottilie Metzger, Julia Lanz und die Geigerin Mary Portman. Das sagt auch etwas über Wikipedia, nicht nur über das Buch.

# Ehrlich messen

Die Liste oben sieht überzeugend aus, weil oben die Berühmtesten stehen. Das ist keine Messung.

Was passiert, wenn man die Regeln so lange verbessert, bis die Fehler in einer Stichprobe verschwinden, und dann an derselben Stichprobe misst?

[( )] Man erhält den genauesten Wert.
[(X)] Der Wert ist zu gut, denn die Regeln wurden auf genau diese Fälle zugeschnitten.
[( )] Nichts, die Stichprobe bleibt ja zufällig.
***
Deshalb trennen wir vorab. Ein Hash der Kennung legt jede Person fest in einen Teil. An einem Teil entwickeln wir, der andere bleibt liegen, bis die Regeln eingefroren sind.
***

{{1}}
****
Ein KI-Agent, der die Regeln nicht kannte, hat 40 Fälle aus dem Entwicklungsteil und danach 60 aus dem Prüfteil anhand von Buchzeile und Artikeltext beurteilt:

| Stufe | richtig | falsch | unklar | richtig, 95-%-Intervall |
|:------|-------:|------:|------:|:------------------------|
| `belegt` | 24 von 30 | 2 | 4 | 63 bis 90 % |
| `moeglich` | 19 von 30 | 9 | 2 | 46 bis 78 % |

In der Entwicklung standen `belegt` bei 17 von 20 und ohne einen falschen Treffer. Das war zu schön. Ohne Prüfteil hätten wir diese Zahl geglaubt.

Deshalb heißt die oberste Stufe auch nicht mehr `sicher`. Die Regeln haben wir nach dieser Messung nicht mehr geändert, sonst wäre die Stichprobe verbraucht.
****

## Was die Zahl nicht sagt

- **Sie ist klein.** 30 Fälle je Stufe ergeben breite Intervalle.
- **Sie misst nur eine Richtung.** Sie sagt, wie viele Treffer stimmen, nicht, wie viele Berühmte fehlen.
- **Sie hat nur einen Prüfer.** Heinrich Wiegand starb im März 1909 und gilt deshalb als falsch. Das Buch könnte aber auf einer älteren Liste beruhen, dann wäre der Eintrag
  doch er. Zwei Prüfende hätten hier vielleicht verschieden geurteilt.

Eine Vermutung darf in die Daten, das kennst du aus Kapitel 3, aber nur als Vermutung erkennbar. Auf der Webseite erscheinen deshalb nur Treffer der Stufe `belegt`, mit dem
Hinweis, dass sie automatisch entstanden sind.

# Wo Regeln an ihre Grenze kommen

Von den 17 nicht richtigen Fällen betreffen sieben die Zeit, die übrigen vor allem Verwandte, Namensvettern und beiläufig erwähnte Orte:

| Buch | Artikel | Problem |
|:-----|:--------|:--------|
| Gustav Spiess, Arzt, Schönberg | Klinik in Frankfurt, Schönberg erst ab 1944 | Zeit |
| Gustav Cords, Berlin | bis 1911 Geiger in Wiesbaden | Zeit |
| Kommerzienrat Valentin, Berlin | der Sohn, der Vater trug den Titel | Familie |
| Ludwig von Battenberg, Jugenheim | Jugenheim nur als Ort der Kindheit | Bedeutung |

Für unsere Regel sehen diese beiden Sätze gleich aus, in beiden steht `Leipzig`:

> 1905 zog er nach Leipzig.
>
> 1912 zog er nach Leipzig.

Mit noch mehr Wortlisten kommt man hier nicht weiter, denn man müsste den Satz verstehen.

{{1}}
****
Dafür gibt es Verfahren, die Text lesen. Ein **RAG-System** (Retrieval-Augmented Generation) arbeitet in zwei Schritten:

```ascii
 Buchzeile --> Regeln finden Kandidaten --> passende Textstellen suchen
                                                     |
                                                     v
                 Urteil mit Begründung <-- Sprachmodell liest beides
```

Unser Prüf-Agent hat im Grunde genau das getan, nur von Hand gestartet. Bauen werden wir so ein System in diesem Kurs nicht.
****

{{2}}
****
Welche Rolle behalten die Regeln dann?

[[X]] Sie filtern 140.000 Artikel auf wenige Kandidaten, das wäre sonst zu teuer.
[[X]] Ihre Belege bleiben nachvollziehbar und in jedem Lauf gleich.
[[ ]] Keine, das Sprachmodell ersetzt sie.
[[X]] Die Messung bleibt nötig, denn auch ein Sprachmodell kann überzeugend irren.
***
Ein Sprachmodell ist kein Beweis, sondern ein weiterer Prüfer. Auch sein Ergebnis muss sich an einem Prüfteil messen lassen.
***
****

# Jetzt du

Im Notebook vergleichst du selbst, veränderst die Schwellen und beurteilst eine eigene Stichprobe.

**Notebook:** [notebooks/C_Analyse/C09_Persoenlichkeiten.ipynb](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/notebooks/C_Analyse/C09_Persoenlichkeiten.ipynb)

**Code:** [src/persoenlichkeiten.py](https://github.com/SebastianZug/AutomobilAdressbuch1909/blob/main/src/persoenlichkeiten.py)

**Daten:** [data/reference/wikidata/](https://github.com/SebastianZug/AutomobilAdressbuch1909/tree/main/data/reference/wikidata), aus Wikidata und der deutschen Wikipedia

Das Wichtigste aus diesem Kapitel:

- [ ] Ich verlasse mich beim Verknüpfen nicht auf den Namen allein.
- [ ] Ich unterscheide Widerspruch und fehlende Angabe.
- [ ] Ich trenne Entwicklung und Messung.
- [ ] Ich nenne, was meine Messung nicht abdeckt.
- [ ] Ich kann erklären, wo Regeln aufhören und Textverstehen anfängt.

[Zurück zur Startseite](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/README.md)
