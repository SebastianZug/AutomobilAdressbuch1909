"""
Konfigurationsloader für Automobile1909-Projekt

Verwendung in Notebooks:
    import sys
    sys.path.insert(0, str(Path("../../src")))
    from config_loader import load_config, get_path

    config = load_config()
    input_path = get_path(config, "raw", "automobil_adressbuch")
"""

import yaml
from pathlib import Path


def find_project_root(start_path: Path = None) -> Path:
    """Findet das Projektroot anhand der config.yaml Datei."""
    if start_path is None:
        start_path = Path.cwd()

    current = start_path.resolve()

    for _ in range(10):  # Max 10 Ebenen nach oben
        if (current / "config.yaml").exists():
            return current
        if current.parent == current:
            break
        current = current.parent

    raise FileNotFoundError("config.yaml nicht gefunden. Bitte aus dem Projektverzeichnis ausführen.")


def load_config(config_path: Path = None) -> dict:
    """Lädt die Projektkonfiguration aus config.yaml."""
    if config_path is None:
        project_root = find_project_root()
        config_path = project_root / "config.yaml"

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    # Projektroot zur Config hinzufügen
    config["_project_root"] = Path(config_path).resolve().parent

    return config


def get_path(config: dict, category: str, name: str) -> Path:
    """
    Gibt den absoluten Pfad für eine Datei zurück.

    Args:
        config: Geladene Konfiguration
        category: "raw", "processed" oder "final"
        name: Name der Datei in der Config

    Returns:
        Absoluter Path zur Datei
    """
    project_root = config["_project_root"]
    relative_path = config["paths"][category][name]
    return project_root / relative_path


def get_csv_settings(config: dict) -> dict:
    """Gibt die CSV-Einstellungen zurück."""
    return config.get("csv", {"separator": "\t", "encoding": "utf-8"})


# Kurzform für häufige Verwendung
def quick_load():
    """Schnellzugriff: Lädt Config und gibt Pfad-Helfer zurück."""
    config = load_config()

    def path(category: str, name: str) -> Path:
        return get_path(config, category, name)

    return config, path
