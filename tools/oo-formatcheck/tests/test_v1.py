"""v1.0 behaviour: matched blocks, child-count wording, grouped summary, no date remarks."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from oo_formatcheck.cli import main  # noqa: E402
from oo_formatcheck.modell import Zeile  # noqa: E402
from oo_formatcheck.pruefen import pruefen  # noqa: E402


def baum(eintraege):
    zeilen, pfad = [], []
    for nr, (ebene, text) in enumerate(eintraege, start=1):
        del pfad[ebene - 1 :]
        zeilen.append(Zeile(text=text, ebene=ebene, pfad=tuple(pfad), nr=nr, zeile=nr))
        pfad.append(text)
    return zeilen


class MatchedBlocks(unittest.TestCase):
    def test_loose_section_filter_lists_every_matched_block(self):
        zeilen = baum(
            [
                (1, "Course"),
                (2, "Cadences"),
                (3, "Authentic close"),
                (2, "Cadence review"),
                (3, "Plagal close"),
            ]
        )
        ergebnis = pruefen(zeilen, "Cadence")
        self.assertEqual(
            [kopf.text for kopf in ergebnis.matched],
            ["Cadences", "Cadence review"],
        )

    def test_cli_prints_matched_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = Path(tmp) / "outline.txt"
            pfad.write_text(
                "Course\n\tCadences\n\t\tAuthentic close\n\tCadence review\n\t\tPlagal close\n",
                encoding="utf-8",
            )
            ausgabe = io.StringIO()
            with redirect_stdout(ausgabe):
                main([str(pfad), "--abschnitt", "Cadence"])
        text = ausgabe.getvalue()
        self.assertIn("Matched blocks (2):", text)
        self.assertIn("Cadences", text)
        self.assertIn("Cadence review", text)


class GleicheBloeckeWording(unittest.TestCase):
    def test_child_count_is_not_called_a_level_difference(self):
        zeilen = baum(
            [
                (1, "Course"),
                (2, "Notenbeispiel Periode"),
                (3, "first child"),
                (3, "second child"),
                (2, "Notenbeispiel Satz"),
                (3, "first child"),
                (3, "second child"),
                (3, "third child"),
            ]
        )
        funde = [b for b in pruefen(zeilen).befunde if b.pruefung == "gleiche_bloecke"]
        self.assertEqual(len(funde), 1)
        self.assertIn("child rows", funde[0].hinweis)
        self.assertIn("child counts do not", funde[0].hinweis)
        self.assertNotIn("nesting levels from", funde[0].hinweis)

    def test_nested_same_depth_different_count(self):
        zeilen = baum(
            [
                (1, "Course"),
                (2, "Notenbeispiel Periode"),
                (3, "a"),
                (4, "detail"),
                (2, "Notenbeispiel Satz"),
                (3, "a"),
                (4, "detail"),
                (4, "detail 2"),
            ]
        )
        funde = [b for b in pruefen(zeilen).befunde if b.pruefung == "gleiche_bloecke"]
        self.assertEqual(len(funde), 1)
        self.assertEqual(funde[0].text, "Notenbeispiel Satz")
        self.assertIn("1 detail row at relative level 2", funde[0].hinweis)
        self.assertIn("2 detail rows at relative level 2", funde[0].hinweis)
        self.assertIn("child counts do not", funde[0].hinweis)
        self.assertNotIn("differs in nesting levels", funde[0].hinweis)

    def test_nesting_difference_still_names_levels(self):
        zeilen = baum(
            [
                (1, "Course"),
                (2, "Notenbeispiel Periode"),
                (3, "T. 1: a"),
                (3, "T. 2: b"),
                (2, "Notenbeispiel Satz"),
                (3, "T. 1: a"),
                (4, "T. 2: b"),
            ]
        )
        funde = [b for b in pruefen(zeilen).befunde if b.pruefung == "gleiche_bloecke"]
        self.assertGreaterEqual(len(funde), 1)
        self.assertIn("nesting levels", funde[0].hinweis)


class SummaryAndDates(unittest.TestCase):
    def test_repeated_hints_are_grouped(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = Path(tmp) / "outline.txt"
            pfad.write_text(
                "Course\n\tCadences\n\t\ta) Authentic cadence\n\t\tb) Plagal cadence\n",
                encoding="utf-8",
            )
            ausgabe = io.StringIO()
            with redirect_stdout(ausgabe):
                code = main([str(pfad)])
        text = ausgabe.getvalue()
        self.assertEqual(code, 1)
        self.assertIn("Summary:", text)
        self.assertIn("Letter prefix: 2", text)

    def test_check_messages_carry_no_project_date(self):
        zeilen = baum(
            [
                (1, "Course"),
                (2, "This section explains in a full sentence why the tonic matters."),
                (3, "Detail"),
            ]
        )
        funde = [b for b in pruefen(zeilen).befunde if b.pruefung == "ueberschrift_satz"]
        self.assertEqual(len(funde), 1)
        self.assertNotIn("Correction", funde[0].hinweis)
        self.assertNotIn("Dec", funde[0].hinweis)
        self.assertIn("short summarizing heading", funde[0].hinweis)


if __name__ == "__main__":
    unittest.main()
