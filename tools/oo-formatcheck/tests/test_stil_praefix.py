"""stil_praefix: a numbering style that shows a bracket is reported, the file is not changed."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from oo_formatcheck.lesen import lade  # noqa: E402
from oo_formatcheck.modell import Zeile  # noqa: E402
from oo_formatcheck.pruefen import pruefen  # noqa: E402
from oo_formatcheck.stil import StilUmgebung, praefix_fuer  # noqa: E402

NS = "http://www.omnigroup.com/namespace/OmniOutliner/v5"


def _xml(level_style: str, row_style: str = "") -> str:
    return f"""<?xml version="1.0"?>
<outline xmlns="{NS}">
  <items>
    <style></style>
    <style>
      {level_style}
    </style>
    <item id="root" is-root="yes">
      <text><p><run><lit>Hidden root</lit></run></p></text>
    </item>
    <item id="course" parent-id="root">
      <text><p><run><lit>Course</lit></run></p></text>
    </item>
    <item id="warm" parent-id="course">
      <text><p><run><lit>Warm-up</lit></run></p></text>
      {row_style}
    </item>
  </items>
</outline>
"""


LETTERS = """
      <value key="heading-type">letters</value>
      <value key="heading-suffix">)</value>
      <value key="heading-lowercase">yes</value>
"""


def _lade(xml: str):
    pfad = Path(tempfile.mkdtemp()) / "contents.xml"
    pfad.write_text(xml, encoding="utf-8")
    vorher = pfad.read_bytes()
    dokument = lade(pfad)
    return dokument, pfad, vorher


class StilPraefix(unittest.TestCase):
    def test_level_style_with_bracket_is_reported(self):
        dokument, pfad, vorher = _lade(_xml(LETTERS))
        warm = next(z for z in dokument.zeilen if z.text == "Warm-up")
        self.assertEqual(warm.stil_praefix, "a)")
        funde = [b for b in pruefen(dokument.zeilen).befunde if b.pruefung == "stil_praefix"]
        self.assertEqual(len(funde), 1)
        self.assertEqual(funde[0].text, "Warm-up")
        self.assertIn("a)", funde[0].hinweis)
        self.assertIn("style", funde[0].hinweis.lower())
        self.assertEqual(pfad.read_bytes(), vorher)

    def test_style_without_bracket_is_silent(self):
        stil = '<value key="heading-type">letters</value>'
        dokument, _, _ = _lade(_xml(stil))
        self.assertTrue(all(z.stil_praefix is None for z in dokument.zeilen))
        self.assertEqual(
            [b for b in pruefen(dokument.zeilen).befunde if b.pruefung == "stil_praefix"],
            [],
        )

    def test_numbering_turned_off_is_silent(self):
        stil = """
      <value key="heading-type">none</value>
      <value key="heading-suffix">)</value>
"""
        dokument, _, _ = _lade(_xml(stil))
        self.assertTrue(all(z.stil_praefix is None for z in dokument.zeilen))

    def test_row_style_overrides_level_style(self):
        row = """
      <style>
        <value key="heading-type">none</value>
      </style>
"""
        dokument, _, _ = _lade(_xml(LETTERS, row))
        warm = next(z for z in dokument.zeilen if z.text == "Warm-up")
        self.assertIsNone(warm.stil_praefix)
        self.assertEqual(
            [b for b in pruefen(dokument.zeilen).befunde if b.pruefung == "stil_praefix"],
            [],
        )

    def test_named_style_ebene_and_level(self):
        umgebung = StilUmgebung()
        umgebung.ebenen[2] = {
            "heading-type": "decimal",
            "heading-suffix": ")",
        }
        self.assertEqual(praefix_fuer(umgebung, 2, {}), "1)")
        self.assertIsNone(praefix_fuer(umgebung, 1, {}))

    def test_finding_uses_the_prefix_stored_on_the_row(self):
        zeile = Zeile(
            text="Warm-up",
            ebene=2,
            pfad=("Course",),
            nr=1,
            stil_praefix="1)",
        )
        funde = pruefen([zeile]).befunde
        self.assertEqual([b.pruefung for b in funde], ["stil_praefix"])
        self.assertIn("1)", funde[0].hinweis)


if __name__ == "__main__":
    unittest.main()
