"""Plotly-Figuren. Alle Achsen fest (fixedrange), damit das Scrollen auf dem Telefon nicht im Diagramm hängen bleibt."""

import math

import numpy as np
import plotly.graph_objects as go

import ebr_constants as C
import ebr_stadt as S
from ebr_evaluation import zahl


def _fest(fig: go.Figure, hoehe: int) -> go.Figure:
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=30, b=10), separators=", ")
    return fig


def orte_xy(welt: S.Welt) -> np.ndarray:
    """Koordinaten der Orte. Ohne Karte (Zufallsmatrix) stehen sie nur zur Ansicht auf einem Kreis."""
    if welt.hat_karte:
        kreuzungen = S.geometrie(welt.modell, welt.seed)[0]
        return np.array([kreuzungen[h] for h in welt.halt], dtype=float)
    winkel = [math.pi / 2 - 2 * math.pi * i / welt.n for i in range(welt.n)]
    return np.array([(5000 + 4500 * math.cos(w), 5000 + 4500 * math.sin(w)) for w in winkel])


def _strassen(fig: go.Figure, welt: S.Welt) -> None:
    kreuzungen, strassen, nach, _ = S.stadt(welt.modell, welt.anteil, welt.seed)
    xs, ys, px, py, winkel = [], [], [], [], []
    for a, b in strassen:
        (ax, ay), (bx, by) = kreuzungen[a], kreuzungen[b]
        xs += [ax, bx, None]
        ys += [ay, by, None]
        hin, her = b in nach[a], a in nach[b]
        if hin != her:                                  # Einbahnstraße: kleiner Pfeil in Fahrtrichtung
            if her:
                ax, ay, bx, by = bx, by, ax, ay
            px.append((ax + bx) / 2)
            py.append((ay + by) / 2)
            winkel.append(math.degrees(math.atan2(bx - ax, by - ay)))
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=C.FARBE_STRASSE, width=1), hoverinfo="skip", showlegend=False))
    if px:
        fig.add_trace(go.Scatter(x=px, y=py, mode="markers", name="Einbahnstraße", hoverinfo="skip",
                                 marker=dict(symbol="triangle-up", size=6, angle=winkel, color=C.FARBE_EINBAHN)))


def _boegen(fig: go.Figure, xy: np.ndarray, boegen, farbe: str, name: str, breite: float = 2.0, legende: bool = True) -> None:
    """Gerade Linien von Ort zu Ort mit Pfeil in Fahrtrichtung (bei Hin-und-zurück-Paaren etwas versetzt)."""
    menge = set(boegen)
    xs, ys, px, py, winkel = [], [], [], [], []
    for i, j in boegen:
        a, b = xy[i], xy[j]
        r = b - a
        lang = float(np.hypot(*r)) or 1.0
        versatz = np.array([r[1], -r[0]]) / lang * (60.0 if (j, i) in menge else 0.0)
        a2, b2 = a + versatz, b + versatz
        xs += [a2[0], b2[0], None]
        ys += [a2[1], b2[1], None]
        p = a2 + 0.62 * (b2 - a2)
        px.append(p[0])
        py.append(p[1])
        winkel.append(math.degrees(math.atan2(r[0], r[1])))
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=farbe, width=breite), hoverinfo="skip", name=name,
                             showlegend=legende, legendgroup=name))
    fig.add_trace(go.Scatter(x=px, y=py, mode="markers", hoverinfo="skip", showlegend=False, legendgroup=name,
                             marker=dict(symbol="triangle-up", size=7 + breite, angle=winkel, color=farbe)))


def _karte_rahmen(fig: go.Figure, welt: S.Welt, xy: np.ndarray, hoehe: int) -> go.Figure:
    fig.add_trace(go.Scatter(
        x=xy[:, 0], y=xy[:, 1], mode="markers+text", text=[str(i + 1) for i in range(welt.n)], textposition="top center",
        textfont=dict(size=10), marker=dict(size=7, color=C.FARBE_ORT), showlegend=False,
        hovertemplate="Ort %{text}<extra></extra>"))
    fig.add_trace(go.Scatter(x=[-100, 10100], y=[-100, 10100], mode="markers", marker=dict(opacity=0), hoverinfo="skip", showlegend=False))
    _fest(fig, hoehe)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1)
    fig.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0))
    return fig


def karte_tour(welt: S.Welt, tour, name: str, hoehe: int = 520) -> go.Figure:
    """Eine Rundreise auf der Karte."""
    fig = go.Figure()
    if welt.hat_karte:
        _strassen(fig, welt)
    xy = orte_xy(welt)
    _boegen(fig, xy, [(tour[i], tour[(i + 1) % len(tour)]) for i in range(len(tour))], C.FARBE_TOUR, name)
    return _karte_rahmen(fig, welt, xy, hoehe)


def karte_kreise(welt: S.Welt, nachfolger, kreise, neu=(), hoehe: int = 520) -> go.Figure:
    """Die Teilkreise in verschiedenen Farben; `neu` sind die beim letzten Schritt eingesetzten Strecken (dick, rot)."""
    fig = go.Figure()
    if welt.hat_karte:
        _strassen(fig, welt)
    xy = orte_xy(welt)
    neu = set(neu)
    for k, kreis in enumerate(sorted(kreise, key=lambda c: (-len(c), min(c)))):
        boegen = [(i, nachfolger[i]) for i in kreis if (i, nachfolger[i]) not in neu]
        if boegen:
            _boegen(fig, xy, boegen, C.KREISFARBEN[k % len(C.KREISFARBEN)], f"Kreis {k + 1}", 2.5, legende=False)
    if neu:
        _boegen(fig, xy, sorted(neu), C.FARBE_NEU, "neu eingesetzt", 4.5)
    return _karte_rahmen(fig, welt, xy, hoehe)


def karte_wege(welt: S.Welt, i: int, j: int, hoehe: int = 520) -> go.Figure:
    """Die kürzesten Wege von Ort i nach Ort j und zurück, auf den Straßen."""
    fig = go.Figure()
    _strassen(fig, welt)
    kreuzungen, _, nach, _ = S.stadt(welt.modell, welt.anteil, welt.seed)
    for von, ziel, farbe, name, breite in ((i, j, C.FARBE_HIN, f"hin: {i + 1} → {j + 1}", 6),
                                           (j, i, C.FARBE_ZURUECK, f"zurück: {j + 1} → {i + 1}", 3)):
        pfad = [kreuzungen[v] for v in S.weg(nach, welt.halt[von], welt.halt[ziel])]
        fig.add_trace(go.Scatter(x=[p[0] for p in pfad], y=[p[1] for p in pfad], mode="lines", name=name,
                                 line=dict(color=farbe, width=breite)))
    xy = orte_xy(welt)
    return _karte_rahmen(fig, welt, xy, hoehe)


def matrix_bild(welt: S.Welt, i: int, j: int, hoehe: int = 480) -> go.Figure:
    """Die Abstandstabelle d(von, nach) mit den Feldern (i, j) und (j, i) markiert."""
    zahlen = list(range(1, welt.n + 1))
    z = np.where(np.eye(welt.n, dtype=bool), np.nan, welt.d.astype(float))
    fig = go.Figure(go.Heatmap(z=z, x=zahlen, y=zahlen, colorscale="Blues", colorbar=dict(title=dict(text="Länge", side="top"), nticks=4),
                               hovertemplate="von %{y} nach %{x}: %{z:,.0f}<extra></extra>"))
    for von, ziel, farbe, name in ((i, j, C.FARBE_ZURUECK, "hin"), (j, i, "#000000", "zurück")):
        fig.add_trace(go.Scatter(x=[ziel + 1], y=[von + 1], mode="markers", name=f"{name}: {von + 1} → {ziel + 1}",
                                 marker=dict(symbol="square-open", size=16, color=farbe, line=dict(width=3))))
    _fest(fig, hoehe)
    fig.update_xaxes(title="nach Ort")
    fig.update_yaxes(title="von Ort", autorange="reversed")
    fig.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0))
    return fig


def wasserfall(zu: int, aufschlaege, optimum: int, bewiesen: bool, schritt: int, hoehe: int = 340) -> go.Figure:
    """Zuordnung, dann je Verschmelzung ein Balken mit dem Aufschlag; Linie: kürzeste Rundreise."""
    stand = [zu]
    for a in aufschlaege:
        stand.append(stand[-1] + a)
    unten = min(zu, optimum)
    oben = max(stand[-1], optimum)
    boden = unten - 0.35 * max(oben - unten, 0.02 * oben)
    namen = ["Zuordnung"] + [f"{k + 1}." for k in range(len(aufschlaege))] + ["Tour"]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=[namen[0]], y=[zu - boden], base=[boden], marker_color=C.FARBE_ZUORDNUNG, name="Zuordnung",
                         hovertemplate=f"Zuordnung: {zahl(zu)}<extra></extra>"))
    if aufschlaege:
        farben = [C.FARBE_AUFSCHLAG if k < schritt else "rgba(245,133,24,0.30)" for k in range(len(aufschlaege))]
        fig.add_trace(go.Bar(x=namen[1:-1], y=list(aufschlaege), base=stand[:-1], marker_color=farben, name="Aufschlag",
                             customdata=[zahl(a) for a in aufschlaege], hovertemplate="Aufschlag: %{customdata}<extra></extra>"))
        null = [k for k, a in enumerate(aufschlaege) if a == 0]
        if null:
            fig.add_trace(go.Scatter(x=[namen[k + 1] for k in null], y=[stand[k] for k in null], mode="markers",
                                     name="Aufschlag 0", marker=dict(symbol="diamond", size=11, color=C.FARBE_NULL), hoverinfo="skip"))
    fig.add_trace(go.Bar(x=[namen[-1]], y=[stand[-1] - boden], base=[boden], marker_color=C.FARBE_TOUR, name="geflickte Tour",
                         hovertemplate=f"geflickte Tour: {zahl(stand[-1])}<extra></extra>"))
    fig.add_hline(y=optimum, line=dict(color=C.FARBE_OPT, dash="dash"),
                  annotation_text="kürzeste Rundreise" if bewiesen else "beste gefundene Rundreise", annotation_position="top left")
    _fest(fig, hoehe)
    fig.update_yaxes(range=[boden, oben + 0.12 * (oben - boden)], title="Länge (Achse beginnt nicht bei 0)")
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=namen, title="Verschmelzung")
    fig.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0), barmode="overlay")
    return fig


def kurven_anteil(anteile, reihen: dict, markiert: int, hoehe: int = 380) -> go.Figure:
    """reihen: Name -> (Mittel je Anteil, Standardfehler je Anteil, Farbe, Strichart)."""
    fig = go.Figure()
    for name, (mittel, se, farbe, strich) in reihen.items():
        fig.add_trace(go.Scatter(x=list(anteile), y=list(mittel), name=name, mode="lines+markers",
                                 line=dict(color=farbe, dash=strich), error_y=dict(type="data", array=list(se), thickness=1),
                                 hovertemplate="%{y:.1f} %<extra>" + name + "</extra>"))
    fig.add_vline(x=markiert, line=dict(color="rgba(128,128,128,0.6)", dash="dot"))
    _fest(fig, hoehe)
    fig.update_xaxes(title="Anteil Einbahnstraßen in %", tickvals=list(anteile))
    fig.update_yaxes(title="Abstand zur kürzesten Rundreise in %", rangemode="tozero")
    fig.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))
    return fig


def temperaturkurve(a, b, tour, hoehe: int = 320) -> go.Figure:
    """Ofentemperatur über die Reihenfolge: waagerechte Position je Auftrag, dazwischen Heizen (rot) oder Kühlen (blau)."""
    fig = go.Figure()
    n = len(tour)
    auftraege = dict(x=[], y=[])
    heizen = dict(x=[], y=[])
    kuehlen = dict(x=[], y=[])
    for k in range(n):
        i, j = tour[k], tour[(k + 1) % n]
        auftraege["x"] += [k, k + 0.6, None]
        auftraege["y"] += [a[i], b[i], None]
        ziel = heizen if a[j] >= b[i] else kuehlen
        ziel["x"] += [k + 0.6, k + 1, None]
        ziel["y"] += [b[i], a[j], None]
    fig.add_trace(go.Scatter(**auftraege, mode="lines+markers", name="Auftrag läuft", line=dict(color="#555555", width=3)))
    fig.add_trace(go.Scatter(**heizen, mode="lines", name="Wechsel: heizen", line=dict(color="#d62728", width=2, dash="dot")))
    fig.add_trace(go.Scatter(**kuehlen, mode="lines", name="Wechsel: kühlen", line=dict(color="#1f77b4", width=2, dash="dot")))
    _fest(fig, hoehe)
    fig.update_xaxes(title="Position in der Reihenfolge (letzter Wechsel führt zurück zum ersten Auftrag)", tickvals=list(range(n)),
                     ticktext=[str(tour[k] + 1) for k in range(n)])
    fig.update_yaxes(title="Temperatur")
    fig.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))
    return fig
