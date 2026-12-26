"""Ruft den Node-Test auf, der docs/suche.js mit den Prüffällen aus src/seite.py vergleicht."""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_suche_js_wie_python():
    if not shutil.which("node"):
        pytest.skip("node nicht installiert")
    lauf = subprocess.run(["node", "--test", "tests/suche.test.mjs"], cwd=ROOT, capture_output=True, text=True)
    assert lauf.returncode == 0, lauf.stdout[-4000:] + lauf.stderr[-2000:]
