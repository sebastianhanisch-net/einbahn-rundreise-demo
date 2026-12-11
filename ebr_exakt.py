"""Die kürzeste Rundreise mit Beweis: Starttour aus der iterierten Suche, dann Branch and Cut (ebr_loeser, HiGHS).

Bei Einbahnstraßen rechnet der Löser gerichtet (je Ort ein Ausgang und ein Eingang), ohne Einbahnstraßen ungerichtet.
„bewiesen“ gibt es nur, wenn der Löser den Beweis fertig hat; sonst ist die Tour die beste gefundene.
"""

from dataclasses import dataclass

import numpy as np

import ebr_loeser as L
from ebr_oropt import iterierte_suche, tourlaenge

KICKS_START = 60


@dataclass(frozen=True)
class Exakt:
    """wert/tour: beste bekannte Rundreise (in Fahrtrichtung). unten: bewiesene untere Schranke.
    bewiesen: wert ist die Länge der kürzesten Rundreise. wurzel: Wert des LP mit allen Subtour-Bedingungen (None: nicht fertig)."""

    bewiesen: bool
    wert: int
    tour: tuple
    unten: float
    wurzel: float = None


def loese(d: np.ndarray, kandidaten, zeitlimit: float, seed: int = 0, kicks: int = KICKS_START) -> Exakt:
    """kandidaten: schon bekannte Touren (mindestens eine). Die kürzeste startet die iterierte Suche, deren Ergebnis den Löser."""
    bekannt = [[int(v) for v in t] for t in kandidaten]
    beste = min(bekannt, key=lambda t: tourlaenge(d, t))
    laenge, tour = iterierte_suche(d, beste, kicks, seed)
    n = len(d)
    gerichtet = n < 3 or not np.array_equal(d, d.T)
    if gerichtet:
        r = L.loese_gerichtet(d, start=(laenge, tour), zeitlimit=zeitlimit)
    else:
        r = L.loese(d, start=(laenge, tour), zeitlimit=zeitlimit)
    wert, bahn = r.wert, r.tour
    if bahn is None or wert is None or wert > laenge:
        wert, bahn = laenge, tour
    if tourlaenge(d, bahn) != wert or sorted(bahn) != list(range(n)):
        raise RuntimeError("Löser meldet eine ungültige Rundreise")
    unten = float(wert) if r.bewiesen else float(r.unten)
    return Exakt(bool(r.bewiesen), int(wert), tuple(bahn), unten, r.wurzel)
