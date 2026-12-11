"""Die Tabellen der README, aus den eingefrorenen Messreihen gesetzt. tests/test_claims.py prüft, dass sie wörtlich dort stehen.

Aufruf als Skript gibt alle Blöcke aus (zum Einfügen in die README)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ebr_constants as C  # noqa: E402
import ebr_tabellen as T  # noqa: E402
from ebr_evaluation import pz, zahl  # noqa: E402

NAMEN = {
    "raster0": "Rasterstadt, 0 %", "raster25": "Rasterstadt, 25 %", "raster50": "Rasterstadt, 50 %", "raster75": "Rasterstadt, 75 %",
    "raster100": "Rasterstadt, 100 %", "wild0": "Wilde Stadt, 0 %", "wild25": "Wilde Stadt, 25 %", "wild50": "Wilde Stadt, 50 %",
    "wild75": "Wilde Stadt, 75 %", "wild100": "Wilde Stadt, 100 %", "abwechselnd": "Abwechselnde Richtungen (100 %)",
    "zufall": "Zufallsmatrix", "zufall_w": "Zufallsmatrix mit Wurzel", "zufall_m": "Zufallsmatrix, kürzeste Wege",
}


def tabelle(kopf, zeilen) -> str:
    return "\n".join(["| " + " | ".join(kopf) + " |", "|" + "---|" * len(kopf)] + ["| " + " | ".join(z) + " |" for z in zeilen])


def welten() -> str:
    kopf = ("Welt (50 Orte)", "Karten", "Zuordnung unter", "Teilkreise", "Patching, größte", "Patching, billigstes",
            "größte + Or-opt", "billigstes + Or-opt", "nächster Nachbar + Or-opt")
    zeilen = []
    for w in NAMEN:
        z = T.zusammen(w, 50)
        zeilen.append((NAMEN[w], str(z["m"]), pz(z["zuordnung"][0]), zahl(z["kreise"], 1), pz(z["patching"][0]), pz(z["billig"][0]),
                       pz(z["oropt"][0]), pz(z["oropt_billig"][0]), pz(z["nn"][0])))
    return tabelle(kopf, zeilen)


def gepaart() -> str:
    kopf = ("Vergleich (gleiche Zufalls-Seeds, Patching größte)", "Unterschied in Prozentpunkten", "erste Welt schlechter in")
    zeilen = []
    for a, b in (("raster0", "raster100"), ("abwechselnd", "raster100"), ("wild0", "wild100")):
        g = T.gepaart(a, b)
        zeilen.append((f"{NAMEN[a]} minus {NAMEN[b]}", f"{pz(g['mittel'])} ± {pz(g['se'])}", f"{g['a_schlechter']} von {g['m']}"))
    return tabelle(kopf, zeilen)


def schranke() -> str:
    kopf = ("Welt (50 Orte)", "Zuordnung unter dem Optimum", "Orte in Zweierkreisen", "Subtour-LP unter dem Optimum (Mittel / größter Wert)")
    zeilen = []
    for w in ("raster0", "wild0", "abwechselnd", "raster100", "wild100", "zufall"):
        z = T.zusammen(w, 50)
        zeilen.append((NAMEN[w], f"{pz(z['zuordnung'][0])} %", f"{zahl(z['zweier'])} %", f"{pz(z['lp'])} % / {pz(z['lp_max'])} %"))
    return tabelle(kopf, zeilen)


def groessen() -> str:
    kopf = ("Orte", "Zufallsmatrix", "Rasterstadt 100 %", "Wilde Stadt 100 %")
    zeilen = []
    for n in (10, 20, 30, 50, 100, 200):
        zellen = [str(n)]
        for w in ("zufall", "raster100", "wild100"):
            z = T.zusammen(w, n)
            zellen.append(f"{pz(z['patching'][0])} % (Median {pz(z['patching_median'])}; {z['m']} von {z['gesamt']})")
        zeilen.append(tuple(zellen))
    return tabelle(kopf, zeilen)


def preis() -> str:
    welten_ = ("zufall", "raster100", "wild100", "zufall_w")
    kopf = ("Mittel bei 50 Orten",) + tuple(NAMEN[w] for w in welten_)
    z = [T.zusammen(w, 50) for w in welten_]
    zeilen = [
        ("Teilkreise",) + tuple(zahl(x["kreise"], 1) for x in z),
        ("Aufschlag je Verschmelzung (mittlere Etappen)",) + tuple(zahl(x["preis"], 2) for x in z),
        ("Summe der Aufschläge",) + tuple(f"{pz(x['aufschlag'])} %" for x in z),
        ("Zuordnung unter dem Optimum",) + tuple(f"{pz(x['zuordnung'][0])} %" for x in z),
        ("Geflickt über dem Optimum",) + tuple(f"{pz(x['patching'][0])} %" for x in z),
    ]
    return tabelle(kopf, zeilen)


def gleichstand() -> str:
    kopf = ("Welt (50 Orte, 100 Karten)", "Kreiszahl wechselt auf", "Spanne je Karte (Mittel / größte)", "Mittel je Variante")
    zeilen = []
    for w in ("raster100", "wild100", "abwechselnd", "raster0", "wild0", "zufall"):
        g = T.gleichstand(w)
        zeilen.append((NAMEN[w], f"{g['kreise_wechseln']} Karten", f"{pz(g['spanne_mittel'])} / {pz(g['spanne_max'])} Punkte",
                       f"{pz(g['mittel_min'])} bis {pz(g['mittel_max'])} %"))
    return tabelle(kopf, zeilen)


def duell() -> str:
    kopf = ("Welt (50 Orte)", "Patching (größte) + Or-opt kürzer", "gleich lang", "nächster Nachbar + Or-opt kürzer")
    zeilen = []
    for w in ("raster0", "raster25", "raster50", "raster75", "raster100", "wild0", "wild25", "wild50", "wild75", "wild100", "abwechselnd", "zufall"):
        d = T.duell(w)
        zeilen.append((NAMEN[w], f"{d['kuerzer']} von {d['m']}", str(d["gleich"]), str(d["laenger"])))
    return tabelle(kopf, zeilen)


def ofen() -> str:
    kopf = ("Zusatzzeit bis (in % des Temperaturbereichs)",) + tuple(f"{s} %" for s in C.ZUSATZ_STUFEN)
    r = [T.ruest_reihe(s) for s in C.ZUSATZ_STUFEN]
    zeilen = [
        ("Sortierregel, über dem Optimum",) + tuple(f"{pz(x['regel'])} %" for x in r),
        ("Zuordnung + Patching, über dem Optimum",) + tuple(f"{zahl(x['patching'], 2)} %" for x in r),
        ("Sortierregel länger als Patching in",) + tuple(f"{x['regel_schlechter']} von {x['m']}" for x in r),
    ]
    return tabelle(kopf, zeilen)


def laengen() -> str:
    kopf = ("Orte", "Karten", "kürzeste Rundreise geteilt durch den größtmöglichen Eintrag")
    zeilen = []
    for n in (10, 20, 30, 50, 100, 200):
        e = T.laenge_in_groesstem_eintrag(n)
        zeilen.append((str(n), str(e["m"]), f"{zahl(e['mittel'], 2)} ± {zahl(e['se'], 2)}"))
    return tabelle(kopf, zeilen)


BLOECKE = {"welten": welten, "gepaart": gepaart, "schranke": schranke, "preis": preis, "groessen": groessen, "gleichstand": gleichstand,
           "duell": duell, "ofen": ofen, "laengen": laengen}

if __name__ == "__main__":
    for name, f in BLOECKE.items():
        print(f"<!-- {name} -->")
        print(f())
        print()
