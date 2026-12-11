"""Jede Einheit an einer Mini-Instanz, die man von Hand nachrechnen kann."""

import numpy as np
import pytest

import ebr_exakt as X
import ebr_oropt as O
import ebr_patching as P
import ebr_ruesten as R
import ebr_stadt as S
import ebr_zuordnung as Z
from ebr_rng import SplitMix64

LINIE = np.abs(np.subtract.outer(np.array([0, 1, 10, 11]), np.array([0, 1, 10, 11])))   # vier Orte auf einer Geraden


# ---------------------------------------------------------------- Zuordnung
def test_kreise_und_nachfolger_sind_umkehrungen():
    nachfolger = [4, 0, 5, 2, 1, 3]
    kreise = Z.kreise_aus(nachfolger)
    assert kreise == [[0, 4, 1], [2, 5, 3]]
    assert Z.nachfolger_aus(kreise) == nachfolger


def test_zuordnung_sechs_orte(sechs):
    assert Z.zuordnung(sechs) == (19, [[0, 4, 1], [2, 5, 3]])


def test_zuordnung_gerade_ist_billiger_als_jede_rundreise():
    wert, kreise = Z.zuordnung(LINIE)
    assert (wert, kreise) == (4, [[0, 1], [2, 3]])
    assert X.loese(LINIE, [[0, 1, 2, 3]], 10.0).wert == 22


def test_zuordnung_mit_gleichstand_bleibt_billigst(kreuz):
    for brecher in range(20):
        assert Z.zuordnung(kreuz, brecher)[0] == 6


# ---------------------------------------------------------------- Patching
def test_bester_tausch_sechs_orte(sechs):
    nach = [4, 0, 5, 2, 1, 3]
    assert P.bester_tausch(sechs, nach, [0, 4, 1], [2, 5, 3]) == (3, 0, 5)


def test_verschmelze_macht_aus_zwei_kreisen_einen(sechs):
    neu = P.verschmelze([4, 0, 5, 2, 1, 3], 0, 5)
    assert neu[0] == 3 and neu[5] == 4
    assert len(Z.kreise_aus(neu)) == 1
    assert P.laenge_nachfolger(sechs, neu) == 22


def test_flicke_sechs_orte(sechs):
    f = P.flicke(sechs, [4, 0, 5, 2, 1, 3])
    assert (f.laenge, f.aufschlag_summe, len(f.schritte)) == (22, 3, 1)
    assert set(f.schritte[0].neue_boegen()) == {(0, 3), (5, 4)}
    assert O.tourlaenge(sechs, f.tour) == 22
    exakt = X.loese(sechs, [f.tour], 10.0)
    assert (exakt.bewiesen, exakt.wert, O.tourlaenge(sechs, exakt.tour[::-1])) == (True, 21, 30)


def test_flicken_kann_nichts_kosten(kreuz):
    f = P.flicke(kreuz, [1, 0, 3, 2])
    assert (f.aufschlag_summe, f.laenge) == (0, 6)
    assert O.tourlaenge(kreuz, f.tour[::-1]) == 12


def test_paar_groesste_und_billigste():
    kreise = [[0, 1], [2, 3, 4], [5, 6, 7], [8, 9]]
    assert P.paar_groesste(kreise) == (1, 2)
    d = np.full((6, 6), 10)
    np.fill_diagonal(d, 0)
    nach = [1, 0, 3, 2, 5, 4]
    d[2, 5] = d[4, 3] = 1            # Kreise {2,3} und {4,5} lassen sich billig verbinden
    assert P.paar_billigste(d, nach, Z.kreise_aus(nach), {}) == (1, 2)


def test_unbekannte_regel():
    with pytest.raises(ValueError):
        P.flicke(LINIE, [1, 0, 3, 2], "zufall")


# ---------------------------------------------------------------- Or-opt und Vergleichsverfahren
def test_tourlaenge_ist_gerichtet(sechs):
    assert O.tourlaenge(sechs, [0, 1, 2, 5, 3, 4]) == 21
    assert O.tourlaenge(sechs, [4, 3, 5, 2, 1, 0]) == 30


def test_verschiebe_setzt_das_stueck_hinter_die_stelle():
    assert O.verschiebe([0, 1, 2, 3, 4], 2, 1, 3) == [3, 1, 2, 4, 0]


def test_or_opt_repariert_eine_schlechte_reihenfolge():
    assert O.tourlaenge(LINIE, [0, 2, 1, 3]) == 40
    laenge, tour = O.or_opt(LINIE, [0, 2, 1, 3])
    assert laenge == 22 and sorted(tour) == [0, 1, 2, 3]
    assert O.beste_verschiebung(LINIE, tour) is None


def test_naechster_nachbar_und_startorte():
    assert O.naechster_nachbar(LINIE, 0) == [0, 1, 2, 3]
    assert O.naechster_nachbar(LINIE, 2) == [2, 3, 1, 0]
    assert O.starts_fuer(5) == [0, 1, 2, 3, 4]
    assert O.starts_fuer(50) == list(range(0, 50, 5))
    assert O.nachbar_mit_oropt(LINIE)[0] == 22


def test_stuecktausch_behaelt_alle_orte():
    rng = SplitMix64(1)
    for _ in range(50):
        assert sorted(O.stuecktausch(list(range(12)), rng)) == list(range(12))


def test_iterierte_suche_wird_nie_laenger():
    d = S.zufallsmatrix("zufall", 20, 3)
    start = list(range(20))
    assert O.iterierte_suche(d, start, 30, 1)[0] <= O.or_opt(d, start)[0] <= O.tourlaenge(d, start)


# ---------------------------------------------------------------- Stadt
def test_gabriel_kanten_drei_punkte_auf_einer_geraden():
    assert S.gabriel_kanten([(0, 0), (5, 0), (10, 0)]) == [(0, 1), (1, 2)]


def test_eine_sackgasse_wird_nie_zur_einbahnstrasse():
    nach = S.zweibahnig([(0, 0), (100, 0), (200, 0)], [(0, 1), (1, 2)])
    assert S.richte_einbahn(nach, [(0, 1), (1, 2)], 100, SplitMix64(1)) == 0
    assert 1 in nach[0] and 0 in nach[1]


def test_ein_dreieck_wird_ganz_zum_einbahnring():
    strassen = [(0, 1), (1, 2), (0, 2)]
    nach = S.zweibahnig([(0, 0), (100, 0), (50, 80)], strassen)
    einbahn = S.richte_einbahn(nach, strassen, 100, SplitMix64(1))
    assert all(S.erreichbar(nach, a, b) for a in range(3) for b in range(3))
    assert einbahn >= 1 and sum(len(x) for x in nach) == 6 - einbahn


def test_kuerzeste_wege_und_weg_folgen_der_richtung():
    nach = [{1: 5}, {2: 7}, {0: 100}]          # Ring 0 -> 1 -> 2 -> 0
    assert S.kuerzeste_wege(nach, 0) == [0, 5, 12]
    assert S.kuerzeste_wege(nach, 2) == [100, 105, 0]
    assert S.weg(nach, 2, 1) == [2, 0, 1]
    with pytest.raises(ValueError):
        S.weg([{1: 5}, {}], 1, 0)


def test_anteil_wirkt_nur_in_raster_und_wild():
    assert S.normiere("zufall", 75) == 0
    assert S.normiere("abwechselnd", 0) == 100
    assert S.normiere("wild", 75) == 75


def test_asymmetrie():
    assert S.asymmetrie(LINIE) == 0
    assert S.asymmetrie(np.array([[0, 1], [3, 0]])) == pytest.approx(1.0)      # |1 - 3| je Richtung, mittlerer Abstand 2


def test_wurzelmatrix_hat_dieselbe_rangfolge():
    a, b = S.zufallsmatrix("zufall", 8, 5), S.generator_seed("zufall_w", 8, 5)
    assert b == S.generator_seed("zufall", 8, 5)
    w = S.zufallsmatrix("zufall_w", 8, 5)
    maske = ~np.eye(8, dtype=bool)
    assert np.array_equal(w[maske], np.floor(np.sqrt(a[maske] * 1_000_000.0)).astype(np.int64))


# ---------------------------------------------------------------- Ofen
def test_wechselkosten():
    assert R.wechselkosten(100, 150) == 100       # heizen: 2 je Grad
    assert R.wechselkosten(150, 100) == 50        # kühlen: 1 je Grad
    assert R.wechselkosten(7, 7) == 0


def test_sortierregel_schritt_fuer_schritt(ofen):
    a, b = ofen
    nach_ende, nach_start, nachfolger = R.sortierpaarung(a, b)
    assert sum(R.wechselkosten(b[i], a[nachfolger[i]]) for i in range(5)) == 40
    assert Z.kreise_aus(nachfolger) == [[0, 1], [2, 4, 3]] or sorted(map(sorted, Z.kreise_aus(nachfolger))) == [[0, 1], [2, 3, 4]]
    kosten = R.tauschkosten(a, b, nach_ende, nach_start)
    assert R.spannbaum_tausche(nach_ende, nachfolger, kosten) == [1]
    assert kosten[1] == 30
    ergebnis = R.sortierregel(a, b)
    assert (ergebnis["grund"], ergebnis["tauschpreis"], ergebnis["wert"], ergebnis["kreise"], ergebnis["tausche"]) == (40, 30, 70, 2, 1)
    assert ergebnis["tour"] == (0, 4, 3, 2, 1)
    assert O.tourlaenge(R.kostenmatrix(a, b), ergebnis["tour"]) == 70


def test_tauschfolge_erst_heizende_stellen_von_hinten():
    a, b = [10, 20, 30, 40], [5, 25, 25, 45]
    nach_ende, nach_start = [0, 1, 2, 3], [0, 1, 2, 3]
    # Stelle 0: 10 >= 5 heizt; Stelle 1: 20 < 25 kühlt; Stelle 2: 30 >= 25 heizt
    assert R.tauschfolge(a, b, nach_ende, nach_start, [0, 1, 2]) == [2, 0, 1]


def test_zusatzzeiten():
    assert not R.zusatzzeiten(6, 1, 0).any()
    z = R.zusatzzeiten(6, 1, 5)
    assert z.max() <= 50 and z.min() == 0 and not np.diag(z).any()
    assert np.array_equal(z, R.zusatzzeiten(6, 1, 5))
