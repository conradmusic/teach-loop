"""Konstruierte Fehlerfälle für die Strukturprüfungen. Aufruf: python3 -m unittest discover -s tests"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from oo_formatcheck.modell import Zeile  # noqa: E402
from oo_formatcheck.pruefen import pruefen  # noqa: E402


def baum(eintraege):
    """(ebene, text[, bilder]) -> Zeilen mit Pfad und Nummer."""
    zeilen = []
    pfad = []
    for nr, eintrag in enumerate(eintraege, start=1):
        ebene, text = eintrag[0], eintrag[1]
        bilder = tuple(eintrag[2:]) if len(eintrag) > 2 else ()
        del pfad[ebene - 1 :]
        zeilen.append(Zeile(text=text, ebene=ebene, pfad=tuple(pfad), nr=nr, bilder=bilder))
        pfad.append(text)
    return zeilen


def finde(zeilen, art):
    return [b for b in pruefen(zeilen).befunde if b.pruefung == art]


GRAFIK = ("x", "bsp.png")
AUDIO = ("y", "bsp.m4a")


class Beispielreihenfolge(unittest.TestCase):
    def test_hoerbeispiel_vor_grafik_wird_gemeldet(self):
        z = baum([(1, "Kapitel"), (2, "Beispiel A"), (3, "", *AUDIO), (3, "", *GRAFIK)])
        funde = finde(z, "beispiel_reihenfolge")
        self.assertEqual(len(funde), 1)
        self.assertIn("audio example before graphic", funde[0].hinweis)

    def test_richtige_reihenfolge_ohne_hinweis(self):
        z = baum([(1, "K"), (2, "Beispiel A"), (3, "", *GRAFIK), (3, "Hörbeispiel T. 1", *AUDIO), (3, "T. 1–2: x")])
        self.assertEqual(finde(z, "beispiel_reihenfolge"), [])

    def test_taktzeilen_vor_hoerbeispiel(self):
        z = baum([(1, "K"), (2, "B"), (3, "", *GRAFIK), (3, "T. 1–2: x"), (3, "Hörbeispiel", *AUDIO)])
        self.assertEqual(len(finde(z, "beispiel_reihenfolge")), 1)

    def test_geschwister_mit_anderer_ebene(self):
        z = baum([
            (1, "K"),
            (2, "Beispiel 1"), (3, "", *GRAFIK), (3, "Hörbeispiel", *AUDIO), (3, "T. 1: a"),
            (2, "Beispiel 2"), (3, "", *GRAFIK), (4, "Hörbeispiel", *AUDIO), (3, "T. 1: a"),
            (2, "Beispiel 3"), (3, "", *GRAFIK), (3, "Hörbeispiel", *AUDIO), (3, "T. 1: a"),
        ])
        funde = finde(z, "beispiel_reihenfolge")
        self.assertEqual([f.text for f in funde], ["Beispiel 2"])

    def test_taktzeilen_schreibweise(self):
        z = baum([
            (1, "K"),
            (2, "Beispiel 1"), (3, "", *GRAFIK), (3, "T. 1–2: a"), (3, "T. 3–4: b"),
            (2, "Beispiel 2"), (3, "", *GRAFIK), (3, "Takt 1–2 a"),
            (2, "Beispiel 3"), (3, "", *GRAFIK), (3, "T. 1: a"),
        ])
        funde = finde(z, "beispiel_reihenfolge")
        self.assertEqual([f.text for f in funde], ["Beispiel 2"])


class Ueberschriften(unittest.TestCase):
    def test_ganzer_satz_als_ueberschrift(self):
        z = baum([(1, "K"), (2, "Die Periode endet auf der Dominante, weil sie offen bleibt."), (3, "Detail")])
        self.assertEqual(len(finde(z, "ueberschrift_satz")), 1)

    def test_kurze_ueberschrift_ok(self):
        z = baum([(1, "K"), (2, "Periodenform: Komma und Punkt"), (3, "Detail")])
        self.assertEqual(finde(z, "ueberschrift_satz"), [])

    def test_einleitung_mit_doppelpunkt_ok(self):
        z = baum([(1, "K"), (2, "In der fünften Art mischen wir alle bisherigen Arten frei und ohne Regel:"), (3, "a")])
        self.assertEqual(finde(z, "ueberschrift_satz"), [])

    def test_ohne_unterpunkte_keine_ueberschrift(self):
        z = baum([(1, "K"), (2, "Ein ganzer Satz am Ende einer Zeile, ohne Kinder, mit Punkt.")])
        self.assertEqual(finde(z, "ueberschrift_satz"), [])


class SatzNebenListe(unittest.TestCase):
    LISTE = [(5, "V7/II: A7 → Dm7"), (5, "V7/III: B7 → Em7"), (5, "V7/IV: C7 → Fmaj7")]

    def test_satz_vor_liste(self):
        z = baum([(1, "K"), (2, "Ü"), (4, "IIm7b5 vor Moll-Zielen klassisch, in der Popmusik oft auch IIm7")] + [(4, t) for _, t in self.LISTE])
        self.assertEqual(len(finde(z, "satz_vor_liste")), 1)

    def test_satz_mit_label_ist_gewollt(self):
        z = baum([(1, "K"), (2, "Ü"), (4, "Zum Vergleich: V7/I = G7 ist die Hauptdominante, keine Sekundärdominante")] + [(4, t) for _, t in self.LISTE])
        self.assertEqual(finde(z, "satz_vor_liste"), [])

    def test_satz_als_ueberschrift_der_liste_ok(self):
        z = baum([(1, "K"), (2, "Ü"), (3, "IIm7b5 vor Moll-Zielen klassisch, in der Popmusik oft auch IIm7")] + [(4, t) for _, t in self.LISTE])
        self.assertEqual(finde(z, "satz_vor_liste"), [])


class Semikolon(unittest.TestCase):
    def test_reihe_in_einer_zeile(self):
        z = baum([(1, "K"), (2, "Vordersatz öffnet den Gedanken; Nachsatz schließt ihn ab; Kadenz bringt den Schluss")])
        self.assertEqual(len(finde(z, "satz_semikolon")), 1)

    def test_ein_semikolon_ok(self):
        z = baum([(1, "K"), (2, "Vordersatz öffnet den Gedanken; Nachsatz schließt ihn ab")])
        self.assertEqual(finde(z, "satz_semikolon"), [])


if __name__ == "__main__":
    unittest.main()
