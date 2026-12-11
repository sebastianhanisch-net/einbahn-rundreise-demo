"""Gemeinsame Fixtures: die Mini-Instanzen, an denen jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "eingefroren"))
sys.path.insert(0, str(ROOT / "tests"))


@pytest.fixture
def kreuz():
    """Vier Orte A, B, C, E auf Einbahnstraßen X -> A -> B -> X und X -> C -> E -> X, jede Strecke 1 lang.

    Billigste Zuordnung 6 (A <-> B und C <-> E), die Rundreise A B C E ist auch 6, rückwärts 12."""
    return np.array([[0, 1, 3, 4], [2, 0, 2, 3], [3, 4, 0, 1], [2, 3, 2, 0]])


@pytest.fixture
def sechs():
    """Sechs Orte A..F. Zuordnung 19 (eindeutig; Kreise A E B und C F D), billigster Tausch 3, geflickt 22, kürzeste Rundreise 21."""
    return np.array([[0, 3, 8, 6, 4, 5], [2, 0, 5, 6, 6, 7], [6, 4, 0, 6, 7, 4], [6, 7, 4, 0, 4, 8], [3, 3, 8, 9, 0, 8], [3, 6, 3, 2, 3, 0]])


@pytest.fixture
def ofen():
    """Fünf Aufträge (Start-, Endtemperatur). Sortieren kostet 40 und gibt zwei Kreise; ein Tausch für 30 verbindet sie: 70."""
    auftraege = [(120, 120), (130, 110), (160, 140), (170, 160), (140, 170)]
    return [a for a, _ in auftraege], [b for _, b in auftraege]
