"""Die erfundenen Städte und die Vergleichsmatrizen.

Eine Stadt hat 400 Kreuzungen und gerichtete Straßen. Der Abstand zwischen zwei Orten ist der kürzeste gerichtete Weg.
  raster       20 x 20 Kreuzungen, Rasterweite 500, jede Koordinate um -75..75 versetzt, 760 Straßen.
  wild         400 zufällige Kreuzungen (ebr_basis „gleich“), Straßen = Gabriel-Graph: zwei Kreuzungen sind verbunden, wenn
               im Kreis mit ihrer Verbindung als Durchmesser keine dritte liegt.
  abwechselnd  Geometrie von raster, alle Straßen Einbahn, Richtung je Zeile und Spalte abwechselnd.
Anteil p (raster, wild): die Straßen werden in zufälliger Reihenfolge zur Einbahnstraße, Richtung per Münzwurf; wäre die Stadt
dann nicht mehr stark zusammenhängend (jeder Ort von jedem erreichbar), die andere Richtung; geht beides nicht, bleibt die
Straße zweibahnig. Gleicher Zufalls-Seed und größeres p: nur zusätzliche Einbahnstraßen.

Vergleichsmatrizen ohne Stadt:
  zufall       jeder Eintrag unabhängig gleichverteilt auf 1..1.000.000
  zufall_w     dieselben Zufallszahlen, davon die Wurzel (mal 1000, abgerundet)
  zufall_m     kürzeste Wege in der Matrix von zufall (Dreiecksungleichung erfüllt)

Zufall nur aus ebr_rng.SplitMix64, Straßenlängen aus ebr_basis.abstand (aufgerundet, ganzzahlig).
"""

import heapq
import math
from collections import deque
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

import ebr_basis
from ebr_rng import SplitMix64

SEITE = 20
KREUZUNGEN = SEITE * SEITE
ZUFALLSMODELLE = ("zufall", "zufall_w", "zufall_m")
STADTFORMEN = ("raster", "wild", "abwechselnd")


def generator_seed(modell: str, n: int, seed: int) -> int:
    """Interner Seed je Welt. Die Stadt hängt nicht an n (gleiche Stadt, mehr Orte); die Zufallsmatrix schon."""
    if modell in ZUFALLSMODELLE:
        return 1_000_003 * 20 + 7919 * n + 104_729 * seed + 12_345
    index = {"raster": 0, "abwechselnd": 0, "wild": 1}[modell]      # abwechselnd nutzt die Geometrie von raster
    return 1_000_003 * (11 + index) + 104_729 * seed + 12_345


# ---------------------------------------------------------------- Geometrie
def raster_geometrie(seed: int):
    """(Kreuzungen, Straßen) des versetzten 20x20-Rasters."""
    rng = SplitMix64(generator_seed("raster", 0, seed))
    kreuzungen = []
    for j in range(SEITE):
        for i in range(SEITE):
            kreuzungen.append((250 + 500 * i + rng.below(151) - 75, 250 + 500 * j + rng.below(151) - 75))
    strassen = []
    for j in range(SEITE):
        for i in range(SEITE):
            v = j * SEITE + i
            if i + 1 < SEITE:
                strassen.append((v, v + 1))
            if j + 1 < SEITE:
                strassen.append((v, v + SEITE))
    return kreuzungen, strassen


def gabriel_kanten(punkte) -> list:
    """Gabriel-Graph: (u, v) genau dann, wenn kein dritter Punkt echt im Kreis mit Durchmesser uv liegt (ganzzahlig gerechnet)."""
    p = np.array(punkte, dtype=np.int64)
    d2 = ((p[:, None, :] - p[None, :, :]) ** 2).sum(axis=2)
    kanten = []
    for u in range(len(p) - 1):
        # w liegt im Kreis über uv, wenn |uw|^2 + |vw|^2 < |uv|^2
        drin = (d2[u][None, :] + d2[u + 1:] < d2[u, u + 1:][:, None]).any(axis=1)
        kanten.extend((u, u + 1 + int(k)) for k in np.nonzero(~drin)[0])
    return kanten


@lru_cache(maxsize=64)
def geometrie(form: str, seed: int):
    """(Kreuzungen, Straßen) als Tupel; abwechselnd hat dieselbe Geometrie wie raster."""
    if form in ("raster", "abwechselnd"):
        k, s = raster_geometrie(seed)
    elif form == "wild":
        k = ebr_basis.punkte("gleich", KREUZUNGEN, seed)
        s = gabriel_kanten(k)
    else:
        raise ValueError(f"unbekannte Stadtform: {form}")
    return tuple(k), tuple(s)


# ---------------------------------------------------------------- Einbahnstraßen
def erreichbar(nach, von: int, ziel: int) -> bool:
    """Gibt es einen gerichteten Weg von `von` nach `ziel`? (Breitensuche)"""
    if von == ziel:
        return True
    gesehen = {von}
    offen = deque([von])
    while offen:
        a = offen.popleft()
        for b in nach[a]:
            if b == ziel:
                return True
            if b not in gesehen:
                gesehen.add(b)
                offen.append(b)
    return False


def zweibahnig(kreuzungen, strassen) -> list:
    """Ausgangskanten je Kreuzung (dict Ziel -> Länge), jede Straße in beide Richtungen."""
    nach = [dict() for _ in kreuzungen]
    for a, b in strassen:
        laenge = ebr_basis.abstand(kreuzungen[a], kreuzungen[b])
        nach[a][b] = laenge
        nach[b][a] = laenge
    return nach


def richte_einbahn(nach, strassen, anteil_prozent: int, rng) -> int:
    """Macht `anteil_prozent` der Straßen zu Einbahnstraßen (verändert `nach`), Rückgabe: Zahl der Einbahnstraßen.

    Voraussetzung: `nach` ist zweibahnig und stark zusammenhängend. Nach jeder Sperrung bleibt es so: Eine Richtung v->u fällt
    nur weg, wenn danach noch ein Weg von v nach u führt."""
    if anteil_prozent <= 0:
        return 0
    folge = list(range(len(strassen)))
    rng.shuffle(folge)
    ziel = (anteil_prozent * len(strassen) + 50) // 100
    einbahn = 0
    for s in folge:
        if einbahn >= ziel:
            break
        a, b = strassen[s]
        if rng.below(2):
            a, b = b, a
        for u, v in ((a, b), (b, a)):          # u->v bliebe, v->u fiele weg
            laenge = nach[v].pop(u)
            if erreichbar(nach, v, u):
                einbahn += 1
                break
            nach[v][u] = laenge
    return einbahn


def richte_abwechselnd(nach, strassen) -> int:
    """Alle Straßen Einbahn: gerade Zeilen nach Osten, ungerade nach Westen; gerade Spalten zu kleinerem j, ungerade zu größerem."""
    einbahn = 0
    for a, b in strassen:
        ja, ia = divmod(a, SEITE)
        jb, _ = divmod(b, SEITE)
        if ja == jb:      # waagerecht (a westlich von b)
            weg = (b, a) if ja % 2 == 0 else (a, b)
        else:             # senkrecht (a bei kleinerem j)
            weg = (a, b) if ia % 2 == 0 else (b, a)
        del nach[weg[0]][weg[1]]
        einbahn += 1
    return einbahn


@lru_cache(maxsize=64)
def stadt(form: str, anteil: int, seed: int):
    """(Kreuzungen, Straßen, nach, Zahl der Einbahnstraßen). `nach` nicht verändern (gecacht)."""
    kreuzungen, strassen = geometrie(form, seed)
    nach = zweibahnig(kreuzungen, strassen)
    if form == "abwechselnd":
        einbahn = richte_abwechselnd(nach, strassen)
    else:
        einbahn = richte_einbahn(nach, strassen, anteil, SplitMix64(generator_seed(form, 0, seed) + 1))
    return kreuzungen, strassen, nach, einbahn


def haltestellen(form: str, n: int, seed: int) -> list:
    """Die Orte: die ersten n Kreuzungen einer festen Zufallsreihenfolge."""
    rng = SplitMix64(generator_seed(form, 0, seed) + 2)
    folge = list(range(KREUZUNGEN))
    rng.shuffle(folge)
    return folge[:n]


# ---------------------------------------------------------------- Kürzeste Wege
def kuerzeste_wege(nach, quelle: int, mit_vorgaenger: bool = False):
    """Dijkstra: Länge des kürzesten gerichteten Wegs von `quelle` zu jeder Kreuzung (None: unerreichbar)."""
    dist = [None] * len(nach)
    vor = [None] * len(nach)
    heap = [(0, quelle, -1)]
    while heap:
        d, a, v = heapq.heappop(heap)
        if dist[a] is not None:
            continue
        dist[a] = d
        vor[a] = v
        for b, laenge in nach[a].items():
            if dist[b] is None:
                heapq.heappush(heap, (d + laenge, b, a))
    return (dist, vor) if mit_vorgaenger else dist


def weg(nach, von: int, ziel: int) -> list:
    """Kreuzungsfolge eines kürzesten gerichteten Wegs."""
    _, vor = kuerzeste_wege(nach, von, mit_vorgaenger=True)
    pfad = [ziel]
    while pfad[-1] != von:
        if vor[pfad[-1]] is None or vor[pfad[-1]] < 0:
            raise ValueError("Ziel nicht erreichbar")
        pfad.append(vor[pfad[-1]])
    return pfad[::-1]


# ---------------------------------------------------------------- Vergleichsmatrizen
def zufallsmatrix(modell: str, n: int, seed: int) -> np.ndarray:
    """n x n Matrix ohne Karte (Diagonale 0)."""
    rng = SplitMix64(generator_seed(modell, n, seed))
    d = np.zeros((n, n), dtype=np.int64)
    for i in range(n):
        for j in range(n):
            if i != j:
                wert = 1 + rng.below(1_000_000)
                d[i, j] = math.isqrt(wert * 1_000_000) if modell == "zufall_w" else wert
    if modell == "zufall_m":
        for k in range(n):
            d = np.minimum(d, d[:, k:k + 1] + d[k:k + 1, :])
    return d


# ---------------------------------------------------------------- Welt
@dataclass(frozen=True)
class Welt:
    """d: n x n Abstandsmatrix (int64, Diagonale 0), von Zeile nach Spalte. halt: Kreuzung je Ort (leer ohne Stadt)."""

    modell: str
    anteil: int
    n: int
    seed: int
    d: np.ndarray
    halt: tuple = ()
    einbahn: int = 0
    strassen: int = 0

    @property
    def hat_karte(self) -> bool:
        return self.modell in STADTFORMEN

    @property
    def symmetrisch(self) -> bool:
        return bool(np.array_equal(self.d, self.d.T))

    @property
    def brecher_seed(self) -> int:
        """Seed des Gleichstandsbrechers der Zuordnung (Generator-Seed + 3)."""
        return generator_seed(self.modell, self.n, self.seed) + 3


def normiere(modell: str, anteil: int) -> int:
    """Wirksamer Anteil Einbahnstraßen: Zufallsmatrizen haben keinen, abwechselnd immer 100."""
    if modell in ZUFALLSMODELLE:
        return 0
    if modell == "abwechselnd":
        return 100
    return int(anteil)


def erzeuge(modell: str, anteil: int, n: int, seed: int) -> Welt:
    """Die Welt zu (Modell, Anteil Einbahnstraßen, Zahl der Orte, Zufalls-Seed)."""
    if n < 2 or n > KREUZUNGEN:
        raise ValueError("2 bis 400 Orte")
    anteil = normiere(modell, anteil)
    if modell in ZUFALLSMODELLE:
        return Welt(modell, anteil, n, seed, zufallsmatrix(modell, n, seed))
    if modell not in STADTFORMEN:
        raise ValueError(f"unbekanntes Modell: {modell}")
    _, strassen, nach, einbahn = stadt(modell, anteil, seed)
    halt = haltestellen(modell, n, seed)
    d = np.array([[w[z] for z in halt] for w in (kuerzeste_wege(nach, h) for h in halt)], dtype=np.int64)
    return Welt(modell, anteil, n, seed, d, tuple(halt), einbahn, len(strassen))


def asymmetrie(d: np.ndarray) -> float:
    """Mittel von |d_ij - d_ji| geteilt durch den mittleren Abstand (über alle Paare i != j)."""
    gesamt = (d + d.T).sum() / 2
    return float(np.abs(d - d.T).sum() / gesamt) if gesamt else 0.0
