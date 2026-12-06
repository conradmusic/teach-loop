"""Kommandozeile. Exit 0: keine Hinweise, 1: Hinweise, 2: Eingabefehler."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from oo_formatcheck.fundstellen import Fundstelle, suche
from oo_formatcheck.lesen import Eingabefehler, lade
from oo_formatcheck.modell import Befund, Pruefung, Ueberschrift
from oo_formatcheck.pruefen import pruefen

_FORMAT_NAME = {
    "ooutline": "OmniOutliner (.ooutline)",
    "contents.xml": "contents.xml",
    "opml": "OPML",
    "text": "eingerückter Text",
}

_LABEL = {
    "buchstaben_prefix": "Buchstabenpräfix",
    "lose_klammer": "Lose Klammer",
    "satz_aufzaehlung": "Aufzählung im Satz",
    "stil_praefix": "Stil-Präfix",
    "gleiche_bloecke": "Gleichartige Blöcke",
    "beispiel_reihenfolge": "Beispiel: Reihenfolge/Format",
    "ueberschrift_satz": "Überschrift als Satz",
    "satz_vor_liste": "Satz neben Liste",
    "satz_semikolon": "Aufzählung mit Semikolon",
}

_QUELLE = {"zeile": "Zeile", "notiz": "Notiz", "bild": "Bild"}


def baue_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="oo_formatcheck",
        description=(
            "Liest ein OmniOutliner-Unterrichtsdokument und gibt Hinweise "
            "zum Korrekturlesen. Die Datei wird nicht verändert."
        ),
        epilog=(
            "Exit-Codes der Formatprüfung: 0 keine Hinweise, 1 Hinweise, 2 Eingabefehler. "
            "Ebene-2-Überschriften zählen dabei nicht als Hinweis. "
            "Fundstellen: 0 nichts gefunden, 1 mindestens eine Fundstelle, 2 Eingabefehler. "
            "Die Datei wird nie verändert."
        ),
    )
    parser.add_argument(
        "datei",
        help="Pfad zu .ooutline, contents.xml, OPML oder eingerücktem Text",
    )
    parser.add_argument(
        "--abschnitt",
        help=(
            "Nur diesen Abschnitt prüfen. Ein Teil des Titels genügt, auch in "
            "einer anderen Textspalte oder in der Notiz. Großschreibung ist egal. "
            "Aufgeführt werden dann die direkten Unterpunkte."
        ),
    )
    parser.add_argument(
        "--abschnitt-id",
        help="Nur die Zeile mit dieser OmniOutliner-ID und ihre Unterpunkte.",
    )
    parser.add_argument(
        "--fundstellen",
        nargs="+",
        metavar="BEGRIFF",
        help=(
            "Statt der Formatprüfung alle Fundstellen dieser Begriffe listen: "
            "Zeilentext, Notizen und Bildbeschriftungen. Großschreibung ist egal, "
            "der Begriff darf am Wortanfang stehen (entschleunig trifft entschleunigt)."
        ),
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Ergebnis als JSON auf der Standardausgabe",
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
        f"Datei: {nutzlast['datei']}",
        f"Format: {_FORMAT_NAME.get(nutzlast['format'], nutzlast['format'])}",
    ]
    if nutzlast["abschnitt"]:
        zeilen.append(f"Abschnitt: {nutzlast['abschnitt']}")
    if nutzlast.get("abschnitt_id"):
        zeilen.append(f"Abschnitt-ID: {nutzlast['abschnitt_id']}")
    zeilen.append(f"Ebene-2-Überschriften ({len(ergebnis.ebene2)}):")
    if ergebnis.ebene2:
        for kopf in ergebnis.ebene2:
            zeilen.append(f"  - {_ort(kopf.pfad, kopf.text)}")
    else:
        zeilen.append("  (keine)")
    zeilen.append(f"Hinweise ({len(ergebnis.befunde)}):")
    if not ergebnis.befunde:
        zeilen.append("  Keine Hinweise.")
    else:
        for nummer, befund in enumerate(ergebnis.befunde, start=1):
            label = _LABEL.get(befund.pruefung, befund.pruefung)
            extra = f", Zeile {befund.zeile}" if befund.zeile else ""
            zeilen.append(
                f"  {nummer}. {label}  Ebene {befund.ebene}{extra}  {_ort(befund.pfad)}"
            )
            zeilen.append(f"     {befund.text}")
            zeilen.append(f"     {befund.hinweis}")
    return "\n".join(zeilen) + "\n"


def formatiere_fundstellen(nutzlast: dict, funde: tuple[Fundstelle, ...]) -> str:
    zeilen = [
        f"Datei: {nutzlast['datei']}",
        f"Format: {_FORMAT_NAME.get(nutzlast['format'], nutzlast['format'])}",
    ]
    if nutzlast["abschnitt"]:
        zeilen.append(f"Abschnitt: {nutzlast['abschnitt']}")
    if nutzlast.get("abschnitt_id"):
        zeilen.append(f"Abschnitt-ID: {nutzlast['abschnitt_id']}")
    zeilen.append("Begriffe: " + ", ".join(nutzlast["begriffe"]))
    zeilen.append(f"Fundstellen ({len(funde)}):")
    if not funde:
        zeilen.append("  Keine Fundstellen.")
    else:
        for nummer, fund in enumerate(funde, start=1):
            quelle = _QUELLE.get(fund.quelle, fund.quelle)
            extra = f", Zeile {fund.zeile}" if fund.zeile else ""
            kennung = f"  {fund.kennung}" if fund.kennung else ""
            zeilen.append(
                f"  {nummer}. {fund.begriff}  {quelle}  "
                f"Ebene {fund.ebene}{extra}  {_ort(fund.pfad)}{kennung}"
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
    return " › ".join(teile) if teile else "(Anfang)"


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
