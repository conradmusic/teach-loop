"""Nur-Lese-Formatprüfung für OmniOutliner-Unterrichtsdokumente."""

from oo_formatcheck.lesen import Eingabefehler, lade, lade_bytes
from oo_formatcheck.pruefen import pruefen

__all__ = ["Eingabefehler", "lade", "lade_bytes", "pruefen"]
__version__ = "0.1.0"
