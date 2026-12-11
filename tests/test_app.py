"""Die App mit Streamlits AppTest: Voreinstellung, jedes Preset, jede Ansicht, die Ränder aller Regler und der Fall ohne Beweis."""

import os
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import ebr_constants as C

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _ok(at):
    assert not at.exception, [str(e.value) for e in at.exception]
    return at


def _app(**parameter) -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    for name, wert in parameter.items():
        at.query_params[name] = str(wert)
    at.run()
    return _ok(at)


def _texte(at) -> str:
    teile = []
    for art in ("success", "info", "warning", "error", "markdown", "caption", "subheader"):
        teile += [str(e.value) for e in getattr(at, art)]
    return "\n".join(teile)


def _nach_label(liste, anfang):
    treffer = [w for w in liste if w.label.startswith(anfang)]
    assert treffer, f"kein Element mit Beschriftung {anfang}"
    return treffer[0]


def test_voreinstellung():
    at = _app()
    assert not at.error
    text = _texte(at)
    assert "Kernfrage" in text and "Experiment 1" in text and "Experiment 6" in text
    assert at.selectbox(key="welt_select").value == C.DEFAULT_WELT
    assert at.slider(key="p_slider").value == C.DEFAULT_P
    assert at.number_input(key="seed_input").value == C.DEFAULT_SEED


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    _ok(at)
    assert not at.error
    assert at.selectbox(key="welt_select").value == C.PRESETS[name]["welt"]


def test_neue_welt_wuerfeln():
    at = _app()
    _nach_label(at.sidebar.button, "🎲").click().run()
    _ok(at)


@pytest.mark.parametrize("welt", C.WELTEN)
@pytest.mark.parametrize("n", [C.N_MIN, C.N_MAX])
def test_jede_welt_an_beiden_groessen(welt, n):
    at = _app(welt=welt, n=n)
    assert (any(s.key == "p_slider" for s in at.slider)) == (welt in C.MIT_ANTEIL)


@pytest.mark.parametrize("welt", C.MIT_ANTEIL)
@pytest.mark.parametrize("p", [0, 25, 100])
def test_anteil_der_einbahnstrassen(welt, p):
    at = _app(welt=welt, p=p, n=20)
    assert at.slider(key="p_slider").value == p
    if p == 0:
        assert "Ohne Einbahnstraßen ist jeder Rückweg so lang wie der Hinweg." in _texte(at)


def test_anteil_bleibt_beim_wechsel_der_welt_erhalten():
    at = _app(p=25, n=12)
    at.selectbox(key="welt_select").set_value("zufall").run()
    at.selectbox(key="welt_select").set_value("wild").run()
    _ok(at)
    assert at.slider(key="p_slider").value == 25


@pytest.mark.parametrize("adresse,erwartet", [("999", 100), ("-5", 0), ("60", 50), ("abc", 100)])
def test_permalink_wird_begrenzt_und_eingerastet(adresse, erwartet):
    assert _app(p=adresse, n=10).slider(key="p_slider").value == erwartet


def test_permalink_mit_unbekannter_welt():
    assert _app(welt="mond", n=10).selectbox(key="welt_select").value == C.DEFAULT_WELT


@pytest.mark.parametrize("welt", C.WELTEN)
def test_experiment_1_gleicher_ort_und_anderes_paar(welt):
    at = _app(welt=welt, n=10)
    von = _nach_label(at.selectbox, "Von Ort")
    nach = _nach_label(at.selectbox, "Nach Ort")
    nach.set_value(von.value).run()
    _ok(at)
    assert "zwei verschiedene Orte" in _texte(at)
    _nach_label(at.selectbox, "Nach Ort").set_value(1 if von.value != 1 else 2).run()
    _ok(at)


@pytest.mark.parametrize("welt", C.WELTEN)
def test_experiment_2_und_3(welt):
    at = _app(welt=welt, n=24)
    at.toggle(key="e2_lp").set_value(True).run()
    _ok(at)
    for regel in ("groesste", "billigste"):
        at.radio(key="e3_regel").set_value(regel).run()
        _ok(at)
        schritt = [s for s in at.slider if s.label.startswith("Schritt")]
        if schritt:
            for wert in (0, int(schritt[0].max)):
                [s for s in at.slider if s.label.startswith("Schritt")][0].set_value(wert).run()
                _ok(at)
        at.toggle(key="e3_oropt").set_value(True).run()
        _ok(at)
        at.toggle(key="e3_oropt").set_value(False).run()


def test_karte_zeigt_auch_die_referenz():
    at = _app(n=12)
    radio = _nach_label(at.radio, "Karte zeigt")
    radio.set_value(radio.options[1]).run()
    _ok(at)


@pytest.mark.parametrize("b", list(C.VERGLEICHSWELTEN))
@pytest.mark.parametrize("n", [8, 50])
def test_experiment_4_jede_welt(b, n):
    at = _app(n=n)
    at.selectbox(key="e4_b").set_value(b).run()
    _ok(at)
    assert "Im Mittel über" in _texte(at)


def test_experiment_4_mit_wurzel_und_gleicher_welt():
    at = _app()
    at.toggle(key="e4_wurzel").set_value(True).run()
    _ok(at)
    assert "Zufallsmatrix mit Wurzel" in _texte(at)
    at.selectbox(key="e4_b").set_value("zufall").run()
    _ok(at)
    assert "gleichauf" in _texte(at)
    at.selectbox(key="e4_a").set_value("raster0").run()
    _ok(at)
    assert not [t for t in at.toggle if t.key == "e4_wurzel"] or at.selectbox(key="e4_b").value == "zufall"


@pytest.mark.parametrize("form", C.MIT_ANTEIL)
@pytest.mark.parametrize("p", [0, 50, 100])
def test_experiment_5(form, p):
    at = _app(n=10)
    at.radio(key="e5_form").set_value(form).run()
    at.select_slider(key="e5_p").set_value(p).run()
    _ok(at)
    at.radio(key="e5_regel").set_value("billigste").run()
    _ok(at)
    assert f"Bei {p} % Einbahnstraßen" in _texte(at)


@pytest.mark.parametrize("auftraege", [C.AUFTRAEGE_MIN, C.AUFTRAEGE_MAX])
@pytest.mark.parametrize("zusatz", [0, 20])
def test_experiment_6_an_den_raendern(auftraege, zusatz):
    at = _app(n=10)
    at.slider(key="e6_n").set_value(auftraege).run()
    at.select_slider(key="e6_zusatz").set_value(zusatz).run()
    _ok(at)
    for auswahl in ("Zuordnung + Patching", "Referenz"):
        at.radio(key="e6_zeigen").set_value(auswahl).run()
        _ok(at)


def test_ohne_beweis_sagt_die_app_das(monkeypatch):
    """Rechenzeit null: der Löser beweist (fast) nichts; die App muss dann „nicht bewiesen“ schreiben und darf nicht abbrechen."""
    st.cache_data.clear()
    monkeypatch.setattr(C, "ZEITLIMIT_HAUPT", 0.0)
    monkeypatch.setattr(C, "ZEITLIMIT_VERGLEICH", 0.0)
    monkeypatch.setattr(C, "ZEITLIMIT_RUESTEN", 0.0)
    try:
        at = _app(welt="raster", p=25, n=50, seed=53)
        assert "nicht bewiesen" in _texte(at)
        assert "Kein Vergleich" in _texte(at)
    finally:
        st.cache_data.clear()
