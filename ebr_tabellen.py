"""Die eingefrorenen Messreihen (ebr_tabellen.json) lesen und zusammenfassen.

Erzeugt von tools/ebr_make_tables.py. Alle Lücken in Prozent der kürzesten Rundreise; Instanzen ohne Beweis sind ausgelassen.
"""

import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

DATEI = Path(__file__).resolve().parent / "ebr_tabellen.json"


@lru_cache(maxsize=1)
def daten() -> dict:
    return json.loads(DATEI.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def alle_zeilen() -> tuple:
    d = daten()
    return tuple(dict(zip(d["spalten"], z)) for z in d["zeilen"])


@lru_cache(maxsize=None)
def zeilen(welt: str, n: int, nur_bewiesen: bool = True) -> tuple:
    """Instanzen einer Welt bei n Orten, nach Zufalls-Seed."""
    return tuple(z for z in alle_zeilen() if z["welt"] == welt and z["n"] == n and (z["bewiesen"] or not nur_bewiesen))


def groessen(welt: str) -> tuple:
    """Die n, für die es zu dieser Welt eine Messreihe gibt."""
    return tuple(sorted({z["n"] for z in alle_zeilen() if z["welt"] == welt}))


def naechste_groesse(n: int, welten) -> int:
    """Das zu n nächstliegende gemessene n, das alle `welten` haben (Gleichstand: das größere)."""
    gemeinsam = set(groessen(welten[0]))
    for w in welten[1:]:
        gemeinsam &= set(groessen(w))
    return min(sorted(gemeinsam), key=lambda m: (abs(m - n), -m))


# ---------------------------------------------------------------- Größen je Instanz
def zuordnungsluecke(z) -> float:
    return (z["opt"] - z["zu"]) / z["opt"] * 100


def luecke(z, feld: str = "pat_g") -> float:
    """Wie viel Prozent die Tour `feld` länger ist als die kürzeste."""
    return (z[feld] - z["opt"]) / z["opt"] * 100


def aufschlag(z, feld: str = "pat_g") -> float:
    """Summe der Aufschläge in Prozent der kürzesten Rundreise."""
    return (z[feld] - z["zu"]) / z["opt"] * 100


def preis_je_verschmelzung(z) -> float:
    """Mittlerer Aufschlag je Verschmelzung in „mittleren Etappen“ (Optimum durch n). None bei nur einem Kreis."""
    if z["kreise"] < 2:
        return None
    return (z["pat_g"] - z["zu"]) / (z["kreise"] - 1) / (z["opt"] / z["n"])


def lp_luecke(z) -> float:
    """Wie weit das LP mit allen Subtour-Bedingungen unter der kürzesten Rundreise liegt."""
    return (z["opt"] - z["wurzel"]) / z["opt"] * 100


def mittel_se(werte) -> tuple:
    """(Mittelwert, Standardfehler)."""
    a = np.asarray(list(werte), dtype=float)
    se = float(a.std(ddof=1) / math.sqrt(len(a))) if len(a) > 1 else 0.0
    return float(a.mean()), se


def zusammen(welt: str, n: int = 50) -> dict:
    """Kennzahlen einer Zelle."""
    z = zeilen(welt, n)
    alle = zeilen(welt, n, nur_bewiesen=False)
    if not z:
        raise ValueError(f"keine Messreihe für {welt}, n = {n}")
    zl = [zuordnungsluecke(x) for x in z]
    pg = [luecke(x, "pat_g") for x in z]
    preise = [p for p in (preis_je_verschmelzung(x) for x in z) if p is not None]
    return dict(
        welt=welt, n=n, m=len(z), gesamt=len(alle),
        zuordnung=mittel_se(zl), zuordnung_median=float(np.median(zl)),
        patching=mittel_se(pg), patching_median=float(np.median(pg)),
        billig=mittel_se(luecke(x, "pat_b") for x in z),
        oropt=mittel_se(luecke(x, "oro_g") for x in z),
        oropt_billig=mittel_se(luecke(x, "oro_b") for x in z),
        nn=mittel_se(luecke(x, "nn") for x in z),
        kreise=float(np.mean([x["kreise"] for x in z])),
        preis=float(np.mean(preise)) if preise else None,
        aufschlag=float(np.mean([aufschlag(x) for x in z])),
        zweier=float(np.mean([x["zweier"] / x["n"] for x in z]) * 100),
        lp=float(np.mean([lp_luecke(x) for x in z])), lp_max=float(max(lp_luecke(x) for x in z)),
        asym=float(np.mean([x["asym"] for x in z])),
    )


def gepaart(welt_a: str, welt_b: str, feld: str = "pat_g", n: int = 50) -> dict:
    """Differenz Lücke(a) - Lücke(b) über gleiche Zufalls-Seeds: Mittel, Standardfehler, wie oft a schlechter."""
    a = {z["seed"]: luecke(z, feld) for z in zeilen(welt_a, n)}
    b = {z["seed"]: luecke(z, feld) for z in zeilen(welt_b, n)}
    gemeinsam = sorted(set(a) & set(b))
    diff = [a[s] - b[s] for s in gemeinsam]
    m, se = mittel_se(diff)
    return dict(m=len(gemeinsam), mittel=m, se=se, a_schlechter=sum(d > 0 for d in diff))


def differenz_in_se(welt_a: str, welt_b: str, feld: str = "pat_g", n: int = 50) -> float:
    """(Mittel a - Mittel b) in Standardfehlern der Differenz zweier unabhängiger Stichproben."""
    ma, sa = mittel_se(luecke(z, feld) for z in zeilen(welt_a, n))
    mb, sb = mittel_se(luecke(z, feld) for z in zeilen(welt_b, n))
    return (ma - mb) / math.sqrt(sa * sa + sb * sb)


# ---------------------------------------------------------------- Vergleich zweier Welten (Experiment 4)
def wer(a: float, b: float) -> str:
    """Wer ist kleiner? „A“, „B“ oder „gleich“ (auf eine Nachkommastelle in Prozent)."""
    if round(a, 1) == round(b, 1):
        return "gleich"
    return "A" if a < b else "B"


def paarungen(welt_a: str, welt_b: str, n: int) -> dict:
    """Über gleiche Zufalls-Seeds: Mittel beider Welten und wie oft welcher Fall (Schranke näher, Tour besser)."""
    a = {z["seed"]: z for z in zeilen(welt_a, n)}
    b = {z["seed"]: z for z in zeilen(welt_b, n)}
    gemeinsam = sorted(set(a) & set(b))
    faelle = {}
    for s in gemeinsam:
        k = (wer(zuordnungsluecke(a[s]), zuordnungsluecke(b[s])), wer(luecke(a[s]), luecke(b[s])))
        faelle[k] = faelle.get(k, 0) + 1
    return dict(
        m=len(gemeinsam), n=n, faelle=faelle,
        schranke_a=float(np.mean([zuordnungsluecke(a[s]) for s in gemeinsam])),
        schranke_b=float(np.mean([zuordnungsluecke(b[s]) for s in gemeinsam])),
        tour_a=float(np.mean([luecke(a[s]) for s in gemeinsam])),
        tour_b=float(np.mean([luecke(b[s]) for s in gemeinsam])),
    )


# ---------------------------------------------------------------- Experiment 5: Patching gegen nächsten Nachbarn
def duell(welt: str, feld: str = "oro_g", n: int = 50) -> dict:
    """Wie oft ist die Tour `feld` kürzer / gleich lang / länger als nächster Nachbar + Or-opt? (alle Instanzen, auch unbewiesene)"""
    z = zeilen(welt, n, nur_bewiesen=False)
    return dict(m=len(z), kuerzer=sum(x[feld] < x["nn"] for x in z), gleich=sum(x[feld] == x["nn"] for x in z),
                laenger=sum(x[feld] > x["nn"] for x in z))


# ---------------------------------------------------------------- Gleichstände
def gleichstand(welt: str) -> dict:
    """Sechs gleich billige Zuordnungen je Instanz: wie stark schwanken Kreiszahl und geflickte Länge?"""
    roh = {z["seed"]: z for z in daten()["gleichstand"] if z["welt"] == welt}
    opt = {z["seed"]: z["opt"] for z in zeilen(welt, 50)}
    seeds = sorted(set(roh) & set(opt))
    spannen, wechselt, je_variante = [], 0, [[] for _ in range(6)]
    for s in seeds:
        l = [(p - opt[s]) / opt[s] * 100 for p in roh[s]["pat"]]
        spannen.append(max(l) - min(l))
        wechselt += len(set(roh[s]["kreise"])) > 1
        for v in range(6):
            je_variante[v].append(l[v])
    mittel = [float(np.mean(v)) for v in je_variante]
    return dict(m=len(seeds), kreise_wechseln=wechselt, spanne_mittel=float(np.mean(spannen)), spanne_max=float(max(spannen)),
                mittel_min=min(mittel), mittel_max=max(mittel), mittel_demo=mittel[0])


# ---------------------------------------------------------------- Rüstreihenfolge
def ruest_reihe(zusatz: int) -> dict:
    """50 Aufträge, 30 Instanzen: Sortierregel und Patching über dem Optimum."""
    z = [r for r in daten()["ruesten"] if r["art"] == "reihe" and r["zusatz"] == zusatz]
    bew = [r for r in z if r["bewiesen"]]
    regel = [(r["regel"] - r["opt"]) / r["opt"] * 100 for r in bew]
    pat = [(r["patching"] - r["opt"]) / r["opt"] * 100 for r in bew]
    return dict(m=len(bew), gesamt=len(z), regel=float(np.mean(regel)), patching=float(np.mean(pat)),
                regel_schlechter=sum(r["regel"] > r["patching"] for r in bew), regel_optimal=sum(r["regel"] == r["opt"] for r in bew),
                patching_optimal=sum(r["patching"] == r["opt"] for r in bew))


def ruest_ohne_zusatz(n: int) -> dict:
    """Ohne Zusatzzeit, n Aufträge: wie oft verfehlt allgemeines Patching das Optimum?"""
    z = [r for r in daten()["ruesten"] if r["art"] == "klein" and r["n"] == n]
    return dict(m=len(z), patching_nicht_optimal=sum(r["patching"] != r["opt"] for r in z),
                regel_nicht_optimal=sum(r["regel"] != r["opt"] for r in z))


def ruest_pruefung() -> dict:
    return next(r for r in daten()["ruesten"] if r["art"] == "pruefung")


# ---------------------------------------------------------------- Zufallsmatrix: die Rundreise wird nicht länger
def laenge_in_groesstem_eintrag(n: int) -> dict:
    """Zufallsmatrix: kürzeste Rundreise geteilt durch den größtmöglichen Eintrag (1 000 000)."""
    z = zeilen("zufall", n)
    m, se = mittel_se(x["opt"] / 1_000_000 for x in z)
    return dict(m=len(z), mittel=m, se=se)
