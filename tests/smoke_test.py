"""Smoke test without a screen. Run from the repo root on Windows:

    set QT_QPA_PLATFORM=offscreen
    python tests\\smoke_test.py

It opens notes in memory only and saves to a temporary file; the user's own notes are never touched.
"""
import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtGui import QFontInfo  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from stickynotes import __version__  # noqa: E402
from stickynotes.fonts import load_note_fonts  # noqa: E402
from stickynotes.note_manager import NoteManager  # noqa: E402
from stickynotes.panels import AboutDialog  # noqa: E402
from stickynotes.storage import NoteStore  # noqa: E402

passed = 0


def check(what, ok):
    global passed
    if not ok:
        print("FAIL:", what)
        sys.exit(1)
    passed += 1
    print("ok  :", what)


app = QApplication(sys.argv)
load_note_fonts()
tmp = Path(tempfile.mkdtemp()) / "notes_data.json"

manager = NoteManager(app)
manager.store = NoteStore(tmp)           # never the user's own file
manager.settings = {}

# a new note, in the packed font at size 14
note = manager.create_note() or next(iter(manager.notes.values()))
check("a new note opens", len(manager.notes) == 1)
note.body.setPlainText("Pilot on board 0612")
font = note.body.currentFont()
check("the note font is JetBrains Mono (packed with the app)", "JetBrains Mono" in QFontInfo(font).family())
check("the note font size is 14", round(font.pointSizeF()) == 14)

# the font stays after the note is emptied
note.body.clear()
note.body.setPlainText("again")
check("the font stays after a note is emptied", "JetBrains Mono" in QFontInfo(note.body.currentFont()).family())

# pin on and off
check("a new note is pinned on top", note.to_dict()["always_on_top"] is True)
note.pin_btn.setChecked(False)
note._toggle_pin()
check("unpinning is kept", note.to_dict()["always_on_top"] is False)
check("the pin says what it does", "Not pinned" in note.pin_btn.toolTip())

# the smallest size keeps every button
note.resize(100, 100)
check("a note cannot be made narrower than 220", note.width() >= 220)
check("the bin is on the note", note.delete_btn.toolTip() == "Delete this note")

# save and read back
manager._on_note_changed(note.note_id)
manager._save_all()
back = NoteStore(tmp).load()
check("the note is saved", len(back["notes"]) == 1 and "again" in back["notes"][0]["html"])
check("the saved file is plain JSON", isinstance(json.loads(tmp.read_text(encoding="utf-8")), dict))

# a second note, then the bin deletes only that one
second = manager.create_note() or [n for n in manager.notes.values() if n is not note][0]
check("a second note opens", len(manager.all_notes) == 2)
manager.delete_note(second.note_id)
manager._save_all()
check("the bin deletes only that note", [n["id"] for n in NoteStore(tmp).load()["notes"]] == [note.note_id])

# an old note (Calibri 12, before 1.5.0) is moved to the new font once
old = manager._add_note(data={"html": "<p style='font-family:Calibri; font-size:12pt'>old note</p>", "font_size": 12})
check("an old note is moved to the new font", "JetBrains Mono" in QFontInfo(old.body.currentFont()).family())

# Undo: a deleted note comes back exactly as it was
manager._forget_deleted()        # the note deleted above is past its 8 seconds
third = manager._add_note(data={"color": "blue", "x": 140, "y": 150, "width": 300, "height": 240, "always_on_top": False})
third.body.setPlainText("ETA pilot station 1430")
third._select_font_size(18)
third._apply_font_size()
manager._on_note_changed(third.note_id)
before = dict(manager.all_notes[third.note_id])
before_order = list(manager.all_notes)
tid = third.note_id
manager.delete_note(tid)          # no question is asked any more
manager._save_all()
check("the note goes at once, with no question", tid not in manager.all_notes and tid not in manager.notes)
check("the deleted note is not in the saved file", tid not in [n["id"] for n in NoteStore(tmp).load()["notes"]])
bar = manager._undo_bar
check('"Note deleted." with an Undo button shows', bar is not None and bar.isVisible()
      and bar.label.text() == "Note deleted." and bar.undo_btn.text() == "Undo")
bar.undo_btn.click()
app.processEvents()
manager._save_all()
back_note = manager.notes.get(tid)
check("Undo opens the note again", back_note is not None and back_note.isVisible())
now = back_note.to_dict()
check("Undo brings back the text", "ETA pilot station 1430" in back_note.body.toPlainText())
check("Undo brings back colour, place, size, pin and font size",
      all(now[k] == before[k] for k in ("color", "x", "y", "width", "height", "always_on_top", "font_size")))
check("the note font is still JetBrains Mono after Undo", "JetBrains Mono" in QFontInfo(back_note.body.currentFont()).family())
check("the note is back in the same place in the list", list(manager.all_notes) == before_order)
check("the note is back in the saved file", tid in [n["id"] for n in NoteStore(tmp).load()["notes"]])
check("the Undo bar goes away after Undo", not bar.isVisible())

# Undo also works when the deleted note was the only one open, and for a note deleted from the list while closed
for n in list(manager.notes.values()):
    n.close()
app.processEvents()
check("no note is open", len(manager.notes) == 0)
manager.delete_note(tid)
check("a closed note can be deleted", tid not in manager.all_notes and manager._undo_bar.isVisible())
manager.undo_delete()
check("Undo brings a closed note back without opening it", tid in manager.all_notes and tid not in manager.notes)

# two deletes: Undo twice brings both back; after the time is up nothing comes back
ids = list(manager.all_notes)[:2]
manager.delete_note(ids[0]); manager.delete_note(ids[1])
manager.undo_delete(); manager.undo_delete()
check("two deleted notes both come back, in order", list(manager.all_notes)[:2] == ids)
manager.delete_note(ids[0])
manager._undo_timer.timeout.emit()   # the 8 seconds are over
check("after the time is up the bar is gone and the note stays deleted",
      not manager._undo_bar.isVisible() and manager.undo_delete() is None and ids[0] not in manager.all_notes)
check("the time for Undo is 8 seconds", manager._undo_timer.interval() == 8000)

about = AboutDialog()
from PySide6.QtWidgets import QLabel  # noqa: E402

check("About shows the version", any(w.text() == f"Version {__version__}" for w in about.findChildren(QLabel)))
print(f"\nAll {passed} checks passed. Version {__version__}.")
