"""Numbering prefix taken from the document, level, and row styles.

The OmniOutliner keys are heading-type, heading-prefix, heading-suffix,
and heading-lowercase, each in the group com.omnigroup.OmniOutliner.

A level style is read when a named style is called "Ebene N" or
"Level N" (the German name stays, because that is how the file stores it).
The row style overrides the level style.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

_NAMEN = (
    "heading-type",
    "heading-prefix",
    "heading-suffix",
    "heading-lowercase",
)
_EBENE = re.compile(r"(?i)^(?:level|ebene)\s*(\d+)\b")
_INAKTIV = {"", "none", "off", "no", "false", "0", "keine"}


class StilUmgebung:
    def __init__(self) -> None:
        self.basis: dict[str, str] = {}
        self.ebenen: dict[int, dict[str, str]] = {}
        self.benannt: dict[str, dict[str, str]] = {}


def ebenen_aus_items(items_el: ET.Element, umgebung: StilUmgebung) -> None:
    """Ebenenstile stehen in OmniOutliner vor den Zeilen, eine ``style``-Gruppe je Ebene."""
    nummer = 1
    for kind in items_el:
        name = _lokal(kind.tag)
        if name == "item":
            break
        if name != "style":
            continue
        werte = _werte_aus_stilknoten(kind, umgebung.benannt)
        if werte:
            umgebung.ebenen[nummer] = werte
        nummer += 1


def sammle_stile(wurzel: ET.Element) -> StilUmgebung:
    umgebung = StilUmgebung()
    for element in wurzel:
        name = _lokal(element.tag)
        if name == "named-styles":
            _benannte(element, umgebung)
        elif name == "settings":
            for kind in element:
                if _lokal(kind.tag) == "base-style":
                    umgebung.basis = _werte_aus_stilknoten(kind, umgebung.benannt)
    return umgebung


def overlay_aus_item(item: ET.Element, benannt: dict[str, dict[str, str]]) -> dict[str, str]:
    werte: dict[str, str] = {}
    for kind in item:
        if _lokal(kind.tag) == "style":
            werte.update(_werte_aus_stilknoten(kind, benannt))
    return werte


def praefix_fuer(umgebung: StilUmgebung, ebene: int, overlay: dict[str, str]) -> str | None:
    """A sample prefix such as \"a)\" or \"1)\" when the style shows a bracket."""
    werte = dict(umgebung.basis)
    werte.update(umgebung.ebenen.get(ebene, {}))
    werte.update(overlay)
    art = (werte.get("heading-type") or "").strip()
    if art.casefold() in _INAKTIV:
        return None
    praefix = werte.get("heading-prefix") or ""
    suffix = werte.get("heading-suffix") or ""
    if ")" not in suffix and "(" not in praefix and ")" not in praefix:
        return None
    klein = (werte.get("heading-lowercase") or "").casefold() in {"yes", "true", "1"}
    zeichen = _zeichen(art, klein)
    return f"{praefix}{zeichen}{suffix}"


def _benannte(container: ET.Element, umgebung: StilUmgebung) -> None:
    for stil in container:
        if _lokal(stil.tag) != "named-style":
            continue
        werte = _werte_aus_stilknoten(stil, umgebung.benannt)
        kennung = stil.get("id")
        if kennung:
            umgebung.benannt[kennung] = werte
        treffer = _EBENE.match((stil.get("name") or "").strip())
        if treffer:
            umgebung.ebenen[int(treffer.group(1))] = werte


def _werte_aus_stilknoten(
    knoten: ET.Element, benannt: dict[str, dict[str, str]]
) -> dict[str, str]:
    werte: dict[str, str] = {}
    for kind in knoten:
        name = _lokal(kind.tag)
        if name == "style":
            werte.update(_werte_aus_stilknoten(kind, benannt))
        elif name == "inherited-style":
            idref = kind.get("idref")
            if idref and idref in benannt:
                werte.update(benannt[idref])
        elif name == "value":
            kurz = _kurz(kind.get("key") or "")
            if kurz:
                werte[kurz] = "".join(kind.itertext()).strip()
    return werte


def _kurz(schluessel: str) -> str | None:
    for name in _NAMEN:
        if schluessel == name or schluessel.startswith(name + "("):
            return name
    return None


def _zeichen(art: str, klein: bool) -> str:
    normal = art.casefold()
    if normal == "letters":
        return "a" if klein else "A"
    if normal == "roman":
        return "i" if klein else "I"
    return "1"


def _lokal(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]
