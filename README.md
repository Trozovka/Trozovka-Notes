# Simple Sticky Notes

Sticky notes for Windows that stay on top of every other window. Like the Sticky Notes that come with Windows, with more text formatting: bold, italic and a font size list from 10 to 72. Free, offline, no account.

By John Winsome Munar, Master Mariner. [captainmunar.com](https://captainmunar.com) · [GitHub](https://github.com/Trozovka)

![Simple Sticky Notes screenshot](docs/screenshot.png)

---

## For users

### What it does

- Several notes at once. Each is its own small window that you can drag and resize from any edge or corner.
- Notes stay on top of any other Windows program.
- Bold, italic, and font sizes from 10 to 72.
- Seven note colours: yellow, green, pink, purple, blue, gray, charcoal.
- Saves by itself. Text, formatting, position, size and colour come back the next time you open it.
- An icon in the notification area (next to the clock): new note, show all notes, quit.
- Nothing leaves your computer. No internet, no account, no cloud.

### How to install

1. Download `Simple Sticky Notes.exe` from the [latest release](https://github.com/Trozovka/simple-sticky-notes/releases/latest).
2. Double-click it. Nothing else needs to be installed.
3. If Windows shows "Windows protected your PC", click **More info**, then **Run anyway**. This appears because the program is not signed.

### How to use

- The app has no button on the taskbar. Use its icon in the notification area to make a new note or bring all notes to the front.
- Type in a note. Select text and use the buttons on the note for bold, italic and size.
- Drag a note by its top. Drag an edge or corner to resize it.
- The bin on a note deletes it at once. "Note deleted. Undo" then shows for 8 seconds: click **Undo** and the note is back as it was.
- Close the app from the icon in the notification area. Your notes are kept.

### Desktop shortcut (optional)

Run `create-desktop-shortcut.ps1` once in Windows PowerShell to put a "Simple Sticky Notes" icon on the Desktop. `remove-desktop-shortcut.ps1` takes it away again.

The app does not start with Windows, on purpose. An earlier version added itself to the Startup folder; Bitdefender treated that as suspicious and shut the app down together with everything running beside it. A plain Desktop shortcut avoids that.

---

## For developers

### Tech stack

- **Python 3.12 and PySide6 (Qt).** Chosen over WPF/C# to stay in line with the author's other projects, and over Tkinter because rich text (`QTextEdit`) and styling are much easier.
- No database and no sync. Notes are kept in a local `notes_data.json` when run from source, or in `%LOCALAPPDATA%\Simple Sticky Notes\` for the packaged `.exe`. Notes saved by older versions are copied over on first start.

**It must run as a native Windows process.** "Always on top of any app" is a property of the Windows window manager. A Linux GUI app, even through WSLg, can only float above other Linux windows. Run it with a Windows Python interpreter, even if the source sits on WSL.

### Run from source

Needs Python 3.12 or newer installed on Windows (not inside WSL).

```
git clone https://github.com/Trozovka/simple-sticky-notes.git
cd simple-sticky-notes
pip install -r requirements.txt
python main.py
```

To build your own `.exe`, run `build-exe.ps1`. The result is `dist\Simple Sticky Notes.exe`.

### Design notes

Before any code was written, existing open-source sticky-note projects were looked at:

| Project | Why it was not forked |
|---|---|
| PaperTodo (WPF) | Has font, size, bold and colours, but its licence is PolyForm Noncommercial, which does not allow free redistribution |
| PinnyNotes (WPF, GPL-2.0) | A real always-on-top implementation, but plain text only: no bold, italic or font size |
| li-zheng-hao/StickyNotes (MIT) | Not maintained since 2023 |
| NoteBot | No LICENSE file |
| Playork/StickyNotes | A web app (Vue), which cannot stay on top at the level of the operating system |

None was both open source and close in features, so this was written from scratch. PinnyNotes' `Topmost` window approach informed the general design, not its code.

---

## License

MIT, see [LICENSE](LICENSE). Copyright (c) 2026 John Winsome Munar.

Keywords: sticky notes Windows, always on top notes, open source sticky notes, rich text notes, offline notes, Python PySide6.
