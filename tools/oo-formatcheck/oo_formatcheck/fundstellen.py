"""Fundstellen eines Begriffs in Zeilentext, Notiz und Bildbeschriftung.

Die Datei wird nicht verändert. Ein Treffer ist ein Bericht, keine Korrektur.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from oo_formatcheck.lesen import Eingabefehler
from oo_formatcheck.modell import Zeile
from oo_formatcheck.pruefen import _auswahl

_KONTEXT = 42


@dataclass(frozen=True)
class Fundstelle:
    begriff: str
    quelle: str
    kontext: str
    ebene: int
    pfad: tuple[str, ...]
    nr: int
    zeile: int | None
    kennung: str


def suche(
    zeilen: list[Zeile] | tuple[Zeile, ...],
    begriffe: list[str],
    abschnitt: str | None = None,
    abschnitt_id: str | None = None,
) -> tuple[Fundstelle, ...]:
    nadeln = _begriffe(begriffe)
    ausgewaehlt, _koepfe = _auswahl(list(zeilen), abschnitt, abschnitt_id)
    funde: list[Fundstelle] = []
    for begriff in nadeln:
        muster = re.compile(r"(?<!\w)" + re.escape(begriff), re.IGNORECASE)
        for zeile in ausgewaehlt:
            for quelle, text in _quellen(zeile):
                for treffer in muster.finditer(text):
                    funde.append(
                        Fundstelle(
                            begriff=begriff,
                            quelle=quelle,
                            kontext=_kontext(text, treffer.start(), treffer.end()),
                            ebene=zeile.ebene,
                            pfad=zeile.pfad,
                            nr=zeile.nr,
                            zeile=zeile.zeile,
                            kennung=zeile.kennung,
                        )
                    )
    return tuple(funde)


def _begriffe(begriffe: list[str]) -> list[str]:
    if not begriffe:
        raise Eingabefehler("Mindestens ein Suchbegriff ist nötig.")
    bereinigt = []
    for begriff in begriffe:
        text = " ".join(begriff.split())
        if not text:
            raise Eingabefehler("Ein Suchbegriff ist leer.")
        bereinigt.append(text)
    return bereinigt


def _quellen(zeile: Zeile) -> list[tuple[str, str]]:
    felder: list[tuple[str, str]] = []
    if zeile.text.strip():
        felder.append(("zeile", zeile.text))
    if zeile.notiz.strip():
        felder.append(("notiz", zeile.notiz))
    for bild in zeile.bilder:
        if bild.strip():
            felder.append(("bild", bild))
    return felder


def _kontext(text: str, start: int, ende: int) -> str:
    links = max(0, start - _KONTEXT)
    rechts = min(len(text), ende + _KONTEXT)
    ausschnitt = text[links:rechts].replace("\n", " ")
    if links:
        ausschnitt = "…" + ausschnitt
    if rechts < len(text):
        ausschnitt = ausschnitt + "…"
    return " ".join(ausschnitt.split())
