# Einbahnstraßen – die Rundreise, wenn hin und zurück verschieden lang sind

**[→ Demo live ausprobieren](https://sebastianhanisch-einbahn-rundreise-demo.streamlit.app/)**

Interaktive Konzept-Demo zum **asymmetrischen Rundreiseproblem** (asymmetric traveling salesman problem): Eine Rundreise besucht jeden Ort genau einmal und kehrt zurück, und mit Einbahnstraßen ist der Weg von A nach B oft anders lang als der von B nach A.

**Sind hin und zurück verschieden lang, kann man erst eine leichtere Aufgabe lösen (jeder Ort bekommt einen Nachfolger) und die entstehenden Teilkreise zu einer Rundreise flicken.** In einer erfundenen Rasterstadt mit 50 Orten, in der jede Straße eine Einbahnstraße mit ausgewürfelter Richtung ist, wird diese Rundreise im Mittel nur 4,0 % länger als die kürzeste, ohne Einbahnstraßen rund 12 %. An den Einbahnstraßen allein liegt das aber nicht: Wechseln sich ihre Richtungen regelmäßig ab, sind es rund 10 %.

(Mittel über je 100 Städte; geflickt ohne Nachbessern, immer die zwei größten Kreise zuerst. Auch mit der Regel „das billigste Paar zuerst“ oder mit Nachbessern sind abwechselnde Richtungen schlechter als ausgewürfelte: 6,8 gegen 3,5 % bzw. 5,9 gegen 2,1 %.)

## Warum dieses Problem

Auslieferung in einer Innenstadt, ein Kehrfahrzeug, eine Maschine, deren Umrüstzeit von der Reihenfolge abhängt: Überall ist „hin“ nicht „zurück“. Viele bekannte Verfahren für die Rundreise setzen gleiche Wege in beide Richtungen voraus. Hier sieht man, was an ihre Stelle tritt, und wie gut es ist.

## Modell

- **Rasterstadt:** 20 × 20 Kreuzungen, leicht versetzt, 760 Straßen. **Wilde Stadt:** 400 zufällige Kreuzungen, verbunden als Gabriel-Graph. Beide sind erfunden.
- **Anteil Einbahnstraßen** 0 bis 100 %: Straßen werden in zufälliger Reihenfolge zur Einbahnstraße, Richtung per Münzwurf. Würde dadurch ein Ort abgehängt, zählt die andere Richtung; geht beides nicht (etwa bei einer Sackgasse oder der einzigen Verbindung zweier Stadtteile), bleibt die Straße zweibahnig.
- **Abwechselnde Richtungen:** dasselbe Raster, alle Straßen Einbahn, Richtung je Zeile und Spalte abwechselnd.
- **Zufallsmatrix:** ohne Karte, jede Entfernung eine eigene Zufallszahl von 1 bis 1 000 000, hin und zurück unabhängig. Variante „mit Wurzel“: dieselben Zahlen, davon die Wurzel.
- **Abstand** zwischen zwei Orten, ganzzahlig: in den Städten der kürzeste Weg in Fahrtrichtung; in der Zufallsmatrix (auch mit Wurzel) der Tabelleneintrag selbst, auch wenn ein Umweg über andere Orte kürzer wäre. Die Variante „kürzeste Wege“ nimmt in dieser Tabelle den kürzesten Weg.
- **Ofen:** Auftrag $i$ beginnt bei Temperatur $a_i$ und endet bei $b_i$. Der Wechsel kostet 2 je Grad Heizen und 1 je Grad Kühlen, dazu wahlweise eine unabhängige Zusatzzeit je Wechsel.

Die Formeln stehen in der App im Abschnitt „📐 Mathematische Formulierung“.

## Methodik

| Verfahren | Was es tut | Was es liefert |
|---|---|---|
| **Zuordnung** (ungarisches Verfahren) | jedem Ort billigst einen Nachfolger geben | untere Schranke, meist mehrere Teilkreise |
| **Patching** (Flicken) | zwei Teilkreise durch Tausch zweier Nachfolger verschmelzen, billigster Tausch; Reihenfolge: die zwei größten Kreise oder das billigste Paar | eine Rundreise |
| **Or-opt** | Stücke aus 1 bis 3 Orten verschieben, ohne sie umzudrehen | eine höchstens so lange Rundreise |
| **Nächster Nachbar** (10 Startorte) + Or-opt | Vergleichsverfahren ohne Zuordnung | eine Rundreise |
| **Subtour-LP**, **Branch and Cut** | lineares Programm mit nachgeladenen Subtour-Bedingungen, dann ganzzahlig (HiGHS) | untere Schranke bzw. die kürzeste Rundreise mit Beweis |
| **Sortierregel** (nur Ofen) | nach Temperaturen paaren, Kreise über die billigsten Nachbartausche verbinden | die billigste Reihenfolge, wenn ein Wechsel nur das Heizen oder Kühlen von der End- zur Starttemperatur kostet |

Die Entscheidungskriterien für Kernbotschaft und Voreinstellungen stehen im Kopf von `tools/ebr_make_tables.py` und sind dort als vor dem Lauf festgelegt vermerkt. Gemessen wird mit Zufalls-Seeds ab 100000, die Voreinstellungen stammen aus den Seeds 1 bis 100. Gibt es mehrere gleich billige Zuordnungen, entscheidet eine feste, ausgewürfelte Regel.

## Befunde (gemessen, keine Behauptungen)

Alle Lücken in Prozent der kürzesten Rundreise (Optimum). Karten, bei denen der Löser den Beweis in 60 Sekunden nicht fertig hatte, zählen nicht (6 von 3 635); das begünstigt leichte Karten.

### 1. Alle Welten bei 50 Orten

| Welt (50 Orte) | Karten | Zuordnung unter | Teilkreise | Patching, größte | Patching, billigstes | größte + Or-opt | billigstes + Or-opt | nächster Nachbar + Or-opt |
|---|---|---|---|---|---|---|---|---|
| Rasterstadt, 0 % | 100 | 19,3 | 23,0 | 12,4 | 16,3 | 5,0 | 8,7 | 5,1 |
| Rasterstadt, 25 % | 100 | 17,5 | 20,4 | 13,6 | 13,6 | 6,5 | 7,8 | 6,1 |
| Rasterstadt, 50 % | 100 | 15,2 | 17,2 | 10,4 | 10,5 | 5,1 | 6,2 | 6,5 |
| Rasterstadt, 75 % | 100 | 12,6 | 13,3 | 7,5 | 6,9 | 3,8 | 3,8 | 6,3 |
| Rasterstadt, 100 % | 100 | 8,1 | 9,5 | 4,0 | 3,5 | 2,1 | 1,9 | 6,4 |
| Wilde Stadt, 0 % | 100 | 21,6 | 22,8 | 11,1 | 15,3 | 4,1 | 7,1 | 4,7 |
| Wilde Stadt, 25 % | 99 | 18,7 | 19,5 | 11,6 | 12,6 | 5,5 | 7,1 | 6,3 |
| Wilde Stadt, 50 % | 100 | 15,6 | 16,6 | 10,5 | 9,9 | 5,2 | 5,9 | 6,3 |
| Wilde Stadt, 75 % | 100 | 12,4 | 12,2 | 6,7 | 5,3 | 3,6 | 2,9 | 6,0 |
| Wilde Stadt, 100 % | 100 | 8,7 | 8,9 | 3,4 | 2,9 | 1,6 | 1,3 | 6,0 |
| Abwechselnde Richtungen (100 %) | 100 | 8,5 | 14,2 | 9,8 | 6,8 | 5,9 | 5,0 | 6,2 |
| Zufallsmatrix | 100 | 1,8 | 3,4 | 7,8 | 7,5 | 7,4 | 6,8 | 50,8 |
| Zufallsmatrix mit Wurzel | 100 | 0,9 | 3,4 | 2,9 | 2,7 | 2,8 | 2,5 | 17,0 |
| Zufallsmatrix, kürzeste Wege | 100 | 0,7 | 3,5 | 1,3 | 1,2 | 1,1 | 1,1 | 10,7 |

Gepaart über dieselben Zufalls-Seeds:

| Vergleich (gleiche Zufalls-Seeds, Patching größte) | Unterschied in Prozentpunkten | erste Welt schlechter in |
|---|---|---|
| Rasterstadt, 0 % minus Rasterstadt, 100 % | 8,4 ± 0,6 | 93 von 100 |
| Abwechselnde Richtungen (100 %) minus Rasterstadt, 100 % | 5,8 ± 0,7 | 85 von 100 |
| Wilde Stadt, 0 % minus Wilde Stadt, 100 % | 7,7 ± 0,6 | 90 von 100 |

„Billigstes Paar“ ist nicht immer besser: Ohne Einbahnstraßen ist es deutlich schlechter als „zwei größte“ (16,3 gegen 12,4 % in der Rasterstadt), mit lauter Einbahnstraßen im Mittel etwas besser (3,5 gegen 4,0 %), dort liegt der Unterschied aber innerhalb von zwei Standardfehlern.

### 2. Die Schranke: ohne Einbahnstraßen schwach, mit ihnen viel näher

| Welt (50 Orte) | Zuordnung unter dem Optimum | Orte in Zweierkreisen | Subtour-LP unter dem Optimum (Mittel / größter Wert) |
|---|---|---|---|
| Rasterstadt, 0 % | 19,3 % | 77 % | 0,7 % / 2,4 % |
| Wilde Stadt, 0 % | 21,6 % | 74 % | 0,6 % / 4,0 % |
| Abwechselnde Richtungen (100 %) | 8,5 % | 29 % | 1,2 % / 4,5 % |
| Rasterstadt, 100 % | 8,1 % | 16 % | 0,3 % / 2,4 % |
| Wilde Stadt, 100 % | 8,7 % | 15 % | 0,2 % / 2,0 % |
| Zufallsmatrix | 1,8 % | 2 % | 0,5 % / 2,5 % |

Ohne Einbahnstraßen stecken die meisten Orte in Zweierkreisen: hin zum Nachbarn und gleich zurück ist erlaubt und billig. Mit Einbahnstraßen kostet der Rückweg einen Umweg.

### 3. Gute Schranke heißt nicht gutes Flicken

Auf der Zufallsmatrix liegt die Schranke näher als in der Stadt, geflickt wird aber in der Stadt besser. Es gilt genau: *geflickt über dem Optimum* = *Summe der Aufschläge* − *Zuordnung unter dem Optimum*. Eine mittlere Etappe ist das Optimum geteilt durch die Zahl der Orte.

| Mittel bei 50 Orten | Zufallsmatrix | Rasterstadt, 100 % | Wilde Stadt, 100 % | Zufallsmatrix mit Wurzel |
|---|---|---|---|---|
| Teilkreise | 3,4 | 9,5 | 8,9 | 3,4 |
| Aufschlag je Verschmelzung (mittlere Etappen) | 1,91 | 0,69 | 0,73 | 0,76 |
| Summe der Aufschläge | 9,6 % | 12,1 % | 12,1 % | 3,8 % |
| Zuordnung unter dem Optimum | 1,8 % | 8,1 % | 8,7 % | 0,9 % |
| Geflickt über dem Optimum | 7,8 % | 4,0 % | 3,4 % | 2,9 % |

Die Stadt hat mehr Teilkreise, aber jede Verschmelzung ist billig. Eine mögliche Erklärung: Bei gleichverteilten Zahlen ist die zweitbeste Möglichkeit meist viel teurer als die beste, in einer Stadt liegen viele Möglichkeiten fast gleichauf. Die Wurzelmatrix stellt das ohne jede Straße her und flickt gut. Das ist **ein** Test dieser Deutung, kein Beweis.

Je Karte (50 Orte, Zufallsmatrix gegen Rasterstadt 100 %, gleiche Zufalls-Seeds): In 56 von 100 Paaren hat die Zufallsmatrix die nähere Schranke und die Stadt die bessere Tour, in 35 gewinnt die Zufallsmatrix beides, in 7 die Stadt beides, in 2 sind die Touren gleich gut (gleich heißt: auf eine Nachkommastelle in Prozent). Die Rasterstadt flickt also in 63 von 100 Paaren besser als die Zufallsmatrix, die wilde Stadt in 68.

Nach Größe (Stadt mit per Münzwurf gerichteten Einbahnstraßen gegen Matrix aus unabhängigen, gleichverteilten Zahlen; in Klammern der Median und die Karten mit Beweis):

| Orte | Zufallsmatrix | Rasterstadt 100 % | Wilde Stadt 100 % |
|---|---|---|---|
| 10 | 5,1 % (Median 0,7; 100 von 100) | 2,2 % (Median 0,0; 100 von 100) | 1,9 % (Median 0,0; 100 von 100) |
| 20 | 7,5 % (Median 5,1; 100 von 100) | 3,7 % (Median 2,4; 100 von 100) | 2,8 % (Median 1,0; 100 von 100) |
| 30 | 7,4 % (Median 5,6; 100 von 100) | 4,8 % (Median 3,3; 100 von 100) | 3,3 % (Median 2,1; 100 von 100) |
| 50 | 7,8 % (Median 6,8; 100 von 100) | 4,0 % (Median 3,0; 100 von 100) | 3,4 % (Median 2,0; 100 von 100) |
| 100 | 6,7 % (Median 5,2; 30 von 30) | 2,9 % (Median 2,6; 30 von 30) | 2,4 % (Median 2,1; 30 von 30) |
| 200 | 9,2 % (Median 9,8; 15 von 15) | 1,9 % (Median 1,8; 13 von 15) | 1,7 % (Median 1,5; 12 von 15) |

**Gegenfall:** Bei abwechselnden Richtungen flickt es sich mit der Regel „zwei größte“ und ohne Nachbessern schlechter als auf der Zufallsmatrix (9,8 gegen 7,8 %). Mit der Regel „billigstes Paar“ liegen beide etwa gleichauf (6,8 gegen 7,5 %, der Unterschied liegt innerhalb von zwei Standardfehlern), mit Or-opt liegt die Stadt im Mittel vorn (5,9 gegen 7,4 %).

### 4. Gleich billige Zuordnungen: das Mittel hält, die einzelne Karte schwankt

Sechs verschiedene Entscheidungsregeln für Gleichstände, je Karte dieselbe Zuordnungslänge:

| Welt (50 Orte, 100 Karten) | Kreiszahl wechselt auf | Spanne je Karte (Mittel / größte) | Mittel je Variante |
|---|---|---|---|
| Rasterstadt, 100 % | 95 Karten | 1,1 / 8,5 Punkte | 4,0 bis 4,2 % |
| Wilde Stadt, 100 % | 98 Karten | 1,8 / 15,1 Punkte | 3,1 bis 3,4 % |
| Abwechselnde Richtungen (100 %) | 75 Karten | 1,9 / 9,6 Punkte | 9,7 bis 10,1 % |
| Rasterstadt, 0 % | 3 Karten | 4,7 / 14,8 Punkte | 12,3 bis 13,0 % |
| Wilde Stadt, 0 % | 6 Karten | 4,8 / 17,8 Punkte | 10,9 bis 11,8 % |
| Zufallsmatrix | 0 Karten | 0,0 / 0,0 Punkte | 7,8 bis 7,8 % |

### 5. Gegen den nächsten Nachbarn

| Welt (50 Orte) | Patching (größte) + Or-opt kürzer | gleich lang | nächster Nachbar + Or-opt kürzer |
|---|---|---|---|
| Rasterstadt, 0 % | 52 von 100 | 0 | 48 |
| Rasterstadt, 25 % | 48 von 100 | 0 | 52 |
| Rasterstadt, 50 % | 59 von 100 | 0 | 41 |
| Rasterstadt, 75 % | 68 von 100 | 1 | 31 |
| Rasterstadt, 100 % | 83 von 100 | 1 | 16 |
| Wilde Stadt, 0 % | 57 von 100 | 1 | 42 |
| Wilde Stadt, 25 % | 59 von 100 | 0 | 41 |
| Wilde Stadt, 50 % | 64 von 100 | 0 | 36 |
| Wilde Stadt, 75 % | 70 von 100 | 3 | 27 |
| Wilde Stadt, 100 % | 86 von 100 | 4 | 10 |
| Abwechselnde Richtungen (100 %) | 51 von 100 | 0 | 49 |
| Zufallsmatrix | 100 von 100 | 0 | 0 |

Deutlich vorn liegt das Flicken erst bei vielen ausgewürfelten Einbahnstraßen (und auf der Zufallsmatrix, wo der nächste Nachbar versagt).

### 6. Rüstreihenfolge: Wo die Voraussetzung gilt, reicht Sortieren

50 Aufträge, je 30 Beispiele:

| Zusatzzeit bis (in % des Temperaturbereichs) | 0 % | 1 % | 2 % | 5 % | 10 % | 20 % |
|---|---|---|---|---|---|---|
| Sortierregel, über dem Optimum | 0,0 % | 3,1 % | 6,2 % | 15,4 % | 29,0 % | 51,8 % |
| Zuordnung + Patching, über dem Optimum | 0,00 % | 0,05 % | 0,11 % | 0,14 % | 0,52 % | 0,46 % |
| Sortierregel länger als Patching in | 0 von 30 | 30 von 30 | 30 von 30 | 30 von 30 | 30 von 30 | 30 von 30 |

Der Vergleich ist ungleich informiert: Nur das Patching sieht die Zusatzzeit. Ohne Zusatzzeit verfehlt auch das allgemeine Patching das Optimum selten (0, 7 und 6 von je 500 Beispielen mit 5, 8 und 12 Aufträgen). Der Vorzug der Sortierregel ist, dass sie unter ihrer Voraussetzung das Optimum **ohne Löser** findet.

### 7. Auf der Zufallsmatrix wird die Rundreise kaum länger

| Orte | Karten | kürzeste Rundreise geteilt durch den größtmöglichen Eintrag |
|---|---|---|
| 10 | 100 | 1,56 ± 0,03 |
| 20 | 100 | 1,62 ± 0,03 |
| 30 | 100 | 1,61 ± 0,02 |
| 50 | 100 | 1,65 ± 0,02 |
| 100 | 30 | 1,63 ± 0,03 |
| 200 | 15 | 1,66 ± 0,03 |

Laut Literatur geht die billigste Zuordnung bei unabhängig gleichverteilten Kosten gegen π²/6 ≈ 1,64 größte Einträge (Aldous 2001), und der Abstand der kürzesten Rundreise zu ihr gegen null (Frieze und Sorkin, SIAM Journal on Computing 2007). Das setzt unabhängige Zahlen voraus und sagt nichts über Straßennetze.

## Befunde und Korrekturen

Gegenüber der Vormessung vor dem Bau hat sich geändert:

- **Abwechselnde Richtungen:** geflickt 9,8 % statt 11,5 % (Vormessung mit 30 Städten, jetzt 100). Die Kernbotschaft sagt deshalb „rund 10 %“ und nicht mehr, es seien wieder so viel wie ohne Einbahnstraßen.
- **Abwechselnd gegen Zufallsmatrix:** Der Gegenfall gilt nur ohne Nachbessern und mit der Regel „zwei größte“; sonst liegt die Stadt gleichauf oder vorn.
- **Wurzelmatrix:** Sie flickt ohne Nachbessern mit 2,9 % mindestens so gut wie beide Städte; nach Or-opt liegen die Städte vorn.
- **Gegen den nächsten Nachbarn** in der Rasterstadt mit 100 %: 83 von 100 Karten statt 90.
- **Subtour-LP:** größter Abstand zum Optimum über alle Welten bei 50 Orten 5,5 % (Vormessung: 4,1 %).
- **Sortierregel ohne Zusatzzeit:** das allgemeine Patching verfehlt das Optimum in 0, 7 und 6 von je 500 Beispielen (Vormessung: 0, 6, 9).

## Ehrliche Grenzen

- Die Städte sind erfunden. Echte Netze haben Hauptstraßen, Sackgassen, Abbiegeverbote und gezielt gesetzte Einbahnstraßen; Kosten sind hier Längen, keine Fahrzeiten.
- Stärkere Verfahren für das asymmetrische Rundreiseproblem (verbessertes Patching, Lin-Kernighan-Varianten) sind nicht verglichen.
- Die Mittel gelten für die gemessenen Welten und Größen. Bei 200 Orten sind es nur 15 Karten je Welt; in der Rasterstadt blieben davon 2, in der wilden Stadt 3 ohne Beweis.
- Live rechnet der Löser höchstens 5 Sekunden. Bei 25 bis 50 % Einbahnstraßen und 50 Orten blieb in einer Stichprobe mehr als jede vierte Karte ohne Beweis; die App sagt das dann.
- Die Sortierregel ist nach dem Vorbild von Gilmore und Gomory (Operations Research 12, 1964) nachgebaut und gegen vollständige Rechnung geprüft, nicht am Originalaufsatz.
- Das Flicken von Teilkreisen geht auf Ideen von R. M. Karp zurück; die Demo baut die einfache Fassung.

## Verifikation

- **Handrechnungen** auf Mini-Instanzen für jede Einheit (`tests/test_algorithm.py`): Zuordnung, Tausch, Flicken, Or-opt, Straßenrichtungen, Sortierregel.
- **Orakel** gegen die Definition (`tests/test_oracle_einbahn_rundreise.py`): Zuordnung gegen alle Permutationen; kürzeste Rundreise gegen alle Reihenfolgen und gegen dynamische Programmierung; Abstände gegen Floyd-Warshall auf allen 400 Kreuzungen; Sortierregel gegen dynamische Programmierung; Or-opt gegen alle Verschiebungen.
- **Zweites Verfahren** für eine Stichprobe: CP-SAT hat in 60 Sekunden 34 von 42 Optima bewiesen, alle 34 stimmen mit dem Löser der Demo überein (die übrigen 8 hat CP-SAT nicht fertig bewiesen).
- **Sortierregel** gegen dynamische Programmierung auf 2000 Instanzen mit vielen Gleichständen: keine Abweichung.
- **Eigenschaften und Ränder** (`tests/test_edge_cases.py`): 2 und 3 Orte, nur ein Teilkreis, Sackgassen, gleiche Temperaturen, kein Beweis.
- **Zahlen:** `tests/test_claims.py` prüft die Tabellen und die meisten Zahlen dieser README gegen die eingefrorenen Messreihen; `tools/ebr_make_tables.py --check` rechnet eine Stichprobe neu.
- **Oberfläche:** AppTest für Voreinstellung, jedes Preset, jede Ansicht und die Ränder der Regler.

Idee, Modell, Code und Erklärtexte sind KI-gestützt entstanden; geprüft wurde automatisiert und in Stichproben.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `ebr_stadt.py` | erfundene Städte, Einbahnstraßen, kürzeste Wege, Zufallsmatrizen |
| `ebr_zuordnung.py` | billigste Zuordnung (ungarisches Verfahren) |
| `ebr_patching.py` | Teilkreise flicken |
| `ebr_oropt.py` | Or-opt, nächster Nachbar, iterierte Suche für die Starttour |
| `ebr_exakt.py` | kürzeste Rundreise mit Beweis |
| `ebr_loeser.py`, `ebr_trennung.py` | Subtour-LP und Branch and Cut mit HiGHS |
| `ebr_ruesten.py` | Ofen: Sortierregel |
| `ebr_evaluation.py` | eine Welt durchrechnen, Verdikte |
| `ebr_tabellen.py`, `ebr_tabellen.json` | eingefrorene Messreihen und ihre Auswertung |
| `ebr_visualization.py` | Plotly-Abbildungen |
| `ebr_constants.py`, `ebr_presets.py`, `ebr_layout.py` | Regler, Presets, Permalink, fester Kopf |
| `ebr_basis.py`, `ebr_rng.py` | Punkte, Abstände, plattformfester Zufallsgenerator |
| `tools/ebr_make_tables.py` | erzeugt und prüft die Messreihen |
| `tests/` | siehe Verifikation |

## Bewusst nicht umgesetzt

- Die Zuordnung selbst und das ungarische Verfahren werden nicht erklärt; dafür gibt es eigene Demos (`hungarian-demo`, `zuordnung-vs-rundreise-demo`).
- 1-Baum-Schranken setzen gleiche Wege in beide Richtungen voraus und kommen hier nicht vor.
- Zeitfenster, mehrere Fahrzeuge, Abbiegeverbote.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Messreihen neu rechnen: `python tools/ebr_make_tables.py --lauf <block>`, dann `--bauen`; die Blöcke stehen im Skriptkopf.

Gebaut mit Streamlit, Plotly, NumPy und HiGHS.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Rundreise: Start, Schranke, Beweis, Einbahn](https://sebastianhanisch.net/konzepte-rundreise.html).
