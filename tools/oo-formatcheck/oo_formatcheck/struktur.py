"""Structure checks for course outlines (hints only; the file is never changed).

These grew out of repeated formatting corrections (as of 4 Dec 2026):

* ``beispiel_reihenfolge``: example blocks with a figure, an audio example,
  and bar lines (25 Nov and 30 Nov: similar example blocks). Figure first,
  then the audio example, then the bar lines, indented and labelled the
  same way in similar blocks.
* ``ueberschrift_satz``: a heading that is a full explanatory sentence (23 Nov, 2 Dec).
* ``satz_vor_liste``: a sentence sits at the same level as a list and hangs
  unconnected before or after it (3 Dec, 4 Dec).
* ``satz_semikolon``: a semicolon series in one row (23 Nov:
  "prefer a list of child rows instead of a list written as a sentence").

Hint text is English. Matching still looks for German teaching words
(Hörbeispiel, Grafik, Takt, and so on). Check ids are unchanged.
"""

from __future__ import annotations

import re
from collections import Counter

from oo_formatcheck.modell import Befund, Zeile, einzeilig

_BILD_ENDUNG = {"png", "jpg", "jpeg", "gif", "tif", "tiff", "heic", "pdf", "svg"}
_AUDIO_ENDUNG = {"m4a", "mp3", "wav", "aif", "aiff", "aac", "flac", "ogg"}
_TAKT = re.compile(r"^\s*(?:T\.|Takte?\b|T\b)\s*\d", re.IGNORECASE)
_TAKT_STIL = re.compile(
    r"^\s*(?P<wort>T\.|Takte|Takt|T)\s*(?P<von>\d+)(?:\s*(?P<strich>[–—-])\s*\d+)?(?P<dp>\s*:)?"
)
_RANG = {"G": 0, "H": 1, "T": 2}
_NAME = {"G": "graphic", "H": "audio example", "T": "bar lines"}

# Überschrift: Zeile mit Unterpunkten auf Ebene 2 oder 3.
_UEBERSCHRIFT_EBENEN = (2, 3)
_UEBERSCHRIFT_MAX_WOERTER = 12
_FRAGE_OK_WOERTER = 6

_LISTE_MIN = 3
_SATZ_MIN_WOERTER = 5
_BESCHRIFTET = re.compile(r"^[^:]{1,25}:\s")
_ROEMISCH = re.compile(r"^[IVX]+\b")
_ZIFFER = re.compile(r"^\d")


def struktur_befunde(zeilen: list[Zeile]) -> list[Befund]:
    kinder = _kinder_indizes(zeilen)
    befunde: list[Befund] = []
    befunde.extend(_beispiel_reihenfolge(zeilen, kinder))
    befunde.extend(_ueberschrift_satz(zeilen, kinder))
    befunde.extend(_satz_vor_liste(zeilen, kinder))
    befunde.extend(_satz_semikolon(zeilen, kinder))
    return befunde


def _befund(zeile: Zeile, pruefung: str, hinweis: str) -> Befund:
    return Befund(
        pruefung=pruefung,
        hinweis=hinweis,
        text=einzeilig(zeile.text),
        ebene=zeile.ebene,
        pfad=zeile.pfad,
        nr=zeile.nr,
        zeile=zeile.zeile,
        kennung=zeile.kennung,
    )


def _kinder_indizes(zeilen: list[Zeile]) -> list[list[int]]:
    """Direkte Kinder je Zeilenindex."""
    ergebnis: list[list[int]] = [[] for _ in zeilen]
    stapel: list[int] = []
    for index, zeile in enumerate(zeilen):
        while stapel and zeilen[stapel[-1]].ebene >= zeile.ebene:
            stapel.pop()
        if stapel:
            ergebnis[stapel[-1]].append(index)
        stapel.append(index)
    return ergebnis


def _ende(zeilen: list[Zeile], index: int) -> int:
    ende = index + 1
    while ende < len(zeilen) and zeilen[ende].ebene > zeilen[index].ebene:
        ende += 1
    return ende


# ---------------------------------------------------------------- Beispielblöcke


def _typ(zeile: Zeile) -> str:
    """G Grafik, H Hörbeispiel, T Taktzeile, X sonstiger Text."""
    endungen = {
        name.rsplit(".", 1)[-1].casefold() for name in zeile.bilder if "." in name
    }
    if endungen & _AUDIO_ENDUNG:
        return "H"
    if endungen & _BILD_ENDUNG:
        return "G"
    text = zeile.text.strip()
    if not text:
        return "X"
    if text.casefold().startswith("hörbeispiel"):
        return "H"
    if text.casefold().startswith(("grafik", "notenbild")):
        return "G"
    if _TAKT.match(text):
        return "T"
    return "X"


def _beispiel_reihenfolge(
    zeilen: list[Zeile], kinder: list[list[int]]
) -> list[Befund]:
    """Beispielblock = Zeile ohne eigenes Medium, an der Grafik oder Hörbeispiel hängt.

    Zum Block zählen alle Medien und Taktzeilen darunter, außer was in einem
    anderen Block weiter unten liegt.
    """
    typen = [_typ(zeile) for zeile in zeilen]
    kopf = {
        index
        for index in range(len(zeilen))
        if typen[index] not in ("G", "H")
        and any(typen[kind] in ("G", "H") for kind in kinder[index])
    }
    bloecke: dict[int, list[tuple[str, int, int]]] = {}
    for index in sorted(kopf):
        folge: list[tuple[str, int, int]] = []
        position = index + 1
        ende = _ende(zeilen, index)
        while position < ende:
            if position in kopf:
                position = _ende(zeilen, position)
                continue
            if typen[position] != "X":
                folge.append(
                    (typen[position], zeilen[position].ebene - zeilen[index].ebene, position)
                )
            position += 1
        bloecke[index] = folge
    befunde: list[Befund] = []
    for index, folge in bloecke.items():
        befunde.extend(_reihenfolge_im_block(zeilen, index, folge))
    befunde.extend(_vergleich_der_bloecke(zeilen, kinder, bloecke))
    return befunde


def _reihenfolge_im_block(
    zeilen: list[Zeile], index: int, folge: list[tuple[str, int, int]]
) -> list[Befund]:
    erste: dict[str, int] = {}
    for art, _, position in folge:
        erste.setdefault(art, position)
    vorhanden = [art for art in ("G", "H", "T") if art in erste]
    falsch = [
        (links, rechts)
        for links, rechts in zip(vorhanden, vorhanden[1:])
        if erste[links] > erste[rechts]
    ]
    if not falsch:
        return []
    teile = ", ".join(
        f"{_NAME[rechts]} before {_NAME[links]}" for links, rechts in falsch
    )
    return [
        _befund(
            zeilen[index],
            "beispiel_reihenfolge",
            f"In the example block, {teile}. Model: graphic first, then "
            "the audio example, then the bar lines (25 Nov, 30 Nov).",
        )
    ]


def _takt_stil(text: str) -> tuple[str, str, bool] | None:
    treffer = _TAKT_STIL.match(text)
    if not treffer:
        return None
    return (
        treffer.group("wort"),
        treffer.group("strich") or "",
        bool(treffer.group("dp")),
    )


def _vergleich_der_bloecke(
    zeilen: list[Zeile],
    kinder: list[list[int]],
    bloecke: dict[int, list[tuple[str, int, int]]],
) -> list[Befund]:
    """Geschwister-Beispielblöcke: gleiche Ebene der Medien, gleiche Takt-Schreibweise."""
    befunde: list[Befund] = []
    for eltern in range(-1, len(zeilen)):
        indizes = (
            [i for i in range(len(zeilen)) if zeilen[i].ebene == 1]
            if eltern == -1
            else kinder[eltern]
        )
        if eltern == -1 and len(indizes) > 300:
            continue
        gruppe = [i for i in indizes if i in bloecke]
        if len(gruppe) < 2:
            continue
        befunde.extend(_ebenen_der_medien(zeilen, bloecke, gruppe))
        befunde.extend(_takt_schreibweise(zeilen, bloecke, gruppe))
    return befunde


def _ebenen_der_medien(
    zeilen: list[Zeile],
    bloecke: dict[int, list[tuple[str, int, int]]],
    gruppe: list[int],
) -> list[Befund]:
    profile: dict[int, tuple[tuple[str, int], ...]] = {}
    for index in gruppe:
        gesehen: dict[str, int] = {}
        for art, tiefe, _ in bloecke[index]:
            if art in ("G", "H"):
                gesehen.setdefault(art, tiefe)
        profile[index] = tuple(sorted(gesehen.items()))
    gemeinsam = Counter(
        art for profil in profile.values() for art, _ in profil
    )
    befunde: list[Befund] = []
    for art in ("G", "H"):
        if gemeinsam[art] < 2:
            continue
        tiefen = {
            index: dict(profil)[art] for index, profil in profile.items() if art in dict(profil)
        }
        haeufig = Counter(tiefen.values()).most_common(1)[0][0]
        for index, tiefe in tiefen.items():
            if tiefe != haeufig:
                befunde.append(
                    _befund(
                        zeilen[index],
                        "beispiel_reihenfolge",
                        f"{_NAME[art]} is {tiefe} level(s) under the example heading here; "
                        f"in similar examples beside it, usually {haeufig}. Similar "
                        "examples should be built the same way (correction 25 Nov).",
                    )
                )
    return befunde


def _takt_schreibweise(
    zeilen: list[Zeile],
    bloecke: dict[int, list[tuple[str, int, int]]],
    gruppe: list[int],
) -> list[Befund]:
    stile: dict[int, set[tuple[str, str, bool]]] = {}
    for index in gruppe:
        gefunden = set()
        for art, _, position in bloecke[index]:
            if art == "T":
                stil = _takt_stil(zeilen[position].text)
                if stil:
                    gefunden.add(stil)
        if gefunden:
            stile[index] = gefunden
    if len(stile) < 2:
        return []
    alle = Counter(stil for gefunden in stile.values() for stil in gefunden)
    haeufig = {
        feld: Counter(stil[feld] for stil in alle.elements()).most_common(1)[0][0]
        for feld in (0, 2)
    }
    befunde: list[Befund] = []
    for index, gefunden in stile.items():
        abweichend = [
            stil for stil in gefunden
            if stil[0] != haeufig[0] or stil[2] != haeufig[2]
        ]
        if abweichend:
            wort, _, dp = abweichend[0]
            befunde.append(
                _befund(
                    zeilen[index],
                    "beispiel_reihenfolge",
                    f"Bar lines are written \"{wort}{'' if dp else ' …'}"
                    f"{':' if dp else ''}\" here, and "
                    f"\"{haeufig[0]}{':' if haeufig[2] else ''}\" in the similar "
                    "examples beside it. Align the line format.",
                )
            )
    return befunde


# ------------------------------------------------------------------ Überschriften


def _woerter(text: str) -> list[str]:
    return [wort for wort in text.split() if any(zeichen.isalnum() for zeichen in wort)]


def _ueberschrift_satz(
    zeilen: list[Zeile], kinder: list[list[int]]
) -> list[Befund]:
    befunde: list[Befund] = []
    for index, zeile in enumerate(zeilen):
        if zeile.ebene not in _UEBERSCHRIFT_EBENEN or not kinder[index]:
            continue
        text = einzeilig(zeile.text)
        if text == "(leer)" or _typ(zeile) != "X":
            continue
        if text.endswith(":") or _BESCHRIFTET.match(text):
            continue
        if any(_typ(zeilen[kind]) in ("G", "H") for kind in kinder[index]):
            continue
        woerter = _woerter(text)
        grund = None
        if text.endswith((".", "!")) and len(woerter) >= 4:
            grund = "ends with a sentence mark"
        elif len(woerter) > _UEBERSCHRIFT_MAX_WOERTER:
            grund = f"has {len(woerter)} words"
        elif text.endswith("?") and len(woerter) > _FRAGE_OK_WOERTER + 3:
            grund = f"is a long question ({len(woerter)} words)"
        if grund:
            befunde.append(
                _befund(
                    zeile,
                    "ueberschrift_satz",
                    f"Heading {grund}: it reads like a full explanatory sentence. "
                    "Correction 2 Dec: a short summarizing heading, with the detail "
                    "in the child rows.",
                )
            )
    return befunde


# --------------------------------------------------------------- Satz neben Liste


def _muster(text: str) -> str | None:
    """Listenmuster einer Zeile oder None. V7/II:, Schritt 1:, T. 1–2: gleichen sich."""
    teile = text.split()
    if not teile:
        return None
    erst = teile[0]
    zweit = teile[1] if len(teile) > 1 else ""
    ziffer_zweit = bool(_ZIFFER.match(zweit)) or bool(
        _ROEMISCH.match(zweit) and zweit.upper() == zweit.rstrip(":.").upper()
    )
    gut = (
        erst.endswith(":")
        or "/" in erst
        or any(zeichen.isdigit() for zeichen in erst)
        or (ziffer_zweit and len(erst) >= 2)
    )
    if not gut:
        return None
    schluessel = re.sub(r"[IVX]+", "R", erst)
    schluessel = re.sub(r"\d+", "#", schluessel).rstrip(":")
    if ziffer_zweit:
        schluessel += " #"
    return schluessel


def _satz_vor_liste(
    zeilen: list[Zeile], kinder: list[list[int]]
) -> list[Befund]:
    befunde: list[Befund] = []
    eltern_liste = [None] + list(range(len(zeilen)))
    for eltern in eltern_liste:
        if eltern is None:
            geschwister = [i for i, z in enumerate(zeilen) if z.ebene == 1]
            if len(geschwister) > 300:
                continue
        else:
            geschwister = kinder[eltern]
        if len(geschwister) < _LISTE_MIN + 1:
            continue
        muster = [_muster(einzeilig(zeilen[i].text)) for i in geschwister]
        position = 0
        while position < len(geschwister):
            if muster[position] is None:
                position += 1
                continue
            ende = position
            while ende + 1 < len(geschwister) and muster[ende + 1] == muster[position]:
                ende += 1
            if ende - position + 1 >= _LISTE_MIN:
                for nachbar, richtung in ((position - 1, "before"), (ende + 1, "after")):
                    if not 0 <= nachbar < len(geschwister):
                        continue
                    kandidat = geschwister[nachbar]
                    text = einzeilig(zeilen[kandidat].text)
                    if (
                        not _BESCHRIFTET.match(text)
                        and muster[nachbar] != muster[position]
                        and not kinder[kandidat]
                        and _typ(zeilen[kandidat]) == "X"
                        and len(_woerter(text)) >= _SATZ_MIN_WOERTER
                    ):
                        befunde.append(
                            _befund(
                                zeilen[kandidat],
                                "satz_vor_liste",
                                f"A sentence sits at the same level {richtung} a list "
                                f"({ende - position + 1} rows in the pattern "
                                f"\"{muster[position]}\"). Check: make it an introduction "
                                "or the list heading one level up, a child row, or tie it "
                                "to the list (correction 3 Dec / 4 Dec).",
                            )
                        )
            position = ende + 1
    return befunde


# ----------------------------------------------------------------- Semikolon-Reihe


def _satz_semikolon(zeilen: list[Zeile], kinder: list[list[int]]) -> list[Befund]:
    befunde: list[Befund] = []
    for index, zeile in enumerate(zeilen):
        if len(kinder[index]) > 1 or _typ(zeile) != "X":
            continue
        for stueck in zeile.text.splitlines() or [zeile.text]:
            inhalt = stueck.strip()
            glieder = [teil for teil in inhalt.split(";") if len(_woerter(teil)) >= 2]
            if inhalt.count(";") >= 2 and len(glieder) >= 3 and len(inhalt) >= 60:
                befunde.append(
                    _befund(
                        zeile,
                        "satz_semikolon",
                        "A semicolon list sits in one row. Prefer a list of child rows "
                        "instead of a list written as a sentence "
                        "(correction 23 Nov).",
                    )
                )
                break
    return befunde
