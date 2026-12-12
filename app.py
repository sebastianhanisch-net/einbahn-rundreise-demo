"""Einbahnstraßen: die Rundreise, wenn hin und zurück verschieden lang sind - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Billigste Zuordnung als untere Schranke, Patching der Teilkreise, Or-opt, Subtour-LP und Branch and Cut auf erfundenen
Einbahnstädten; dazu die Rüstreihenfolge an einem Ofen als Sonderfall mit Sortierregel.

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

import ebr_constants as C
import ebr_evaluation as ev
import ebr_tabellen as T
import ebr_visualization as V
from ebr_layout import dunkles_design, kopf_css
from ebr_patching import REGELN
from ebr_presets import (
    KEPT,
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    seed_widget,
    sidebar_presets,
    sync_query_params,
    wert,
)
from ebr_zuordnung import kreise_aus

st.set_page_config(page_title="Einbahnstraßen – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False, max_entries=64)
def _analyse(modell, anteil, n, seed, zeitlimit):
    return ev.analyse(modell, anteil, n, seed, zeitlimit)


@st.cache_data(show_spinner=False, max_entries=64)
def _ruesten(n, zusatz, seed, zeitlimit):
    return ev.ruesten(n, zusatz, seed, zeitlimit)


pz, zahl = ev.pz, ev.zahl

# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in ebr_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🚦 Einbahnstraßen")

_lauter, _ohne, _wechsel = (T.zusammen(w) for w in ("raster100", "raster0", "abwechselnd"))
st.markdown(
    f"""
Eine **Rundreise** besucht jeden Ort genau einmal und kehrt zurück. Mit Einbahnstraßen ist der Weg hin oft anders lang als zurück
(das Problem heißt dann **asymmetrisches Rundreiseproblem**).

**Sind hin und zurück verschieden lang, kann man erst eine leichtere Aufgabe lösen (jeder Ort bekommt einen Nachfolger) und die
entstehenden Teilkreise zu einer Rundreise flicken.** In einer erfundenen Rasterstadt mit 50 Orten, in der jede Straße eine Einbahnstraße
mit ausgewürfelter Richtung ist, wird diese Rundreise im Mittel nur **{pz(_lauter['patching'][0])} %** länger als die kürzeste, ohne
Einbahnstraßen rund **{zahl(_ohne['patching'][0])} %**. An den Einbahnstraßen allein liegt das aber nicht: Wechseln sich ihre
Richtungen regelmäßig ab, sind es rund **{zahl(_wechsel['patching'][0])} %**.
"""
)
st.caption(
    f"Mittel über je {_lauter['m']} Städte; geflickt ohne Nachbessern, immer die zwei größten Kreise zuerst. Auch mit der anderen "
    "Flickregel („das billigste Paar zuerst“) oder mit Nachbessern sind abwechselnde Richtungen schlechter als ausgewürfelte: "
    f"{pz(_wechsel['billig'][0])} gegen {pz(_lauter['billig'][0])} % bzw. {pz(_wechsel['oropt'][0])} gegen {pz(_lauter['oropt'][0])} %."
)

with st.expander("So funktioniert die Rundreise mit Einbahnstraßen", expanded=True):
    st.markdown(
        """
1. **Zuordnung** (die leichtere Aufgabe): Jeder Ort bekommt genau einen Nachfolger und ist genau einmal Nachfolger, so billig wie
   möglich. Das lässt sich schnell exakt lösen. Weil jede Rundreise auch so eine Zuordnung ist, kann keine Rundreise kürzer sein: Die
   Zuordnung ist eine **untere Schranke**.
2. **Das Problem daran:** Die Zuordnung zerfällt meist in mehrere **Teilkreise**, kleine Rundfahrten, die nichts voneinander wissen.
3. **Patching** (Flicken): Zwei Kreise werden verschmolzen, indem an je einem Ort der Nachfolger getauscht wird. Von allen solchen
   Tauschen nimmt man den billigsten; sein Mehrpreis heißt **Aufschlag**. Das wiederholt man, bis ein einziger Kreis übrig ist.
4. **Nachbessern** mit **Or-opt**: Stücke aus ein bis drei Orten an eine bessere Stelle schieben, ohne sie umzudrehen (umgedreht
   wäre ein Stück bei Einbahnstraßen anders lang).
5. **Zum Vergleich** rechnet ein Löser die wirklich kürzeste Rundreise aus (Branch and Cut) und sagt, ob er sie bewiesen hat.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    welt_key = st.selectbox("Welt", C.WELTEN, format_func=C.WELT_NAMEN.get, key="welt_select",
                            help="Rasterstadt und wilde Stadt sind erfundene Straßennetze mit 400 Kreuzungen. „Abwechselnde Richtungen“ "
                                 "ist die Rasterstadt mit regelmäßig wechselnden Einbahnstraßen. Die Zufallsmatrix hat keine Karte.")
    if welt_key in C.MIT_ANTEIL:
        seed_widget("p_slider")
        anteil = st.slider("Anteil Einbahnstraßen in %", *bounds("p_slider"), step=C.P_SCHRITT, key="p_slider",
                           help="So viele Straßen werden zur Einbahnstraße, Richtung ausgewürfelt; die Stadt bleibt so befahrbar, dass "
                                "jeder Ort jeden anderen erreicht.")
        st.session_state[KEPT["p_slider"]] = anteil
    else:
        anteil = int(wert("p_slider"))
        st.caption("Diese Welt hat keinen Regler für den Anteil der Einbahnstraßen.")
    n = st.slider("Zahl der Orte", *bounds("n_slider"), key="n_slider",
                  help="Bis 50 Orte rechnet der Löser live; auf manchen Karten reicht die Zeit nicht für den Beweis.")
    seed = st.number_input("Zufalls-Seed der Welt", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neue Welt würfeln", width="stretch", on_click=randomize_seed)

sync_query_params({"welt_select": welt_key, "p_slider": int(anteil), "n_slider": int(n), "seed_input": int(seed)})

n, seed, anteil = int(n), int(seed), int(anteil)
anteil_wirksam = ev.S.normiere(welt_key, anteil)
with st.spinner(f"Rechnet die kürzeste Rundreise (höchstens {zahl(C.ZEITLIMIT_HAUPT)} Sekunden) …"):
    a = _analyse(welt_key, anteil_wirksam, n, seed, C.ZEITLIMIT_HAUPT)
w = a.welt
sig = f"{welt_key}_{anteil_wirksam}_{n}_{seed}"
BEZUG = "kürzeste Rundreise" if a.bewiesen else "beste gefundene Tour (nicht bewiesen)"
ohne_einbahn = w.hat_karte and w.anteil == 0
KREIS_HINWEIS = "" if w.hat_karte else (" Die Zufallsmatrix hat keine Karte: Die Orte stehen nur zur Ansicht auf einem Kreis, die "
                                        "Längen der Linien bedeuten nichts.")

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
if w.hat_karte:
    st.caption(f"{C.WELT_NAMEN[welt_key]} mit {n} Orten; {w.einbahn} von {w.strassen} Straßen sind Einbahnstraßen.")
else:
    st.caption(f"Zufallsmatrix mit {n} Orten: Jede Entfernung ist eine eigene Zufallszahl von 1 bis 1 000 000.")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Billigste Zuordnung (untere Schranke)", zahl(a.zu), delta=f"{a.k} {'Kreis' if a.k == 1 else 'Teilkreise'}", delta_color="off")
g = a.flick["groesste"]
m2.metric("Geflickte Rundreise", zahl(g.laenge), delta=f"{pz(a.patching_luecke())} % über der Referenz", delta_color="off")
m3.metric("Nach Or-opt", zahl(a.oropt["groesste"][0]), delta=f"{pz(a.prozent(a.oropt['groesste'][0]))} % über der Referenz", delta_color="off")
m4.metric("Kürzeste Rundreise" if a.bewiesen else "Beste gefundene (nicht bewiesen)", zahl(a.referenz),
          delta="Referenz" if a.bewiesen else f"mindestens {zahl(a.exakt.unten)}", delta_color="off")
ansicht = st.radio("Karte zeigt", ("geflickte Rundreise", BEZUG), horizontal=True, key=f"ansicht_{a.bewiesen}")
tour_zeigen = g.tour if ansicht == "geflickte Rundreise" else a.exakt.tour
st.plotly_chart(V.karte_tour(w, tour_zeigen, ansicht), width="stretch", key="karte_ergebnis")
st.caption("Die Linien verbinden die Orte in Fahrtreihenfolge; gefahren wird auf den Straßen." + KREIS_HINWEIS if w.hat_karte
           else "Pfeile zeigen die Fahrtrichtung." + KREIS_HINWEIS)

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Wie gut ist die geflickte Rundreise?")
art, text = ev.verdict_ergebnis(a.k, a.patching_luecke(), g.laenge, a.referenz, a.bewiesen)
getattr(st, art)(text)
tw = ev.tabellen_welt(welt_key, w.anteil)
n_tab = T.naechste_groesse(n, [tw])
zt = T.zusammen(tw, n_tab)
st.caption(f"Zum Einordnen, Messreihe dieser Art Welt mit {n_tab} Orten ({zt['m']} Karten): Die Zuordnung liegt im Mittel "
           f"{pz(zt['zuordnung'][0])} % unter der kürzesten Rundreise, die geflickte Tour {pz(zt['patching'][0])} % darüber "
           f"(Median {pz(zt['patching_median'])} %).")

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------

reiter_stadt, reiter_ofen = st.tabs(["🚦 Hin und zurück verschieden (Experimente 1 bis 5)", "🔥 Rüstreihenfolge am Ofen (Experiment 6)"])

with reiter_stadt:
    # ---- 1
    st.subheader("🔬 Experiment 1: Hin ist nicht zurück")
    st.markdown("Wählen Sie zwei Orte. " + ("Der Abstand ist der **kürzeste Weg in Fahrtrichtung**." if w.hat_karte else
                "Der Abstand ist der **Eintrag in der Tabelle**, auch wenn ein Umweg über andere Orte kürzer wäre."))
    i0, j0 = ev.groesster_unterschied(w.d)
    s1, s2 = st.columns(2)
    von = s1.selectbox("Von Ort", list(range(1, n + 1)), index=i0, key=f"e1_von_{sig}")
    nach_ort = s2.selectbox("Nach Ort", list(range(1, n + 1)), index=j0, key=f"e1_nach_{sig}")
    i, j = von - 1, nach_ort - 1
    if i == j:
        st.info("Bitte zwei verschiedene Orte wählen.")
    else:
        if w.hat_karte:
            st.plotly_chart(V.karte_wege(w, i, j), width="stretch", key="karte_wege")
            st.caption("Blau (breit): der Hinweg. Rot (schmal): der Rückweg. Die kleinen Dreiecke zeigen die Richtung der Einbahnstraßen.")
        else:
            st.plotly_chart(V.matrix_bild(w, i, j), width="stretch", key="matrix_bild")
            st.caption("Die Tabelle aller Abstände: Zeile = Start, Spalte = Ziel. Rot umrahmt der Hinweg, schwarz der Rückweg.")
        rueck = ev.rueckwaerts(a)
        art, text = ev.verdict_hin_zurueck(von, nach_ort, int(w.d[i, j]), int(w.d[j, i]), ohne_einbahn, a.prozent(rueck), a.bewiesen)
        getattr(st, art)(text)
        st.caption(f"Rundreise vorwärts: {zahl(a.referenz)}; dieselben Orte in umgekehrter Reihenfolge: {zahl(rueck)}. "
                   "Voreingestellt ist das Paar mit dem größten Unterschied.")

    # ---- 2
    st.subheader("🔬 Experiment 2: Die Schranke – jeder bekommt einen Nachfolger")
    st.markdown("Jede Farbe ist ein Teilkreis der billigsten Zuordnung. Zwei Orte, die sich gegenseitig als Nachfolger haben, bilden "
                "einen **Zweierkreis** (hin und gleich wieder zurück).")
    mit_lp = st.toggle("Auch das Subtour-LP zeigen", key="e2_lp",
                       help="Ein lineares Programm, das zusätzlich verlangt, dass jede Ortsgruppe mindestens einmal verlassen wird. "
                            "Brüche sind erlaubt; es ist ebenfalls eine untere Schranke, meist viel näher.")
    spalten = st.columns(3 if mit_lp else 2)
    spalten[0].metric("Zuordnung", zahl(a.zu), delta=f"{pz(a.zuordnungsluecke)} % unter der Referenz", delta_color="off")
    if mit_lp:
        if a.exakt.wurzel is None:
            spalten[1].metric("Subtour-LP", "nicht fertig")
        else:
            spalten[1].metric("Subtour-LP", zahl(a.exakt.wurzel), delta=f"{pz((a.referenz - a.exakt.wurzel) / a.referenz * 100)} % unter der Referenz",
                              delta_color="off")
    spalten[-1].metric("Kürzeste Rundreise" if a.bewiesen else "Beste gefundene (nicht bewiesen)", zahl(a.referenz))
    st.plotly_chart(V.karte_kreise(w, a.nachfolger, a.kreise), width="stretch", key="karte_zuordnung")
    zweier = sum(len(k) for k in a.kreise if len(k) == 2)
    st.caption(f"{zweier} von {n} Orten stecken in Zweierkreisen. Gibt es mehrere gleich billige Zuordnungen, entscheidet eine feste, "
               "ausgewürfelte Regel; eine andere Wahl kann andere Kreise ergeben." + KREIS_HINWEIS)
    art, text = ev.verdict_schranke(a.k, a.zuordnungsluecke, a.bewiesen)
    getattr(st, art)(text)

    # ---- 3
    st.subheader("🔬 Experiment 3: Flicken, Schritt für Schritt")
    s1, s2 = st.columns(2)
    regel = s1.radio("Welche zwei Kreise zuerst?", REGELN, format_func=C.REGEL_NAMEN.get, key="e3_regel", horizontal=True)
    mit_oropt = s2.toggle("Danach mit Or-opt nachbessern", key="e3_oropt")
    f = a.flick[regel]
    schritte = len(f.schritte)
    if schritte:
        schritt = st.slider("Schritt (so viele Verschmelzungen sind ausgeführt)", 0, schritte, min(1, schritte), key=f"e3_schritt_{sig}_{regel}")
    else:
        schritt = 0
    nachfolger = list(f.schritte[schritt - 1].nachfolger) if schritt else list(a.nachfolger)
    neu = f.schritte[schritt - 1].neue_boegen() if schritt else ()
    zeige_oropt = mit_oropt and schritt == schritte and schritte > 0
    if zeige_oropt:
        tour = a.oropt[regel][1]
        nachfolger = [0] * n
        for k_, v_ in enumerate(tour):
            nachfolger[v_] = tour[(k_ + 1) % n]
        neu = ()
    kreise = kreise_aus(nachfolger)
    st.plotly_chart(V.karte_kreise(w, nachfolger, kreise, neu), width="stretch", key=f"karte_flicken_{schritt}_{zeige_oropt}")
    if zeige_oropt:
        st.caption("Die fertige Rundreise nach Or-opt." + KREIS_HINWEIS)
    elif schritt:
        s_ = f.schritte[schritt - 1]
        st.caption(f"Schritt {schritt} von {schritte}: Kreise mit {len(s_.kreis_a)} und {len(s_.kreis_b)} Orten verschmolzen, getauscht an "
                   f"den Orten {s_.a + 1} und {s_.b + 1}, Aufschlag {zahl(s_.aufschlag)}. Jetzt {len(kreise)} "
                   f"{'Kreis' if len(kreise) == 1 else 'Kreise'}." + KREIS_HINWEIS)
    else:
        st.caption(f"Ausgangslage: die billigste Zuordnung mit {len(kreise)} {'Kreis' if len(kreise) == 1 else 'Kreisen'}." + KREIS_HINWEIS)
    aufschlaege = [s_.aufschlag for s_ in f.schritte]
    st.plotly_chart(V.wasserfall(a.zu, aufschlaege, a.referenz, a.bewiesen, schritt), width="stretch", key="wasserfall")
    null = sum(x == 0 for x in aufschlaege)
    if null:
        st.caption(f"Grüne Raute: {null} {'Verschmelzung kostet' if null == 1 else 'Verschmelzungen kosten'} nichts "
                   "(Aufschlag 0). Das passiert, wenn die beiden neuen Wege zusammen so lang sind wie die beiden alten.")
    art, text = ev.verdict_flicken(a.k, a.aufschlag_prozent(regel), a.zuordnungsluecke, a.patching_luecke(regel), f.laenge, a.referenz,
                                   a.oropt[regel][0], mit_oropt, a.bewiesen)
    getattr(st, art)(text)
    st.caption("Prozentangaben bezogen auf die Referenz (kürzeste bzw. beste gefundene Rundreise). Die Werte sind einzeln gerundet, "
               "eine Differenz kann deshalb um 0,1 abweichen.")

    # ---- 4
    st.subheader("🔬 Experiment 4: Gute Schranke, gutes Flicken?")
    st.markdown(f"Eine nahe Schranke heißt nicht, dass auch das Flicken gut wird. Vergleichen Sie zwei Welten mit **{n} Orten** und "
                f"demselben Zufalls-Seed ({seed}).")
    s1, s2 = st.columns(2)
    schluessel = list(C.VERGLEICHSWELTEN)
    wa = s1.selectbox("Welt A", schluessel, index=schluessel.index(C.DEFAULT_A), format_func=lambda k_: C.VERGLEICHSWELTEN[k_][2], key="e4_a")
    wb = s2.selectbox("Welt B", schluessel, index=schluessel.index(C.DEFAULT_B), format_func=lambda k_: C.VERGLEICHSWELTEN[k_][2], key="e4_b")
    wurzel = False
    if "zufall" in (wa, wb):
        wurzel = st.toggle("Wurzel der Zufallszahlen nehmen", key="e4_wurzel",
                           help="Dieselben Zufallszahlen, aber davon die Wurzel. Dann liegen viele Alternativen fast so günstig wie die beste.")
    seiten = []
    with st.spinner(f"Rechnet beide Welten (höchstens {zahl(2 * C.ZEITLIMIT_VERGLEICH)} Sekunden) …"):
        for gewaehlt in (wa, wb):
            modell, p_, name = C.VERGLEICHSWELTEN[gewaehlt]
            if gewaehlt == "zufall" and wurzel:
                modell, name = "zufall_w", "Zufallsmatrix mit Wurzel"
            gleiche_welt = (modell, ev.S.normiere(modell, p_)) == (w.modell, w.anteil)
            x = a if gleiche_welt else _analyse(modell, p_, n, seed, C.ZEITLIMIT_VERGLEICH)
            seiten.append(dict(name=name, tab=ev.tabellen_welt(modell, x.welt.anteil), x=x))
    spalten = st.columns(2)
    for spalte, buchstabe, seite in zip(spalten, "AB", seiten):
        x = seite["x"]
        spalte.markdown(f"**{buchstabe}: {seite['name']}**" + ("" if x.bewiesen else " (nicht bewiesen)"))
        u1, u2 = spalte.columns(2)
        u1.metric("Schranke unter der Referenz", f"{pz(x.zuordnungsluecke)} %")
        u2.metric("Geflickt über der Referenz", f"{pz(x.patching_luecke())} %")
        u1.metric("Teilkreise", str(x.k))
        preis = x.preis_je_verschmelzung
        u2.metric("Aufschlag je Verschmelzung", "–" if preis is None else f"{zahl(preis, 2)} Etappen",
                  help="In mittleren Etappen: Länge der Rundreise geteilt durch die Zahl der Orte.")
    daten = [dict(name=s_["name"], schranke=s_["x"].zuordnungsluecke, tour=s_["x"].patching_luecke(), bewiesen=s_["x"].bewiesen) for s_ in seiten]
    art, text, fall = ev.verdict_paar(*daten)
    getattr(st, art)(text)
    n_paar = T.naechste_groesse(n, [seiten[0]["tab"], seiten[1]["tab"]])
    st.markdown(ev.satz_mittel(T.paarungen(seiten[0]["tab"], seiten[1]["tab"], n_paar), fall))

    st.markdown("**Warum?** Bei 50 Orten ist eine Verschmelzung in der Stadt im Mittel billiger. Wegen der vielen Kreise summieren sich "
                "die Aufschläge dort zwar auf mehr, aber ein großer Teil davon schließt nur die Lücke zwischen Schranke und kürzester "
                "Rundreise. Es gilt genau: *geflickt über der kürzesten* = *Summe der Aufschläge* − *Abstand der Schranke* (alles in "
                "Prozent der kürzesten Rundreise).")
    zf, st_, zw = T.zusammen("zufall"), T.zusammen("raster100"), T.zusammen("zufall_w")
    st.markdown(
        f"""
| Mittel bei 50 Orten | Zufallsmatrix | Rasterstadt, lauter Einbahnstraßen | Zufallsmatrix mit Wurzel |
|---|---|---|---|
| Teilkreise | {zahl(zf['kreise'], 1)} | {zahl(st_['kreise'], 1)} | {zahl(zw['kreise'], 1)} |
| Aufschlag je Verschmelzung (mittlere Etappen) | {zahl(zf['preis'], 2)} | {zahl(st_['preis'], 2)} | {zahl(zw['preis'], 2)} |
| Summe der Aufschläge | {pz(zf['aufschlag'])} % | {pz(st_['aufschlag'])} % | {pz(zw['aufschlag'])} % |
| Schranke unter der kürzesten | {pz(zf['zuordnung'][0])} % | {pz(st_['zuordnung'][0])} % | {pz(zw['zuordnung'][0])} % |
| Geflickt über der kürzesten | **{pz(zf['patching'][0])} %** | **{pz(st_['patching'][0])} %** | **{pz(zw['patching'][0])} %** |
"""
    )
    st.caption("Eine mittlere Etappe ist die Länge der kürzesten Rundreise geteilt durch die Zahl der Orte.")
    st.markdown(
        "Die Stadt hat mehr Teilkreise, aber jede Verschmelzung ist billig. Eine mögliche Erklärung: Bei gleichverteilten Zufallszahlen "
        "ist die zweitbeste Möglichkeit meist viel teurer als die beste; in einer Stadt liegen viele Möglichkeiten fast gleichauf. Die "
        "Wurzel stellt das ohne jede Straße her, und das Flicken wird gut. Das ist **ein** Test dieser Deutung, kein Beweis."
    )
    st.markdown("**Wie weit reicht der Vorsprung der Stadt, wenn mehr Orte dazukommen?** Verglichen wird die Stadt, in der die Richtung "
                "jeder Einbahnstraße per Münzwurf fällt, mit der Zufallsmatrix aus unabhängigen, gleichverteilten Zahlen. Mittel der "
                "geflickten Tour über der kürzesten:")
    zeilen_b3 = []
    for groesse in (50, 100, 200):
        c = [T.zusammen(w_, groesse) for w_ in ("zufall", "raster100", "wild100")]
        zeilen_b3.append(f"| {groesse} | " + " | ".join(f"{pz(x['patching'][0])} % ({x['m']} von {x['gesamt']})" for x in c) + " |")
    st.markdown("| Orte | Zufallsmatrix | Rasterstadt, lauter Einbahnstraßen | Wilde Stadt, lauter Einbahnstraßen |\n|---|---|---|---|\n"
                + "\n".join(zeilen_b3))
    st.caption("In Klammern: Karten mit bewiesener kürzester Rundreise (nur sie zählen) von allen Karten der Messreihe.")
    ab, wd = T.zusammen("abwechselnd"), T.zusammen("wild100")
    st.markdown(
        f"**Zwei Gegenfälle bei 50 Orten.** Erstens: Wechseln die Einbahnstraßen regelmäßig ab, wird die geflickte Tour "
        f"{pz(ab['patching'][0])} % länger als die kürzeste, auf der Zufallsmatrix {pz(zf['patching'][0])} %. Mit der Regel „die zwei "
        f"größten Kreise“ und ohne Nachbessern ist der Vorsprung der Stadt also weg. (Mit der Regel „das billigste Paar“ liegen beide "
        f"etwa gleichauf: {pz(ab['billig'][0])} gegen {pz(zf['billig'][0])} %; mit Nachbessern liegt die Stadt im Mittel vorn: "
        f"{pz(ab['oropt'][0])} gegen {pz(zf['oropt'][0])} %.) Zweitens: Die Zufallsmatrix mit Wurzel, ganz ohne Straßen, flickt ohne "
        f"Nachbessern mit {pz(zw['patching'][0])} % mindestens so gut wie die Städte (Rasterstadt {pz(st_['patching'][0])} %, wilde "
        f"Stadt {pz(wd['patching'][0])} %); nach Or-opt liegen die Städte vorn."
    )
    e50, e200 = T.laenge_in_groesstem_eintrag(50), T.laenge_in_groesstem_eintrag(200)
    st.markdown(
        f"**Nebenbei: Auf der Zufallsmatrix wird die Rundreise kaum länger, wenn Orte dazukommen.** Gemessen am größtmöglichen Eintrag ist "
        f"die kürzeste Rundreise bei 50 Orten im Mittel {zahl(e50['mittel'], 2)} Einträge lang ({e50['m']} Karten), bei 200 Orten "
        f"{zahl(e200['mittel'], 2)} ({e200['m']} Karten). Mehr Orte bieten jedem Ort billigere Nachbarn. Laut Literatur nähert sich die "
        "billigste Zuordnung bei unabhängig gleichverteilten Kosten dem Wert π²/6 ≈ 1,64, und die Rundreise rückt an sie heran."
    )

    # ---- 5
    st.subheader("🔬 Experiment 5: Wie viele Einbahnstraßen?")
    st.markdown("Hier steht eine **vorab gerechnete Messreihe** mit 50 Orten. Zum Vergleich ein ganz anderer Weg: **nächster Nachbar** "
                "(immer zum nächsten unbesuchten Ort, von 10 Startorten die beste Tour), ebenfalls mit Or-opt.")
    s1, s2, s3 = st.columns(3)
    form = s1.radio("Stadtform", C.MIT_ANTEIL, format_func=C.WELT_NAMEN.get, key="e5_form", horizontal=True)
    p5 = s2.select_slider("Anteil Einbahnstraßen in %", options=[0, 25, 50, 75, 100], value=100, key="e5_p")
    regel5 = s3.radio("Flickregel", REGELN, format_func=C.REGEL_NAMEN.get, key="e5_regel")
    anteile = (0, 25, 50, 75, 100)
    zellen = [T.zusammen(f"{form}{p_}") for p_ in anteile]
    feld_pat, feld_oro = ("patching", "oropt") if regel5 == "groesste" else ("billig", "oropt_billig")
    reihen = {
        "Zuordnung (Abstand nach unten)": ([z_["zuordnung"][0] for z_ in zellen], [z_["zuordnung"][1] for z_ in zellen], C.FARBE_ZUORDNUNG, "dot"),
        "Patching": ([z_[feld_pat][0] for z_ in zellen], [z_[feld_pat][1] for z_ in zellen], C.FARBE_AUFSCHLAG, "solid"),
        "Patching + Or-opt": ([z_[feld_oro][0] for z_ in zellen], [z_[feld_oro][1] for z_ in zellen], C.FARBE_TOUR, "solid"),
        "Nächster Nachbar + Or-opt": ([z_["nn"][0] for z_ in zellen], [z_["nn"][1] for z_ in zellen], C.FARBE_NEU, "dash"),
    }
    st.plotly_chart(V.kurven_anteil(anteile, reihen, p5), width="stretch", key="kurven_anteil")
    anzahl = sorted({z_["m"] for z_ in zellen})
    st.caption(f"Mittel je Punkt über {anzahl[0] if len(anzahl) == 1 else f'{anzahl[0]} bis {anzahl[-1]}'} Städte mit bewiesener kürzester "
               "Rundreise; Striche: ein Standardfehler nach oben und unten. Die Zuordnung ist ein Abstand nach unten, die anderen drei "
               "sind Abstände nach oben.")
    d5 = T.duell(f"{form}{p5}", "oro_g" if regel5 == "groesste" else "oro_b")
    art, text = ev.verdict_anteil(p5, d5, C.REGEL_NAMEN[regel5])
    getattr(st, art)(text)
    d_ab = T.duell("abwechselnd", "oro_g")
    st.markdown(f"**Gegenfall:** Bei abwechselnden Richtungen, auch lauter Einbahnstraßen, ist Patching + Or-opt (zwei größte Kreise) in "
                f"{d_ab['kuerzer']} von {d_ab['m']} Städten kürzer als der nächste Nachbar + Or-opt.")

with reiter_ofen:
    st.subheader("🔬 Experiment 6: Rüstreihenfolge am Ofen")
    st.markdown(
        "Auch hier ist hin nicht zurück. Aufträge laufen nacheinander durch **einen Ofen**; jeder beginnt bei einer Temperatur und "
        f"endet bei einer anderen. Der Wechsel zum nächsten Auftrag kostet **{C.HEIZEN} je Grad Heizen** und **{C.KUEHLEN} je Grad "
        "Kühlen**. Gesucht ist die billigste Reihenfolge im Kreis (die Rundreise durch die Aufträge).\n\n"
        "Weil beim Wechsel **nur das Heizen oder Kühlen** von der Endtemperatur davor zur Starttemperatur danach etwas kostet, reicht hier eine "
        "**Sortierregel** ohne Löser: nach Temperaturen sortiert paaren, dann die entstehenden Kreise mit den billigsten Tauschen "
        "benachbarter Aufträge verbinden. Kommt je Wechsel eine **Zusatzzeit** dazu, die nicht an der Temperatur hängt (etwa Reinigen), "
        "kennt die Regel sie nicht."
    )
    s1, s2, s3 = st.columns(3)
    n6 = s1.slider("Aufträge", C.AUFTRAEGE_MIN, C.AUFTRAEGE_MAX, C.DEFAULT_AUFTRAEGE, key="e6_n")
    s6 = s2.select_slider("Zusatzzeit je Wechsel, höchstens (in % des Temperaturbereichs)", options=list(C.ZUSATZ_STUFEN),
                          value=C.DEFAULT_ZUSATZ, key="e6_zusatz")
    seed6 = int(s3.number_input("Zufalls-Seed der Aufträge", 0, C.SEED_MAX, C.DEFAULT_RUEST_SEED, key="e6_seed", step=1))
    with st.spinner(f"Rechnet die Reihenfolgen (höchstens {zahl(C.ZEITLIMIT_RUESTEN)} Sekunde) …"):
        r = _ruesten(n6, s6, seed6, C.ZEITLIMIT_RUESTEN)
    ex = r.exakt
    c1, c2, c3 = st.columns(3)
    bez = ex.wert
    c1.metric("Sortierregel", zahl(r.regel), delta=f"{pz((r.regel - bez) / bez * 100 if bez else 0)} % über der Referenz", delta_color="off")
    c2.metric("Zuordnung + Patching", zahl(r.patching), delta=f"{pz((r.patching - bez) / bez * 100 if bez else 0)} % über der Referenz",
              delta_color="off")
    c3.metric("Kürzeste Reihenfolge" if ex.bewiesen else "Beste gefundene (nicht bewiesen)", zahl(ex.wert))
    welche = st.radio("Reihenfolge zeigen", ("Sortierregel", "Zuordnung + Patching", "Referenz"), horizontal=True, key="e6_zeigen")
    tour6 = {"Sortierregel": r.regel_tour, "Zuordnung + Patching": r.patch_tour, "Referenz": ex.tour}[welche]
    st.plotly_chart(V.temperaturkurve(r.a, r.b, tour6), width="stretch", key="temperatur")
    art, text = ev.verdict_ruesten(s6, r.regel, r.patching, ex.wert, ex.bewiesen)
    getattr(st, art)(text)
    st.markdown("**Vorab gerechnet, 50 Aufträge, je 30 Beispiele:** wie weit über der kürzesten Reihenfolge?")
    reihe = [T.ruest_reihe(s_) for s_ in C.ZUSATZ_STUFEN]
    st.markdown("| Zusatzzeit bis | " + " | ".join(f"{s_} %" for s_ in C.ZUSATZ_STUFEN) + " |\n|---|" + "---|" * len(reihe)
                + "\n| Sortierregel (kennt die Zusatzzeit nicht) | " + " | ".join(f"{pz(x['regel'])} %" for x in reihe)
                + " |\n| Zuordnung + Patching (kennt sie) | " + " | ".join(f"{zahl(x['patching'], 2)} %" for x in reihe) + " |")
    k12 = [T.ruest_ohne_zusatz(m_) for m_ in (5, 8, 12)]
    st.markdown(
        "Der Vergleich ist **ungleich informiert**: Nur das Patching sieht die Zusatzzeiten. Und ohne Zusatzzeit trifft auch das "
        f"allgemeine Patching meist das Optimum (verfehlt in {k12[0]['patching_nicht_optimal']}, {k12[1]['patching_nicht_optimal']} und "
        f"{k12[2]['patching_nicht_optimal']} von je {k12[0]['m']} Beispielen mit 5, 8 und 12 Aufträgen). Der Vorzug der Sortierregel ist "
        "hier vor allem, dass sie das Optimum **ohne Löser** findet, kaum die Güte."
    )

st.markdown("---")

# --- Verfahren, Grenzen, Formeln --------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme hier | Was in Wirklichkeit dazukommt |
|---|---|
| Die Städte sind **erfunden**: ein versetztes Raster und ein zufälliges Straßennetz | Echte Netze haben Hauptstraßen, Sackgassen und gezielt gesetzte Einbahnstraßen |
| Kosten = **Länge** des kürzesten Wegs | Fahrzeiten, Stau, Maut |
| Keine **Abbiegeverbote** | Ein Weg kann länger werden, weil man nicht links abbiegen darf |
| Keine **Zeitfenster**, ein Fahrzeug, keine Ladegrenze | Tourenplanung ist meist ein Problem mit vielen solchen Bedingungen |
| Am Ofen kostet ein Wechsel **nur das Heizen oder Kühlen** (sonst gilt die Sortierregel nicht) | Rüstzeiten hängen oft auch an Material, Farbe oder Werkzeug |
"""
)

with st.expander("🧭 Die Verfahren in einem Satz"):
    st.markdown(
        """
| Verfahren | Was es tut | Was es liefert |
|---|---|---|
| **Zuordnung** (ungarisches Verfahren) | jedem Ort billigst einen Nachfolger geben | untere Schranke, meist mehrere Teilkreise |
| **Patching, zwei größte Kreise** | immer die zwei Kreise mit den meisten Orten billigst verschmelzen | eine Rundreise |
| **Patching, billigstes Paar** | immer das Kreispaar verschmelzen, bei dem es am wenigsten kostet | eine Rundreise, nicht immer die kürzere |
| **Or-opt** | Stücke aus 1 bis 3 Orten verschieben, ohne sie umzudrehen, solange es kürzer wird | eine höchstens so lange Rundreise |
| **Nächster Nachbar** | immer zum nächsten unbesuchten Ort fahren | eine Rundreise, nur zum Vergleich |
| **Subtour-LP** | lineares Programm: jeder Ort einmal raus, einmal rein, jede Gruppe wird verlassen; Brüche erlaubt | untere Schranke |
| **Branch and Cut** | das LP lösen, Teilkreise verbieten, verzweigen, bis eine einzige Rundreise als kürzeste bewiesen ist | das Optimum, wenn die Zeit reicht |
| **Sortierregel** (nur Ofen) | nach Temperaturen paaren, Kreise über die billigsten Nachbartausche verbinden | die billigste Reihenfolge ohne Zusatzzeiten |
"""
    )

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    _unbewiesen = sum(not z_["bewiesen"] for z_ in T.alle_zeilen())
    st.markdown(
        f"""
**Annahmen.** Erfundene Städte mit 400 Kreuzungen, Straßenlängen aufgerundet auf ganze Zahlen. Gleich billige Zuordnungen werden mit
einer festen, ausgewürfelten Regel entschieden. Keine Beratung, nur Anschauung.

**Grenzen.** Die Aussagen gelten für die gemessenen Welten, Größen (bis 200 Orte in den vorab gerechneten Tabellen, bis {C.N_MAX} live) und
Verfahren. Stärkere Verfahren für das asymmetrische Rundreiseproblem (zum Beispiel verbessertes Patching oder Lin-Kernighan-Varianten)
wurden nicht verglichen. Karten ohne Beweis fehlen in den Mitteln ({_unbewiesen} von {zahl(len(T.alle_zeilen()))} der Messreihe); das
begünstigt leichte Karten. In der wilden Stadt bleiben bei „100 %“ wenige Straßen zweibahnig, weil sonst ein Ort abgehängt wäre.

**Bekannte Probleme.** Der Löser rechnet live höchstens {zahl(C.ZEITLIMIT_HAUPT)} Sekunden (im Vergleich {zahl(C.ZEITLIMIT_VERGLEICH)} je Welt).
Bei 25 bis 50 % Einbahnstraßen und 50 Orten reicht das oft nicht: In einer Stichprobe blieb dort mehr als jede vierte Karte ohne Beweis.
Die App sagt das dann; weniger Orte helfen. Ob der Beweis zustande kommt, hängt auch am Rechner. Gibt es mehrere gleich lange Rundreisen, kann
je nach Rechner eine andere angezeigt werden.
"""
    )

with st.expander("📐 Mathematische Formulierung"):
    st.markdown("**Gegeben** sind $n$ Orte und für jedes Paar die Länge $d_{ij}$ von $i$ nach $j$, im Allgemeinen $d_{ij} \\ne d_{ji}$. "
                "**Gesucht** ist die kürzeste Rundreise.")
    st.markdown(
        """
| Symbol | Bedeutung |
|---|---|
| $x_{ij}$ | 1, wenn auf Ort $i$ direkt Ort $j$ folgt, sonst 0 |
| $s(i)$ | Nachfolger von Ort $i$ |
| $Z$, $L$, $O$ | Länge der billigsten Zuordnung, der geflickten Tour, der kürzesten Rundreise |
| $\\Delta_k$ | Aufschlag der $k$-ten Verschmelzung |
"""
    )
    st.markdown("**Rundreise als ganzzahliges Programm** (alle $x_{ij} \\in \\{0, 1\\}$, $i \\ne j$):")
    st.markdown(r"$$\min \sum_{i \ne j} d_{ij}\, x_{ij}$$")
    st.markdown(r"$$\sum_{j \ne i} x_{ij} = 1 \quad \text{für jeden Ort } i \qquad \text{(ein Ausgang)}$$")
    st.markdown(r"$$\sum_{i \ne j} x_{ij} = 1 \quad \text{für jeden Ort } j \qquad \text{(ein Eingang)}$$")
    st.markdown(r"$$\sum_{i \in S} \sum_{j \in S,\, j \ne i} x_{ij} \le |S| - 1 \quad \text{für jede Menge } S \text{ mit } 2 \le |S| \le n - 1$$")
    st.markdown("Ohne die letzte Zeile bleibt die **Zuordnung** (Wert $Z$). Mit allen Zeilen, aber $0 \\le x_{ij} \\le 1$, entsteht das "
                "**Subtour-LP**. Es gilt $Z \\le$ LP-Wert $\\le O \\le L$. Ohne Einbahnstraßen ($d_{ij} = d_{ji}$) rechnet der Löser mit "
                "ungerichteten Kanten.")
    st.markdown("**Patching.** Liegen $a$ und $b$ in verschiedenen Kreisen, werden die Nachfolger getauscht ($a \\to s(b)$, $b \\to s(a)$). "
                "Das verschmilzt die Kreise und kostet")
    st.markdown(r"$$\Delta(a, b) = d_{a\,s(b)} + d_{b\,s(a)} - d_{a\,s(a)} - d_{b\,s(b)}$$")
    st.markdown("Der erste Aufschlag ist nie negativ, denn die Zuordnung war die billigste. Nach allen Verschmelzungen gilt $L = Z + \\sum_k \\Delta_k$, also")
    st.markdown(r"$$\frac{L - O}{O} = \frac{\sum_k \Delta_k}{O} - \frac{O - Z}{O}$$")
    st.markdown("**Ofen.** Auftrag $i$ beginnt bei $a_i$ und endet bei $b_i$; Wechselkosten:")
    st.markdown(rf"$$c_{{ij}} = {C.HEIZEN} \cdot \max(0,\, a_j - b_i) + {C.KUEHLEN} \cdot \max(0,\, b_i - a_j)$$")
    st.markdown(
        "**Literatur.** Das Flicken von Teilkreisen geht auf Ideen von R. M. Karp zurück. Für unabhängig gleichverteilte Kosten rückt "
        "die kürzeste Rundreise an die Zuordnung heran (Frieze und Sorkin, SICOMP 2007; das setzt unabhängige Zahlen voraus und sagt "
        "nichts über Straßennetze). Die Sortierregel folgt dem Vorbild von Gilmore und Gomory (Operations Research 12, 1964); sie ist "
        "hier nachgebaut und gegen vollständige Rechnung geprüft, nicht am Originalaufsatz."
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Rundreise: Start, Schranke, Beweis, Einbahn](https://sebastianhanisch.net/konzepte-rundreise.html)."
)
