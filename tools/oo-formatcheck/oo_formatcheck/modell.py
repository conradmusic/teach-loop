"""Gemeinsame Daten, unabhängig vom Dateiformat."""

from dataclasses import dataclass


def einzeilig(text: str) -> str:
    """Überschrift oder Pfadglied: Leerzeichen zusammenziehen."""
    gekuerzt = " ".join(text.split())
    return gekuerzt if gekuerzt else "(leer)"


def norm(text: str) -> str:
    """Vergleich von Abschnittsnamen: Großschreibung und Leerraum egal."""
    return " ".join(text.casefold().split())


@dataclass(frozen=True)
class Zeile:
    """Eine Gliederungszeile. Ebene 1 ist die oberste sichtbare Ebene.

    Die Wurzel eines OmniOutliner-Dokuments (is-root) zählt nicht mit.
    ``pfad`` enthält die Überschriften der Vorfahren, nicht den eigenen Text.
    ``zeile`` ist die 1-basierte Zeilennummer in Textdateien, sonst None.
    """

    text: str
    ebene: int
    pfad: tuple[str, ...]
    nr: int
    zeile: int | None = None
    stil_praefix: str | None = None
    kennung: str = ""
    suchtext: str = ""
    notiz: str = ""
    bilder: tuple[str, ...] = ()


@dataclass(frozen=True)
class Dokument:
    format: str
    zeilen: tuple[Zeile, ...]


@dataclass(frozen=True)
class Befund:
    pruefung: str
    hinweis: str
    text: str
    ebene: int
    pfad: tuple[str, ...]
    nr: int
    zeile: int | None
    kennung: str = ""


@dataclass(frozen=True)
class Ueberschrift:
    text: str
    pfad: tuple[str, ...]
    nr: int
    zeile: int | None
    ebene: int
    kennung: str = ""


@dataclass(frozen=True)
class Pruefung:
    ebene2: tuple[Ueberschrift, ...]
    befunde: tuple[Befund, ...]
    matched: tuple[Ueberschrift, ...] = ()
