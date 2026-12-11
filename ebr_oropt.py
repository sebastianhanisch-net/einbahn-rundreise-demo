"""Nachbessern bei gerichteten Abständen: Or-opt, nächster Nachbar und eine iterierte Suche für die Starttour des Lösers.

Or-opt: ein Stück aus 1 bis 3 aufeinanderfolgenden Orten an eine andere Stelle der Tour schieben, OHNE es umzudrehen.
(2-opt würde einen Teilweg umdrehen; bei Einbahnstraßen ändert das dessen Länge.) Ausgeführt wird immer die Verschiebung mit dem
größten Gewinn (Gleichstand: kürzeres Stück, dann frühere Stelle), bis keine mehr etwas gewinnt.
Eine Tour ist eine Folge aller Orte; die letzte Strecke führt zurück zum Anfang.
"""

import numpy as np

from ebr_rng import SplitMix64

STUECK_MAX = 3


def tourlaenge(d: np.ndarray, tour) -> int:
    """Länge der geschlossenen Tour in Fahrtrichtung."""
    t = np.asarray(tour)
    return int(d[t, np.roll(t, -1)].sum())


def beste_verschiebung(d: np.ndarray, tour):
    """Beste Or-opt-Verschiebung. Rückgabe: (Änderung < 0, Stücklänge s, Startstelle i, neue Stelle j) oder None.

    Das Stück tour[i], ..., tour[i+s-1] wird zwischen tour[j] und dessen Nachfolger gesetzt."""
    t = np.asarray(tour)
    n = len(t)
    stellen = np.arange(n)
    beste = None
    for s in range(1, min(STUECK_MAX, n - 2) + 1):
        erst = t
        letzt = t[(stellen + s - 1) % n]
        vorher = t[(stellen - 1) % n]
        danach = t[(stellen + s) % n]
        gewinn = d[vorher, erst] + d[letzt, danach] - d[vorher, danach]
        u = t[None, :]                                    # Strecke j -> j+1, für jedes Stück i
        v = t[(stellen + 1) % n][None, :]
        kosten = d[u, erst[:, None]] + d[letzt[:, None], v] - d[u, v]
        delta = kosten - gewinn[:, None]
        abstand = (stellen[None, :] - stellen[:, None]) % n
        erlaubt = (abstand >= s) & (abstand <= n - 2)     # Strecke liegt ganz außerhalb des Stücks und ist nicht die alte Lücke
        delta = np.where(erlaubt, delta, 0)
        i, j = np.unravel_index(int(np.argmin(delta)), delta.shape)
        wert = int(delta[i, j])
        if wert < 0 and (beste is None or wert < beste[0]):
            beste = (wert, s, int(i), int(j))
    return beste


def verschiebe(tour, s: int, i: int, j: int) -> list:
    """Führt die Verschiebung aus: Stück der Länge s ab Stelle i hinter den Ort an Stelle j."""
    n = len(tour)
    gedreht = list(tour[i:]) + list(tour[:i])
    stueck, rest = gedreht[:s], gedreht[s:]
    k = (j - i) % n - s
    return rest[:k + 1] + stueck + rest[k + 1:]


def or_opt(d: np.ndarray, tour):
    """Or-opt bis zum Stillstand. Rückgabe: (Länge, Tour als Liste)."""
    t = [int(v) for v in tour]
    while True:
        zug = beste_verschiebung(d, t)
        if zug is None:
            return tourlaenge(d, t), t
        t = verschiebe(t, zug[1], zug[2], zug[3])


def naechster_nachbar(d: np.ndarray, start: int) -> list:
    """Immer zum nächsten noch nicht besuchten Ort (Abstand in Fahrtrichtung; Gleichstand: kleinere Nummer)."""
    n = len(d)
    offen = np.ones(n, dtype=bool)
    offen[start] = False
    tour = [start]
    gross = np.iinfo(np.int64).max
    for _ in range(n - 1):
        zeile = np.where(offen, d[tour[-1]], gross)
        w = int(np.argmin(zeile))
        offen[w] = False
        tour.append(w)
    return tour


def starts_fuer(n: int, zahl: int = 10) -> list:
    """Die Startorte des Vergleichsverfahrens: höchstens `zahl` gleichmäßig verteilte Ortsnummern."""
    if n <= zahl:
        return list(range(n))
    return [k * n // zahl for k in range(zahl)]


def nachbar_mit_oropt(d: np.ndarray):
    """Vergleichsverfahren: nächster Nachbar von 10 Startorten, die kürzeste dieser Touren, dann Or-opt."""
    beste = min((naechster_nachbar(d, s) for s in starts_fuer(len(d))), key=lambda t: tourlaenge(d, t))
    return or_opt(d, beste)


def stuecktausch(tour, rng) -> list:
    """Störung der iterierten Suche: zwei benachbarte Stücke (je 1 bis 10 Orte) tauschen, nichts umdrehen."""
    n = len(tour)
    p = rng.below(n)
    gedreht = list(tour[p:]) + list(tour[:p])
    a = 1 + rng.below(min(10, n // 3))
    b = 1 + rng.below(min(10, n // 3))
    return gedreht[a:a + b] + gedreht[:a] + gedreht[a + b:]


def iterierte_suche(d: np.ndarray, start, kicks: int, seed: int):
    """Or-opt, dann wiederholt stören und neu verbessern; behalten, was nicht länger ist. Rückgabe: (Länge, Tour)."""
    laenge, tour = or_opt(d, start)
    if len(tour) < 8:
        return laenge, tour
    rng = SplitMix64(seed)
    for _ in range(kicks):
        wert, neu = or_opt(d, stuecktausch(tour, rng))
        if wert <= laenge:
            laenge, tour = wert, neu
    return laenge, tour
