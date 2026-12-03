"""The note font. JetBrains Mono is packed with the app (SIL Open Font License,
see assets/fonts/OFL.txt), so every note looks the same on every computer."""

import sys
from pathlib import Path

from PySide6.QtGui import QFontDatabase

NOTE_FONT_FAMILY = "JetBrains Mono"
NOTE_FONT_SIZE = 14


def _fonts_dir() -> Path:
    # PyInstaller unpacks packed files under sys._MEIPASS; from source they sit beside main.py.
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return root / "assets" / "fonts"


def load_note_fonts() -> bool:
    """Registers the packed font files. Returns False when none could be loaded
    (the notes then fall back to a font of the computer)."""
    loaded = False
    for ttf in sorted(_fonts_dir().glob("*.ttf")):
        if QFontDatabase.addApplicationFont(str(ttf)) != -1:
            loaded = True
    return loaded
