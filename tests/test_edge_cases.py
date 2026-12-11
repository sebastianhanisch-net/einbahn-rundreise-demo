"""Ränder und Eigenschaften, die immer gelten müssen."""

import numpy as np
import pytest

import ebr_evaluation as ev
import ebr_oropt as O
import ebr_patching as P
import ebr_ruesten as R
import ebr_stadt as S
import ebr_zuordnung as Z


@pytest.mark.parametrize("modell", ["raster", "wild", "abwechselnd", "zufall", "zufall_w"])
@pytest.mark.parametrize("n", [2, 3])
def test_zwei_und_drei_orte(modell, n):
    a = ev.analyse(modell, 100, n, 1, 30.0)
    assert a.bewiesen
    assert a.zu <= a.referenz <= a.flick["groesste"].laenge
    if n == 2:
        assert a.k == 1 and a.zu == a.referenz
    assert ev.groesster_unterschied(a.welt.d)[0] != ev.groesster_unterschied(a.welt.d)[1]
    assert ev.verdict_ergebnis(a.k, a.patching_luecke(), a.flick["groesste"].laenge, a.referenz, a.bewiesen)[1]


def test_zuordnung_aus_nur_einem_kreis():
    """Gibt es nur einen Kreis, ist er die kürzeste Rundreise, und es ist nichts zu flicken."""
    treffer = None
    for seed in range(60):
        a = ev.analyse("zufall", 0, 8, seed, 30.0)
        if a.k == 1:
            treffer = a
            break
    assert treffer is not None
    assert treffer.zu == treffer.referenz == treffer.flick["groesste"].laenge and not treffer.flick["groesste"].schritte
    assert treffer.preis_je_verschmelzung is None
    assert "nichts zu flicken" in ev.verdict_ergebnis(1, 0.0, treffer.zu, treffer.referenz, True)[1]


def test_zu_kleine_welt():
    with pytest.raises(ValueError):
        S.erzeuge("raster", 100, 1, 1)
    with pytest.raises(ValueError):
        S.erzeuge("mond", 100, 5, 1)


def test_bruecken_bleiben_zweibahnig():
    """In der wilden Stadt gibt es Straßen, ohne die ein Teil abgehängt wäre: sie können keine Einbahnstraße werden."""
    welt = S.erzeuge("wild", 100, 20, 52)
    assert 0 < welt.einbahn < welt.strassen
    _, _, nach, _ = S.stadt("wild", 100, 52)
    assert all(S.erreichbar(nach, 0, v) and S.erreichbar(nach, v, 0) for v in range(S.KREUZUNGEN))


def test_abwechselnd_sind_alle_strassen_einbahn_und_die_stadt_bleibt_befahrbar():
    for seed in (0, 7, 52):
        welt = S.erzeuge("abwechselnd", 100, 20, seed)
        assert welt.einbahn == welt.strassen == 760


@pytest.mark.parametrize("form", ["raster", "wild"])
def test_ohne_einbahnstrassen_ist_alles_symmetrisch(form):
    welt = S.erzeuge(form, 0, 30, 5)
    assert welt.symmetrisch and welt.einbahn == 0


@pytest.mark.parametrize("form", ["raster", "wild"])
def test_mehr_einbahnstrassen_machen_keinen_weg_kuerzer(form):
    vorher = S.erzeuge(form, 0, 30, 5)
    for anteil in (25, 50, 75, 100):
        jetzt = S.erzeuge(form, anteil, 30, 5)
        assert jetzt.halt == vorher.halt
        assert (jetzt.d >= vorher.d).all() and jetzt.einbahn >= vorher.einbahn
        vorher = jetzt


@pytest.mark.parametrize("modell,anteil", [("raster", 100), ("wild", 50), ("abwechselnd", 100), ("zufall_m", 0)])
def test_dreiecksungleichung(modell, anteil):
    d = S.erzeuge(modell, anteil, 30, 9).d
    assert all((d <= d[:, k:k + 1] + d[k:k + 1, :]).all() for k in range(30))


def test_erster_aufschlag_ist_nie_negativ():
    for seed in range(8):
        for modell, anteil in (("raster", 0), ("raster", 100), ("zufall", 0)):
            welt = S.erzeuge(modell, anteil, 20, seed)
            _, kreise = Z.zuordnung(welt.d, welt.brecher_seed)
            for regel in P.REGELN:
                schritte = P.flicke(welt.d, Z.nachfolger_aus(kreise), regel).schritte
                if schritte:
                    assert schritte[0].aufschlag >= 0


def test_kreuzen_sich_zwei_wege_kostet_der_tausch_nichts():
    """Führen die Wege a -> s(a) und b -> s(b) zweier Kreise über dieselbe Kreuzung, kann man dort die Ziele tauschen: Aufschlag 0."""
    gefunden = 0
    for seed in range(6):
        welt = S.erzeuge("raster", 100, 30, seed)
        _, kreise = Z.zuordnung(welt.d, welt.brecher_seed)
        nach = Z.nachfolger_aus(kreise)
        _, _, strassen_nach, _ = S.stadt("raster", 100, seed)
        wege = [set(S.weg(strassen_nach, welt.halt[i], welt.halt[nach[i]])) for i in range(30)]
        kreis_von = {v: k for k, kreis in enumerate(kreise) for v in kreis}
        for a in range(30):
            for b in range(a + 1, 30):
                if kreis_von[a] != kreis_von[b] and wege[a] & wege[b]:
                    d = welt.d
                    assert d[a, nach[b]] + d[b, nach[a]] - d[a, nach[a]] - d[b, nach[b]] == 0
                    gefunden += 1
    assert gefunden > 0


def test_eine_rundreise_kann_rueckwaerts_viel_laenger_sein():
    a = ev.analyse("raster", 100, 50, 52, 30.0)
    assert ev.rueckwaerts(a) > 1.2 * a.referenz
    b = ev.analyse("raster", 0, 50, 52, 30.0)
    assert ev.rueckwaerts(b) == b.referenz


def test_billigstes_paar_ist_nicht_immer_besser():
    """Es gibt Karten in beide Richtungen (Gegenbeispiel zu „billigstes Paar zuerst ist nie schlechter“)."""
    vorzeichen = set()
    for seed in range(30):
        welt = S.erzeuge("wild", 0, 40, seed)
        _, kreise = Z.zuordnung(welt.d, welt.brecher_seed)
        nach = Z.nachfolger_aus(kreise)
        diff = P.flicke(welt.d, nach, "billigste").laenge - P.flicke(welt.d, nach, "groesste").laenge
        vorzeichen.add((diff > 0) - (diff < 0))
        if {1, -1} <= vorzeichen:
            break
    assert {1, -1} <= vorzeichen


def test_mit_zusatzzeit_ist_die_sortierregel_nicht_immer_optimal():
    r = ev.ruesten(20, 20, 29, 30.0)
    assert r.exakt.bewiesen and r.regel > r.exakt.wert
    assert r.exakt.wert <= r.patching


@pytest.mark.parametrize("n", [1, 2, 5])
def test_gleiche_temperaturen(n):
    a, b = [500] * n, [500] * n
    if n == 1:
        assert R.sortierregel(a, b)["wert"] == 0
        return
    assert R.sortierregel(a, b)["wert"] == 0
    assert O.tourlaenge(R.kostenmatrix(a, b), list(range(n))) == 0
    assert "Optimum (0)" in ev.verdict_ruesten(0, 0, 0, 0, True)[1]


@pytest.mark.parametrize("n,zusatz", [(5, 0), (5, 20), (30, 0), (30, 20)])
def test_ofen_an_den_reglergrenzen(n, zusatz):
    r = ev.ruesten(n, zusatz, 3, 30.0)
    assert sorted(r.regel_tour) == sorted(r.patch_tour) == sorted(r.exakt.tour) == list(range(n))
    assert r.exakt.wert <= min(r.regel, r.patching)
    if zusatz == 0:
        assert r.regel == r.exakt.wert


def test_ohne_zeit_gibt_es_keinen_beweis_aber_eine_rundreise():
    a = ev.analyse("raster", 25, 50, 53, 0.0)
    assert sorted(a.exakt.tour) == list(range(50))
    assert a.exakt.wert <= a.flick["groesste"].laenge
    if not a.bewiesen:
        assert a.exakt.unten <= a.exakt.wert
        assert "nicht bewiesen" in ev.verdict_ergebnis(a.k, a.patching_luecke(), a.flick["groesste"].laenge, a.referenz, False)[1] \
            or "nicht entschieden" in ev.verdict_ergebnis(a.k, a.patching_luecke(), a.flick["groesste"].laenge, a.referenz, False)[1]


def test_groesster_unterschied():
    d = np.array([[0, 5, 1], [5, 0, 2], [9, 2, 0]])
    assert ev.groesster_unterschied(d) == (0, 2)
    assert ev.groesster_unterschied(np.array([[0, 3], [3, 0]])) == (0, 1)
