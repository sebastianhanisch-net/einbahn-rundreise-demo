"""Erzeugt die eingefrorenen Messreihen der Demo (ebr_tabellen.json).

Aufruf (Python mit numpy, highspy; --zweit braucht zusätzlich ortools):
  ebr_make_tables.py --lauf <block>   rechnet einen Block und hängt die Zeilen an tools/roh/<block>.jsonl an (abbrechbar, setzt fort)
                                      Blöcke: n50, klein, n100, n200, gleichstand, ruesten, zweit, vorein
  ebr_make_tables.py --bauen          setzt ebr_tabellen.json aus den Rohzeilen zusammen
  ebr_make_tables.py --check          rechnet eine Stichprobe neu und vergleicht sie mit ebr_tabellen.json
Läuft einfädig, die Zeiten hängen am Rechner und gehen in keine Zahl ein.

VOR DEM LAUF FESTGELEGT (2026-12-11):
Instanzen: Mess-Seeds ab 100000; Voreinstellungen der Oberfläche aus den Seeds 1 bis 100. Zeitlimit des Beweises 60 s je Instanz;
unbewiesene Instanzen werden gezählt und aus allen Mitteln gelassen (das begünstigt leichte Instanzen, so ausweisen).
Gleichstandsregel der Demo: ebr_zuordnung mit brecher_seed = Generator-Seed + 3.
Größen je Instanz: Zuordnungslücke = (Optimum - Zuordnung) / Optimum; Patching-Lücke = (Länge - Optimum) / Optimum.

A) Kernbotschaft (n = 50, je 100 Städte, Regel „zwei größte“, ohne Nachbessern). Sie HÄLT, wenn die Patching-Lücke in der
   Rasterstadt mit 100 % ausgewürfelten Einbahnstraßen im Mittel um mehr als 2 Standardfehler (gepaart über den Seed) kleiner ist
   als (a) in derselben Stadt ohne Einbahnstraßen und (b) bei abwechselnden Richtungen. Sonst wird die Botschaft geändert.
   Der Zusatz „auch mit der anderen Regel und mit Or-opt sind abwechselnde Richtungen schlechter als ausgewürfelte“ steht nur,
   wenn (b) auch dort mit mehr als 2 Standardfehlern gilt.
B) Stadt gegen Zufallsmatrix: „die Stadt flickt besser“ nur, wenn bei n = 50 das Mittel in beiden Stadtformen (100 %) um mehr als
   2 Standardfehler der Differenz kleiner ist als auf der Zufallsmatrix und der Median nicht größer; getrennt für n = 100, 200.
   Gegenfälle: abwechselnd gegen Zufallsmatrix und Wurzelmatrix gegen Stadt werden mit demselben Maß ausgewiesen.
C) Voreinstellung (n = 50, ein gemeinsamer Zufalls-Seed der vier Presets, Kandidaten 1 bis 100). Zulässig, wenn
   (a) Zufallsmatrix gegen Rasterstadt 100 % den in der Messreihe häufigsten Fall zeigt (wer hat die nähere Schranke, wer die
       bessere geflickte Tour; „gleich“ = auf eine Nachkommastelle),
   (b) Rasterstadt 0 % bei Schranke UND geflickter Tour schlechter ist als Rasterstadt 100 %,
   (c) abwechselnde Richtungen schlechter flicken als Rasterstadt 100 %,
   (d) alle vier Optima lokal in höchstens 1,0 s bewiesen sind (Reserve: die Cloud ist zwei- bis dreimal langsamer, das
       Live-Limit für den Vergleich ist 2 s).
   Gewählt wird der zulässige Seed mit der kleinsten Summe |Wert - Median der Reihe| / Quartilsabstand über die acht Werte
   (je Welt Zuordnungslücke und Patching-Lücke).
D) Reiter Rüstreihenfolge, Vorgabe 20 Aufträge: Reihe Zufalls-Seeds 100000 bis 100029 bei 5 % Zusatzzeit; Kandidaten 1 bis 60.
   Zulässig, wenn die Sortierregel strikt länger ist als das Patching; gewählt der Seed, dessen Lücke der Sortierregel dem Median
   der Reihe am nächsten ist.
"""

import json
import sys
import time
from pathlib import Path

import numpy as np

ORDNER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ORDNER))

import ebr_exakt as E  # noqa: E402
import ebr_oropt as O  # noqa: E402
import ebr_patching as P  # noqa: E402
import ebr_ruesten as R  # noqa: E402
import ebr_stadt as S  # noqa: E402
import ebr_zuordnung as Z  # noqa: E402

ROH = Path(__file__).resolve().parent / "roh"
DATEI = ORDNER / "ebr_tabellen.json"
SERIEN_AB = 100000
LIMIT = 60.0

WELTEN = {
    "raster0": ("raster", 0), "raster25": ("raster", 25), "raster50": ("raster", 50), "raster75": ("raster", 75), "raster100": ("raster", 100),
    "wild0": ("wild", 0), "wild25": ("wild", 25), "wild50": ("wild", 50), "wild75": ("wild", 75), "wild100": ("wild", 100),
    "abwechselnd": ("abwechselnd", 100), "zufall": ("zufall", 0), "zufall_w": ("zufall_w", 0), "zufall_m": ("zufall_m", 0),
}
KLEINE_N = (10, 20, 30)
KLEINE_WELTEN = ("zufall", "zufall_w", "raster100", "raster0", "wild100", "wild0", "abwechselnd")
GROSSE_WELTEN = ("zufall", "raster100", "wild100")
SPALTEN = ("welt", "n", "seed", "bewiesen", "opt", "unten", "wurzel", "zu", "kreise", "zweier", "pat_g", "pat_b", "oro_g", "oro_b",
           "nn", "asym")
RUEST_STUFEN = (0, 1, 2, 5, 10, 20)


def messe(welt: str, n: int, seed: int, limit: float = LIMIT, exakt: bool = True) -> dict:
    """Alle Größen einer Instanz."""
    modell, p = WELTEN[welt]
    w = S.erzeuge(modell, p, n, seed)
    zu, kreise = Z.zuordnung(w.d, w.brecher_seed)
    nach = Z.nachfolger_aus(kreise)
    g = P.flicke(w.d, nach, "groesste")
    b = P.flicke(w.d, nach, "billigste")
    og = O.or_opt(w.d, g.tour)
    ob = O.or_opt(w.d, b.tour)
    nn = O.nachbar_mit_oropt(w.d)
    z = dict(welt=welt, n=n, seed=seed, zu=zu, kreise=len(kreise), zweier=sum(len(k) for k in kreise if len(k) == 2),
             pat_g=g.laenge, pat_b=b.laenge, oro_g=og[0], oro_b=ob[0], nn=nn[0], asym=round(S.asymmetrie(w.d), 5))
    if exakt:
        r = E.loese(w.d, [g.tour, b.tour, og[1], ob[1], nn[1]], limit, seed, kicks=60 if n <= 50 else 300)
        z.update(bewiesen=int(r.bewiesen), opt=r.wert, unten=round(r.unten, 1), wurzel=None if r.wurzel is None else round(r.wurzel, 1))
        if r.bewiesen:
            assert zu <= r.wert <= min(g.laenge, b.laenge, og[0], ob[0], nn[0]), (welt, n, seed)
            assert r.wurzel is None or r.wurzel <= r.wert + 0.5, (welt, n, seed)
    return z


def _vorhanden(datei: Path, schluessel) -> set:
    if not datei.exists():
        return set()
    return {tuple(json.loads(z)[k] for k in schluessel) for z in datei.read_text(encoding="utf-8").splitlines() if z}


def _anhaengen(datei: Path, zeile: dict) -> None:
    ROH.mkdir(exist_ok=True)
    with open(datei, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(zeile) + "\n")


def lauf_reihe(block: str, auftraege) -> None:
    datei = ROH / f"{block}.jsonl"
    fertig = _vorhanden(datei, ("welt", "n", "seed"))
    t0 = time.perf_counter()
    for welt, n, zahl in auftraege:
        unbewiesen, neu, t1 = 0, 0, time.perf_counter()
        for seed in range(SERIEN_AB, SERIEN_AB + zahl):
            if (welt, n, seed) in fertig:
                continue
            z = messe(welt, n, seed)
            _anhaengen(datei, z)
            neu += 1
            unbewiesen += not z["bewiesen"]
        print(f"{welt} n={n}: {neu} neu, {unbewiesen} unbewiesen, {time.perf_counter() - t1:.0f} s (gesamt {time.perf_counter() - t0:.0f} s)",
              flush=True)


# ---------------------------------------------------------------- Gleichstände
def lauf_gleichstand() -> None:
    """Sechs gleich billige Zuordnungen je Instanz (die der Demo und fünf mit anderem Brecher-Seed), Regel „zwei größte“."""
    datei = ROH / "gleichstand.jsonl"
    fertig = _vorhanden(datei, ("welt", "seed"))
    # „abwechselnd“ kam nach der ersten Auswertung dazu (die Kernbotschaft nennt diese Welt), die Kriterien oben blieben unverändert.
    for welt in ("raster100", "wild100", "raster0", "wild0", "zufall", "zufall_w", "abwechselnd"):
        modell, p = WELTEN[welt]
        for seed in range(SERIEN_AB, SERIEN_AB + 100):
            if (welt, seed) in fertig:
                continue
            w = S.erzeuge(modell, p, 50, seed)
            werte, pat, kreise = [], [], []
            for v in range(6):
                zu, k = Z.zuordnung(w.d, w.brecher_seed + 1000 * v)
                werte.append(zu)
                kreise.append(len(k))
                pat.append(P.flicke(w.d, Z.nachfolger_aus(k)).laenge)
            assert len(set(werte)) == 1
            _anhaengen(datei, dict(welt=welt, seed=seed, pat=pat, kreise=kreise))
        print(welt, "fertig", flush=True)


# ---------------------------------------------------------------- Rüstreihenfolge
def dp_optimum(d: np.ndarray) -> int:
    """Held-Karp-Algorithmus (dynamische Programmierung)."""
    n = len(d)
    m = n - 1
    gross = 10**15
    best = np.full((1 << m, m), gross, dtype=np.int64)
    for j in range(m):
        best[1 << j, j] = d[0, j + 1]
    innen = d[1:, 1:]
    for maske in range(1, 1 << m):
        kandidat = (best[maske][:, None] + innen).min(axis=0)
        for k in range(m):
            if not maske >> k & 1:
                neu = maske | 1 << k
                if kandidat[k] < best[neu, k]:
                    best[neu, k] = kandidat[k]
    return int((best[(1 << m) - 1] + d[1:, 0]).min())


def ruest_instanz(n: int, seed: int, zusatz: int, limit: float = LIMIT) -> dict:
    """Sortierregel (kennt die Zusatzzeit nicht), Zuordnung + Patching (kennt sie) und Optimum."""
    a, b = R.auftraege(n, seed)
    d = R.kostenmatrix(a, b) + R.zusatzzeiten(n, seed, zusatz)
    regel = R.sortierregel(a, b)
    wert_regel = O.tourlaenge(d, regel["tour"])
    zu, kreise = Z.zuordnung(d, 7_000_000 + seed + 3)
    pat = P.flicke(d, Z.nachfolger_aus(kreise))
    r = E.loese(d, [regel["tour"], pat.tour], limit, seed)
    return dict(n=n, seed=seed, zusatz=zusatz, regel=wert_regel, patching=pat.laenge, zu=zu, opt=r.wert, bewiesen=int(r.bewiesen))


def lauf_ruesten() -> None:
    datei = ROH / "ruesten.jsonl"
    fertig = _vorhanden(datei, ("art", "n", "seed", "zusatz"))
    # 1) Gegenlage: 50 Aufträge, 30 Instanzen je Stufe
    for zusatz in RUEST_STUFEN:
        for seed in range(SERIEN_AB, SERIEN_AB + 30):
            if ("reihe", 50, seed, zusatz) not in fertig:
                _anhaengen(datei, dict(art="reihe", **ruest_instanz(50, seed, zusatz)))
        print("ruesten 50, Zusatz", zusatz, flush=True)
    # 2) Reihe zur Wahl der Voreinstellung: 20 Aufträge, 5 %
    for seed in range(SERIEN_AB, SERIEN_AB + 30):
        if ("vorgabe", 20, seed, 5) not in fertig:
            _anhaengen(datei, dict(art="vorgabe", **ruest_instanz(20, seed, 5)))
    # 3) Ohne Zusatzzeit: wie oft trifft allgemeines Patching das Optimum? Optimum per dynamischer Programmierung
    for n in (5, 8, 12):
        for seed in range(SERIEN_AB, SERIEN_AB + 500):
            if ("klein", n, seed, 0) in fertig:
                continue
            a, b = R.auftraege(n, seed)
            d = R.kostenmatrix(a, b)
            opt = dp_optimum(d)
            zu, kreise = Z.zuordnung(d, 7_000_000 + seed + 3)
            pat = P.flicke(d, Z.nachfolger_aus(kreise))
            regel = O.tourlaenge(d, R.sortierregel(a, b)["tour"])
            _anhaengen(datei, dict(art="klein", n=n, seed=seed, zusatz=0, regel=regel, patching=pat.laenge, zu=zu, opt=opt, bewiesen=1))
        print("ruesten klein", n, flush=True)
    # 4) Sortierregel gegen dynamische Programmierung: n = 2..9, vier Kostenpaare, viele Gleichstände
    if ("pruefung", 0, 0, 0) not in fertig:
        zahl = fehler = 0
        for s in range(2000):
            n = 2 + s % 8
            werte = (5, 20, R.BEREICH + 1)[s % 3]
            heiz, kuehl = ((1, 0), (2, 1), (1, 1), (0, 1))[s % 4]
            a, b = R.auftraege(n, 9000 + s, werte)
            d = R.kostenmatrix(a, b, heiz, kuehl)
            zahl += 1
            fehler += O.tourlaenge(d, R.sortierregel(a, b, heiz, kuehl)["tour"]) != dp_optimum(d)
        _anhaengen(datei, dict(art="pruefung", n=0, seed=0, zusatz=0, zahl=zahl, fehler=fehler))
        print(f"Sortierregel gegen DP: GESAMT: {zahl} Prüfungen, {fehler} Fehler", flush=True)


# ---------------------------------------------------------------- Zweites Verfahren für eine Stichprobe der Optima
def cpsat_optimum(d: np.ndarray, limit: float):
    from ortools.sat.python import cp_model

    n = len(d)
    m = cp_model.CpModel()
    boegen, ziel = [], []
    for i in range(n):
        for j in range(n):
            if i != j:
                x = m.NewBoolVar(f"x{i}_{j}")
                boegen.append((i, j, x))
                ziel.append(int(d[i, j]) * x)
    m.AddCircuit(boegen)
    m.Minimize(sum(ziel))
    s = cp_model.CpSolver()
    s.parameters.num_workers = 1
    s.parameters.max_time_in_seconds = limit
    status = s.Solve(m)
    return (int(round(s.ObjectiveValue())), True) if status == cp_model.OPTIMAL else (None, False)


def lauf_zweit() -> None:
    """CP-SAT (AddCircuit, ein Arbeiter) auf den ersten drei Seeds jeder Welt bei n = 50."""
    zeilen = {(z["welt"], z["seed"]): z for z in _lies("n50")}
    datei = ROH / "zweit.jsonl"
    fertig = _vorhanden(datei, ("welt", "seed"))
    for welt in WELTEN:
        for seed in range(SERIEN_AB, SERIEN_AB + 3):
            z = zeilen[(welt, seed)]
            if (welt, seed) in fertig or not z["bewiesen"]:
                continue
            modell, p = WELTEN[welt]
            wert, ok = cpsat_optimum(S.erzeuge(modell, p, 50, seed).d, 60.0)
            _anhaengen(datei, dict(welt=welt, seed=seed, cpsat=wert, bewiesen=int(ok), highs=z["opt"]))
            print(welt, seed, "CP-SAT", wert, "HiGHS", z["opt"], flush=True)


# ---------------------------------------------------------------- Voreinstellungen
def _luecken(z):
    return (z["opt"] - z["zu"]) / z["opt"] * 100, (z["pat_g"] - z["opt"]) / z["opt"] * 100


def wer(a: float, b: float) -> str:
    if round(a, 1) == round(b, 1):
        return "gleich"
    return "A" if a < b else "B"


def lauf_vorein() -> None:
    zeilen = _lies("n50")
    reihe = {w: {z["seed"]: _luecken(z) for z in zeilen if z["welt"] == w and z["bewiesen"]}
             for w in ("zufall", "raster100", "raster0", "abwechselnd")}
    faelle = {}
    for s in sorted(set(reihe["zufall"]) & set(reihe["raster100"])):
        a, b = reihe["zufall"][s], reihe["raster100"][s]
        k = (wer(a[0], b[0]), wer(a[1], b[1]))
        faelle[k] = faelle.get(k, 0) + 1
    haeufig = max(faelle, key=faelle.get)
    print("Fälle (Schranke näher, Tour besser):", {f"{k[0]}/{k[1]}": v for k, v in faelle.items()}, "häufigster:", haeufig, flush=True)
    med = {w: np.median(np.array(list(r.values())), axis=0) for w, r in reihe.items()}
    iqr = {w: np.percentile(np.array(list(r.values())), 75, axis=0) - np.percentile(np.array(list(r.values())), 25, axis=0)
           for w, r in reihe.items()}

    def instanz(welt, seed):
        t0 = time.perf_counter()
        z = messe(welt, 50, seed, limit=3.0)
        z["sek"] = time.perf_counter() - t0
        return z if z["bewiesen"] and z["sek"] <= 1.0 else None

    zulaessig = []
    for seed in range(1, 101):
        a = instanz("zufall", seed)
        b = instanz("raster100", seed) if a else None
        if not (a and b):
            continue
        la, lb = _luecken(a), _luecken(b)
        if (wer(la[0], lb[0]), wer(la[1], lb[1])) != haeufig:
            continue
        c = instanz("raster0", seed)
        if not c:
            continue
        lc = _luecken(c)
        if not (lc[0] > lb[0] and lc[1] > lb[1]):
            continue
        d = instanz("abwechselnd", seed)
        if not d or not _luecken(d)[1] > lb[1]:
            continue
        alle = {"zufall": a, "raster100": b, "raster0": c, "abwechselnd": d}
        score = sum(float(np.sum(np.abs(np.array(_luecken(z)) - med[w]) / iqr[w])) for w, z in alle.items())
        zulaessig.append((score, seed, alle))
    zulaessig.sort(key=lambda x: x[:2])
    print(f"zulässig {len(zulaessig)} von 100; beste fünf: " + ", ".join(f"{s} ({sc:.2f})" for sc, s, _ in zulaessig[:5]))
    score, seed, alle = zulaessig[0]
    print("GEWÄHLT Zufalls-Seed", seed)
    for w, z in alle.items():
        lu = _luecken(z)
        print(f"  {w}: Zuordnungslücke {lu[0]:.1f} %, Patching {lu[1]:.1f} %, Kreise {z['kreise']}, {z['sek']:.2f} s")

    # D) Rüstreihenfolge
    serie = [z for z in _lies("ruesten") if z["art"] == "vorgabe" and z["bewiesen"]]
    gap = [(z["regel"] / z["opt"] - 1) * 100 for z in serie]
    median = float(np.median(gap))
    laenger = sum(z["regel"] > z["patching"] for z in serie)
    print(f"Rüsten Reihe {len(serie)}: Median Sortierregel {median:.2f} %, länger als Patching in {laenger}")
    kandidaten = []
    for s in range(1, 61):
        z = ruest_instanz(20, s, 5)
        if z["bewiesen"] and z["regel"] > z["patching"]:
            kandidaten.append((abs((z["regel"] / z["opt"] - 1) * 100 - median), s, z))
    kandidaten.sort(key=lambda t: t[:2])
    _, s, z = kandidaten[0]
    print(f"GEWÄHLT Rüst-Seed {s}: Sortierregel {(z['regel'] / z['opt'] - 1) * 100:.1f} %, Patching {(z['patching'] / z['opt'] - 1) * 100:.1f} %")
    _anhaengen(ROH / "vorein.jsonl", dict(seed=seed, ruest_seed=s))


# ---------------------------------------------------------------- Zusammenbauen und Prüfen
def _lies(block: str) -> list:
    datei = ROH / f"{block}.jsonl"
    return [json.loads(z) for z in datei.read_text(encoding="utf-8").splitlines() if z] if datei.exists() else []


def bauen() -> None:
    reihen = []
    for block in ("klein", "n50", "n100", "n200"):
        reihen += _lies(block)
    reihen.sort(key=lambda z: (z["n"], list(WELTEN).index(z["welt"]), z["seed"]))
    daten = {
        "spalten": list(SPALTEN),
        "zeilen": [[z.get(k) for k in SPALTEN] for z in reihen],
        "gleichstand": sorted(_lies("gleichstand"), key=lambda z: (z["welt"], z["seed"])),
        "ruesten": sorted(_lies("ruesten"), key=lambda z: (z["art"], z["n"], z["zusatz"], z["seed"])),
        "zweit": sorted(_lies("zweit"), key=lambda z: (z["welt"], z["seed"])),
    }
    text = json.dumps(daten, ensure_ascii=False, separators=(",", ":"))
    DATEI.write_text(text.replace('],["', '],\n["').replace('},{', '},\n{') + "\n", encoding="utf-8", newline="\n")
    print(f"geschrieben: {DATEI.name}: {len(daten['zeilen'])} Instanzen, {len(daten['gleichstand'])} Gleichstandszeilen, "
          f"{len(daten['ruesten'])} Rüstzeilen, {len(daten['zweit'])} Zweitprüfungen")


def check(je_zelle: int = 1) -> int:
    """Rechnet je (Welt, n <= 50) die erste Instanz und einen Teil der Rüstzeilen neu."""
    daten = json.loads(DATEI.read_text(encoding="utf-8"))
    sp = daten["spalten"]
    zeilen = [dict(zip(sp, z)) for z in daten["zeilen"]]
    zahl = fehler = 0
    gesehen = {}
    for z in zeilen:
        k = (z["welt"], z["n"])
        if z["n"] > 50 or gesehen.get(k, 0) >= je_zelle:
            continue
        gesehen[k] = gesehen.get(k, 0) + 1
        neu = messe(z["welt"], z["n"], z["seed"])
        felder = ["zu", "kreise", "zweier", "pat_g", "pat_b", "oro_g", "oro_b", "nn"] + (["opt"] if z["bewiesen"] and neu["bewiesen"] else [])
        for f in felder:
            zahl += 1
            if neu[f] != z[f]:
                fehler += 1
                print("ABWEICHUNG", k, z["seed"], f, z[f], neu[f])
    for z in [r for r in daten["ruesten"] if r["art"] == "reihe" and r["seed"] == SERIEN_AB]:
        neu = ruest_instanz(z["n"], z["seed"], z["zusatz"])
        for f in ("regel", "patching", "zu", "opt"):
            zahl += 1
            if neu[f] != z[f]:
                fehler += 1
                print("ABWEICHUNG ruesten", z["zusatz"], f, z[f], neu[f])
    for z in daten["zweit"]:
        zahl += 1
        if z["bewiesen"] and z["cpsat"] != z["highs"]:
            fehler += 1
            print("ABWEICHUNG zweit", z)
    print(f"GESAMT: {zahl} Prüfungen, {fehler} Fehler")
    return fehler


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(1 if check() else 0)
    if "--bauen" in sys.argv:
        bauen()
        sys.exit(0)
    if "--lauf" not in sys.argv:
        print(__doc__)
        sys.exit(2)
    block = sys.argv[sys.argv.index("--lauf") + 1]
    if block == "n50":
        lauf_reihe("n50", [(w, 50, 100) for w in ("raster100", "raster0", "abwechselnd", "zufall", "wild100", "zufall_w", "wild0", "zufall_m",
                                                  "raster25", "raster50", "raster75", "wild25", "wild50", "wild75")])
    elif block == "klein":
        lauf_reihe("klein", [(w, n, 100) for n in KLEINE_N for w in KLEINE_WELTEN])
    elif block == "n100":
        lauf_reihe("n100", [(w, 100, 30) for w in GROSSE_WELTEN])
    elif block == "n200":
        lauf_reihe("n200", [(w, 200, 15) for w in GROSSE_WELTEN])
    elif block == "gleichstand":
        lauf_gleichstand()
    elif block == "ruesten":
        lauf_ruesten()
    elif block == "zweit":
        lauf_zweit()
    elif block == "vorein":
        lauf_vorein()
    else:
        raise SystemExit(f"unbekannter Block: {block}")
    print("FERTIG")
