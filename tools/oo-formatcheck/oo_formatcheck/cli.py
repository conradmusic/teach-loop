"""Command line. Exit 0: no hints, 1: hints, 2: bad input."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from oo_formatcheck.fundstellen import Fundstelle, suche
from oo_formatcheck.labels import CHECK_LABELS as _LABEL
from oo_formatcheck.lesen import Eingabefehler, lade
from oo_formatcheck.modell import Befund, Pruefung, Ueberschrift
from oo_formatcheck.pruefen import pruefen

_FORMAT_NAME = {
    "ooutline": "OmniOutliner (.ooutline)",
    "contents.xml": "contents.xml",
    "opml": "OPML",
    "text": "indented text",
    "markdown": "Markdown",
}

_QUELLE = {"zeile": "line", "notiz": "note", "bild": "figure"}


def baue_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="oo_formatcheck",
        description=(
            "Reads a course outline and prints proofreading hints. "
            "The file is not changed."
        ),
        epilog=(
            "Format-check exit codes: 0 no hints, 1 hints, 2 bad input. "
            "Level-2 headings are listed and are not hints. "
            "Term search: 0 nothing found, 1 at least one hit, 2 bad input. "
            "The file is never changed."
        ),
    )
    parser.add_argument(
        "datei",
        metavar="FILE",
        help="Path to .ooutline, contents.xml, OPML, indented text, or Markdown (.md)",
    )
    parser.add_argument(
        "--abschnitt",
        metavar="SECTION",
        help=(
            "Check only this section. A fragment of the title is enough, including "
            "another text column or the note. Case does not matter. "
            "Direct children are then listed. Works for Markdown headings too."
        ),
    )
    parser.add_argument(
        "--abschnitt-id",
        metavar="ID",
        help="Only the row with this OmniOutliner id and its children.",
    )
    parser.add_argument(
        "--fundstellen",
        nargs="+",
        metavar="TERM",
        help=(
            "Instead of the format check, list every hit for these terms: "
            "line text, notes, and figure captions. Case does not matter; "
            "the term may match the start of a word."
        ),
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the result as JSON on standard output",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    _utf8(sys.stdout)
    _utf8(sys.stderr)
    parser = baue_parser()
    args = parser.parse_args(argv)
    try:
        dokument = lade(Path(args.datei))
        if args.fundstellen:
            funde = suche(
                dokument.zeilen, args.fundstellen, args.abschnitt, args.abschnitt_id
            )
        else:
            ergebnis = pruefen(dokument.zeilen, args.abschnitt, args.abschnitt_id)
            funde = None
    except Eingabefehler as fehler:
        print(str(fehler), file=sys.stderr)
        return 2
    if funde is not None:
        nutzlast = _fund_nutzlast(
            args.datei,
            dokument.format,
            args.abschnitt,
            args.abschnitt_id,
            args.fundstellen,
            funde,
        )
        if args.json:
            json.dump(nutzlast, sys.stdout, ensure_ascii=False, indent=2)
            sys.stdout.write("\n")
        else:
            sys.stdout.write(formatiere_fundstellen(nutzlast, funde))
        return 1 if funde else 0
    nutzlast = _nutzlast(
        args.datei, dokument.format, args.abschnitt, args.abschnitt_id, ergebnis
    )
    if args.json:
        json.dump(nutzlast, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
    else:
        sys.stdout.write(formatiere(nutzlast, ergebnis))
    return 1 if ergebnis.befunde else 0


def formatiere(nutzlast: dict, ergebnis: Pruefung) -> str:
    zeilen = [
        f"File: {nutzlast['datei']}",
        f"Format: {_FORMAT_NAME.get(nutzlast['format'], nutzlast['format'])}",
    ]
    if nutzlast["abschnitt"]:
        zeilen.append(f"Section: {nutzlast['abschnitt']}")
    if nutzlast.get("abschnitt_id"):
        zeilen.append(f"Section ID: {nutzlast['abschnitt_id']}")
    if ergebnis.matched:
        zeilen.append(f"Matched blocks ({len(ergebnis.matched)}):")
        for kopf in ergebnis.matched:
            kennung = f"  {kopf.kennung}" if kopf.kennung else ""
            zeilen.append(f"  - {_ort(kopf.pfad, kopf.text)}{kennung}")
    zeilen.append(f"Level-2 headings ({len(ergebnis.ebene2)}):")
    if ergebnis.ebene2:
        for kopf in ergebnis.ebene2:
            zeilen.append(f"  - {_ort(kopf.pfad, kopf.text)}")
    else:
        zeilen.append("  (none)")
    zeilen.append(f"Hints ({len(ergebnis.befunde)}):")
    if not ergebnis.befunde:
        zeilen.append("  No hints.")
    else:
        for nummer, befund in enumerate(ergebnis.befunde, start=1):
            label = _LABEL.get(befund.pruefung, befund.pruefung)
            extra = f", line {befund.zeile}" if befund.zeile else ""
            zeilen.append(
                f"  {nummer}. {label}  level {befund.ebene}{extra}  {_ort(befund.pfad)}"
            )
            zeilen.append(f"     {befund.text}")
            zeilen.append(f"     {befund.hinweis}")
        zeilen.extend(_zusammenfassung(ergebnis.befunde))
    return "\n".join(zeilen) + "\n"


def _zusammenfassung(befunde: tuple[Befund, ...]) -> list[str]:
    """Repeated hints grouped by check, so a long list is easier to act on."""
    gruppen: dict[str, list[Befund]] = {}
    for befund in befunde:
        gruppen.setdefault(befund.pruefung, []).append(befund)
    zeilen = ["Summary:"]
    for pruefung, gruppe in gruppen.items():
        label = _LABEL.get(pruefung, pruefung)
        if pruefung == "stil_praefix":
            eltern = {befund.pfad for befund in gruppe}
            zeilen.append(
                f"  {label}: {len(gruppe)} rows under {len(eltern)} parents"
            )
        else:
            zeilen.append(f"  {label}: {len(gruppe)}")
    return zeilen


def formatiere_fundstellen(nutzlast: dict, funde: tuple[Fundstelle, ...]) -> str:
    zeilen = [
        f"File: {nutzlast['datei']}",
        f"Format: {_FORMAT_NAME.get(nutzlast['format'], nutzlast['format'])}",
    ]
    if nutzlast["abschnitt"]:
        zeilen.append(f"Section: {nutzlast['abschnitt']}")
    if nutzlast.get("abschnitt_id"):
        zeilen.append(f"Section ID: {nutzlast['abschnitt_id']}")
    zeilen.append("Terms: " + ", ".join(nutzlast["begriffe"]))
    zeilen.append(f"Hits ({len(funde)}):")
    if not funde:
        zeilen.append("  No hits.")
    else:
        for nummer, fund in enumerate(funde, start=1):
            quelle = _QUELLE.get(fund.quelle, fund.quelle)
            extra = f", line {fund.zeile}" if fund.zeile else ""
            kennung = f"  {fund.kennung}" if fund.kennung else ""
            zeilen.append(
                f"  {nummer}. {fund.begriff}  {quelle}  "
                f"level {fund.ebene}{extra}  {_ort(fund.pfad)}{kennung}"
            )
            zeilen.append(f"     {fund.kontext}")
    return "\n".join(zeilen) + "\n"


def _fund_nutzlast(
    datei: str,
    format_name: str,
    abschnitt: str | None,
    abschnitt_id: str | None,
    begriffe: list[str],
    funde: tuple[Fundstelle, ...],
) -> dict:
    return {
        "version": 1,
        "modus": "fundstellen",
        "datei": datei,
        "format": format_name,
        "abschnitt": abschnitt,
        "abschnitt_id": abschnitt_id,
        "begriffe": begriffe,
        "fundstellen": [
            {
                "begriff": fund.begriff,
                "quelle": fund.quelle,
                "kontext": fund.kontext,
                "ebene": fund.ebene,
                "pfad": list(fund.pfad),
                "nr": fund.nr,
                "zeile": fund.zeile,
                "id": fund.kennung or None,
            }
            for fund in funde
        ],
        "anzahl": len(funde),
    }


def _nutzlast(
    datei: str,
    format_name: str,
    abschnitt: str | None,
    abschnitt_id: str | None,
    ergebnis: Pruefung,
) -> dict:
    return {
        "version": 1,
        "datei": datei,
        "format": format_name,
        "abschnitt": abschnitt,
        "abschnitt_id": abschnitt_id,
        "ebene2": [_ueberschrift(eintrag) for eintrag in ergebnis.ebene2],
        "matched": [_ueberschrift(eintrag) for eintrag in ergebnis.matched],
        "befunde": [_befund(eintrag) for eintrag in ergebnis.befunde],
        "anzahl": len(ergebnis.befunde),
    }


def _ueberschrift(eintrag: Ueberschrift) -> dict:
    return {
        "text": eintrag.text,
        "pfad": list(eintrag.pfad),
        "ebene": eintrag.ebene,
        "nr": eintrag.nr,
        "zeile": eintrag.zeile,
        "id": eintrag.kennung or None,
    }


def _befund(eintrag: Befund) -> dict:
    return {
        "pruefung": eintrag.pruefung,
        "hinweis": eintrag.hinweis,
        "text": eintrag.text,
        "ebene": eintrag.ebene,
        "pfad": list(eintrag.pfad),
        "nr": eintrag.nr,
        "zeile": eintrag.zeile,
        "id": eintrag.kennung or None,
    }


def _ort(pfad: tuple[str, ...], eigener: str | None = None) -> str:
    teile = list(pfad)
    if eigener:
        teile.append(eigener)
    return " › ".join(teile) if teile else "(start)"


def _utf8(strom: object) -> None:
    reconfigure = getattr(strom, "reconfigure", None)
    if reconfigure is None:
        return
    try:
        reconfigure(encoding="utf-8")
    except (OSError, ValueError):
        return


if __name__ == "__main__":
    raise SystemExit(main())
