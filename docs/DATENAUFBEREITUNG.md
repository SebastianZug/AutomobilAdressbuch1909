# Datenaufbereitung: Automobil-Adressbuch 1909

Diese Dokumentation beschreibt die Herausforderungen bei der Verarbeitung des historischen Datensatzes und die angewandten Vorverarbeitungsschritte.

## Warum ist das mehr als "nur eine CSV parsen"?

Der Datensatz aus dem Jahr 1909 wurde 2019 von Freiwilligen des Vereins für Computergenealogie erfasst und enthält historische Schreibweisen, Abkürzungen und komplexe Strukturen, die eine einfache tabellarische Verarbeitung unmöglich machen. Die folgenden fünf Beispiele zeigen exemplarisch die Komplexität:

---

### Beispiel 1: Königliche Hoheit mit verschachtelten Titeln

**Rohdaten:**
```
lastname:     Bourbon-Orleans, S. K. Hoh. Prinz v.
firstname:    Alfons
Beruf/Stand:  Infant von Spanien
Wohnort:      Koburg
Kennzeichen:  C G 48
```

**Herausforderungen:**
- Der Familienname enthält die hoheitliche Anrede `S. K. Hoh.` (Seine Königliche Hoheit)
- Der Adelstitel `Prinz` ist im Nachnamen versteckt
- Das Adelsprädikat `v.` (von) muss erkannt werden
- `Bourbon-Orleans` ist der eigentliche Familienname (ein Doppelname)
- Der Beruf "Infant von Spanien" ist eigentlich ein weiterer Titel

**Erforderliche Extraktion:**
| Feld | Wert |
|------|------|
| Hoheitliche Anrede | Seine Königliche Hoheit |
| Adelstitel | Prinz |
| Familienname | Bourbon-Orleans |
| Adelsprädikat | von |
| Vorname | Alfons |

---

### Beispiel 2: Mehrere Fahrzeuge mit Nummernbereich

**Rohdaten:**
```
lastname:     (leer)
firstname:    (leer)
Kennzeichen:  IV 1022-1025
Wohnort:      Chemnitz
Firma:        Prestowerke, A.-G.
```

**Herausforderungen:**
- Kein Personenname, nur eine Firma
- Das Kennzeichen `1022-1025` bedeutet **4 Fahrzeuge** (1022, 1023, 1024, 1025)
- Die Rechtsform `A.-G.` (Aktiengesellschaft) muss erkannt werden
- Der Eintrag muss in 4 separate Datensätze aufgeteilt werden

**Erforderliche Transformation:**
Ein Rohdatensatz wird zu 4 Einträgen mit identischen Halterdaten aber unterschiedlichen Kennzeichen.

---

### Beispiel 3: Akademischer Titel im Nachnamen + Vorname mit Lesefehler

**Rohdaten:**
```
lastname:     Klöpper, Dr. med.
firstname:    W. Frz. Jul. Th.
Beruf/Stand:  (leer)
Kennzeichen:  IV 621
```

**Herausforderungen:**
- Der akademische Titel `Dr. med.` (Doktor der Medizin) ist im Nachnamen
- Der Vorname besteht aus **4 abgekürzten Vornamen**: Wilhelm Franz Julius Theodor
- Jede Abkürzung muss einzeln aufgelöst werden
- Der Familienname ist `Klöpper`, nicht `Klöpper, Dr. med.`

**Erforderliche Auflösungen:**
| Abkürzung | Vollname | Konfidenz |
|-----------|----------|-----------|
| W. | Wilhelm | unsicher (könnte auch Walter, Werner sein) |
| Frz. | Franz | sicher |
| Jul. | Julius | sicher |
| Th. | Theodor | sicher |

---

### Beispiel 4: Adlige Dame ohne Vornamen + historischer Ortsname

**Rohdaten:**
```
lastname:     Waldburg-Syrgenstein, Gräfin
firstname:    (leer)
Wohnort:      Schloß Syrgenstein, Gmd. Heimenkirch
Kennzeichen:  II Z 1117
```

**Herausforderungen:**
- Kein Vorname angegeben (bei Adeligen häufig)
- Der Titel `Gräfin` ist im Nachnamen
- Der Wohnort enthält `Schloß` als Präfix und `Gmd.` (Gemeinde) als Abkürzung
- Der Haltertyp ist **Person** (erkennbar am weiblichen Adelstitel), nicht Firma
- Geschlecht ist **weiblich** (abgeleitet aus `Gräfin`)

**Erforderliche Klassifikation:**
- Haltertyp: `person` (nicht `unklar`, trotz fehlendem Vornamen)
- Grund: Weiblicher Adelstitel erkannt
- Geschlecht: `female`

---

### Beispiel 5: Gemeinschaftlicher Halter mit Lesefehler im Ort

**Rohdaten:**
```
lastname:     Findeiß
firstname:    Heinrich und Christian
Wohnort:      Chremnitz
Kennzeichen:  IV 4059
```

**Herausforderungen:**
- Der Vorname enthält **zwei Personen**: "Heinrich und Christian"
- Dies ist ein gemeinschaftlicher Halter (Haltertyp: `gemeinschaftlich`)
- Der Ortsname `Chremnitz` ist ein Lesefehler → muss zu `Chemnitz` korrigiert werden
- Bei der Geschlechtsbestimmung sind beide Vornamen relevant

**Erforderliche Verarbeitung:**
| Feld | Wert |
|------|------|
| Haltertyp | gemeinschaftlich |
| Haltertyp_Grund | "und" im Vornamen |
| Wohnort (korrigiert) | Chemnitz |
| Geschlecht | male (beide Vornamen männlich) |

---

> **Fazit:** Jeder dieser Einträge erfordert mehrere Verarbeitungsschritte: Titel-Extraktion, Abkürzungsauflösung, Fehlerkorrektur, Haltertyp-Klassifikation und Geocoding. Eine einfache CSV-Verarbeitung würde alle diese Informationen verlieren oder falsch interpretieren.

> **Hinweis:** Trotz sorgfältiger Aufbereitung können Fehler im Datensatz verbleiben. Die automatische Verarbeitung historischer Daten ist inhärent fehlerbehaftet.

---

## Überblick

Der Datensatz basiert auf dem digitalisierten **Automobil-Adressbuch von 1909** und enthält ca. 47.000 Einträge von Kraftfahrzeughaltern im Deutschen Reich. Die Erfassung lief über das Daten-Eingabe-System DES des Vereins für Computergenealogie. Lesefehler sind dabei unvermeidlich.

