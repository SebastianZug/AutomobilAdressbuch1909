"""
Prüft die öffentliche Seite im echten Browser, nicht Teil von pytest.

Chrome lädt die Seite ohne Fenster, führt die Skripte aus und gibt das fertige HTML zurück. Geprüft wird, was über den
Direktlink ?k= erreichbar ist. Lokal:

    python -m http.server -d docs 8765 &
    python tests/smoke_seite.py                      # gegen http://localhost:8765/
    python tests/smoke_seite.py https://sebastianzug.github.io/AutomobilAdressbuch1909/
"""

import re
import shutil
import subprocess
import sys
from urllib.parse import quote

CHROME = next((p for p in ("google-chrome", "chromium", "chromium-browser") if shutil.which(p)), None)


def seite(basis: str, k: str = None) -> str:
    url = basis + (f"?k={quote(k)}" if k is not None else "")
    lauf = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-first-run", "--virtual-time-budget=20000",
                           "--window-size=390,844", "--dump-dom", url], capture_output=True, text=True, timeout=120)
    return lauf.stdout


def pruefen(basis: str) -> list:
    fehler = []

    def soll(bedingung, text):
        print(("ok    " if bedingung else "FEHLER ") + text)
        if not bedingung:
            fehler.append(text)

    html = seite(basis, "IP 1035")
    soll("Preußen" in html, "IP 1035: Halter aus dem Haus Preußen")
    soll("1417-7835.pdf?page=555" in html, "IP 1035: Scan-Link auf PDF-Seite 555 (Buchseite 545)")
    soll("de.wikipedia.org/wiki/" in html, "IP 1035: Wikipedia-Link")
    soll("Ein Treffer ist kein Beleg." in html, "IP 1035: Hinweis zum Beleg")
    soll("Prinz Heinrich repariert sein Auto" in html, "IP 1035: Foto mit dieser Lesung")

    html = seite(basis, "IT *")
    soll("Bitte genauer eingeben" in html, "IT *: Hinweis bei zu vielen Treffern")
    zeilen = len(re.findall(r'class="treffer[ "]', html))
    soll(0 < zeilen <= 200, f"IT *: höchstens 200 Trefferzeilen ({zeilen})")
    dauer = re.search(r'data-suchdauer="(\d+)"', html)
    soll(dauer is not None and int(dauer.group(1)) < 2000, f"IT *: Suche unter 2 s ({dauer and dauer.group(1)} ms)")

    soll("Kein Kennzeichen erkannt" in seite(basis, "IA"), "IA: Kein Kennzeichen erkannt")
    soll("unbekannter Bezirk" in seite(basis, "HK 42"), "HK 42: unbekannter Bezirk")
    soll("Erfurt" in seite(basis, "IA 9999999"), "IA 9999999: Hinweis auf die Lücken des Buchs")

    html = seite(basis)
    soll("46.934" in html, "Tabelle: 46.934 Einträge gezählt")
    return fehler


if __name__ == "__main__":
    if CHROME is None:
        sys.exit("Chrome oder Chromium nicht gefunden")
    fehler = pruefen(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8765/")
    print(f"\n{len(fehler)} Fehler" if fehler else "\nAlle Prüfungen bestanden")
    sys.exit(1 if fehler else 0)
