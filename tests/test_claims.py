"""Die Tabellen und die meisten Zahlen der README, nachgerechnet aus den eingefrorenen Messreihen (ebr_tabellen.json).

Die Zahlen der App entstehen im Code aus denselben Funktionen; ihre qualitativen Sätze prüft tests/test_claims_app.py.
Ob die eingefrorenen Messreihen noch zum Code passen, prüft die Stichprobe am Ende (kleine Welten, exakt)."""

import re
from pathlib import Path

import pytest
import readme_tabellen as R

import ebr_constants as C
import ebr_evaluation as ev
import ebr_stadt as S
import ebr_tabellen as T
from ebr_evaluation import pz, zahl

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")


def steht(text: str) -> None:
    assert text in README, f"fehlt in der README: {text}"


@pytest.mark.parametrize("name", list(R.BLOECKE))
def test_tabelle_steht_woertlich_in_der_readme(name):
    steht(R.BLOECKE[name]())


def _p(welt, feld="patching"):
    return pz(T.zusammen(welt, 50)[feld][0])


def test_kernbotschaft():
    steht(f"im Mittel nur {_p('raster100')} % länger als die kürzeste, ohne Einbahnstraßen rund {zahl(T.zusammen('raster0')['patching'][0])} %")
    steht(f"Wechseln sich ihre Richtungen regelmäßig ab, sind es rund {zahl(T.zusammen('abwechselnd')['patching'][0])} %.")
    steht(f"Mittel über je {T.zusammen('raster100')['m']} Städte")
    steht(f"{_p('abwechselnd', 'billig')} gegen {_p('raster100', 'billig')} % bzw. {_p('abwechselnd', 'oropt')} gegen {_p('raster100', 'oropt')} %")


def test_unbewiesene_karten():
    alle = T.alle_zeilen()
    steht(f"zählen nicht ({sum(not z['bewiesen'] for z in alle)} von {zahl(len(alle))})")
    a, b = T.zusammen("raster100", 200), T.zusammen("wild100", 200)
    steht(f"Bei 200 Orten sind es nur {a['gesamt']} Karten je Welt; in der Rasterstadt blieben davon {a['gesamt'] - a['m']}, "
          f"in der wilden Stadt {b['gesamt'] - b['m']} ohne Beweis.")


def test_billigstes_paar_gegen_zwei_groesste():
    steht(f"({_p('raster0', 'billig')} gegen {_p('raster0')} % in der Rasterstadt)")
    steht(f"im Mittel etwas besser ({_p('raster100', 'billig')} gegen {_p('raster100')} %), dort liegt der Unterschied aber innerhalb "
          "von zwei Standardfehlern")
    assert T.zusammen("raster0")["billig"][0] > T.zusammen("raster0")["patching"][0]
    assert T.zusammen("raster100")["billig"][0] < T.zusammen("raster100")["patching"][0]
    mittel, se = T.mittel_se(T.luecke(z, "pat_b") - T.luecke(z, "pat_g") for z in T.zeilen("raster100", 50))
    assert abs(mittel) < 2 * se


def test_paare_zufallsmatrix_gegen_stadt():
    f = T.paarungen("zufall", "raster100", 50)["faelle"]
    steht(f"In {f[('A', 'B')]} von 100 Paaren hat die Zufallsmatrix die nähere Schranke und die Stadt die bessere Tour, in "
          f"{f[('A', 'A')]} gewinnt die Zufallsmatrix beides, in {f[('B', 'B')]} die Stadt beides, in {f[('A', 'gleich')]} sind die Touren gleich gut "
          "(gleich heißt: auf eine Nachkommastelle in Prozent).")
    assert sum(f.values()) == 100 and len(f) == 4
    besser = []
    for stadt in ("raster100", "wild100"):
        z = {x["seed"]: T.luecke(x) for x in T.zeilen("zufall", 50)}
        s = {x["seed"]: T.luecke(x) for x in T.zeilen(stadt, 50)}
        besser.append(sum(T.wer(z[k], s[k]) == "B" for k in z))                 # dieselbe Regel für „gleich“ wie in der Fallzählung
    assert besser[0] == f[("A", "B")] + f[("B", "B")]
    steht(f"Die Rasterstadt flickt also in {besser[0]} von 100 Paaren besser als die Zufallsmatrix, die wilde Stadt in {besser[1]}.")


def test_gegenfall_abwechselnd():
    steht(f"({_p('abwechselnd')} gegen {_p('zufall')} %)")
    steht(f"({_p('abwechselnd', 'billig')} gegen {_p('zufall', 'billig')} %, der Unterschied liegt innerhalb von zwei Standardfehlern)")
    steht(f"({_p('abwechselnd', 'oropt')} gegen {_p('zufall', 'oropt')} %)")


def test_ofen_ohne_zusatzzeit():
    k = [T.ruest_ohne_zusatz(n) for n in (5, 8, 12)]
    wie_oft = f"{k[0]['patching_nicht_optimal']}, {k[1]['patching_nicht_optimal']} und {k[2]['patching_nicht_optimal']} von je {k[0]['m']} Beispielen"
    assert README.count(wie_oft) == 2


def test_korrekturen():
    steht(f"geflickt {_p('abwechselnd')} % statt 11,5 %")
    steht(f"Sie flickt ohne Nachbessern mit {_p('zufall_w')} % mindestens so gut wie beide Städte; nach Or-opt liegen die Städte vorn.")
    d = T.duell("raster100")
    steht(f"{d['kuerzer']} von {d['m']} Karten statt 90.")
    groesste = max(T.zusammen(w, 50)["lp_max"] for w in R.NAMEN)
    steht(f"über alle Welten bei 50 Orten {pz(groesste)} %")


def test_zweites_verfahren_und_sortierpruefung():
    zweit = T.daten()["zweit"]
    bewiesen = [z for z in zweit if z["bewiesen"]]
    assert all(z["cpsat"] == z["highs"] for z in bewiesen)
    steht(f"CP-SAT hat in 60 Sekunden {len(bewiesen)} von {len(zweit)} Optima bewiesen, alle {len(bewiesen)} stimmen")
    steht(f"(die übrigen {len(zweit) - len(bewiesen)} hat CP-SAT nicht fertig bewiesen)")
    pruefung = T.ruest_pruefung()
    assert pruefung["fehler"] == 0
    steht(f"auf {pruefung['zahl']} Instanzen")


def test_modellzahlen():
    welt = S.erzeuge("raster", 100, 5, 1)
    steht(f"20 × 20 Kreuzungen, leicht versetzt, {welt.strassen} Straßen")
    assert S.KREUZUNGEN == 400
    steht(f"{C.HEIZEN} je Grad Heizen und {C.KUEHLEN} je Grad Kühlen")
    steht(f"höchstens {zahl(C.ZEITLIMIT_HAUPT)} Sekunden")


def test_keine_verbotenen_saetze():
    """Die „Nicht schreiben“-Liste des Bauplans."""
    app = (Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8")
    for text in (README, app):
        glatt = re.sub(r"\s+", " ", text).lower()
        for satz in ("der vergleich dreht sich", "einbahnstraßen machen das problem leichter", "patching ist fast optimal",
                     "weniger teilkreise, besseres flicken"):
            assert satz not in glatt, satz


@pytest.mark.parametrize("welt,modell,anteil", [("raster100", "raster", 100), ("raster0", "raster", 0), ("wild100", "wild", 100),
                                                ("abwechselnd", "abwechselnd", 100), ("zufall", "zufall", 0), ("zufall_w", "zufall_w", 0)])
def test_eingefrorene_zeilen_passen_zum_code(welt, modell, anteil):
    """Je Welt drei Instanzen mit 20 Orten neu gerechnet: Zuordnung, Teilkreise, geflickte Längen und Optimum exakt."""
    for z in T.zeilen(welt, 20)[:3]:
        a = ev.analyse(modell, anteil, 20, z["seed"], 60.0)
        assert a.bewiesen
        assert (a.zu, a.k, a.flick["groesste"].laenge, a.flick["billigste"].laenge, a.referenz) == \
            (z["zu"], z["kreise"], z["pat_g"], z["pat_b"], z["opt"])
        assert (a.oropt["groesste"][0], a.oropt["billigste"][0]) == (z["oro_g"], z["oro_b"])
