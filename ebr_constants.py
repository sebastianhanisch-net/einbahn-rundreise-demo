"""Konstanten: Welten, Regler-Grenzen, Rechenbudget, Farben und Presets."""

# ---------------------------------------------------------------- Welten
# Schlüssel der Welt (Generator), Anzeigename in der Auswahl
WELTEN = ("raster", "wild", "abwechselnd", "zufall")
WELT_NAMEN = {
    "raster": "Rasterstadt",
    "wild": "Wilde Stadt",
    "abwechselnd": "Abwechselnde Richtungen",
    "zufall": "Zufallsmatrix (ohne Karte)",
}
STAEDTE = ("raster", "wild", "abwechselnd")      # Welten mit Straßennetz
MIT_ANTEIL = ("raster", "wild")                  # nur hier wirkt der Regler „Anteil Einbahnstraßen“
SEITE = 20                                       # 20 x 20 = 400 Kreuzungen
KREUZUNGEN = SEITE * SEITE

DEFAULT_WELT = "raster"
P_MIN, P_MAX, P_SCHRITT, DEFAULT_P = 0, 100, 25, 100
N_MIN, N_MAX, DEFAULT_N = 8, 50, 50              # n = 50: Optimum live (Branch and Cut), O(n^2) = 2450 Variablen
SEED_MAX = 999999
DEFAULT_SEED = 92                                # nach der Regel in tools/ebr_make_tables.py gewählt

# ---------------------------------------------------------------- Rechenbudget je Klick (Sekunden Löserzeit)
# Zusammen höchstens 5 + 2 + 2 + 1 = 10 s Löserzeit, auch wenn ein Klick alle Rechnungen neu auslöst.
ZEITLIMIT_HAUPT = 5.0                            # die gewählte Welt (Ergebnis und Experimente 1 bis 3)
ZEITLIMIT_VERGLEICH = 2.0                        # je Welt in Experiment 4
ZEITLIMIT_RUESTEN = 1.0                          # Experiment 6
KICKS_START = 60                                 # Kicks der iterierten Suche für die Starttour des Lösers

# ---------------------------------------------------------------- Experiment 4: wählbare Welten (Schlüssel -> (Modell, Anteil, Name))
VERGLEICHSWELTEN = {
    "zufall": ("zufall", 0, "Zufallsmatrix"),
    "raster100": ("raster", 100, "Rasterstadt, lauter Einbahnstraßen"),
    "raster0": ("raster", 0, "Rasterstadt ohne Einbahnstraßen"),
    "wild100": ("wild", 100, "Wilde Stadt, lauter Einbahnstraßen"),
    "wild0": ("wild", 0, "Wilde Stadt ohne Einbahnstraßen"),
    "abwechselnd": ("abwechselnd", 100, "Abwechselnde Richtungen"),
}
DEFAULT_A, DEFAULT_B = "zufall", "raster100"

# ---------------------------------------------------------------- Experiment 6: Rüstreihenfolge
AUFTRAEGE_MIN, AUFTRAEGE_MAX, DEFAULT_AUFTRAEGE = 5, 30, 20
ZUSATZ_STUFEN = (0, 1, 2, 5, 10, 20)             # Zusatzzeit je Wechsel, höchstens so viel Prozent des Temperaturbereichs
DEFAULT_ZUSATZ = 0
DEFAULT_RUEST_SEED = 21                          # nach der Regel in tools/ebr_make_tables.py gewählt
TEMPERATUR_BEREICH = 1000
HEIZEN, KUEHLEN = 2, 1                           # Kosten je Grad

REGEL_NAMEN = {"groesste": "die zwei größten Kreise zuerst", "billigste": "das billigste Paar zuerst"}

# ---------------------------------------------------------------- Farben
FARBE_STRASSE = "rgba(140,140,140,0.40)"
FARBE_EINBAHN = "rgba(110,110,110,0.75)"
FARBE_ORT = "#2F6B65"
FARBE_TOUR = "#2F6B65"
FARBE_HIN = "#1f77b4"
FARBE_ZURUECK = "#d62728"
FARBE_NEU = "#d62728"
FARBE_OPT = "#222222"
FARBE_ZUORDNUNG = "#4c78a8"
FARBE_AUFSCHLAG = "#f58518"
FARBE_NULL = "#54a24b"
KREISFARBEN = (
    "#4c78a8", "#f58518", "#54a24b", "#e45756", "#72b7b2", "#b279a2", "#ff9da6", "#9d755d", "#bab0ac", "#eeca3b",
    "#1b9e77", "#d95f02", "#7570b3", "#e7298a", "#66a61e", "#e6ab02", "#a6761d", "#17becf", "#8c564b", "#7f7f7f",
)

# ---------------------------------------------------------------- Presets
PRESETS = {
    "Ohne Einbahnstraßen": {"welt": "raster", "p": 0, "n": 50, "seed": DEFAULT_SEED},
    "Lauter Einbahnstraßen": {"welt": "raster", "p": 100, "n": 50, "seed": DEFAULT_SEED},
    "Abwechselnd": {"welt": "abwechselnd", "p": 100, "n": 50, "seed": DEFAULT_SEED},
    "Zufallsmatrix": {"welt": "zufall", "p": 100, "n": 50, "seed": DEFAULT_SEED},
}
STANDARD_PRESET = "Lauter Einbahnstraßen"
PRESET_HELP = {
    "Ohne Einbahnstraßen": "Rasterstadt, jede Straße in beide Richtungen: hin und zurück sind gleich lang.",
    "Lauter Einbahnstraßen": "Rasterstadt, jede Straße ist eine Einbahnstraße mit ausgewürfelter Richtung. Die Voreinstellung.",
    "Abwechselnd": "Auch lauter Einbahnstraßen, aber die Richtung wechselt regelmäßig von Zeile zu Zeile und von Spalte zu Spalte.",
    "Zufallsmatrix": "Keine Stadt: jede Entfernung ist eine eigene Zufallszahl, hin und zurück unabhängig voneinander.",
}
