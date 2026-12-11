"""Die kopierten Module der Linie „Rundreise“ rechnen noch wie ihre Vorlage (eingefrorene Ergebnisse in tests/eingefroren/).

Nur die Abschnitte der kopierten Module: Basis und Zufallsgenerator, Zuordnung, Trennung, Löser."""

import json
from pathlib import Path

import rr_kern_eingefroren as E

import ebr_basis
import ebr_loeser
import ebr_trennung
import ebr_zuordnung

ORDNER = Path(__file__).resolve().parent / "eingefroren"


def _soll(abschnitt):
    return json.loads(E.DATEI.read_text(encoding="utf-8"))[abschnitt]


def _ist(werte):
    return json.loads(json.dumps(werte))


def test_basis_und_zufallsgenerator():
    soll = json.loads((ORDNER / "rr_eingefroren.json").read_text(encoding="utf-8"))
    for familie in ebr_basis.FAMILIEN:
        orte = ebr_basis.punkte(familie, 12)
        d = ebr_basis.abstaende(orte)
        assert [list(p) for p in orte] == soll[familie]["orte"]
        assert ebr_basis.tourlaenge(d, list(range(12))) == soll[familie]["laenge_in_reihenfolge"]


def test_zuordnung():
    assert E.vergleiche(_soll("zuordnung"), _ist(E.abschnitt_zuordnung(ebr_basis, ebr_zuordnung))) == []


def test_trennung():
    assert E.vergleiche(_soll("trennung"), _ist(E.abschnitt_trennung(ebr_trennung))) == []


def test_loeser():
    assert E.vergleiche(_soll("loeser"), _ist(E.abschnitt_loeser(ebr_basis, ebr_loeser))) == []
