"""Markdown outlines use the same row model and the same checks."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from oo_formatcheck.cli import main  # noqa: E402
from oo_formatcheck.lesen import lade  # noqa: E402
from oo_formatcheck.markdown import lese_markdown  # noqa: E402
from oo_formatcheck.pruefen import pruefen  # noqa: E402

UMRISS = """# Course: Intro to Chord Progressions

## Warm-up

- Listen to the example
  - Name the last chord
    * Write it down

## Cadences

- a) Authentic cadence
- b) Plagal cadence
* The authentic cadence goes V to I.

### A nested heading

1. Count the beats

## This section explains in a full sentence why the tonic is the most important chord of the key.

- Tonic is home
"""

DEUTSCH = """# Kurs

- Erstens muss der Auftakt klar sein und zweitens darf der Schluss nicht zu schnell kommen.
"""


class MarkdownStruktur(unittest.TestCase):
    def test_headings_and_nested_lists(self):
        zeilen = lese_markdown(UMRISS)
        paare = [(z.ebene, z.text) for z in zeilen]
        self.assertEqual(
            paare[:6],
            [
                (1, "Course: Intro to Chord Progressions"),
                (2, "Warm-up"),
                (3, "Listen to the example"),
                (4, "Name the last chord"),
                (5, "Write it down"),
                (2, "Cadences"),
            ],
        )
        self.assertIn((3, "a) Authentic cadence"), paare)
        self.assertIn((3, "The authentic cadence goes V to I."), paare)
        self.assertIn((3, "A nested heading"), paare)
        self.assertIn((4, "Count the beats"), paare)
        self.assertTrue(all(not text.startswith("#") for _, text in paare))

    def test_extension_selects_markdown_not_indented_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            wurzel = Path(tmp)
            md = wurzel / "outline.md"
            txt = wurzel / "outline.txt"
            md.write_text("# Title\n\n- child\n", encoding="utf-8")
            txt.write_text("# Title\n\tchild\n", encoding="utf-8")
            markdown = lade(md)
            text = lade(txt)
        self.assertEqual(markdown.format, "markdown")
        self.assertEqual([(z.ebene, z.text) for z in markdown.zeilen], [(1, "Title"), (2, "child")])
        self.assertEqual(text.format, "text")
        self.assertTrue(text.zeilen[0].text.startswith("#"))

    def test_letter_prefix_and_sentence_heading(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = Path(tmp) / "module.md"
            pfad.write_text(UMRISS, encoding="utf-8")
            dokument = lade(pfad)
        funde = pruefen(dokument.zeilen).befunde
        prefix = [b for b in funde if b.pruefung == "buchstaben_prefix"]
        satz = [b for b in funde if b.pruefung == "ueberschrift_satz"]
        self.assertGreaterEqual(len(prefix), 1)
        self.assertEqual(prefix[0].text, "a) Authentic cadence")
        self.assertIn("letter prefix", prefix[0].hinweis.lower())
        self.assertEqual(len(satz), 1)
        self.assertIn("sentence", satz[0].hinweis.lower())

    def test_abschnitt_limits_to_markdown_heading(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = Path(tmp) / "module.md"
            pfad.write_text(UMRISS, encoding="utf-8")
            ausgabe = io.StringIO()
            with redirect_stdout(ausgabe):
                code = main([str(pfad), "--abschnitt", "Cadences"])
        text = ausgabe.getvalue()
        self.assertEqual(code, 1)
        self.assertIn("Section: Cadences", text)
        self.assertIn("Format: Markdown", text)
        self.assertIn("a) Authentic cadence", text)
        self.assertNotIn("tonic is the most important", text)

    def test_german_phrase_rules_still_match_markdown(self):
        zeilen = lese_markdown(DEUTSCH)
        funde = [b for b in pruefen(zeilen).befunde if b.pruefung == "satz_aufzaehlung"]
        self.assertEqual(len(funde), 1)
        self.assertIn("erstens", funde[0].hinweis)


if __name__ == "__main__":
    unittest.main()
