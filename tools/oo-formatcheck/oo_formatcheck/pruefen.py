"""Checks. Each finding is a proofreading hint, not a correction.

The hint text is English. The patterns that look at teaching text stay
German (letter prefixes, erstens/zweitens, month names, and so on).
Check ids are unchanged.
"""

from __future__ import annotations

import re
from collections import Counter

from oo_formatcheck.lesen import Eingabefehler
from oo_formatcheck.struktur import struktur_befunde
from oo_formatcheck.modell import (
    Befund,
    Pruefung,
    Ueberschrift,
    Zeile,
    einzeilig,
    norm,
)

# Drei Glieder sind die Schwelle für eine Aufzählung mit Markern.
# Zwei Ordinalia oder eine Komma-und-Liste zählen erst ab 80 Zeichen.
_MINDEST = 3
_LANG = 80
_KOMMA_UND = re.compile(r"(?:,\s*[^,\n]+){3,}\s+und\s+")
_ERSTES_WORT = re.compile(r"^[\wÄÖÜäöüß-]{8,}", re.UNICODE)

_MONATE = (
    "januar|februar|märz|maerz|april|mai|juni|juli|august|september|"
    "oktober|november|dezember"
)
_ZAHL_PUNKT = re.compile(
    rf"(\d{{1,2}})\.(?=\s+(?!(?:{_MONATE})\b))",
    re.IGNORECASE,
)
_ZAHL_KLAMMER = re.compile(r"(\d{1,2})\)(?=\s+\S)")
_BUCHSTABE = re.compile(r"([A-Za-z])\)(?=\s+\S)")
_ORDINAL_WOERTER = (
    "erstens",
    "zweitens",
    "drittens",
    "viertens",
    "fünftens",
    "sechstens",
    "siebtens",
    "achtens",
    "neuntens",
    "zehntens",
)
_ORDINAL = re.compile(
    r"\b(" + "|".join(_ORDINAL_WOERTER + ("fuenftens",)) + r")\b",
    re.IGNORECASE,
)
_PRAEFIX = re.compile(r"^([A-Za-z])\)(?:\s|$)")

_SATZ_ENDE = (
    " Long list inside one sentence. Check whether each item should become "
    "its own outline row."
)


def pruefen(
    zeilen: list[Zeile] | tuple[Zeile, ...],
    abschnitt: str | None = None,
    abschnitt_id: str | None = None,
) -> Pruefung:
    alle = list(zeilen)
    kinder = _kinder_zahlen(alle)
    ausgewaehlt, koepfe, matched_rows = _auswahl(alle, abschnitt, abschnitt_id)
    ueberschriften = tuple(
        Ueberschrift(
            text=einzeilig(zeile.text),
            pfad=zeile.pfad,
            nr=zeile.nr,
            zeile=zeile.zeile,
            ebene=zeile.ebene,
            kennung=zeile.kennung,
        )
        for zeile in koepfe
    )
    befunde: list[Befund] = []
    for zeile in ausgewaehlt:
        if zeile.stil_praefix:
            befunde.append(
                _befund(
                    zeile,
                    "stil_praefix",
                    (
                        f"The level or row style shows \"{zeile.stil_praefix}\" "
                        "in front of this row. Unnecessary prefixes such as \"a)\" and \")\" "
                        "should be set to no numbering."
                    ),
                    einzeilig(zeile.text),
                )
            )
        for stueck in zeile.text.splitlines() or [zeile.text]:
            inhalt = stueck.strip()
            if not inhalt:
                continue
            for pruefung_id, hinweis in _pruefe_zeile(inhalt, kinder[zeile.nr]):
                befunde.append(_befund(zeile, pruefung_id, hinweis, inhalt))
    befunde.extend(_gleiche_bloecke(ausgewaehlt))
    befunde.extend(struktur_befunde(ausgewaehlt))
    matched = tuple(
        Ueberschrift(
            text=einzeilig(zeile.text),
            pfad=zeile.pfad,
            nr=zeile.nr,
            zeile=zeile.zeile,
            ebene=zeile.ebene,
            kennung=zeile.kennung,
        )
        for zeile in matched_rows
    )
    return Pruefung(ebene2=ueberschriften, befunde=tuple(befunde), matched=matched)


def _auswahl(
    zeilen: list[Zeile],
    abschnitt: str | None,
    abschnitt_id: str | None = None,
) -> tuple[list[Zeile], list[Zeile], list[Zeile]]:
    """Zeilen im Prüfbereich und die Überschriften der nächsten Ebene darunter.

    Ohne Filter sind die Überschriften die absolute Ebene 2. Mit Filter genügt
    ein Teil des Titels in irgendeiner Textspalte oder der Notiz. Eine Zeilen-ID
    trifft genau diese Zeile. Die aufgeführten Überschriften sind dann die
    direkten Kinder des Treffers. Der dritte Wert sind die getroffenen
    Abschnittsköpfe, damit ein loser Titelfilter sichtbar bleibt.
    """
    if abschnitt_id is not None:
        ziel_id = abschnitt_id.strip()
        if not ziel_id:
            raise Eingabefehler("The row id is empty.")
        spannen = _spannen_fuer(zeilen, lambda zeile: zeile.kennung == ziel_id)
        if not spannen:
            raise Eingabefehler(f"Row not found: {abschnitt_id}")
        ausgewaehlt, koepfe = _aus_spannen(zeilen, spannen)
        return ausgewaehlt, koepfe, [zeilen[start] for start, _ende in spannen]
    if abschnitt is None:
        return zeilen, [zeile for zeile in zeilen if zeile.ebene == 2], []
    ziel = norm(abschnitt)
    if not ziel:
        raise Eingabefehler("The section name is empty.")
    spannen = _spannen_fuer(zeilen, lambda zeile: _passt(zeile, ziel))
    if not spannen:
        raise Eingabefehler(f"Section not found: {abschnitt}")
    ausgewaehlt, koepfe = _aus_spannen(zeilen, spannen)
    return ausgewaehlt, koepfe, [zeilen[start] for start, _ende in spannen]


def _spannen_fuer(zeilen: list[Zeile], treffer) -> list[tuple[int, int]]:
    spannen: list[tuple[int, int]] = []
    for index, zeile in enumerate(zeilen):
        if not treffer(zeile):
            continue
        ende = index + 1
        while ende < len(zeilen) and zeilen[ende].ebene > zeile.ebene:
            ende += 1
        if any(start <= index < stop for start, stop in spannen):
            continue
        spannen.append((index, ende))
    return spannen


def _aus_spannen(
    zeilen: list[Zeile], spannen: list[tuple[int, int]]
) -> tuple[list[Zeile], list[Zeile]]:
    ausgewaehlt: list[Zeile] = []
    koepfe: list[Zeile] = []
    for start, ende in spannen:
        basis = zeilen[start].ebene
        ausgewaehlt.extend(zeilen[start:ende])
        koepfe.extend(zeile for zeile in zeilen[start:ende] if zeile.ebene == basis + 1)
    return ausgewaehlt, koepfe


def _passt(zeile: Zeile, ziel: str) -> bool:
    """Teiltreffer, groß/klein egal, über Gliederung, andere Textspalten und Notiz.

    „BK Kurzform Perioden- und Satzform“ trifft auch, wenn „BK“ selbst fehlt
    und die übrigen Wörter (ab vier Buchstaben) in der Zeile stehen.
    """
    heu = norm("\n".join(teil for teil in (zeile.suchtext, zeile.text) if teil))
    if ziel in heu:
        return True
    woerter = [wort for wort in ziel.split() if len(wort) >= 4]
    return len(woerter) >= 2 and all(wort in heu for wort in woerter)


def _befund(zeile: Zeile, pruefung_id: str, hinweis: str, text: str) -> Befund:
    return Befund(
        pruefung=pruefung_id,
        hinweis=hinweis,
        text=text,
        ebene=zeile.ebene,
        pfad=zeile.pfad,
        nr=zeile.nr,
        zeile=zeile.zeile,
        kennung=zeile.kennung,
    )


def _kinder_zahlen(zeilen: list[Zeile]) -> dict[int, int]:
    zahlen: dict[int, int] = {}
    for index, zeile in enumerate(zeilen):
        anzahl = 0
        for spaeter in zeilen[index + 1 :]:
            if spaeter.ebene <= zeile.ebene:
                break
            if spaeter.ebene == zeile.ebene + 1:
                anzahl += 1
        zahlen[zeile.nr] = anzahl
    return zahlen


def _pruefe_zeile(inhalt: str, kinder: int) -> list[tuple[str, str]]:
    funde: list[tuple[str, str]] = []
    praefix = _PRAEFIX.match(inhalt)
    if praefix:
        buchstabe = praefix.group(1)
        funde.append(
            (
                "buchstaben_prefix",
                f"Unnecessary letter prefix \"{buchstabe})\" at the start of the line. "
                "The outline already carries the list; the prefix is only "
                "a proofreading hint.",
            )
        )
    elif inhalt.startswith(")"):
        funde.append(
            (
                "lose_klammer",
                "Closing bracket \")\" at the start of the line. "
                "Check whether a sentence start is missing here.",
            )
        )
    if kinder <= 1:
        funde.extend(_satz_hinweise(inhalt))
    return funde


def _satz_hinweise(inhalt: str) -> list[tuple[str, str]]:
    hinweise: list[tuple[str, str]] = []
    if _buchstabenfolge(inhalt):
        hinweise.append(
            (
                "satz_aufzaehlung",
                "Letters a), b), c) appear inside one sentence." + _SATZ_ENDE,
            )
        )
    if _zahlenfolge(inhalt, _ZAHL_PUNKT):
        hinweise.append(
            (
                "satz_aufzaehlung",
                "Numbering 1. 2. 3. appears inside one sentence." + _SATZ_ENDE,
            )
        )
    if _zahlenfolge(inhalt, _ZAHL_KLAMMER):
        hinweise.append(
            (
                "satz_aufzaehlung",
                "Parenthesized numbering 1) 2) 3) appears inside one sentence." + _SATZ_ENDE,
            )
        )
    mindest_ordinal = 2 if len(inhalt) >= _LANG else _MINDEST
    if _ordinalfolge(inhalt, mindest_ordinal):
        hinweise.append(
            (
                "satz_aufzaehlung",
                "The words erstens, zweitens, drittens appear inside one sentence."
                + _SATZ_ENDE,
            )
        )
    if len(inhalt) >= _LANG and _KOMMA_UND.search(inhalt):
        hinweise.append(
            (
                "satz_aufzaehlung",
                "Long comma-and list inside one sentence." + _SATZ_ENDE,
            )
        )
    return hinweise


def _buchstabenfolge(inhalt: str) -> bool:
    treffer = [
        fund
        for fund in _BUCHSTABE.finditer(inhalt)
        if _davor_ist_trenner(inhalt, fund.start())
    ]
    werte = [ord(fund.group(1).casefold()) - ord("a") for fund in treffer]
    return _folge(werte, treffer, inhalt, start=0) is not None


def _zahlenfolge(inhalt: str, muster: re.Pattern[str]) -> bool:
    treffer = [
        fund
        for fund in muster.finditer(inhalt)
        if _davor_ist_trenner(inhalt, fund.start())
    ]
    werte = [int(fund.group(1)) for fund in treffer]
    return _folge(werte, treffer, inhalt, start=1) is not None


def _ordinalfolge(inhalt: str, mindest: int) -> bool:
    treffer = list(_ORDINAL.finditer(inhalt))
    werte = [_ordinal_index(fund.group(1)) for fund in treffer]
    return _folge(werte, treffer, inhalt, start=0, mindest=mindest) is not None


def _ordinal_index(wort: str) -> int:
    normal = wort.casefold()
    if normal == "fuenftens":
        normal = "fünftens"
    return _ORDINAL_WOERTER.index(normal)


def _folge(
    werte: list[int],
    treffer: list[re.Match[str]],
    inhalt: str,
    start: int,
    mindest: int = _MINDEST,
) -> list[re.Match[str]] | None:
    """Aufeinanderfolgende Werte ab ``start``, ohne Lücken zu überspringen."""
    for beginn, wert in enumerate(werte):
        if wert != start:
            continue
        indizes = [beginn]
        erwartet = start + 1
        for position in range(beginn + 1, len(werte)):
            if werte[position] == erwartet:
                indizes.append(position)
                erwartet += 1
            else:
                break
        if len(indizes) < mindest:
            continue
        auswahl = [treffer[index] for index in indizes]
        if _luecken_ok(inhalt, auswahl):
            return auswahl
    return None


def _luecken_ok(inhalt: str, treffer: list[re.Match[str]]) -> bool:
    """Zwischen zwei Markern muss ein kurzes Wort stehen, nicht nur „a) b) c)“."""
    for links, rechts in zip(treffer, treffer[1:]):
        luecke = inhalt[links.end() : rechts.start()]
        buchstaben = sum(1 for zeichen in luecke if zeichen.isalpha())
        if buchstaben < 3:
            return False
    return True


def _davor_ist_trenner(text: str, start: int) -> bool:
    """Marker nach Zeilenanfang oder Leerraum. Nicht nach „(“ und nicht in „Hallo)“."""
    if start == 0:
        return True
    zeichen = text[start - 1]
    return zeichen.isspace() or zeichen in ",;:"


def _gleiche_bloecke(zeilen: list[Zeile]) -> list[Befund]:
    """Geschwister mit demselben langen Leitwort sollen gleich aufgebaut sein."""
    gruppen: dict[tuple[tuple[str, ...], int, str], list[int]] = {}
    for index, zeile in enumerate(zeilen):
        wort = _leitwort(zeile.text)
        if not wort:
            continue
        schluessel = (zeile.pfad, zeile.ebene, wort)
        gruppen.setdefault(schluessel, []).append(index)
    befunde: list[Befund] = []
    for indizes in gruppen.values():
        if len(indizes) < 2:
            continue
        signaturen = [_signatur(zeilen, index) for index in indizes]
        vorbild = Counter(signaturen).most_common(1)[0][0]
        referenz = zeilen[indizes[signaturen.index(vorbild)]]
        for index, signatur in zip(indizes, signaturen):
            if signatur == vorbild:
                continue
            zeile = zeilen[index]
            befunde.append(
                _befund(
                    zeile,
                    "gleiche_bloecke",
                    _gleiche_hinweis(zeile, referenz, signatur, vorbild),
                    einzeilig(zeile.text),
                )
            )
    return befunde


def _gleiche_hinweis(
    zeile: Zeile, referenz: Zeile, signatur: tuple[int, ...], vorbild: tuple[int, ...]
) -> str:
    """Child count and nesting are named separately. Wording of children does not count."""
    if _tiefen(signatur) != _tiefen(vorbild):
        return (
            f"Similar example \"{einzeilig(zeile.text)}\" differs in nesting levels "
            f"from \"{einzeilig(referenz.text)}\". "
            "The wording of the child rows does not count."
        )
    if _zaehlung(signatur) != _zaehlung(vorbild):
        return (
            f"Similar example \"{einzeilig(zeile.text)}\" has {_zaehltext(signatur)}; "
            f"\"{einzeilig(referenz.text)}\" has {_zaehltext(vorbild)}. "
            "The nesting levels match; the child counts do not. "
            "The wording of the child rows does not count."
        )
    return (
        f"Similar example \"{einzeilig(zeile.text)}\" uses the same nesting levels "
        f"as \"{einzeilig(referenz.text)}\" in a different order. "
        "The wording of the child rows does not count."
    )


def _tiefen(signatur: tuple[int, ...]) -> tuple[int, frozenset[int]]:
    """Max relative depth and the set of relative levels. Empty blocks count as depth 0."""
    if not signatur:
        return (0, frozenset())
    return (max(signatur), frozenset(signatur))


def _zaehlung(signatur: tuple[int, ...]) -> tuple[tuple[int, int], ...]:
    return tuple(sorted((tiefe, signatur.count(tiefe)) for tiefe in set(signatur)))


def _zaehltext(signatur: tuple[int, ...]) -> str:
    teile = []
    for tiefe, anzahl in _zaehlung(signatur):
        wort = "child row" if tiefe == 1 and anzahl == 1 else (
            "child rows" if tiefe == 1 else ("detail row" if anzahl == 1 else "detail rows")
        )
        teile.append(f"{anzahl} {wort} at relative level {tiefe}")
    return ", ".join(teile) if teile else "no child rows"


def _leitwort(text: str) -> str:
    treffer = _ERSTES_WORT.match(text.lstrip())
    if treffer is None:
        return ""
    return treffer.group(0).casefold()


def _signatur(zeilen: list[Zeile], index: int) -> tuple[int, ...]:
    """Nur die Ebenen unter dem Block, nicht der Wortlaut der Zeilen."""
    kopf = zeilen[index]
    signatur: list[int] = []
    for spaeter in zeilen[index + 1 :]:
        if spaeter.ebene <= kopf.ebene:
            break
        signatur.append(spaeter.ebene - kopf.ebene)
    return tuple(signatur)
