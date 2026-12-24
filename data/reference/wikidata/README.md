# Wikipedia und Wikidata

`personen.tsv` enthält Personen mit Artikel in der deutschen Wikipedia, geboren 1825 bis 1891, die 1908 noch lebten und deren
Familienname im Adressbuch steht. Erzeugt von `persoenlichkeiten.personen_laden` (Stand 2026-11-01). Inhalte von Wikidata stehen
unter CC0, `orte_im_artikel` ist aus den Artikeln abgeleitet (Wikipedia, CC BY-SA).

`pruefstichprobe.tsv` misst die Qualität des Abgleichs: 60 zufällige Treffer aus dem Prüfteil, 30 je Stufe, die beim Entwickeln der
Regeln nicht verwendet wurden. Ein KI-Agent (Claude) ohne Kenntnis der Regeln hat jeden Fall anhand von Buchzeile und Artikeltext
beurteilt. Die Urteile sind die einer einzigen Prüfinstanz und verändern keinen Treffer.
