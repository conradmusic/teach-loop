"""Tests for the five original checks (letter prefix, loose bracket, sentence enumeration,
similar blocks) that had no test. Drop into tools/oo-formatcheck/tests/.
Run: python3 -m unittest discover -s tests"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from oo_formatcheck.modell import Zeile  # noqa: E402
from oo_formatcheck.pruefen import pruefen  # noqa: E402


def baum(eintraege):
    zeilen, pfad = [], []
    for nr, (ebene, text) in enumerate(eintraege, start=1):
        del pfad[ebene - 1:]
        zeilen.append(Zeile(text=text, ebene=ebene, pfad=tuple(pfad), nr=nr))
        pfad.append(text)
    return zeilen


def finde(eintraege, art):
    return [b for b in pruefen(baum(eintraege)).befunde if b.pruefung == art]


class Buchstabenpraefix(unittest.TestCase):
    def test_a_klammer_wird_gemeldet(self):
        self.assertEqual(len(finde([(1, "K"), (2, "T"), (3, "a) Erster Punkt")], "buchstaben_prefix")), 1)

    def test_runde_klammer_um_buchstaben_ok(self):
        self.assertEqual(finde([(1, "K"), (2, "T"), (3, "(a) Erster Punkt")], "buchstaben_prefix"), [])

    def test_wort_mit_klammer_ok(self):
        self.assertEqual(finde([(1, "K"), (2, "T"), (3, "Hallo) Welt")], "buchstaben_prefix"), [])


class LoseKlammer(unittest.TestCase):
    def test_zeile_beginnt_mit_klammer(self):
        self.assertEqual(len(finde([(1, "K"), (2, "T"), (3, ") Rest")], "lose_klammer")), 1)


class Satzaufzaehlung(unittest.TestCase):
    def test_a_b_c_in_einer_zeile(self):
        z = [(1, "K"), (2, "T"), (3, "Drei Dinge: a) Rhythmus b) Melodie c) Harmonie beachten")]
        self.assertEqual(len(finde(z, "satz_aufzaehlung")), 1)

    def test_erstens_zweitens_lange_zeile(self):
        z = [(1, "K"), (2, "T"), (3, "Erstens muss der Auftakt klar sein und zweitens darf der Schluss nicht zu schnell kommen.")]
        self.assertEqual(len(finde(z, "satz_aufzaehlung")), 1)

    def test_datum_ist_keine_nummerierung(self):
        z = [(1, "K"), (2, "T"), (3, "Am 1. Mai 2. Juni 3. Juli ist Unterricht")]
        self.assertEqual(finde(z, "satz_aufzaehlung"), [])

    def test_mit_zwei_unterpunkten_kein_hinweis(self):
        z = [(1, "K"), (2, "T"), (3, "a) Rhythmus b) Melodie c) Harmonie"), (4, "x"), (4, "y")]
        self.assertEqual(finde(z, "satz_aufzaehlung"), [])


class GleicheBloecke(unittest.TestCase):
    def test_andere_schachtelung_wird_gemeldet(self):
        z = [(1, "K"),
             (2, "Notenbeispiel Periode"), (3, "T. 1: a"), (3, "T. 2: b"),
             (2, "Notenbeispiel Satz"), (3, "T. 1: a"), (4, "T. 2: b")]
        self.assertGreaterEqual(len(finde(z, "gleiche_bloecke")), 1)

    def test_gleiche_schachtelung_ok(self):
        z = [(1, "K"),
             (2, "Notenbeispiel Periode"), (3, "T. 1: a"), (3, "T. 2: b"),
             (2, "Notenbeispiel Satz"), (3, "T. 1: a"), (3, "T. 2: b")]
        self.assertEqual(finde(z, "gleiche_bloecke"), [])

    def test_kurzes_erstes_wort_bildet_keine_gruppe(self):
        z = [(1, "K"), (2, "Der Anfang"), (3, "x"), (2, "Der Schluss"), (3, "y"), (4, "z")]
        self.assertEqual(finde(z, "gleiche_bloecke"), [])


if __name__ == "__main__":
    unittest.main()
