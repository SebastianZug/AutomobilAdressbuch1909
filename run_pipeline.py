#!/usr/bin/env python3
"""
Automobile1909 - Pipeline Runner

Führt alle Preprocessing-Schritte in der korrekten Reihenfolge aus.

Schritte mit "function" rufen ein Modul aus src/ direkt auf; das Notebook
dazu erklärt nur und wird nicht ausgeführt. Schritte ohne "function" sind
noch nicht umgebaut und laufen weiterhin als Notebook (papermill).

Verwendung:
    python run_pipeline.py              # Führt alle Schritte aus
    python run_pipeline.py --from 3     # Startet ab Schritt 3
    python run_pipeline.py --only 2     # Führt nur Schritt 2 aus
    python run_pipeline.py --list       # Zeigt alle Schritte
    python run_pipeline.py --dry-run    # Zeigt was ausgeführt würde
"""

import argparse
import importlib
import subprocess
import sys
from pathlib import Path
from datetime import datetime

# Projektroot ermitteln
PROJECT_ROOT = Path(__file__).parent.resolve()
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

# Pipeline-Definition (Reihenfolge ist wichtig!)
PIPELINE_STEPS = [
    # A_PreprocessData (A-Serie)
    {
        "step": 1,
        "function": "fahrzeuge.run",
        "notebook": "A_PreprocessData/A01_Zeile_und_Fahrzeug.ipynb",
        "description": "Spalten bereinigen, Nummernbereiche und Mengen ausrollen, Index vergeben",
        "output": "AAB_reindexed.csv"
    },
    {
        "step": 2,
        "function": "titel.run",
        "notebook": "A_PreprocessData/A02_Wer_war_der_Halter.ipynb",
        "description": "Titel (akademisch, Adel, Ehrentitel) aus Namen extrahieren",
        "output": "AAB_titel_preprocessed.csv"
    },
    {
        "step": 3,
        "function": "haltertyp.run",
        "notebook": "A_PreprocessData/A02_Wer_war_der_Halter.ipynb",
        "description": "Haltertyp klassifizieren (Person/Firma/Gemeinschaftlich/Institution)",
        "output": "AAB_haltertyp_preprocessed.csv"
    },
    {
        "step": 4,
        "function": "namen.run",
        "notebook": "A_PreprocessData/A02_Wer_war_der_Halter.ipynb",
        "description": "Vornamen auflösen (mit Konfidenz), Familiennamen bereinigen",
        "output": "AAB_vornamen_preprocessed.csv, AAB_familiennamen_preprocessed.csv"
    },
    {
        "step": 5,
        "function": "orte.run",
        "notebook": "A_PreprocessData/A03a_Ortsnamen_zuordnen.ipynb",
        "description": "Ortsnamen bereinigen und im Gebiet des Kennzeichens zuordnen",
        "output": "AAB_orte_preprocessed.csv"
    },
    {
        "step": 6,
        "function": "gov.run",
        "notebook": "A_PreprocessData/A03b_Orte_im_GOV.ipynb",
        "description": "Orte mit dem GOV verknüpfen (Kennung, Koordinaten, Gemeinde 1910)",
        "output": "AAB_gov.csv"
    },
    {
        "step": 7,
        "function": "heute.run",
        "notebook": "A_PreprocessData/A03c_Heutige_Gemeinde.ipynb",
        "description": "Ortspunkte der heutigen Gemeinde zuordnen (VG250)",
        "output": "AAB_heute.csv"
    },
    {
        "step": 8,
        "function": "berufe.run",
        "notebook": "A_PreprocessData/A04_Was_machte_der_Halter.ipynb",
        "description": "Berufe bereinigen und zu Gruppen zusammenfassen",
        "output": "AAB_berufe.csv, AAB_berufsgruppen.csv, docs/berufsgruppen.md"
    },
    {
        "step": 9,
        "function": "zusammenfuehren.run",
        "notebook": "A_PreprocessData/A05_Alles_zusammenfuehren.ipynb",
        "description": "Alle Daten zusammenführen, Geschlecht ableiten, Endtabelle prüfen",
        "output": "AAB_final.csv, docs/spalten.md"
    },
    # C_Analyse
    # B02 (Geocoding über Wikidata/Nominatim) ist stillgelegt: Koordinaten kommen aus dem GOV (Schritt 6)
    # B03 (Einzelabfragen je Name bei Wikidata) ist durch diesen Schritt ersetzt
    {
        "step": 10,
        "function": "persoenlichkeiten.run",
        "notebook": "C_Analyse/C09_Persoenlichkeiten.ipynb",
        "description": "Halter mit Artikeln der deutschen Wikipedia abgleichen",
        "output": "AAB_persoenlichkeiten.csv"
    },
    {
        "step": 11,
        "function": "seite.run",
        "notebook": "C_Analyse/C10_Foto.ipynb",
        "description": "Daten für die öffentliche Seite schreiben",
        "output": "docs/daten/*.json"
    },
]


def print_header(text: str):
    """Gibt eine formatierte Überschrift aus."""
    width = 60
    print("\n" + "=" * width)
    print(f" {text}")
    print("=" * width)


def step_label(step: dict) -> str:
    """Funktion (src/) oder Notebook, das der Schritt ausführt."""
    return f"src/{step['function']}()" if "function" in step else step["notebook"]


def print_step(step: dict, status: str = ""):
    """Gibt einen Pipeline-Schritt formatiert aus."""
    status_str = f" [{status}]" if status else ""
    print(f"  {step['step']:2}. {step_label(step)}{status_str}")
    print(f"      → {step['description']}")


def list_steps():
    """Zeigt alle Pipeline-Schritte."""
    print_header("Pipeline-Schritte")
    for step in PIPELINE_STEPS:
        print_step(step)
        print(f"      Output: {step['output']}")
    print()


def run_function(spec: str) -> bool:
    """
    Führt eine Pipeline-Funktion aus src/ aus, z.B. "orte.run".

    Returns:
        True bei Erfolg, False bei Fehler
    """
    from config_loader import load_config

    module_name, func_name = spec.rsplit(".", 1)
    try:
        func = getattr(importlib.import_module(module_name), func_name)
        print()
        func(load_config(PROJECT_ROOT / "config.yaml"))
        return True
    except Exception as e:  # Fehler melden, Pipeline bricht danach ab
        print(f"    FEHLER: {type(e).__name__}: {e}")
        return False


def run_notebook(notebook_path: Path, timeout: int = 600) -> bool:
    """
    Führt ein Jupyter Notebook aus.

    Returns:
        True bei Erfolg, False bei Fehler
    """
    try:
        # Versuche papermill (bevorzugt)
        result = subprocess.run(
            [
                sys.executable, "-m", "papermill",
                str(notebook_path),
                str(notebook_path),  # In-place ausführen
                "--cwd", str(notebook_path.parent)
            ],
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=PROJECT_ROOT
        )

        if result.returncode == 0:
            return True
        else:
            print(f"    FEHLER: {result.stderr[:500]}")
            return False

    except subprocess.TimeoutExpired:
        print(f"    TIMEOUT: Notebook hat das Zeitlimit überschritten ({timeout}s)")
        return False
    except FileNotFoundError:
        # Papermill nicht installiert, versuche nbconvert
        try:
            result = subprocess.run(
                [
                    sys.executable, "-m", "jupyter", "nbconvert",
                    "--to", "notebook",
                    "--execute",
                    "--inplace",
                    str(notebook_path)
                ],
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=PROJECT_ROOT
            )

            if result.returncode == 0:
                return True
            else:
                print(f"    FEHLER: {result.stderr[:500]}")
                return False

        except FileNotFoundError:
            print("    FEHLER: Weder papermill noch jupyter nbconvert verfügbar.")
            print("    Installiere mit: pip install papermill")
            return False


def run_pipeline(from_step: int = 1, to_step: int = None, only_step: int = None, dry_run: bool = False):
    """
    Führt die Pipeline aus.

    Args:
        from_step: Startet ab diesem Schritt
        to_step: Endet bei diesem Schritt (inklusive)
        only_step: Führt nur diesen Schritt aus
        dry_run: Zeigt nur was ausgeführt würde
    """
    # Schritte filtern
    if only_step:
        steps_to_run = [s for s in PIPELINE_STEPS if s["step"] == only_step]
    else:
        to_step = to_step or len(PIPELINE_STEPS)
        steps_to_run = [s for s in PIPELINE_STEPS if from_step <= s["step"] <= to_step]

    if not steps_to_run:
        print("Keine Schritte zum Ausführen gefunden.")
        return False

    # Header
    mode = "DRY-RUN: " if dry_run else ""
    print_header(f"{mode}Pipeline-Ausführung")
    print(f"  Startzeit: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Schritte:  {len(steps_to_run)}")

    if dry_run:
        print("\n  Würde ausführen:")
        for step in steps_to_run:
            print_step(step)
        return True

    # Ausführung
    results = []
    for step in steps_to_run:
        print(f"\n  [{step['step']}/{len(PIPELINE_STEPS)}] {step_label(step)}")
        print(f"      {step['description']}")

        if "function" in step:
            print("      Ausführung läuft...", end="", flush=True)
            start_time = datetime.now()
            success = run_function(step["function"])
        else:
            notebook_path = NOTEBOOKS_DIR / step["notebook"]

            if not notebook_path.exists():
                print(f"    WARNUNG: Notebook nicht gefunden: {notebook_path}")
                results.append((step, False, "Nicht gefunden"))
                continue

            print("      Ausführung läuft...", end="", flush=True)
            start_time = datetime.now()
            success = run_notebook(notebook_path)

        duration = (datetime.now() - start_time).total_seconds()

        if success:
            print(f"\r      ✅ Erfolgreich ({duration:.1f}s)")
            results.append((step, True, f"{duration:.1f}s"))
        else:
            print(f"\r      ❌ Fehlgeschlagen ({duration:.1f}s)")
            results.append((step, False, "Fehler"))

            # Bei Fehler abbrechen?
            print("\n    Pipeline abgebrochen wegen Fehler.")
            break

    # Zusammenfassung
    print_header("Zusammenfassung")
    successful = sum(1 for _, success, _ in results if success)
    failed = sum(1 for _, success, _ in results if not success)

    print(f"  Erfolgreich: {successful}")
    print(f"  Fehlgeschlagen: {failed}")
    print(f"  Endzeit: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    if failed == 0:
        print("\n  ✅ Pipeline erfolgreich abgeschlossen!")
        return True
    else:
        print("\n  ❌ Pipeline mit Fehlern beendet.")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Automobile1909 Pipeline Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Beispiele:
  python run_pipeline.py              # Alle Schritte ausführen
  python run_pipeline.py --from 3     # Ab Schritt 3 starten
  python run_pipeline.py --only 2     # Nur Schritt 2 ausführen
  python run_pipeline.py --to 4       # Bis Schritt 4 (inklusive)
  python run_pipeline.py --list       # Alle Schritte anzeigen
  python run_pipeline.py --dry-run    # Nur anzeigen, nicht ausführen
        """
    )

    parser.add_argument(
        "--from", dest="from_step", type=int, default=1,
        help="Startet ab diesem Schritt (Standard: 1)"
    )
    parser.add_argument(
        "--to", dest="to_step", type=int, default=None,
        help="Endet bei diesem Schritt (inklusive)"
    )
    parser.add_argument(
        "--only", dest="only_step", type=int, default=None,
        help="Führt nur diesen Schritt aus"
    )
    parser.add_argument(
        "--list", "-l", action="store_true",
        help="Zeigt alle Pipeline-Schritte"
    )
    parser.add_argument(
        "--dry-run", "-n", action="store_true",
        help="Zeigt was ausgeführt würde, ohne tatsächlich auszuführen"
    )

    args = parser.parse_args()

    if args.list:
        list_steps()
        return 0

    success = run_pipeline(
        from_step=args.from_step,
        to_step=args.to_step,
        only_step=args.only_step,
        dry_run=args.dry_run
    )

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
