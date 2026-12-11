"""Patching: aus den Teilkreisen der billigsten Zuordnung eine einzige Rundreise machen.

Ein Schritt verschmilzt zwei Kreise: An einem Ort a des ersten und einem Ort b des zweiten werden die Nachfolger getauscht
(a -> Nachfolger von b, b -> Nachfolger von a). Der Mehrpreis heißt Aufschlag. Genommen wird das billigste Paar (a, b).
Zwei Regeln, welche Kreise als Nächstes drankommen:
  groesste   immer die zwei Kreise mit den meisten Orten (Gleichstand: der mit der kleineren Ortsnummer zuerst)
  billigste  immer das Kreispaar mit dem kleinsten Aufschlag
Nachfolger: Liste, nach[i] = Ort, der auf i folgt. Abstände d von Zeile nach Spalte, ganzzahlig.
"""

from dataclasses import dataclass

import numpy as np

from ebr_zuordnung import kreise_aus

REGELN = ("groesste", "billigste")


def bester_tausch(d: np.ndarray, nach, kreis_a, kreis_b):
    """Billigste Verschmelzung zweier Kreise. Rückgabe: (Aufschlag, a, b); bei Gleichstand das erste Paar in Kreisreihenfolge."""
    a = np.asarray(kreis_a)
    b = np.asarray(kreis_b)
    na = np.array([nach[v] for v in a])
    nb = np.array([nach[v] for v in b])
    delta = d[np.ix_(a, nb)] + d[np.ix_(b, na)].T - d[a, na][:, None] - d[b, nb][None, :]
    i, j = np.unravel_index(int(np.argmin(delta)), delta.shape)
    return int(delta[i, j]), int(a[i]), int(b[j])


def verschmelze(nach, a: int, b: int) -> list:
    """Neue Nachfolgerliste, in der a und b ihre Nachfolger getauscht haben (a und b aus verschiedenen Kreisen)."""
    neu = list(nach)
    neu[a], neu[b] = neu[b], neu[a]
    return neu


def paar_groesste(kreise) -> tuple:
    """Indizes der zwei größten Kreise (Gleichstand: kleinste Ortsnummer zuerst)."""
    folge = sorted(range(len(kreise)), key=lambda i: (-len(kreise[i]), min(kreise[i])))
    return folge[0], folge[1]


def paar_billigste(d, nach, kreise, merker: dict) -> tuple:
    """Indizes des Kreispaars mit dem kleinsten Aufschlag. `merker` hält schon berechnete Paare (Schlüssel: Kreisinhalte)."""
    schluessel = [tuple(k) for k in kreise]
    beste = None
    for x in range(len(kreise)):
        for y in range(x + 1, len(kreise)):
            s = (schluessel[x], schluessel[y])
            if s not in merker:
                merker[s] = bester_tausch(d, nach, kreise[x], kreise[y])
            if beste is None or merker[s][0] < beste[0]:
                beste = (merker[s][0], x, y)
    return beste[1], beste[2]


@dataclass(frozen=True)
class Schritt:
    """Eine Verschmelzung: Aufschlag, die Orte a und b, die zwei verschmolzenen Kreise und die Nachfolgerliste danach."""

    aufschlag: int
    a: int
    b: int
    kreis_a: tuple
    kreis_b: tuple
    nachfolger: tuple

    def neue_boegen(self) -> tuple:
        return (self.a, self.nachfolger[self.a]), (self.b, self.nachfolger[self.b])


@dataclass(frozen=True)
class Flickung:
    """tour: die fertige Rundreise ab Ort 0 (in Fahrtrichtung). schritte: je Verschmelzung ein Schritt."""

    tour: tuple
    laenge: int
    schritte: tuple

    @property
    def aufschlag_summe(self) -> int:
        return sum(s.aufschlag for s in self.schritte)


def laenge_nachfolger(d, nach) -> int:
    """Summe der Strecken i -> nach[i]."""
    return int(sum(int(d[i, nach[i]]) for i in range(len(nach))))


def flicke(d: np.ndarray, nachfolger, regel: str = "groesste") -> Flickung:
    """Verschmilzt Kreise, bis einer übrig ist."""
    if regel not in REGELN:
        raise ValueError(f"unbekannte Regel: {regel}")
    nach = list(nachfolger)
    schritte = []
    merker: dict = {}
    while True:
        kreise = kreise_aus(nach)
        if len(kreise) == 1:
            break
        if regel == "groesste":
            i, j = paar_groesste(kreise)
        else:
            i, j = paar_billigste(d, nach, kreise, merker)
        aufschlag, a, b = bester_tausch(d, nach, kreise[i], kreise[j])
        nach = verschmelze(nach, a, b)
        schritte.append(Schritt(aufschlag, a, b, tuple(kreise[i]), tuple(kreise[j]), tuple(nach)))
    tour = tuple(kreise_aus(nach)[0])
    return Flickung(tour, laenge_nachfolger(d, nach), tuple(schritte))
