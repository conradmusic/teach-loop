"""Reads .ooutline, contents.xml, OPML, indented text, and Markdown.

Input is only read. There is no write path. ``.md`` is chosen by extension.
"""

from __future__ import annotations

import io
import math
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from oo_formatcheck.markdown import lese_markdown
from oo_formatcheck.modell import Dokument, Zeile, einzeilig
from oo_formatcheck.stil import (
    StilUmgebung,
    ebenen_aus_items,
    overlay_aus_item,
    praefix_fuer,
    sammle_stile,
)


class Eingabefehler(Exception):
    """The file cannot be checked. Exit code 2."""


OO_NS_TEIL = "OmniOutliner"
_EBENE_MARK = re.compile(r"^(?:\[(\d+)\]|L(\d+))\s+(\S.*)$")
_WERT_TAGS = {"checkbox", "text", "entry", "date", "duration", "enum", "number", "null"}


def lade(pfad: Path) -> Dokument:
    if not pfad.exists():
        raise Eingabefehler(f"File not found: {pfad}")
    if not pfad.is_file():
        raise Eingabefehler(f"Not a file: {pfad}")
    try:
        daten = pfad.read_bytes()
    except OSError as fehler:
        raise Eingabefehler(f"Cannot read file: {pfad}") from fehler
    if pfad.suffix.casefold() in {".md", ".markdown"}:
        return _markdown_dokument(daten)
    return lade_bytes(daten)


def _markdown_dokument(daten: bytes) -> Dokument:
    try:
        text = daten.decode("utf-8-sig")
    except UnicodeDecodeError as fehler:
        raise Eingabefehler("The text file is not valid UTF-8.") from fehler
    return Dokument("markdown", tuple(lese_markdown(text)))


def lade_bytes(daten: bytes) -> Dokument:
    if daten.startswith((b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")):
        return Dokument("ooutline", tuple(lese_ooutline(daten)))
    anfang = daten.lstrip()
    if anfang.startswith((b"<", b"\xef\xbb\xbf<")):
        return lese_xml(daten)
    if b"\x00" in daten:
        raise Eingabefehler("Unknown file format.")
    try:
        text = daten.decode("utf-8-sig")
    except UnicodeDecodeError as fehler:
        raise Eingabefehler("The text file is not valid UTF-8.") from fehler
    return Dokument("text", tuple(lese_text(text)))


def lese_ooutline(daten: bytes) -> list[Zeile]:
    try:
        archiv = zipfile.ZipFile(io.BytesIO(daten))
    except zipfile.BadZipFile as fehler:
        raise Eingabefehler("The .ooutline file is not a readable zip archive.") from fehler
    with archiv:
        namen = [
            name
            for name in archiv.namelist()
            if name == "contents.xml" or name.endswith("/contents.xml")
        ]
        if not namen:
            raise Eingabefehler("The .ooutline file contains no contents.xml.")
        namen.sort(key=len)
        xml_bytes = archiv.read(namen[0])
    dokument = lese_xml(xml_bytes)
    if dokument.format != "contents.xml":
        raise Eingabefehler(
            "The contents.xml in the archive is not an OmniOutliner outline."
        )
    return list(dokument.zeilen)


def lese_xml(daten: bytes) -> Dokument:
    try:
        wurzel = ET.fromstring(daten)
    except ET.ParseError as fehler:
        raise Eingabefehler(f"XML is not well-formed: {fehler}") from fehler
    name = lokal(wurzel.tag)
    if name == "opml":
        return Dokument("opml", tuple(lese_opml(wurzel)))
    if name == "outline":
        namensraum = namensraum_von(wurzel.tag)
        if OO_NS_TEIL not in namensraum:
            raise Eingabefehler(
                "The outline does not use an OmniOutliner namespace."
            )
        return Dokument("contents.xml", tuple(lese_outline(wurzel)))
    raise Eingabefehler(
        f"Unknown XML root element \"{name}\". "
        "Expected contents.xml (OmniOutliner) or OPML."
    )


def lese_outline(wurzel: ET.Element) -> list[Zeile]:
    umgebung = sammle_stile(wurzel)
    if any(lokal(kind.tag) == "items" for kind in wurzel):
        return lese_flach(wurzel, umgebung)
    if any(lokal(kind.tag) == "root" for kind in wurzel):
        return lese_verschachtelt(wurzel, umgebung)
    raise Eingabefehler("contents.xml has no items or root element.")


def lese_flach(wurzel: ET.Element, umgebung: StilUmgebung) -> list[Zeile]:
    items_el = next(kind for kind in wurzel if lokal(kind.tag) == "items")
    ebenen_aus_items(items_el, umgebung)
    spalten = lese_spalten(wurzel)
    anhaenge = lese_anhaenge(wurzel)
    roh: list[_Knoten] = []
    for position, element in enumerate(
        kind for kind in items_el if lokal(kind.tag) == "item"
    ):
        text, suchtext, notiz, bilder = inhalt_der_zeile(element, spalten, anhaenge)
        roh.append(
            _Knoten(
                kennung=element.get("id") or "",
                eltern=element.get("parent-id"),
                # rank ist Hex für vorzeichenbehaftete Bytes: 0xFF sortiert
                # vor 0x01. „00011“ wird als Verlängerung von „0001“ gelesen.
                rang=element.get("rank") or "",
                position=position,
                text=text,
                suchtext=suchtext,
                notiz=notiz,
                bilder=bilder,
                ist_wurzel=element.get("is-root", "no").casefold() == "yes",
                overlay=overlay_aus_item(element, umgebung.benannt),
            )
        )
    return baue_baum(roh, umgebung)


def lese_verschachtelt(wurzel: ET.Element, umgebung: StilUmgebung) -> list[Zeile]:
    """OmniOutliner-3-ähnlich: root/item/children statt flacher parent-id."""
    behaelter = next(kind for kind in wurzel if lokal(kind.tag) == "root")
    zeilen: list[Zeile] = []

    def gehe(element: ET.Element, ebene: int, pfad: tuple[str, ...]) -> None:
        text = gliederungstext(element)
        notiz, bilder = notiz_und_bilder(element, _Spalten(), [], lese_anhaenge(wurzel))
        suchtext = "\n".join(teil for teil in (text, notiz, *bilder) if teil.strip())
        zeilen.append(
            Zeile(
                text=text,
                ebene=ebene,
                pfad=pfad,
                nr=len(zeilen) + 1,
                zeile=None,
                stil_praefix=praefix_fuer(
                    umgebung, ebene, overlay_aus_item(element, umgebung.benannt)
                ),
                kennung=element.get("id") or "",
                suchtext=suchtext or text,
                notiz=notiz,
                bilder=bilder,
            )
        )
        label = einzeilig(text)
        kinder = next(
            (kind for kind in element if lokal(kind.tag) == "children"), None
        )
        if kinder is None:
            return
        for kind in kinder:
            if lokal(kind.tag) == "item":
                gehe(kind, ebene + 1, pfad + (label,))

    for kind in behaelter:
        if lokal(kind.tag) == "item":
            gehe(kind, 1, ())
    return zeilen


def lese_opml(wurzel: ET.Element) -> list[Zeile]:
    koerper = next((kind for kind in wurzel if lokal(kind.tag) == "body"), None)
    if koerper is None:
        raise Eingabefehler("OPML has no body element.")
    zeilen: list[Zeile] = []

    def text_von(element: ET.Element) -> str:
        if "text" in element.attrib:
            return element.attrib["text"]
        return element.attrib.get("title", "")

    def gehe(element: ET.Element, ebene: int, pfad: tuple[str, ...]) -> None:
        if lokal(element.tag) != "outline":
            return
        text = text_von(element)
        notiz = (element.get("_note") or "").strip()
        suchtext = "\n".join(teil for teil in (text, notiz) if teil)
        zeilen.append(
            Zeile(
                text=text,
                ebene=ebene,
                pfad=pfad,
                nr=len(zeilen) + 1,
                zeile=None,
                kennung=element.get("id") or "",
                suchtext=suchtext or text,
                notiz=notiz,
            )
        )
        label = einzeilig(text)
        for kind in element:
            gehe(kind, ebene + 1, pfad + (label,))

    for kind in koerper:
        gehe(kind, 1, ())
    return zeilen


def lese_text(text: str) -> list[Zeile]:
    rohzeilen = text.splitlines()
    inhalte: list[tuple[int, int, int, str]] = []
    for nummer, roh in enumerate(rohzeilen, start=1):
        if not roh.strip():
            continue
        tabs = len(roh) - len(roh.lstrip("\t"))
        rest = roh[tabs:]
        leer = len(rest) - len(rest.lstrip(" "))
        inhalte.append((nummer, tabs, leer, rest.lstrip(" ")))
    if not inhalte:
        return []

    mit_tab = any(tabs > 0 for _, tabs, _, _ in inhalte)
    einheit = 0
    if not mit_tab:
        positive = [leer for _, _, leer, _ in inhalte if leer > 0]
        for leer in positive:
            einheit = leer if einheit == 0 else math.gcd(einheit, leer)

    zeilen: list[Zeile] = []
    stapel: list[tuple[int, str]] = []
    for nummer, tabs, leer, inhalt in inhalte:
        if mit_tab:
            ebene = tabs + 1
        elif einheit == 0:
            ebene = 1
        else:
            ebene = (leer // einheit) + 1
        markierung = _EBENE_MARK.match(inhalt)
        if markierung:
            ebene = int(markierung.group(1) or markierung.group(2))
            inhalt = markierung.group(3)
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


class _Spalten:
    def __init__(self) -> None:
        self.outline: int | None = None
        self.note: int | None = None


def lese_spalten(wurzel: ET.Element) -> _Spalten:
    spalten = _Spalten()
    for kind in wurzel:
        if lokal(kind.tag) != "columns":
            continue
        kennungen = [
            spalte.get("id") or ""
            for spalte in kind
            if lokal(spalte.tag) == "column"
        ]
        umriss = kind.get("outline-column")
        notiz = kind.get("note-column")
        if umriss in kennungen:
            spalten.outline = kennungen.index(umriss)
        if notiz in kennungen:
            spalten.note = kennungen.index(notiz)
        break
    return spalten


def lese_anhaenge(wurzel: ET.Element) -> dict[str, str]:
    """Anhang-ID → angezeigter Dateiname."""
    namen: dict[str, str] = {}
    for element in wurzel.iter():
        if lokal(element.tag) != "attachment":
            continue
        kennung = element.get("id") or ""
        roh = element.get("name") or element.get("href") or ""
        anzeige = roh.replace("\\", "/").rsplit("/", 1)[-1].strip()
        if kennung and anzeige:
            namen[kennung] = anzeige
    return namen


def inhalt_der_zeile(
    item: ET.Element, spalten: _Spalten, anhaenge: dict[str, str]
) -> tuple[str, str, str, tuple[str, ...]]:
    """Gliederungstext, Suchtext, Notiz und Bildnamen."""
    zellen = [_zelltext(kind) for kind in item if lokal(kind.tag) in _WERT_TAGS]
    if spalten.outline is not None and spalten.outline < len(zellen):
        text = zellen[spalten.outline]
    else:
        text = ""
    if not text.strip():
        text = gliederungstext(item)
    notiz, bilder = notiz_und_bilder(item, spalten, zellen, anhaenge)
    teile = [zelle.strip() for zelle in zellen if zelle.strip()]
    for extra in (notiz, *bilder):
        if extra.strip() and extra.strip() not in teile:
            teile.append(extra.strip())
    if text.strip() and text.strip() not in teile:
        teile.insert(0, text.strip())
    return text, "\n".join(teile), notiz, bilder


def notiz_und_bilder(
    item: ET.Element,
    spalten: _Spalten,
    zellen: list[str],
    anhaenge: dict[str, str],
) -> tuple[str, tuple[str, ...]]:
    notizen: list[str] = []
    if spalten.note is not None and spalten.note < len(zellen):
        spaltennotiz = zellen[spalten.note].strip()
        if spaltennotiz:
            notizen.append(spaltennotiz)
    for kind in item:
        if lokal(kind.tag) != "note":
            continue
        text = _notiztext(kind).strip()
        if text and text not in notizen:
            notizen.append(text)
    bilder: list[str] = []
    for element in item.iter():
        if lokal(element.tag) != "cell":
            continue
        name = (element.get("name") or "").strip()
        if name and name not in bilder:
            bilder.append(name)
        anhang = anhaenge.get(element.get("refid") or "", "")
        if anhang and anhang not in bilder:
            bilder.append(anhang)
    return "\n".join(notizen), tuple(bilder)


def _zelltext(element: ET.Element) -> str:
    name = lokal(element.tag)
    if name == "text":
        return absaetze(element)
    if name == "entry":
        for kind in element:
            if lokal(kind.tag) == "text":
                text = absaetze(kind)
                if text.strip():
                    return text
    return ""


def gliederungstext(item: ET.Element) -> str:
    """Nur die Gliederungsspalte: das erste nicht leere direkte text-Element.

    Weitere text-Elemente und entry-Spalten gehören nicht zur Zeile.
    Ist die Gliederungsspalte leer, wird eine note-Spalte gelesen.
    Spaltentitel liegen außerhalb von item und kommen hier nicht vor.
    """
    for kind in item:
        if lokal(kind.tag) == "text":
            text = absaetze(kind)
            if text.strip():
                return text
    for kind in item:
        if lokal(kind.tag) != "values":
            continue
        for wert in kind:
            if lokal(wert.tag) == "text":
                text = absaetze(wert)
                if text.strip():
                    return text
    for kind in item:
        if lokal(kind.tag) == "note":
            text = _notiztext(kind)
            if text.strip():
                return text
    return ""


def _notiztext(note: ET.Element) -> str:
    if any(lokal(kind.tag) == "p" for kind in note):
        return absaetze(note)
    for kind in note:
        if lokal(kind.tag) == "text":
            return absaetze(kind)
    return ""


def absaetze(text_el: ET.Element) -> str:
    teile: list[str] = []
    for absatz in text_el:
        if lokal(absatz.tag) != "p":
            continue
        stuecke: list[str] = []
        for lauf in absatz:
            if lokal(lauf.tag) != "run":
                continue
            for kind in lauf:
                if lokal(kind.tag) == "lit":
                    stuecke.append(kind.text or "")
                    for unter in kind:
                        stuecke.append(unter.tail or "")
        zeile = "".join(stuecke)
        if zeile.strip():
            teile.append(zeile)
    return "\n".join(teile)


def lokal(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def namensraum_von(tag: str) -> str:
    if tag.startswith("{"):
        return tag[1:].split("}", 1)[0]
    return ""


class _Knoten:
    def __init__(
        self,
        kennung: str,
        eltern: str | None,
        rang: str,
        position: int,
        text: str,
        ist_wurzel: bool,
        suchtext: str = "",
        notiz: str = "",
        bilder: tuple[str, ...] = (),
        overlay: dict[str, str] | None = None,
    ) -> None:
        self.kennung = kennung
        self.intern = kennung or f"#{position}"
        self.eltern = eltern
        self.rang = rang
        self.position = position
        self.text = text
        self.suchtext = suchtext
        self.notiz = notiz
        self.bilder = bilder
        self.ist_wurzel = ist_wurzel
        self.overlay = overlay or {}


def rank_schluessel(rank: str | None) -> tuple:
    """Sortierschlüssel für OmniOutliner-rank.

    Der Wert ist Hex für vorzeichenbehaftete Bytes (Ken Case: 0xFF ist -1
    und steht damit vor 0x01). Kürzere Schlüssel werden mit Nullbytes auf
    acht Bytes aufgefüllt. Eine ungerade Länge bekommt ein angehängtes
    Null-Nibble, damit „00011“ „0001“ verlängert und nicht verschiebt.
    """
    roh = (rank or "").strip()
    if len(roh) % 2 == 1:
        roh += "0"
    try:
        daten = bytes.fromhex(roh) if roh else b""
    except ValueError:
        return (1, roh)
    signiert = [(byte - 256) if byte > 127 else byte for byte in daten]
    if len(signiert) < 8:
        signiert.extend([0] * (8 - len(signiert)))
    return (0, tuple(signiert))


def baue_baum(knoten: list[_Knoten], umgebung: StilUmgebung | None = None) -> list[Zeile]:
    gesehen: dict[str, _Knoten] = {}
    for knoten_eintrag in knoten:
        if not knoten_eintrag.kennung:
            continue
        if knoten_eintrag.kennung in gesehen:
            raise Eingabefehler(
                f"Duplicate row id \"{knoten_eintrag.kennung}\"."
            )
        gesehen[knoten_eintrag.kennung] = knoten_eintrag

    wurzeln = [eintrag for eintrag in knoten if eintrag.ist_wurzel]
    versteckte_wurzel = bool(wurzeln)
    if not wurzeln:
        wurzeln = [
            eintrag
            for eintrag in knoten
            if not eintrag.eltern or eintrag.eltern not in gesehen
        ]

    kinder: dict[str, list[_Knoten]] = {eintrag.intern: [] for eintrag in knoten}
    wurzel_intern = {eintrag.intern for eintrag in wurzeln}
    for eintrag in knoten:
        if eintrag.intern in wurzel_intern:
            continue
        eltern = gesehen.get(eintrag.eltern or "")
        if eltern is not None:
            kinder[eltern.intern].append(eintrag)
        else:
            wurzeln.append(eintrag)

    def schluessel(eintrag: _Knoten) -> tuple:
        return (rank_schluessel(eintrag.rang), eintrag.position)

    for gruppe in kinder.values():
        gruppe.sort(key=schluessel)
    wurzeln.sort(key=schluessel)

    zeilen: list[Zeile] = []
    besucht: set[str] = set()

    def gehe(eintrag: _Knoten, ebene: int, pfad: tuple[str, ...], ausgeben: bool) -> None:
        if eintrag.intern in besucht:
            raise Eingabefehler(
                f"Cycle in the outline at id \"{eintrag.kennung or eintrag.intern}\"."
            )
        besucht.add(eintrag.intern)
        if ausgeben:
            zeilen.append(
                Zeile(
                    text=eintrag.text,
                    ebene=ebene,
                    pfad=pfad,
                    nr=len(zeilen) + 1,
                    zeile=None,
                    stil_praefix=(
                        praefix_fuer(umgebung, ebene, eintrag.overlay)
                        if umgebung is not None
                        else None
                    ),
                    kennung=eintrag.kennung,
                    suchtext=eintrag.suchtext or eintrag.text,
                    notiz=eintrag.notiz,
                    bilder=eintrag.bilder,
                )
            )
            naechster_pfad = pfad + (einzeilig(eintrag.text),)
            naechste_ebene = ebene + 1
        else:
            naechster_pfad = ()
            naechste_ebene = 1
        for kind in kinder.get(eintrag.intern, []):
            gehe(kind, naechste_ebene, naechster_pfad, True)

    for wurzel in wurzeln:
        gehe(wurzel, 1, (), ausgeben=not (versteckte_wurzel and wurzel.ist_wurzel))
    # Abgeschnittene Zyklen hängen an keinem Wurzelknoten. Ein Einstieg dort
    # meldet den Zyklus, statt die Zeilen still zu verwerfen.
    for eintrag in knoten:
        if eintrag.intern not in besucht:
            gehe(eintrag, 1, (), True)
    return zeilen
