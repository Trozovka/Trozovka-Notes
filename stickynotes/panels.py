"""Notes List, Settings, and About panels — everything that isn't an individual note window."""

import webbrowser
from stickynotes import __version__
from html.parser import HTMLParser

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QGuiApplication
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
    QSizePolicy,
)

from .palette import DEFAULT_COLOR, PALETTE


class _PlainTextExtractor(HTMLParser):
    _SKIPPED_TAGS = {"style", "script", "head"}

    def __init__(self):
        super().__init__()
        self.parts = []
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in self._SKIPPED_TAGS:
            self._skip_depth += 1

    def handle_endtag(self, tag):
        if tag in self._SKIPPED_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data):
        if self._skip_depth == 0:
            self.parts.append(data)

    def text(self):
        return "".join(self.parts).strip()


def _snippet(html, length=48):
    parser = _PlainTextExtractor()
    try:
        parser.feed(html or "")
    except Exception:
        return "(empty note)"
    text = " ".join(parser.text().split())
    if not text:
        return "(empty note)"
    if len(text) > length:
        return text[: length - 1] + "…"
    return text


class _NoteRow(QWidget):
    """A clickable list row. Its own background opens the note; the delete
    button is a real child widget, so it gets its own click first."""

    def __init__(self, note_id, on_open):
        super().__init__()
        self._note_id = note_id
        self._on_open = on_open
        self.setCursor(Qt.PointingHandCursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._on_open(self._note_id)
        super().mousePressEvent(event)


class NotesListPanel(QWidget):
    def __init__(self, get_notes, on_open, on_new, on_delete, on_settings):
        super().__init__()
        self._get_notes = get_notes
        self._on_open = on_open
        self._on_new = on_new
        self._on_delete = on_delete
        self._on_settings = on_settings

        self.setWindowTitle("Notes List")
        self.setWindowFlags(Qt.Tool | Qt.WindowStaysOnTopHint)
        self.resize(300, 420)

        layout = QVBoxLayout(self)

        top_icon_font = QFont("Segoe UI", 15)

        top = QHBoxLayout()
        new_btn = QToolButton()
        new_btn.setText("+")
        new_btn.setFont(top_icon_font)
        new_btn.setToolTip("New note")
        new_btn.clicked.connect(self._new_clicked)
        top.addWidget(new_btn)

        title = QLabel("Notes")
        title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        top.addWidget(title, 1, Qt.AlignCenter)

        settings_btn = QToolButton()
        settings_btn.setText("⚙")
        settings_btn.setFont(top_icon_font)
        settings_btn.setToolTip("Settings")
        settings_btn.clicked.connect(self._on_settings)
        top.addWidget(settings_btn)

        layout.addLayout(top)

        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(QAbstractItemView.NoSelection)
        self.list_widget.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        layout.addWidget(self.list_widget)

    def _new_clicked(self):
        self._on_new()
        self.refresh()

    def refresh(self):
        self.list_widget.clear()
        notes = sorted(
            self._get_notes().values(),
            key=lambda n: n.get("updated_at", 0),
            reverse=True,
        )
        for note in notes:
            note_id = note.get("id")
            row = _NoteRow(note_id, self._open_and_refresh)
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(6, 6, 6, 6)

            colors = PALETTE.get(note.get("color"), PALETTE[DEFAULT_COLOR])
            swatch = QLabel()
            swatch.setFixedSize(16, 16)
            swatch.setStyleSheet(f"background-color: {colors['body']}; border-radius: 4px;")
            row_layout.addWidget(swatch)

            text_label = QLabel(_snippet(note.get("html", "")))
            # The text gives way on a narrow list, so the bin is always in view.
            text_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            text_label.setMinimumWidth(0)
            row_layout.addWidget(text_label, 1)

            delete_btn = QToolButton()
            delete_btn.setText("🗑")
            delete_btn.setFont(QFont("Segoe UI", 13))
            delete_btn.setToolTip("Delete note")
            delete_btn.clicked.connect(lambda checked=False, nid=note_id: self._delete_clicked(nid))
            row_layout.addWidget(delete_btn)

            item = QListWidgetItem()
            item.setSizeHint(row.sizeHint())
            self.list_widget.addItem(item)
            self.list_widget.setItemWidget(item, row)

    def _open_and_refresh(self, note_id):
        self._on_open(note_id)
        self.hide()

    def _delete_clicked(self, note_id):
        self._on_delete(note_id)
        self.refresh()


class SettingsDialog(QDialog):
    def __init__(self, settings, on_change, on_about, parent=None):
        super().__init__(parent)
        # NotesListPanel (the usual opener) is WindowStaysOnTopHint; without
        # this flag too, this modal dialog could render behind it — invisible,
        # but still blocking the whole app via its modal event loop.
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("Settings")
        self._settings = dict(settings)
        self._on_change = on_change

        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("Default color for new notes"))
        self.color_combo = QComboBox()
        for key in PALETTE:
            self.color_combo.addItem(key.capitalize(), key)
        idx = self.color_combo.findData(self._settings.get("default_color", DEFAULT_COLOR))
        if idx >= 0:
            self.color_combo.setCurrentIndex(idx)
        layout.addWidget(self.color_combo)

        hint = QLabel("A deleted note can be brought back with Undo for a few seconds.")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        help_btn = QPushButton("Help && Feedback")
        help_btn.clicked.connect(self._open_help)
        layout.addWidget(help_btn)

        about_btn = QPushButton("About")
        about_btn.clicked.connect(on_about)
        layout.addWidget(about_btn)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _open_help(self):
        webbrowser.open("https://github.com/Trozovka/simple-sticky-notes/issues")

    def _accept(self):
        self._on_change(
            {
                "default_color": self.color_combo.currentData(),
            }
        )
        self.accept()


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("About Simple Sticky Notes")
        self.setFixedWidth(320)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        heart_row = QLabel("💛 🖤 💛")
        heart_row.setAlignment(Qt.AlignCenter)
        heart_row.setFont(QFont("Segoe UI", 18))
        layout.addWidget(heart_row)

        caption = QLabel("It's FOSS, Hell Yeah!")
        caption.setAlignment(Qt.AlignCenter)
        caption.setFont(QFont("Segoe UI", 15, QFont.Bold))
        layout.addWidget(caption)

        body = QLabel(
            "Simple Sticky Notes is a free, open-source project by John Winsome Munar, "
            "Master Mariner — "
            "no ads, no tracking, no account required. Just notes, on your "
            "desktop, the way they should be."
        )
        body.setWordWrap(True)
        body.setAlignment(Qt.AlignCenter)
        layout.addWidget(body)

        version = QLabel(f"Version {__version__}")
        version.setAlignment(Qt.AlignCenter)
        layout.addWidget(version)

        link = QLabel(
            '<a href="https://captainmunar.com">Website: captainmunar.com</a><br>'
            '<a href="https://github.com/Trozovka/simple-sticky-notes">'
            "Source code on GitHub</a>"
        )
        link.setOpenExternalLinks(True)
        link.setAlignment(Qt.AlignCenter)
        layout.addWidget(link)

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)


class UndoBar(QWidget):
    """A small bar, "Note deleted.  Undo", shown where the deleted note was.
    It is its own window, so it also works when no note is left open."""

    def __init__(self, on_undo):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowTitle("Note deleted")
        self.setObjectName("undoBar")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(
            "#undoBar { background: #2B2B2B; border: 1px solid #555555; }"
            "QLabel { color: #F2F2F2; font-size: 10pt; }"
            "QPushButton { color: #FFE066; background: transparent; border: none;"
            " font-size: 10pt; font-weight: bold; padding: 4px 8px; }"
            "QPushButton:hover { text-decoration: underline; }"
        )
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 8, 8, 8)
        row.setSpacing(12)
        self.label = QLabel("Note deleted.")
        row.addWidget(self.label)
        self.undo_btn = QPushButton("Undo")
        self.undo_btn.setCursor(Qt.PointingHandCursor)
        self.undo_btn.setToolTip("Bring the note back")
        self.undo_btn.clicked.connect(on_undo)
        row.addWidget(self.undo_btn)

    def show_at(self, anchor):
        """anchor: the rectangle of the deleted note (or of the Notes List)."""
        self.adjustSize()
        screen = QGuiApplication.screenAt(anchor.center()) if anchor is not None else None
        screen = screen or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        if anchor is not None:
            x = anchor.center().x() - self.width() // 2
            y = anchor.center().y() - self.height() // 2
        else:
            x = area.center().x() - self.width() // 2
            y = area.bottom() - self.height() - 60
        x = max(area.left() + 8, min(x, area.right() - self.width() - 8))
        y = max(area.top() + 8, min(y, area.bottom() - self.height() - 8))
        self.move(x, y)
        self.show()
        self.raise_()
