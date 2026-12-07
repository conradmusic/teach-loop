"""Markdown outlines mapped onto the same row model as OmniOutliner.

``#`` ``##`` ``###`` are levels 1, 2, 3. Items marked ``-``, ``*``, or
``1.`` become child rows; deeper indentation is a deeper level. The
German phrase checks still read the row text. This module only reads.
"""

from __future__ import annotations

import math
import re

from oo_formatcheck.modell import Zeile, einzeilig

_HEADING = re.compile(r"^(#{1,6})[ \t]+(.*\S)\s*$")
_LIST = re.compile(r"^([ \t]*)(?:[-*]|\d+[.)])[ \t]+(.*\S)\s*$")
_FENCE = re.compile(r"^[ \t]{0,3}```")


def lese_markdown(text: str) -> list[Zeile]:
    rohzeilen = _zeilen(text)
    einheit = _einheit(rohzeilen)
    zeilen: list[Zeile] = []
    stapel: list[tuple[int, str]] = []
    heading_ebene = 0
    for nummer, art, mass, inhalt in rohzeilen:
        if art == "h":
            ebene = mass
            heading_ebene = ebene
        else:
            extra = 0 if mass == 0 else mass // einheit
            ebene = heading_ebene + 1 + extra if heading_ebene else 1 + extra
        while stapel and stapel[-1][0] >= ebene:
            stapel.pop()
        pfad = tuple(label for _, label in stapel)
        zeilen.append(
            Zeile(
                text=inhalt,
                ebene=ebene,
                pfad=pfad,
                nr=len(zeilen) + 1,
                zeile=nummer,
                suchtext=inhalt,
            )
        )
        stapel.append((ebene, einzeilig(inhalt)))
    return zeilen


def _zeilen(text: str) -> list[tuple[int, str, int, str]]:
    """(line number, kind, measure, text). Measure is the hash count or the indent width."""
    funde: list[tuple[int, str, int, str]] = []
    im_zaun = False
    for nummer, roh in enumerate(text.splitlines(), start=1):
        if _FENCE.match(roh):
            im_zaun = not im_zaun
            continue
        if im_zaun or not roh.strip():
            continue
        leer = len(roh) - len(roh.lstrip(" "))
        if leer <= 3:
            kopf = _HEADING.match(roh.lstrip(" "))
            if kopf:
                funde.append((nummer, "h", len(kopf.group(1)), kopf.group(2).strip()))
                continue
        punkt = _LIST.match(roh)
        if punkt:
            funde.append((nummer, "b", _breite(punkt.group(1)), punkt.group(2).strip()))
            continue
        prefix = roh[: len(roh) - len(roh.lstrip(" \t"))]
        funde.append((nummer, "b", _breite(prefix), roh.strip()))
    return funde


def _einheit(zeilen: list[tuple[int, str, int, str]]) -> int:
    positive = [mass for _, art, mass, _ in zeilen if art == "b" and mass > 0]
    einheit = 0
    for mass in positive:
        einheit = mass if einheit == 0 else math.gcd(einheit, mass)
    return einheit or 2


def _breite(prefix: str) -> int:
    breite = 0
    for zeichen in prefix:
        breite += 2 if zeichen == "\t" else 1
    return breite
