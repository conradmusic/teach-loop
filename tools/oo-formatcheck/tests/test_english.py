"""English user-facing text. Check ids stay unchanged."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from oo_formatcheck.cli import baue_parser, main  # noqa: E402
from oo_formatcheck.labels import CHECK_LABELS  # noqa: E402
from oo_formatcheck.modell import Zeile  # noqa: E402
from oo_formatcheck.pruefen import pruefen  # noqa: E402


def _zeile(text: str, ebene: int = 3) -> Zeile:
    return Zeile(text=text, ebene=ebene, pfad=("Course", "Section"), nr=1, zeile=1)


class EnglishHints(unittest.TestCase):
    def test_letter_prefix_id_and_english_hint(self):
        funde = [b for b in pruefen([_zeile("a) Authentic cadence")]).befunde if b.pruefung == "buchstaben_prefix"]
        self.assertEqual(len(funde), 1)
        self.assertIn("letter prefix", funde[0].hinweis.lower())
        self.assertNotIn("Buchstaben", funde[0].hinweis)

    def test_sentence_heading_id_and_english_hint(self):
        zeilen = [
            Zeile(text="Course", ebene=1, pfad=(), nr=1),
            Zeile(
                text="This section explains in a full sentence why the tonic is the most important chord of the key.",
                ebene=2,
                pfad=("Course",),
                nr=2,
            ),
            Zeile(text="Tonic is home", ebene=3, pfad=("Course", "heading"), nr=3),
        ]
        funde = [b for b in pruefen(zeilen).befunde if b.pruefung == "ueberschrift_satz"]
        self.assertEqual(len(funde), 1)
        self.assertIn("heading", funde[0].hinweis.lower())
        self.assertIn("sentence", funde[0].hinweis.lower())
        self.assertNotIn("Überschrift", funde[0].hinweis)

    def test_label_table_keeps_ids(self):
        self.assertEqual(
            set(CHECK_LABELS),
            {
                "buchstaben_prefix",
                "lose_klammer",
                "satz_aufzaehlung",
                "stil_praefix",
                "gleiche_bloecke",
                "beispiel_reihenfolge",
                "ueberschrift_satz",
                "satz_vor_liste",
                "satz_semikolon",
            },
        )
        self.assertEqual(CHECK_LABELS["gleiche_bloecke"], "Similar blocks")
        self.assertEqual(CHECK_LABELS["stil_praefix"], "Style prefix")
        for label in CHECK_LABELS.values():
            self.assertTrue(label.isascii(), label)

    def test_cli_help_is_english(self):
        hilfe = baue_parser().format_help()
        self.assertIn("Markdown", hilfe)
        self.assertIn("not changed", hilfe)
        self.assertIn("--abschnitt", hilfe)
        self.assertIn("SECTION", hilfe)
        self.assertNotIn("ABSCHNITT", hilfe)
        self.assertNotIn("Hinweise", hilfe)
        self.assertNotIn("eingerück", hilfe)

    def test_cli_report_uses_english_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = Path(tmp) / "outline.txt"
            pfad.write_text("Course\n\ta) Authentic cadence\n", encoding="utf-8")
            ausgabe = io.StringIO()
            with redirect_stdout(ausgabe):
                code = main([str(pfad)])
        text = ausgabe.getvalue()
        self.assertEqual(code, 1)
        self.assertIn("File:", text)
        self.assertIn("Letter prefix", text)
        self.assertIn("Hints (", text)
        self.assertNotIn("Buchstabenpräfix", text)
        self.assertNotIn("Hinweise", text)

    def test_missing_file_is_english(self):
        fehler = io.StringIO()
        with redirect_stderr(fehler):
            code = main(["/tmp/teach-loop-no-such-outline.md"])
        self.assertEqual(code, 2)
        self.assertIn("File not found", fehler.getvalue())
        self.assertNotIn("Datei nicht gefunden", fehler.getvalue())


if __name__ == "__main__":
    unittest.main()
