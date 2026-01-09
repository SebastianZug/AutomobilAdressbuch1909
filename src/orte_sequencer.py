#!/usr/bin/env python3
"""
Ortsnamen-Sequenzer für Automobile1909-Projekt

Findet ähnliche Ortsnamen innerhalb desselben Kreises, die möglicherweise
Schreibfehler oder OCR-Fehler sind.

Verwendung:
    python src/orte_sequencer.py                    # Analyse ausführen
    python src/orte_sequencer.py --threshold 0.85   # Anderer Schwellenwert
    python src/orte_sequencer.py --dry-run          # Nur Vorschau

Die Analyse ist rechenintensiv (O(n²)) und kann mehrere Minuten dauern.
Das Ergebnis wird in data/reference/orte/sequencer_analyse.csv gespeichert.
"""

import argparse
import sys
from pathlib import Path
from difflib import SequenceMatcher
from collections import defaultdict
from datetime import datetime

import pandas as pd

# Projektpfade einrichten
SCRIPT_DIR = Path(__file__).parent.resolve()
PROJECT_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

from config_loader import load_config, get_path, get_csv_settings


def similarity(a: str, b: str) -> float:
    """Berechnet die Ähnlichkeit zweier Strings (0-1)."""
    return SequenceMatcher(None, a, b).ratio()


def klassifiziere_paar(ort1: str, ort2: str, sim: float) -> str:
    """
    Klassifiziert ein Ortspaar nach Art des möglichen Fehlers.

    Returns:
        Klassifikation: formatierung_leerzeichen, formatierung_punkt,
                       wahrscheinlich_schreibfehler, moeglich_schreibfehler
    """
    # Leerzeichen-Unterschiede (z.B. "Leipzig- Reudnitz" vs "Leipzig-Reudnitz")
    if ort1.replace(" ", "") == ort2.replace(" ", ""):
        return "formatierung_leerzeichen"

    # Punkt-Unterschiede (z.B. "Nakel a. N." vs "Nakel. a. N.")
    if ort1.replace(".", "") == ort2.replace(".", ""):
        return "formatierung_punkt"

    # Nach Ähnlichkeit klassifizieren
    if sim >= 0.92:
        return "wahrscheinlich_schreibfehler"
    else:
        return "moeglich_schreibfehler"


def finde_aehnliche_orte(df: pd.DataFrame, threshold: float = 0.85,
                         verbose: bool = True) -> pd.DataFrame:
    """
    Findet ähnliche Ortsnamen innerhalb desselben Kreises.

    Args:
        df: DataFrame mit Spalten 'Wohnort' und 'Kreis_Stadt'
        threshold: Minimale Ähnlichkeit (0-1)
        verbose: Fortschrittsanzeige

    Returns:
        DataFrame mit gefundenen Kandidaten
    """
    # Orte pro Kreis gruppieren
    orte_pro_kreis = defaultdict(set)
    for _, row in df.iterrows():
        if pd.notna(row['Wohnort']) and row['Wohnort'] != '-':
            orte_pro_kreis[row['Kreis_Stadt']].add(row['Wohnort'])

    # Häufigkeiten zählen
    ort_counts = df['Wohnort'].value_counts().to_dict()

    # Kandidaten sammeln
    kandidaten = []
    total_kreise = len(orte_pro_kreis)

    if verbose:
        print(f"Analysiere {total_kreise} Kreise...")

    for idx, (kreis, orte) in enumerate(orte_pro_kreis.items()):
        if verbose and (idx + 1) % 50 == 0:
            print(f"  Fortschritt: {idx + 1}/{total_kreise} Kreise")

        orte_liste = sorted(orte)
        n = len(orte_liste)

        # Paarweise Vergleiche innerhalb des Kreises
        for i in range(n):
            for j in range(i + 1, n):
                ort1, ort2 = orte_liste[i], orte_liste[j]
                sim = similarity(ort1, ort2)

                if sim >= threshold:
                    anzahl1 = ort_counts.get(ort1, 0)
                    anzahl2 = ort_counts.get(ort2, 0)

                    # Häufigerer Ort ist wahrscheinlich korrekt
                    if anzahl1 >= anzahl2:
                        falsch, korrekt = ort2, ort1
                        n_falsch, n_korrekt = anzahl2, anzahl1
                    else:
                        falsch, korrekt = ort1, ort2
                        n_falsch, n_korrekt = anzahl1, anzahl2

                    kandidaten.append({
                        'ort_1': ort1,
                        'ort_2': ort2,
                        'similarity': round(sim, 3),
                        'kreis': kreis,
                        'anzahl_1': anzahl1,
                        'anzahl_2': anzahl2,
                        'klassifikation': klassifiziere_paar(ort1, ort2, sim),
                        'vorschlag_falsch': falsch,
                        'vorschlag_korrekt': korrekt,
                        'geprueft': False,
                        'bestaetigt': ''
                    })

    if verbose:
        print(f"  Gefunden: {len(kandidaten)} Kandidaten")

    # Nach Klassifikation und Similarity sortieren
    df_result = pd.DataFrame(kandidaten)
    if not df_result.empty:
        # Sortierung: Formatierung zuerst, dann nach Similarity
        klassifikation_order = {
            'formatierung_leerzeichen': 0,
            'formatierung_punkt': 1,
            'wahrscheinlich_schreibfehler': 2,
            'moeglich_schreibfehler': 3
        }
        df_result['_sort_key'] = df_result['klassifikation'].map(klassifikation_order)
        df_result = df_result.sort_values(
            ['_sort_key', 'similarity'],
            ascending=[True, False]
        ).drop('_sort_key', axis=1)

    return df_result


def main():
    parser = argparse.ArgumentParser(
        description="Ortsnamen-Sequenzer: Findet ähnliche Ortsnamen",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Beispiele:
    python src/orte_sequencer.py                    # Standard-Analyse
    python src/orte_sequencer.py --threshold 0.9    # Strengerer Schwellenwert
    python src/orte_sequencer.py --dry-run          # Nur Statistik anzeigen
        """
    )

    parser.add_argument(
        "--threshold", "-t", type=float, default=0.85,
        help="Minimale Ähnlichkeit (0-1, Standard: 0.85)"
    )
    parser.add_argument(
        "--dry-run", "-n", action="store_true",
        help="Nur Statistik anzeigen, nicht speichern"
    )
    parser.add_argument(
        "--quiet", "-q", action="store_true",
        help="Weniger Ausgaben"
    )

    args = parser.parse_args()
    verbose = not args.quiet

    # Konfiguration laden
    config = load_config()
    csv_settings = get_csv_settings(config)

    # Eingabedatei bestimmen
    input_file = get_path(config, "processed", "aab_kennzeichen")
    output_file = PROJECT_ROOT / "data/reference/orte/sequencer_analyse.csv"

    if verbose:
        print("=" * 60)
        print(" Ortsnamen-Sequenzer")
        print("=" * 60)
        print(f"  Input:     {input_file}")
        print(f"  Output:    {output_file}")
        print(f"  Threshold: {args.threshold}")
        print()

    # Daten laden
    if not input_file.exists():
        print(f"FEHLER: Eingabedatei nicht gefunden: {input_file}")
        print("Bitte zuerst die Pipeline bis Schritt 2 ausführen.")
        return 1

    if verbose:
        print("Lade Daten...")
    df = pd.read_csv(input_file, sep=csv_settings["separator"])

    if verbose:
        print(f"  {len(df)} Einträge geladen")
        print(f"  {df['Wohnort'].nunique()} verschiedene Orte")
        print()

    # Analyse durchführen
    start_time = datetime.now()
    df_result = finde_aehnliche_orte(df, threshold=args.threshold, verbose=verbose)
    duration = (datetime.now() - start_time).total_seconds()

    if verbose:
        print()
        print(f"Analyse abgeschlossen in {duration:.1f}s")
        print()

    # Statistik
    if not df_result.empty:
        print("Gefundene Kandidaten nach Klassifikation:")
        print(df_result['klassifikation'].value_counts().to_string())
        print()
    else:
        print("Keine Kandidaten gefunden.")
        return 0

    # Speichern
    if args.dry_run:
        print("(Dry-run: Nicht gespeichert)")
    else:
        output_file.parent.mkdir(parents=True, exist_ok=True)
        df_result.to_csv(output_file, sep='\t', index=False)
        print(f"Gespeichert: {output_file}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
