"""Jedes Preset zeigt, was sein Name und seine Verdikte sagen (Auswahlregel: tools/ebr_make_tables.py, Block vorein)."""

import numpy as np
import pytest

import ebr_constants as C
import ebr_evaluation as ev
import ebr_presets as P
import ebr_tabellen as T


@pytest.fixture(scope="module")
def karten():
    return {name: ev.analyse(p["welt"], p["p"], p["n"], p["seed"], 60.0) for name, p in C.PRESETS.items()}


def test_presets_liegen_innerhalb_der_reglergrenzen():
    for preset in C.PRESETS.values():
        assert preset["welt"] in C.WELTEN
        for key in ("p", "n", "seed"):
            lo, hi = P.bounds(P.PRESET_KEYS[key])
            assert lo <= preset[key] <= hi
        assert preset["p"] % C.P_SCHRITT == 0
    assert C.STANDARD_PRESET in C.PRESETS and set(C.PRESET_HELP) == set(C.PRESETS)


def test_startwerte_sind_das_standard_preset():
    preset = C.PRESETS[C.STANDARD_PRESET]
    assert (preset["welt"], preset["p"], preset["n"], preset["seed"]) == (C.DEFAULT_WELT, C.DEFAULT_P, C.DEFAULT_N, C.DEFAULT_SEED)


def test_jede_preset_karte_ist_bewiesen_und_hat_teilkreise(karten):
    for name, a in karten.items():
        assert a.bewiesen, name
        assert a.k > 1, name


def test_ohne_einbahnstrassen(karten):
    a = karten["Ohne Einbahnstraßen"]
    assert a.welt.einbahn == 0 and a.welt.symmetrisch and ev.rueckwaerts(a) == a.referenz


def test_lauter_einbahnstrassen(karten):
    a = karten["Lauter Einbahnstraßen"]
    assert a.welt.einbahn == a.welt.strassen and not a.welt.symmetrisch
    assert ev.rueckwaerts(a) > a.referenz


def test_abwechselnd(karten):
    a = karten["Abwechselnd"]
    assert a.welt.modell == "abwechselnd" and a.welt.einbahn == a.welt.strassen


def test_zufallsmatrix(karten):
    assert not karten["Zufallsmatrix"].welt.hat_karte


def test_die_voreinstellung_zeigt_die_kernbotschaft(karten):
    """Auf der voreingestellten Karte flickt es sich mit Einbahnstraßen besser als ohne, und abwechselnd wieder schlechter."""
    lauter = karten["Lauter Einbahnstraßen"].patching_luecke()
    assert lauter < karten["Ohne Einbahnstraßen"].patching_luecke()
    assert lauter < karten["Abwechselnd"].patching_luecke()
    assert karten["Ohne Einbahnstraßen"].zuordnungsluecke > karten["Lauter Einbahnstraßen"].zuordnungsluecke


def test_der_voreingestellte_vergleich_ist_der_haeufigste_fall(karten):
    """Experiment 4 startet mit Zufallsmatrix gegen Rasterstadt: auf dieser Karte soll der häufigste Ausgang zu sehen sein."""
    a, b = karten["Zufallsmatrix"], karten["Lauter Einbahnstraßen"]
    daten = [dict(name=n, schranke=x.zuordnungsluecke, tour=x.patching_luecke(), bewiesen=x.bewiesen) for n, x in (("A", a), ("B", b))]
    fall = ev.verdict_paar(*daten)[2]
    faelle = T.paarungen(C.DEFAULT_A, C.DEFAULT_B, 50)["faelle"]
    assert fall == max(faelle, key=faelle.get)


def test_voreinstellung_ofen():
    """Ohne Zusatzzeit trifft die Sortierregel das Optimum; mit 5 % liegt sie darüber, das Patching näher."""
    ohne = ev.ruesten(C.DEFAULT_AUFTRAEGE, 0, C.DEFAULT_RUEST_SEED, 60.0)
    assert ohne.exakt.bewiesen and ohne.regel == ohne.exakt.wert
    mit = ev.ruesten(C.DEFAULT_AUFTRAEGE, 5, C.DEFAULT_RUEST_SEED, 60.0)
    assert mit.exakt.bewiesen and mit.exakt.wert < mit.regel and mit.patching < mit.regel
    assert ev.verdict_ruesten(5, mit.regel, mit.patching, mit.exakt.wert, True)[0] == "warning"
    assert np.array_equal(ohne.a, mit.a)
