"""Jeder Zweig jedes Verdikts mit kleinen Zahlen."""

import ebr_evaluation as ev


def test_zahl_und_prozent():
    assert ev.zahl(1234567) == "1 234 567"
    assert ev.zahl(2.5, 1) == "2,5"
    assert ev.pz(-0.01) == "0,0"
    assert ev.pz(12.34) == "12,3"


# ---------------------------------------------------------------- Ergebnis
def test_ergebnis():
    assert ev.verdict_ergebnis(1, 0.0, 10, 10, True)[0] == "success"
    assert "genau die **kürzeste Rundreise**" in ev.verdict_ergebnis(3, 0.0, 10, 10, True)[1]
    assert "weniger als 0,05 %" in ev.verdict_ergebnis(3, 0.01, 10001, 10000, True)[1]
    art, text = ev.verdict_ergebnis(3, 4.0, 104, 100, True)
    assert art == "success" and "**4,0 %** länger als die kürzeste" in text
    assert ev.verdict_ergebnis(3, 12.0, 112, 100, True)[0] == "info"
    art, text = ev.verdict_ergebnis(3, 4.0, 104, 100, False)
    assert art == "warning" and "nicht bewiesen" in text and "mindestens so groß" in text
    art, text = ev.verdict_ergebnis(3, 0.0, 100, 100, False)
    assert art == "warning" and "nicht entschieden" in text


# ---------------------------------------------------------------- Experiment 1
def test_hin_zurueck():
    assert "sind es **475**, zurück **19 593**" in ev.verdict_hin_zurueck(12, 49, 475, 19593, False, 161.0, True)[1]
    assert "**161,0 %** länger" in ev.verdict_hin_zurueck(12, 49, 475, 19593, False, 161.0, True)[1]
    assert "beide Richtungen gleich lang" in ev.verdict_hin_zurueck(1, 2, 7, 7, False, 5.0, True)[1]
    text = ev.verdict_hin_zurueck(1, 2, 7, 7, True, 0.0, True)[1]
    assert text.startswith("Ohne Einbahnstraßen") and "rückwärts gefahren gleich lang" in text
    text = ev.verdict_hin_zurueck(1, 2, 7, 9, False, -2.0, False)[1]
    assert "2,0 % kürzer" in text and "nicht bewiesen" in text


# ---------------------------------------------------------------- Experiment 2
def test_schranke():
    assert "also die kürzeste" in ev.verdict_schranke(1, 0.0, True)[1]
    assert "zerfällt in **4 Kreise** und liegt **8,1 %** unter der kürzesten" in ev.verdict_schranke(4, 8.1, True)[1]
    assert "so lang wie die kürzeste Rundreise" in ev.verdict_schranke(2, 0.0, True)[1]
    assert "nicht bewiesen" in ev.verdict_schranke(4, 8.1, False)[1]
    assert "nicht bewiesen" in ev.verdict_schranke(2, 0.0, False)[1]


# ---------------------------------------------------------------- Experiment 3
def test_flicken():
    assert "Nichts zu flicken" in ev.verdict_flicken(1, 0, 0, 0, 10, 10, 10, False, True)[1]
    text = ev.verdict_flicken(5, 12.0, 8.0, 4.0, 104, 100, 102, False, True)[1]
    assert "4 Verschmelzungen kosten zusammen **12,0 %**" in text and "**4,0 %** darüber" in text
    assert text.startswith("4 ")
    assert "1 Verschmelzung kostet **" in ev.verdict_flicken(2, 1.0, 0.5, 0.5, 1005, 1000, 1005, False, True)[1]
    assert "Die geflickte Tour ist optimal." in ev.verdict_flicken(3, 8.0, 8.0, 0.0, 100, 100, 100, False, True)[1]
    assert "Or-opt findet nichts" in ev.verdict_flicken(3, 8.0, 8.0, 0.0, 100, 100, 100, True, True)[1]
    assert "nicht bewiesen" in ev.verdict_flicken(3, 8.0, 8.0, 0.0, 100, 100, 100, False, False)[1]
    assert "Or-opt bringt sie auf **2,0 %**" in ev.verdict_flicken(5, 12.0, 8.0, 4.0, 104, 100, 102, True, True)[1]
    assert "Or-opt findet nichts zu verbessern" in ev.verdict_flicken(5, 12.0, 8.0, 4.0, 104, 100, 104, True, True)[1]
    assert "bis auf die kürzeste Rundreise" in ev.verdict_flicken(5, 12.0, 8.0, 4.0, 104, 100, 100, True, True)[1]
    assert "bis auf die beste gefundene" in ev.verdict_flicken(5, 12.0, 8.0, 4.0, 104, 100, 100, True, False)[1]


# ---------------------------------------------------------------- Experiment 4
def _seite(name, schranke, tour, bewiesen=True):
    return dict(name=name, schranke=schranke, tour=tour, bewiesen=bewiesen)


def test_paar_alle_faelle():
    art, text, fall = ev.verdict_paar(_seite("Z", 1.0, 8.0), _seite("S", 8.0, 4.0))
    assert fall == ("A", "B") and art == "warning"
    assert "näher (1,0 gegen 8,0 %)" in text and "in „S“ besser (4,0 gegen 8,0 %)" in text
    art, text, fall = ev.verdict_paar(_seite("Z", 8.0, 4.0), _seite("S", 1.0, 8.0))
    assert fall == ("B", "A") and "in „Z“ besser (4,0 gegen 8,0 %)" in text
    assert ev.verdict_paar(_seite("Z", 1.0, 2.0), _seite("S", 3.0, 4.0))[2] == ("A", "A")
    text = ev.verdict_paar(_seite("Z", 5.0, 9.0), _seite("S", 3.0, 4.0))[1]
    assert "gewinnt „S“ bei beidem" in text
    assert "die Touren sind gleich gut" in ev.verdict_paar(_seite("Z", 1.0, 4.0), _seite("S", 3.0, 4.04))[1]
    assert "Die Schranken sind gleich nah" in ev.verdict_paar(_seite("Z", 3.0, 4.0), _seite("S", 3.0, 6.0))[1]
    assert "gleichauf" in ev.verdict_paar(_seite("Z", 3.0, 4.0), _seite("S", 3.01, 4.01))[1]
    art, text, fall = ev.verdict_paar(_seite("Z", 1.0, 2.0, False), _seite("S", 3.0, 4.0))
    assert fall is None and art == "warning" and "Kein Vergleich" in text and "Z" in text


def test_satz_mittel():
    p = dict(m=100, n=50, schranke_a=1.8, schranke_b=8.1, tour_a=7.8, tour_b=4.0, faelle={("A", "B"): 56})
    assert "so wie hier gingen 56 von 100 Paaren aus" in ev.satz_mittel(p, ("A", "B"))
    assert "gingen 0 von 100" in ev.satz_mittel(p, ("gleich", "gleich"))
    assert ev.satz_mittel(p, None).endswith("(erst A, dann B).")


# ---------------------------------------------------------------- Experiment 5
def _duell(k, g, l):
    return dict(m=k + g + l, kuerzer=k, gleich=g, laenger=l)


def test_anteil():
    art, text = ev.verdict_anteil(100, _duell(90, 2, 8), "x")
    assert art == "success" and "meistens" in text and "**90 von 100**" in text
    assert ev.verdict_anteil(0, _duell(50, 0, 50), "x")[0] == "info"
    assert "etwa in der Hälfte der Fälle" in ev.verdict_anteil(0, _duell(40, 0, 60), "x")[1]
    assert "etwa in der Hälfte der Fälle" in ev.verdict_anteil(0, _duell(60, 0, 40), "x")[1]
    art, text = ev.verdict_anteil(0, _duell(20, 0, 80), "x")
    assert art == "warning" and "seltener als umgekehrt" in text
    art, text = ev.verdict_anteil(0, _duell(20, 70, 10), "x")
    assert art == "info" and "meist sind beide gleich lang" in text


# ---------------------------------------------------------------- Experiment 6
def test_ruesten():
    assert "trifft das Optimum (70)" in ev.verdict_ruesten(0, 70, 70, 70, True)[1]
    assert "nicht bewiesen" in ev.verdict_ruesten(0, 70, 70, 70, False)[1]
    assert ev.verdict_ruesten(0, 80, 70, 70, True)[0] == "warning"
    assert "Trotz Zusatzzeiten optimal" in ev.verdict_ruesten(5, 70, 75, 70, True)[1]
    assert "nicht bewiesen" in ev.verdict_ruesten(5, 70, 75, 70, False)[1]
    art, text = ev.verdict_ruesten(5, 115, 101, 100, True)
    assert art == "warning" and "**15,0 %** über dem Optimum" in text and "**1,0 %**" in text
    art, text = ev.verdict_ruesten(5, 101, 101, 100, True)
    assert art == "info" and "mindestens so gut wie das Patching" in text
    assert "nicht bewiesen" in ev.verdict_ruesten(5, 115, 101, 100, False)[1]
