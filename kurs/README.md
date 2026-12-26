<!--
author:   Sebastian Zug
email:    sebastian.zug@informatik.tu-freiberg.de
version:  0.1.0
language: de
narrator: Deutsch Female

comment:  Datenbereinigung und Datenanalyse an einem echten historischen Datensatz: dem Automobil-Adressbuch von 1909.
-->

# Das Automobil-Adressbuch von 1909

--{{0}}--
Willkommen. In diesem Kurs bereitest du einen echten historischen Datensatz auf und wertest ihn danach aus.

1909 erschien ein Adressbuch, das fast alle Kraftfahrzeuge im Deutschen Reich mit ihren Haltern aufführt: rund
47.000 von knapp 50.000 amtlich gezählten Fahrzeugen, vom Motorrad des Landarztes bis zur Droschkenflotte in Hamburg. Dieser Kurs macht daraus
Schritt für Schritt eine Tabelle, mit der man Fragen beantworten kann:

- Wie groß war der Frauenanteil unter den Autobesitzenden?
- Wo waren die Automobilhochburgen?
- Welche berühmten Persönlichkeiten stehen im Buch?
- Was verrät ein Kennzeichen auf einem alten Foto?

**Vollständig ist das Buch nicht.** Erfurt, 1910 eine Stadt mit 111.463 Einwohnern, steht nirgends als Wohnort darin. Das liegt
weder an der Erfassung noch an unserer Bereinigung, die Fahrzeuge fehlen schon im gedruckten Buch. Erfurt hatte 1909 Automobile,
sie sind nur nicht verzeichnet. Eine Null in unserer Tabelle heißt deshalb nicht automatisch „keine Fahrzeuge“.

## So ist der Kurs aufgebaut

**Voraussetzung:** ein Kurs zu Python und pandas. Grundlagen wie `groupby` oder `merge` erklären wir nicht.

Jedes Kapitel ist ein eigenes Dokument. Es erklärt den Hintergrund und führt dich zu einem Notebook. Dort
siehst du das Problem in den Daten und probierst die Lösung aus, die in `src/` steckt.

```ascii
  LiaScript-Kapitel          Notebook                  src/
  Warum ist das        -->   Wie sieht das Problem --> Wie lösen wir es
  schwierig?                 in den Daten aus?         für alle Daten?
```

## Teil 1: Datenbereinigung

1. [Die Quelle](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/01_die_quelle.md)
2. [Eine Zeile ist nicht ein Fahrzeug](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/02_zeile_und_fahrzeug.md)
3. [Wer war der Halter?](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/03_wer_war_der_halter.md)
4. [Wo wohnte der Halter?](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/04_wo_wohnte_der_halter.md)
5. [Was machte der Halter?](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/05_was_machte_der_halter.md)
6. [Alles zusammenführen](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/06_alles_zusammenfuehren.md)

## Teil 2: Datenanalyse

7. [Wie groß war der Frauenanteil?](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/07_frauenanteil.md)
8. [Wo waren die Automobilhochburgen?](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/08_hochburgen.md)
9. [Welche berühmten Persönlichkeiten tauchen auf?](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/09_persoenlichkeiten.md)
10. [Was verrät ein Kennzeichen auf einem alten Foto?](https://liascript.github.io/course/?https://raw.githubusercontent.com/SebastianZug/AutomobilAdressbuch1909/main/kurs/10_foto.md)

## Selbst nachschlagen

Auf der [öffentlichen Seite](https://sebastianzug.github.io/AutomobilAdressbuch1909/) schlägst du ein Kennzeichen nach, auch wenn du nur einen Teil lesen kannst, und siehst den Eintrag im Scan des Buchs. Darunter stehen alle Einträge als durchsuchbare Tabelle.

## Selbst mitmachen

Du brauchst das Repository und Python 3.12:

```bash
git clone https://github.com/SebastianZug/AutomobilAdressbuch1909.git
cd AutomobilAdressbuch1909
pipenv sync
pipenv run jupyter lab notebooks
```

Die Notebooks laufen ohne Netz. Alle Zwischenergebnisse liegen im Repository.
