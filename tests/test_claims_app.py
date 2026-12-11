"""Die qualitativen Sätze der App gegen die eingefrorenen Messreihen (die Zahlen selbst setzt die App aus denselben Tabellen ein)."""

import math

import ebr_tabellen as T


def _p(welt, n=50):
    return T.zusammen(welt, n)["patching"][0]


# ---------------------------------------------------------------- Kernbotschaft (Kriterium A im Erzeugerskript)
def test_lauter_einbahnstrassen_flicken_besser_als_keine():
    g = T.gepaart("raster0", "raster100")
    assert g["m"] >= 95 and g["mittel"] > 2 * g["se"]


def test_abwechselnde_richtungen_flicken_wieder_schlechter():
    g = T.gepaart("abwechselnd", "raster100")
    assert g["mittel"] > 2 * g["se"]


def test_kernbotschaft_rundet_wie_geschrieben():
    """„nur 4,0 %“, „ohne Einbahnstraßen rund 12 %“, „abwechselnd rund 10 %“."""
    assert round(_p("raster100"), 1) == 4.0
    assert round(_p("raster0")) == 12
    assert round(_p("abwechselnd")) == 10


def test_auch_mit_anderer_regel_und_or_opt_sind_abwechselnde_richtungen_schlechter():
    for feld in ("pat_b", "oro_g"):
        g = T.gepaart("abwechselnd", "raster100", feld)
        assert g["mittel"] > 2 * g["se"], feld


def test_gleichstaende_kippen_die_kernbotschaft_nicht():
    """Sechs gleich billige Zuordnungen je Karte: die Mittel der drei Welten bleiben weit auseinander."""
    lauter, ohne, ab = (T.gleichstand(w) for w in ("raster100", "raster0", "abwechselnd"))
    assert lauter["mittel_max"] < ab["mittel_min"] < ohne["mittel_min"]


# ---------------------------------------------------------------- Experiment 4
def test_zufallsmatrix_hat_die_naehere_schranke_die_stadt_flickt_besser():
    """Kriterium B bei 50 Orten."""
    z = T.zusammen("zufall")
    for stadt in ("raster100", "wild100"):
        s = T.zusammen(stadt)
        assert z["zuordnung"][0] < s["zuordnung"][0]
        assert T.differenz_in_se("zufall", stadt) > 2
        assert s["patching_median"] <= z["patching_median"]


def test_die_stadt_hat_mehr_teilkreise_aber_billigere_verschmelzungen():
    z, s = T.zusammen("zufall"), T.zusammen("raster100")
    assert s["kreise"] > z["kreise"] and s["preis"] < z["preis"]


def test_die_wurzel_macht_das_flicken_ohne_strassen_gut():
    z, w, s = T.zusammen("zufall"), T.zusammen("zufall_w"), T.zusammen("raster100")
    assert w["preis"] < z["preis"] and w["patching"][0] < z["patching"][0]
    assert w["patching"][0] <= s["patching"][0]                                 # „mindestens so gut wie die Städte“
    assert w["patching"][0] <= T.zusammen("wild100")["patching"][0]
    for stadt in ("raster100", "wild100"):                                      # „nach Or-opt liegen die Städte vorn“
        assert T.zusammen(stadt)["oropt"][0] < w["oropt"][0]


def test_bei_abwechselnden_richtungen_ist_der_vorsprung_der_stadt_ohne_nachbessern_weg():
    ab, z = T.zusammen("abwechselnd"), T.zusammen("zufall")
    assert ab["patching"][0] > z["patching"][0]
    g = T.gepaart("abwechselnd", "zufall", "pat_b")
    assert abs(g["mittel"]) < 2 * g["se"]                                       # billigstes Paar: „etwa gleichauf“
    assert ab["oropt"][0] < z["oropt"][0]                                       # „mit Nachbessern liegt die Stadt im Mittel vorn“


def test_identitaet_geflickt_ist_aufschlaege_minus_schranke():
    for welt in ("zufall", "raster100", "zufall_w"):
        for z in T.zeilen(welt, 50):
            assert math.isclose(T.luecke(z), T.aufschlag(z) - T.zuordnungsluecke(z), abs_tol=1e-9)


def test_zufallsmatrix_die_rundreise_wird_nicht_laenger():
    e50, e200 = T.laenge_in_groesstem_eintrag(50), T.laenge_in_groesstem_eintrag(200)
    assert abs(e50["mittel"] - e200["mittel"]) < 0.15
    for n in (50, 200):
        assert 1.4 < T.laenge_in_groesstem_eintrag(n)["mittel"] < 1.9


# ---------------------------------------------------------------- Experiment 6
def test_sortierregel_ist_ohne_zusatzzeit_optimal_und_mit_ihr_schlechter():
    ohne = T.ruest_reihe(0)
    assert ohne["regel_optimal"] == ohne["m"]
    werte = [T.ruest_reihe(s)["regel"] for s in (0, 1, 2, 5, 10, 20)]
    assert werte == sorted(werte) and werte[-1] > werte[1] > 0
    for s in (1, 2, 5, 10, 20):
        r = T.ruest_reihe(s)
        assert r["regel_schlechter"] > r["m"] / 2 and r["patching"] < r["regel"]
    assert T.ruest_pruefung()["fehler"] == 0


def test_auch_das_patching_trifft_ohne_zusatzzeit_meist_das_optimum():
    for n in (5, 8, 12):
        k = T.ruest_ohne_zusatz(n)
        assert k["regel_nicht_optimal"] == 0
        assert k["patching_nicht_optimal"] < 0.1 * k["m"]
