"""--fundstellen: term hits in line text, notes, and figure names. The file is not changed."""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from oo_formatcheck.cli import main  # noqa: E402
from oo_formatcheck.fundstellen import suche  # noqa: E402
from oo_formatcheck.lesen import Eingabefehler  # noqa: E402
from oo_formatcheck.modell import Zeile  # noqa: E402

OUTLINE = """Course: Intro
\tWarm-up
\t\tListen and name the last chord.
\tCadences
\t\tThe authentic cadence goes V to I.
"""


def _datei(text: str = OUTLINE) -> Path:
    pfad = Path(tempfile.mkdtemp()) / "outline.txt"
    pfad.write_text(text, encoding="utf-8")
    return pfad


class FundstellenSuche(unittest.TestCase):
    def test_case_insensitive_word_start(self):
        zeilen = [
            Zeile(text="The cadence is open.", ebene=1, pfad=(), nr=1, zeile=1, suchtext="The cadence is open."),
            Zeile(text="Cadences close.", ebene=1, pfad=(), nr=2, zeile=2, suchtext="Cadences close."),
            Zeile(text="decadence is not a hit.", ebene=1, pfad=(), nr=3, zeile=3, suchtext="decadence is not a hit."),
        ]
        funde = suche(zeilen, ["cadence"])
        self.assertEqual([f.zeile for f in funde], [1, 2])
        self.assertTrue(all(f.quelle == "zeile" for f in funde))

    def test_note_and_figure_are_searched(self):
        zeile = Zeile(
            text="Example",
            ebene=2,
            pfad=("Course",),
            nr=1,
            notiz="See the cadence chart.",
            bilder=("cadence-chart.png",),
        )
        funde = suche([zeile], ["cadence"])
        self.assertEqual(sorted(f.quelle for f in funde), ["bild", "notiz"])

    def test_abschnitt_limits_the_search(self):
        zeilen = [
            Zeile(text="Course", ebene=1, pfad=(), nr=1, suchtext="Course"),
            Zeile(text="Warm-up", ebene=2, pfad=("Course",), nr=2, suchtext="Warm-up"),
            Zeile(text="cadence here", ebene=3, pfad=("Course", "Warm-up"), nr=3, suchtext="cadence here"),
            Zeile(text="Cadences", ebene=2, pfad=("Course",), nr=4, suchtext="Cadences"),
            Zeile(text="cadence there", ebene=3, pfad=("Course", "Cadences"), nr=5, suchtext="cadence there"),
        ]
        funde = suche(zeilen, ["cadence"], abschnitt="Warm-up")
        self.assertEqual([f.kontext for f in funde], ["cadence here"])

    def test_empty_term_is_an_input_error(self):
        with self.assertRaises(Eingabefehler):
            suche([], ["   "])
        with self.assertRaises(Eingabefehler):
            suche([], [])


class FundstellenCli(unittest.TestCase):
    def test_hit_exits_1_and_does_not_change_the_file(self):
        pfad = _datei()
        vorher = pfad.read_bytes()
        ausgabe = io.StringIO()
        with redirect_stdout(ausgabe):
            code = main([str(pfad), "--fundstellen", "cadence"])
        text = ausgabe.getvalue()
        self.assertEqual(code, 1)
        self.assertIn("Hits (", text)
        self.assertIn("cadence", text.lower())
        self.assertEqual(pfad.read_bytes(), vorher)

    def test_no_hit_exits_0(self):
        pfad = _datei()
        ausgabe = io.StringIO()
        with redirect_stdout(ausgabe):
            code = main([str(pfad), "--fundstellen", "modulation"])
        self.assertEqual(code, 0)
        self.assertIn("No hits.", ausgabe.getvalue())

    def test_json_names_term_and_source(self):
        pfad = _datei()
        ausgabe = io.StringIO()
        with redirect_stdout(ausgabe):
            code = main([str(pfad), "--fundstellen", "cadence", "--json"])
        self.assertEqual(code, 1)
        nutzlast = json.loads(ausgabe.getvalue())
        self.assertEqual(nutzlast["modus"], "fundstellen")
        self.assertGreaterEqual(nutzlast["anzahl"], 1)
        self.assertEqual(nutzlast["fundstellen"][0]["begriff"], "cadence")
        self.assertEqual(nutzlast["fundstellen"][0]["quelle"], "zeile")

    def test_missing_file_exits_2(self):
        fehler = io.StringIO()
        with redirect_stderr(fehler):
            code = main(["/tmp/teach-loop-no-such-outline.txt", "--fundstellen", "cadence"])
        self.assertEqual(code, 2)
        self.assertIn("File not found", fehler.getvalue())


if __name__ == "__main__":
    unittest.main()
