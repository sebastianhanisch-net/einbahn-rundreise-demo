"""Rüstreihenfolge an einem Ofen: ein Sonderfall, den eine Sortierregel exakt löst.

Auftrag i beginnt bei Temperatur a_i und endet bei b_i. Der Wechsel von i zu j kostet HEIZEN je Grad, wenn der Ofen von b_i auf a_j
heizen muss, sonst KUEHLEN je Grad. Voraussetzung der Sortierregel: Die Wechselkosten sind genau das Heizen bzw. Kühlen von
b_i nach a_j (Preis je Grad). Eine beliebige Funktion von b_i und a_j reicht nicht.

Die Regel (nach dem Vorbild von Gilmore und Gomory, 1964; hier nachgebaut und gegen vollständige Rechnung geprüft):
  1. Sortieren: der Auftrag mit der k-t niedrigsten Endtemperatur bekommt als Nachfolger den mit der k-t niedrigsten Starttemperatur.
  2. Zerfällt das in mehrere Kreise, werden Nachfolger benachbarter Sortierstellen getauscht; jeder Tausch hat einen Preis.
  3. Gewählt werden die billigsten Tausche, die alle Kreise verbinden (ein Spannbaum), und in fester Reihenfolge ausgeführt.
"""

import numpy as np

from ebr_rng import SplitMix64
from ebr_zuordnung import kreise_aus

BEREICH = 1000
HEIZEN, KUEHLEN = 2, 1


def auftraege(n: int, seed: int, werte: int = BEREICH + 1):
    """n Aufträge mit Start- und Endtemperatur, gleichverteilt auf 0..werte-1."""
    rng = SplitMix64(1_000_003 * 30 + 7919 * n + 104_729 * seed + 12_345)
    a = [rng.below(werte) for _ in range(n)]
    b = [rng.below(werte) for _ in range(n)]
    return a, b


def wechselkosten(von: int, auf: int, heiz: int = HEIZEN, kuehl: int = KUEHLEN) -> int:
    """Kosten, den Ofen von Temperatur `von` auf Temperatur `auf` zu bringen."""
    return heiz * (auf - von) if auf >= von else kuehl * (von - auf)


def kostenmatrix(a, b, heiz: int = HEIZEN, kuehl: int = KUEHLEN) -> np.ndarray:
    """d[i][j] = Kosten, nach Auftrag i den Auftrag j zu beginnen (Diagonale 0)."""
    n = len(a)
    d = np.zeros((n, n), dtype=np.int64)
    for i in range(n):
        for j in range(n):
            if i != j:
                d[i, j] = wechselkosten(b[i], a[j], heiz, kuehl)
    return d


def zusatzzeiten(n: int, seed: int, prozent: int, bereich: int = BEREICH) -> np.ndarray:
    """Unabhängige Zusatzzeit je Wechsel, gleichverteilt auf 0..prozent % des Temperaturbereichs (ganzzahlig)."""
    z = np.zeros((n, n), dtype=np.int64)
    grenze = prozent * bereich // 100
    if grenze <= 0:
        return z
    rng = SplitMix64(7_000_000 + seed)
    for i in range(n):
        for j in range(n):
            wert = rng.below(grenze + 1)
            if i != j:
                z[i, j] = wert
    return z


def sortierpaarung(a, b):
    """Schritt 1: (nach_ende, nach_start, nachfolger). nach_ende[k] bekommt den Nachfolger nach_start[k]."""
    n = len(a)
    nach_ende = sorted(range(n), key=lambda i: (b[i], i))
    nach_start = sorted(range(n), key=lambda i: (a[i], i))
    nachfolger = [0] * n
    for k in range(n):
        nachfolger[nach_ende[k]] = nach_start[k]
    return nach_ende, nach_start, nachfolger


def tauschkosten(a, b, nach_ende, nach_start, heiz: int = HEIZEN, kuehl: int = KUEHLEN) -> list:
    """Schritt 2: Mehrpreis, die Nachfolger der Sortierstellen k und k+1 zu tauschen: Überlappung der Intervalle mal (heiz + kuehl)."""
    kosten = []
    for k in range(len(a) - 1):
        unten = max(b[nach_ende[k]], a[nach_start[k]])
        oben = min(b[nach_ende[k + 1]], a[nach_start[k + 1]])
        kosten.append((heiz + kuehl) * max(0, oben - unten))
    return kosten


def spannbaum_tausche(nach_ende, nachfolger, kosten) -> list:
    """Schritt 3a: die billigsten Sortierstellen, deren Tausche alle Kreise verbinden (Kruskal)."""
    kreise = kreise_aus(nachfolger)
    kreis_von = {v: k for k, kreis in enumerate(kreise) for v in kreis}
    eltern = list(range(len(kreise)))

    def finde(x):
        while eltern[x] != x:
            eltern[x] = eltern[eltern[x]]
            x = eltern[x]
        return x

    gewaehlt = []
    for c, k in sorted((c, k) for k, c in enumerate(kosten)):
        x, y = finde(kreis_von[nach_ende[k]]), finde(kreis_von[nach_ende[k + 1]])
        if x != y:
            eltern[x] = y
            gewaehlt.append(k)
    return gewaehlt


def tauschfolge(a, b, nach_ende, nach_start, gewaehlt) -> list:
    """Schritt 3b: erst die Stellen, an denen geheizt wird (von hinten), dann die übrigen (von vorn). Die Reihenfolge ist wesentlich."""
    heizt = sorted((k for k in gewaehlt if a[nach_start[k]] >= b[nach_ende[k]]), reverse=True)
    kuehlt = sorted(k for k in gewaehlt if a[nach_start[k]] < b[nach_ende[k]])
    return heizt + kuehlt


def sortierregel(a, b, heiz: int = HEIZEN, kuehl: int = KUEHLEN):
    """Die ganze Regel. Rückgabe: dict(tour, wert, grund = Kosten nach Schritt 1, kreise nach Schritt 1, tausche, tauschpreis)."""
    nach_ende, nach_start, nachfolger = sortierpaarung(a, b)
    grund = sum(wechselkosten(b[i], a[nachfolger[i]], heiz, kuehl) for i in range(len(a)))
    kreise = kreise_aus(nachfolger)
    kosten = tauschkosten(a, b, nach_ende, nach_start, heiz, kuehl)
    gewaehlt = spannbaum_tausche(nach_ende, nachfolger, kosten)
    folge = list(nach_start)
    for k in tauschfolge(a, b, nach_ende, nach_start, gewaehlt):
        folge[k], folge[k + 1] = folge[k + 1], folge[k]
    for k in range(len(a)):
        nachfolger[nach_ende[k]] = folge[k]
    alle = kreise_aus(nachfolger)
    if len(alle) != 1:
        raise RuntimeError("Sortierregel liefert keine einzige Reihenfolge")
    wert = sum(wechselkosten(b[i], a[nachfolger[i]], heiz, kuehl) for i in range(len(a)))
    return dict(tour=tuple(alle[0]), wert=int(wert), grund=int(grund), kreise=len(kreise), tausche=len(gewaehlt),
                tauschpreis=int(sum(kosten[k] for k in gewaehlt)))
