"""Eine Welt durchrechnen und die Verdikte formulieren (reine Funktionen: Zahlen rein, (Art, Text) raus).

„gleich“ heißt in allen Verdikten: auf eine Nachkommastelle in Prozent gleich. Ohne Beweis heißt die Bezugsgröße überall
„beste gefundene Tour (nicht bewiesen)“ statt „kürzeste Rundreise“.
"""

from dataclasses import dataclass

import numpy as np

import ebr_exakt as E
import ebr_oropt as O
import ebr_patching as P
import ebr_ruesten as R
import ebr_stadt as S
import ebr_zuordnung as Z
from ebr_tabellen import wer


def zahl(x, stellen: int = 0) -> str:
    """Zahl deutsch: Dezimalkomma, geschütztes Leerzeichen als Tausendertrenner."""
    text = f"{x:,.{stellen}f}".replace(",", " ").replace(".", ",")
    return text


def pz(x) -> str:
    """Prozentwert mit einer Nachkommastelle (ohne -0,0)."""
    return zahl(0.0 if round(x, 1) == 0 else x, 1)


@dataclass(frozen=True)
class Analyse:
    """flick/oropt: je Regel („groesste“, „billigste“) die geflickte Tour bzw. (Länge, Tour) nach Or-opt."""

    welt: S.Welt
    zu: int
    nachfolger: tuple
    kreise: tuple
    flick: dict
    oropt: dict
    exakt: E.Exakt

    @property
    def referenz(self) -> int:
        """Länge der kürzesten bekannten Rundreise."""
        return self.exakt.wert

    @property
    def bewiesen(self) -> bool:
        return self.exakt.bewiesen or self.exakt.wert == self.zu

    @property
    def k(self) -> int:
        return len(self.kreise)

    def prozent(self, laenge) -> float:
        """Wie viel Prozent `laenge` über der Referenz liegt."""
        return (laenge - self.referenz) / self.referenz * 100

    @property
    def zuordnungsluecke(self) -> float:
        """Wie viel Prozent die Zuordnung unter der Referenz liegt."""
        return (self.referenz - self.zu) / self.referenz * 100

    def patching_luecke(self, regel: str = "groesste") -> float:
        return self.prozent(self.flick[regel].laenge)

    def aufschlag_prozent(self, regel: str = "groesste") -> float:
        return self.flick[regel].aufschlag_summe / self.referenz * 100

    @property
    def preis_je_verschmelzung(self):
        """Aufschlag je Verschmelzung in mittleren Etappen (Referenz durch n); None bei nur einem Kreis."""
        if self.k < 2:
            return None
        return self.flick["groesste"].aufschlag_summe / (self.k - 1) / (self.referenz / self.welt.n)


def analyse(modell: str, anteil: int, n: int, seed: int, zeitlimit: float) -> Analyse:
    """Zuordnung, Patching mit beiden Regeln, Or-opt, kürzeste Rundreise."""
    welt = S.erzeuge(modell, anteil, n, seed)
    zu, kreise = Z.zuordnung(welt.d, welt.brecher_seed)
    nach = Z.nachfolger_aus(kreise)
    flick = {regel: P.flicke(welt.d, nach, regel) for regel in P.REGELN}
    oropt = {regel: O.or_opt(welt.d, flick[regel].tour) for regel in P.REGELN}
    kandidaten = [flick[r].tour for r in P.REGELN] + [oropt[r][1] for r in P.REGELN]
    exakt = E.loese(welt.d, kandidaten, zeitlimit, seed)
    return Analyse(welt, zu, tuple(nach), tuple(tuple(k) for k in kreise), flick, oropt, exakt)


@dataclass(frozen=True)
class Ruestplan:
    """Aufträge mit Start- und Endtemperatur, wahre Wechselkosten d und drei Reihenfolgen."""

    a: tuple
    b: tuple
    d: np.ndarray
    regel_tour: tuple
    regel: int
    patch_tour: tuple
    patching: int
    exakt: E.Exakt


def ruesten(n: int, zusatz: int, seed: int, zeitlimit: float) -> Ruestplan:
    """Sortierregel (kennt die Zusatzzeiten nicht), Zuordnung + Patching (kennt sie) und die kürzeste Reihenfolge."""
    a, b = R.auftraege(n, seed)
    d = R.kostenmatrix(a, b) + R.zusatzzeiten(n, seed, zusatz)
    regel = R.sortierregel(a, b)
    wert_regel = O.tourlaenge(d, regel["tour"])
    _, kreise = Z.zuordnung(d, 7_000_000 + seed + 3)
    pat = P.flicke(d, Z.nachfolger_aus(kreise))
    exakt = E.loese(d, [regel["tour"], pat.tour], zeitlimit, seed)
    return Ruestplan(tuple(a), tuple(b), d, regel["tour"], wert_regel, pat.tour, pat.laenge, exakt)


def groesster_unterschied(d: np.ndarray) -> tuple:
    """Das Paar (i, j) mit dem größten Unterschied zwischen Hin- und Rückweg, so gedreht, dass i -> j der kürzere Weg ist.

    Sind alle Wege gleich lang: (0, 1)."""
    diff = np.abs(d - d.T)
    if diff.max() == 0:
        return 0, 1
    i, j = np.unravel_index(int(np.argmax(diff)), diff.shape)
    i, j = int(i), int(j)
    return (i, j) if d[i, j] < d[j, i] else (j, i)


def rueckwaerts(a: Analyse) -> int:
    """Länge der kürzesten bekannten Rundreise, wenn man sie in Gegenrichtung fährt."""
    return O.tourlaenge(a.welt.d, a.exakt.tour[::-1])


def tabellen_welt(modell: str, anteil: int) -> str:
    """Schlüssel der Messreihe zu einer Einstellung der Oberfläche."""
    if modell in ("raster", "wild"):
        return f"{modell}{anteil}"
    return modell


# ---------------------------------------------------------------- Verdikte
def verdict_ergebnis(k: int, pat: float, geflickt: int, referenz: int, bewiesen: bool):
    """Kernfrage: Wie gut ist die geflickte Tour auf dieser Karte?"""
    if k == 1:
        return "success", "Die billigste Zuordnung ist hier schon eine einzige Rundreise: nichts zu flicken, kürzer geht es nicht."
    if not bewiesen:
        if geflickt == referenz:
            return "warning", ("Die geflickte Tour ist so kurz wie die beste gefundene Rundreise. Ob es eine kürzere gibt, hat der Löser "
                               "in der Rechenzeit nicht entschieden.")
        return "warning", (f"Die geflickte Tour ist **{pz(pat)} %** länger als die beste gefundene Rundreise (nicht bewiesen). Gegenüber "
                           "der kürzesten Rundreise ist der Abstand mindestens so groß.")
    if geflickt == referenz:
        return "success", "Geflickt ergibt sich auf dieser Karte genau die **kürzeste Rundreise**."
    if round(pat, 1) == 0:
        return "success", "Die geflickte Tour ist weniger als 0,05 % länger als die kürzeste Rundreise."
    art = "success" if pat <= 5 else "info"
    return art, f"Die geflickte Tour ist auf dieser Karte **{pz(pat)} %** länger als die kürzeste Rundreise."


def verdict_hin_zurueck(i: int, j: int, hin: int, zurueck: int, ohne_einbahn: bool, rueck: float, bewiesen: bool):
    """Experiment 1. i, j: Ortsnummern ab 1. rueck: Prozent, die die Rundreise in Gegenrichtung länger ist."""
    if ohne_einbahn:
        erst = "Ohne Einbahnstraßen ist jeder Rückweg so lang wie der Hinweg."
    elif hin == zurueck:
        erst = f"Zwischen Ort {i} und Ort {j} ist der Weg in beide Richtungen gleich lang ({zahl(hin)})."
    else:
        erst = f"Von Ort {i} nach Ort {j} sind es **{zahl(hin)}**, zurück **{zahl(zurueck)}**."
    tour = "Die kürzeste Rundreise" if bewiesen else "Die beste gefundene Rundreise (nicht bewiesen)"
    if round(rueck, 1) == 0:
        zweit = f"{tour} ist rückwärts gefahren gleich lang."
    elif rueck > 0:
        zweit = f"{tour} ist rückwärts gefahren **{pz(rueck)} %** länger."
    else:
        zweit = f"{tour} ist rückwärts gefahren {pz(-rueck)} % kürzer."
    return "info", f"{erst} {zweit}"


def verdict_schranke(k: int, luecke: float, bewiesen: bool):
    """Experiment 2."""
    bezug = "der kürzesten Rundreise" if bewiesen else "der besten gefundenen Rundreise (nicht bewiesen)"
    if k == 1:
        return "success", "Die billigste Zuordnung ist schon eine Rundreise, also die kürzeste."
    if round(luecke, 1) == 0:
        vergleich = "die kürzeste Rundreise" if bewiesen else "die beste gefundene Rundreise (nicht bewiesen)"
        return "success", f"Die billigste Zuordnung zerfällt in **{k} Kreise**, ist aber auf eine Nachkommastelle so lang wie {vergleich}."
    return "info", f"Die billigste Zuordnung zerfällt in **{k} Kreise** und liegt **{pz(luecke)} %** unter {bezug}."


def verdict_flicken(k: int, aufschlag: float, luecke: float, pat: float, geflickt: int, referenz: int, nach_oropt: int,
                    mit_oropt: bool, bewiesen: bool):
    """Experiment 3. aufschlag: Summe der Aufschläge, luecke: Zuordnungslücke, pat: geflickt über Referenz (alles in Prozent)."""
    bezug = "der kürzesten Rundreise" if bewiesen else "der besten gefundenen Rundreise (nicht bewiesen)"
    if k == 1:
        return "success", "Nichts zu flicken: die Zuordnung ist schon eine Rundreise."
    n = k - 1
    wort = "Verschmelzung kostet" if n == 1 else "Verschmelzungen kosten zusammen"
    optimal = "Die geflickte Tour ist optimal." if bewiesen else "Die geflickte Tour ist so kurz wie die beste gefundene (nicht bewiesen)."
    if geflickt == referenz:
        zusatz = " Or-opt findet nichts zu verbessern." if mit_oropt and nach_oropt == geflickt else ""
        return "success", f"{n} {wort} {pz(aufschlag)} % und holen damit genau den Abstand der Zuordnung auf. {optimal}{zusatz}"
    if mit_oropt:
        kopf = f"Die geflickte Tour liegt **{pz(pat)} %** über {bezug}; "
        if nach_oropt == geflickt:
            return "info", kopf + "Or-opt findet nichts zu verbessern."
        rest = (nach_oropt - referenz) / referenz * 100
        if nach_oropt == referenz:
            ende = "Or-opt verkürzt sie bis auf " + ("die kürzeste Rundreise." if bewiesen else "die beste gefundene Rundreise.")
        else:
            ende = f"Or-opt bringt sie auf **{pz(rest)} %** darüber."
        return "success", kopf + ende
    return "info", (f"{n} {wort} **{pz(aufschlag)} %**; die Zuordnung lag **{pz(luecke)} %** unter {bezug}, also endet die Tour "
                    f"**{pz(pat)} %** darüber.")


def verdict_paar(a: dict, b: dict):
    """Experiment 4. a, b: dict(name, schranke, tour, bewiesen) mit Lücken in Prozent.

    Rückgabe: (Art, Text, Fall); Fall = (wer hat die nähere Schranke, wer die bessere Tour) mit „A“/„B“/„gleich“, ohne Beweis None."""
    if not (a["bewiesen"] and b["bewiesen"]):
        offen = [w["name"] for w in (a, b) if not w["bewiesen"]]
        return "warning", f"Kein Vergleich: nicht bewiesen ({' und '.join(offen)}). Anderen Zufalls-Seed oder weniger Orte wählen.", None
    s = wer(a["schranke"], b["schranke"])
    t = wer(a["tour"], b["tour"])
    namen = {"A": a["name"], "B": b["name"]}

    def paar(feld, sieger):
        x, y = (a, b) if sieger == "A" else (b, a)
        return f"{pz(x[feld])} gegen {pz(y[feld])} %"

    if s == "gleich" and t == "gleich":
        return "info", "Beide Welten liegen auf dieser Karte gleichauf.", (s, t)
    if t == "gleich":
        return "info", f"Die Schranke ist in „{namen[s]}“ näher ({paar('schranke', s)}), die Touren sind gleich gut.", (s, t)
    if s == "gleich":
        return "info", f"Die Schranken sind gleich nah, geflickt wird in „{namen[t]}“ besser ({paar('tour', t)}).", (s, t)
    if s == t:
        return "info", f"Auf dieser Karte gewinnt „{namen[s]}“ bei beidem: Schranke {paar('schranke', s)}, Tour {paar('tour', t)}.", (s, t)
    return "warning", (f"Die Schranke ist in „{namen[s]}“ näher ({paar('schranke', s)}), geflickt wird in „{namen[t]}“ besser "
                       f"({paar('tour', t)})."), (s, t)


def satz_mittel(p: dict, fall) -> str:
    """Der Satz unter dem Verdikt aus der eingefrorenen Messreihe (p = ebr_tabellen.paarungen)."""
    text = (f"Im Mittel über {p['m']} Karten mit {p['n']} Orten: Schranke {pz(p['schranke_a'])} gegen {pz(p['schranke_b'])} %, "
            f"Tour {pz(p['tour_a'])} gegen {pz(p['tour_b'])} % (erst A, dann B)")
    if fall is None:
        return text + "."
    return text + f"; so wie hier gingen {p['faelle'].get(fall, 0)} von {p['m']} Paaren aus."


def verdict_anteil(anteil: int, d: dict, regel_text: str):
    """Experiment 5. d: ebr_tabellen.duell."""
    k, g, m, verloren = d["kuerzer"], d["gleich"], d["m"], d["laenger"]
    quote = k / m
    if quote > 0.6:
        art, wort = "success", "also meistens"
    elif quote >= 0.4:
        art, wort = "info", "also etwa in der Hälfte der Fälle"
    elif verloren > k:
        art, wort = "warning", "also seltener als umgekehrt"
    else:
        art, wort = "info", "meist sind beide gleich lang"
    return art, (f"Bei {anteil} % Einbahnstraßen schlägt Patching ({regel_text}) + Or-opt den nächsten Nachbarn + Or-opt in "
                 f"**{k} von {m}** Städten, {wort}; in {g} sind beide gleich lang, in {verloren} ist der nächste Nachbar kürzer.")


def verdict_ruesten(zusatz: int, regel: int, patching: int, optimum: int, bewiesen: bool):
    """Experiment 6. Längen in Kosteneinheiten."""
    bezug = "dem Optimum" if bewiesen else "der besten gefundenen Reihenfolge (nicht bewiesen)"
    x = (regel - optimum) / optimum * 100 if optimum else 0.0
    y = (patching - optimum) / optimum * 100 if optimum else 0.0
    if zusatz == 0:
        if regel == optimum and bewiesen:
            return "success", f"Die Sortierregel trifft das Optimum ({zahl(optimum)}), ohne Löser."
        if regel == optimum:
            return "info", f"Die Sortierregel liefert {zahl(regel)}; der Löser hat nichts Kürzeres gefunden, das aber nicht bewiesen."
        return "warning", f"Die Sortierregel liefert {zahl(regel)}, die beste gefundene Reihenfolge {zahl(optimum)}."
    if regel == optimum:
        if bewiesen:
            return "success", "Trotz Zusatzzeiten optimal: die Sortierregel trifft auch hier die kürzeste Reihenfolge."
        return "info", "Trotz Zusatzzeiten hat der Löser nichts Kürzeres als die Sortierregel gefunden (nicht bewiesen)."
    if regel > patching:
        return "warning", (f"Mit Zusatzzeiten bis {zusatz} % liegt die Sortierregel **{pz(x)} %** über {bezug}, das Patching, "
                           f"das die Zusatzzeiten kennt, **{pz(y)} %**.")
    return "info", f"Die Sortierregel liegt {pz(x)} % über {bezug} und ist hier mindestens so gut wie das Patching ({pz(y)} %)."
