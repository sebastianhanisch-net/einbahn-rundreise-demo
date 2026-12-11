"""Unabhängige Gegenrechnungen gegen die Definition (nicht gegen dieselbe Funktion).

Zuordnung gegen alle Permutationen ohne Fixpunkt; kürzeste Rundreise gegen alle Reihenfolgen und gegen die dynamische
Programmierung; Abstände der Stadt gegen Floyd-Warshall; Sortierregel gegen die dynamische Programmierung; Or-opt gegen alle
Verschiebungen als Listen; Patching gegen die Rohabstände."""

from itertools import permutations

import numpy as np
import pytest

import ebr_evaluation as ev
import ebr_oropt as O
import ebr_patching as P
import ebr_ruesten as R
import ebr_stadt as S
import ebr_zuordnung as Z
from ebr_rng import SplitMix64

WELTEN = (("raster", 0), ("raster", 50), ("raster", 100), ("wild", 0), ("wild", 100), ("abwechselnd", 100), ("zufall", 0), ("zufall_w", 0))


def laenge(d, folge):
    return sum(int(d[folge[i]][folge[(i + 1) % len(folge)]]) for i in range(len(folge)))


def alle_reihenfolgen(d):
    n = len(d)
    return min(laenge(d, (0,) + rest) for rest in permutations(range(1, n)))


def dynamisch(d):
    """Held-Karp: kürzester Weg ab Ort 0 durch jede Teilmenge."""
    n = len(d)
    d = [[int(x) for x in zeile] for zeile in d]
    beste = {(1 << (j - 1), j): d[0][j] for j in range(1, n)}
    for menge in range(1, 1 << (n - 1)):
        for j in range(1, n):
            if (menge, j) not in beste:
                continue
            for k in range(1, n):
                bit = 1 << (k - 1)
                if not menge & bit:
                    wert = beste[(menge, j)] + d[j][k]
                    if wert < beste.get((menge | bit, k), 10**18):
                        beste[(menge | bit, k)] = wert
    voll = (1 << (n - 1)) - 1
    return min(beste[(voll, j)] + d[j][0] for j in range(1, n))


def zuordnung_durch_aufzaehlen(d):
    n = len(d)
    return min(sum(int(d[i][p[i]]) for i in range(n)) for p in permutations(range(n)) if all(p[i] != i for i in range(n)))


@pytest.mark.parametrize("n", [2, 3, 4, 5, 6, 7])
def test_zuordnung_gegen_alle_permutationen(n):
    rng = SplitMix64(100 + n)
    for versuch in range(25):
        grenze = 5 if versuch % 2 else 1000                        # kleine Grenze: viele Gleichstände
        d = np.array([[0 if i == j else rng.below(grenze) for j in range(n)] for i in range(n)])
        soll = zuordnung_durch_aufzaehlen(d)
        for brecher in (None, versuch):
            wert, kreise = Z.zuordnung(d, brecher)
            nach = Z.nachfolger_aus(kreise)
            assert wert == soll == sum(int(d[i, nach[i]]) for i in range(n))
            assert sorted(nach) == list(range(n)) and all(nach[i] != i for i in range(n))


@pytest.mark.parametrize("modell,anteil", WELTEN)
def test_kuerzeste_rundreise_gegen_alle_reihenfolgen(modell, anteil):
    for seed in range(3):
        for n in (3, 5, 7):
            a = ev.analyse(modell, anteil, n, seed, 60.0)
            assert a.exakt.bewiesen
            assert a.exakt.wert == alle_reihenfolgen(a.welt.d) == laenge(a.welt.d, a.exakt.tour)


@pytest.mark.parametrize("modell,anteil", WELTEN)
def test_kuerzeste_rundreise_gegen_dynamische_programmierung(modell, anteil):
    for seed, n in ((3, 9), (4, 11), (5, 12)):
        a = ev.analyse(modell, anteil, n, seed, 60.0)
        assert a.exakt.bewiesen
        assert a.exakt.wert == dynamisch(a.welt.d)
        assert a.zu <= a.exakt.wert
        for regel in P.REGELN:
            assert a.exakt.wert <= a.oropt[regel][0] <= a.flick[regel].laenge


@pytest.mark.parametrize("modell,anteil", [("raster", 0), ("raster", 100), ("wild", 100), ("abwechselnd", 100)])
def test_abstaende_der_stadt_gegen_floyd_warshall(modell, anteil):
    """Floyd-Warshall auf allen 400 Kreuzungen; zugleich: jeder Ort erreicht jeden (starker Zusammenhang nach Definition)."""
    welt = S.erzeuge(modell, anteil, 30, 7)
    _, _, nach, _ = S.stadt(modell, anteil, 7)
    gross = 10**12
    m = np.full((S.KREUZUNGEN, S.KREUZUNGEN), gross, dtype=np.int64)
    np.fill_diagonal(m, 0)
    for a, ziele in enumerate(nach):
        for b, l in ziele.items():
            m[a, b] = l
    for k in range(S.KREUZUNGEN):
        m = np.minimum(m, m[:, k:k + 1] + m[k:k + 1, :])
    assert m.max() < gross
    assert np.array_equal(welt.d, m[np.ix_(welt.halt, welt.halt)])


def test_patching_gegen_die_rohabstaende():
    """Jeder Schritt ist eine Permutation mit einem Kreis weniger, und sein Aufschlag ist die Längendifferenz."""
    for modell, anteil in WELTEN:
        welt = S.erzeuge(modell, anteil, 25, 2)
        wert, kreise = Z.zuordnung(welt.d, welt.brecher_seed)
        for regel in P.REGELN:
            vorher = Z.nachfolger_aus(kreise)
            alt = wert
            for schritt in P.flicke(welt.d, vorher, regel).schritte:
                jetzt = list(schritt.nachfolger)
                assert sorted(jetzt) == list(range(25))
                assert len(Z.kreise_aus(jetzt)) == len(Z.kreise_aus(vorher)) - 1
                neu = sum(int(welt.d[i, jetzt[i]]) for i in range(25))
                assert neu - alt == schritt.aufschlag
                vorher, alt = jetzt, neu


def test_bester_tausch_gegen_alle_paare():
    d = S.zufallsmatrix("zufall", 12, 4)
    _, kreise = Z.zuordnung(d)
    nach = Z.nachfolger_aus(kreise)
    for x in range(len(kreise)):
        for y in range(x + 1, len(kreise)):
            soll = min(int(d[a, nach[b]] + d[b, nach[a]] - d[a, nach[a]] - d[b, nach[b]]) for a in kreise[x] for b in kreise[y])
            assert P.bester_tausch(d, nach, kreise[x], kreise[y])[0] == soll


def test_or_opt_gegen_alle_verschiebungen():
    """Am Ende gibt es kein Stück aus 1 bis 3 Orten, das man (unverdreht) anderswo einsetzen und damit verkürzen kann."""
    for modell, anteil in (("raster", 100), ("zufall", 0), ("raster", 0)):
        d = S.erzeuge(modell, anteil, 14, 8).d
        wert, tour = O.or_opt(d, list(range(14)))
        assert wert == laenge(d, tour)
        for s in (1, 2, 3):
            for i in range(14):
                gedreht = tour[i:] + tour[:i]
                stueck, rest = gedreht[:s], gedreht[s:]
                for k in range(len(rest)):
                    assert laenge(d, rest[:k + 1] + stueck + rest[k + 1:]) >= wert


@pytest.mark.parametrize("n", [2, 3, 5, 7, 9])
def test_sortierregel_gegen_dynamische_programmierung(n):
    for seed in range(40):
        werte = 6 if seed % 2 else 1001                            # kleine Wertemenge: gleiche Temperaturen
        a, b = R.auftraege(n, seed, werte)
        ergebnis = R.sortierregel(a, b)
        d = R.kostenmatrix(a, b)
        assert ergebnis["wert"] == dynamisch(d) == laenge(d, ergebnis["tour"])


@pytest.mark.parametrize("heiz,kuehl", [(1, 1), (5, 1), (1, 4), (3, 0)])
def test_sortierregel_mit_anderen_kosten(heiz, kuehl):
    for seed in range(15):
        a, b = R.auftraege(7, seed, 50)
        assert R.sortierregel(a, b, heiz, kuehl)["wert"] == dynamisch(R.kostenmatrix(a, b, heiz, kuehl))


def test_subtour_lp_liegt_zwischen_zuordnung_und_rundreise():
    for modell, anteil in WELTEN:
        a = ev.analyse(modell, anteil, 30, 1, 60.0)
        assert a.exakt.wurzel is not None
        assert a.zu - 1e-6 <= a.exakt.wurzel <= a.exakt.wert + 1e-6
