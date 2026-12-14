"""Playhead UI primitives — the "modern" layer of playhead.

Everything here is self-contained PyQt6 and deliberately cheap to construct:
the hero card and the command palette are built once and then only mutated, so
none of this adds to the measured startup path.

Contents
--------
install_win11_chrome(hwnd)  Native Windows 11 rounded corners + dark title bar.
fade_widget(widget)         One cross-fade animation, reused by the tab switch.
ProgressRing                Antialiased animated arc, replaces the flat bar in
                            the hero card.
HeroCard                    "Continue watching" band: big title, progress ring,
                            play action.
CommandPalette              Ctrl+K fuzzy launcher over tabs, actions and videos.
"""

from __future__ import annotations

import ctypes
import os

from PyQt6.QtCore import (
    QEasingCurve,
    QPropertyAnimation,
    QRectF,
    Qt,
    QVariantAnimation,
    pyqtSignal,
)
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

# ───────────────────────────── native window chrome ─────────────────────────────

DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWCP_ROUND = 2


def install_win11_chrome(hwnd: int) -> bool:
    """Ask DWM for rounded corners + a dark title bar. No-op before Win11."""
    if os.name != "nt" or not hwnd:
        return False
    ok = False
    try:
        dark = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, ctypes.byref(dark), ctypes.sizeof(dark)
        )
        pref = ctypes.c_int(DWMWCP_ROUND)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, ctypes.byref(pref), ctypes.sizeof(pref)
        )
        ok = True
    except Exception:  # noqa: BLE001 - cosmetic only, never fail startup
        return False
    return ok


def fade_widget(widget: QWidget, duration: int = 180, start: float = 0.0) -> QPropertyAnimation:
    """Cross-fade a widget in. Keeps a reference so Qt doesn't GC the animation."""
    effect = widget.graphicsEffect()
    if not isinstance(effect, QGraphicsOpacityEffect):
        effect = QGraphicsOpacityEffect(widget)
        effect.setOpacity(start)
        widget.setGraphicsEffect(effect)

    anim = QPropertyAnimation(effect, b"opacity", widget)
    anim.setDuration(duration)
    anim.setStartValue(start)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    # Clear the effect when done: a lingering QGraphicsOpacityEffect forces the
    # whole subtree through an offscreen surface on every repaint.
    anim.finished.connect(lambda: widget.setGraphicsEffect(None))
    widget._fade_anim = anim  # type: ignore[attr-defined]
    anim.start()
    return anim


# ────────────────────────────────── progress ring ──────────────────────────────────


class ProgressRing(QWidget):
    """Antialiased arc with an animated sweep. Value is 0-100."""

    def __init__(self, size: int = 46, thickness: int = 5, parent=None):
        super().__init__(parent)
        self._value = 0
        self._shown = 0.0
        self._thickness = thickness
        self.setFixedSize(size, size)
        self._color = QColor("#a78bfa")
        self._track = QColor(255, 255, 255, 26)
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(420)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)

    def _on_anim(self, val):
        self._shown = float(val)
        self.update()

    def setColor(self, color: str):
        self._color = QColor(color)
        self.update()

    def setValue(self, value: int):  # noqa: N802 - Qt-style API
        value = max(0, min(100, int(value)))
        if value == self._value:
            return
        self._value = value
        self._anim.stop()
        self._anim.setStartValue(self._shown)
        self._anim.setEndValue(float(value))
        self._anim.start()

    def value(self) -> int:
        return self._value

    def paintEvent(self, event):  # noqa: N802 - Qt override
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pad = self._thickness / 2 + 1
        rect = QRectF(pad, pad, self.width() - 2 * pad, self.height() - 2 * pad)

        pen = QPen(self._track, self._thickness)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.drawEllipse(rect)

        if self._shown > 0:
            pen.setColor(self._color)
            p.setPen(pen)
            p.drawArc(rect, 90 * 16, -int(360 * 16 * (self._shown / 100.0)))
        p.end()


# ─────────────────────────────────── hero card ───────────────────────────────────


class HeroCard(QFrame):
    """Wide "continue watching" band: the most recent video, big and clickable."""

    play_requested = pyqtSignal(str)
    open_requested = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("HeroCard")
        self.setFixedHeight(112)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._title = ""

        root = QHBoxLayout(self)
        root.setContentsMargins(22, 16, 22, 16)
        root.setSpacing(18)

        text_col = QVBoxLayout()
        text_col.setSpacing(3)

        self.kicker = QLabel("CONTINUE WATCHING")
        self.kicker.setObjectName("HeroKicker")
        self.kicker.setFont(QFont("Inter", 8, QFont.Weight.Bold))

        self.title_label = QLabel("—")
        self.title_label.setObjectName("HeroTitle")
        self.title_label.setFont(QFont("Inter", 17, QFont.Weight.Bold))

        self.meta_label = QLabel("")
        self.meta_label.setObjectName("HeroMeta")
        self.meta_label.setFont(QFont("Inter", 10))

        text_col.addWidget(self.kicker)
        text_col.addWidget(self.title_label)
        text_col.addWidget(self.meta_label)
        text_col.addStretch()
        root.addLayout(text_col, 1)

        self.ring = ProgressRing(size=58, thickness=6, parent=self)
        root.addWidget(self.ring, 0, Qt.AlignmentFlag.AlignVCenter)

        self.play_btn = QPushButton("▶  Resume")
        self.play_btn.setObjectName("HeroPlay")
        self.play_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.play_btn.setFixedHeight(34)
        self.play_btn.clicked.connect(lambda: self.play_requested.emit(self._title))
        root.addWidget(self.play_btn, 0, Qt.AlignmentFlag.AlignVCenter)

        self.open_btn = QPushButton("📁")
        self.open_btn.setObjectName("HeroIcon")
        self.open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_btn.setFixedSize(34, 34)
        self.open_btn.clicked.connect(lambda: self.open_requested.emit(self._title))
        root.addWidget(self.open_btn, 0, Qt.AlignmentFlag.AlignVCenter)

    def set_entry(self, title: str, meta: str, progress: int, accent: str = "#a78bfa"):
        if title != self._title:
            self._title = title
            display = title if len(title) <= 74 else title[:71] + "…"
            self.title_label.setText(display)
            self.title_label.setToolTip(title)
            fade_widget(self.title_label, 200, 0.25)
        self.meta_label.setText(meta)
        self.ring.setColor(accent)
        self.ring.setValue(progress)

    def clear(self):
        self._title = ""
        self.title_label.setText("Nothing watched yet")
        self.meta_label.setText("Play something in PotPlayer and it will show up here.")
        self.ring.setValue(0)
        self.play_btn.setEnabled(False)


# ──────────────────────────────── command palette ────────────────────────────────


class CommandPalette(QDialog):
    """Ctrl+K launcher. Fuzzy-filters a list of (label, hint, action_id) tuples."""

    activated = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setModal(True)
        self._entries = []

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.panel = QFrame()
        self.panel.setObjectName("PalettePanel")
        panel_layout = QVBoxLayout(self.panel)
        panel_layout.setContentsMargins(14, 14, 14, 10)
        panel_layout.setSpacing(8)

        self.input = QLineEdit()
        self.input.setObjectName("PaletteInput")
        self.input.setPlaceholderText("Search videos, series, actions…")
        self.input.textChanged.connect(self._refilter)
        self.input.returnPressed.connect(self._run_current)
        panel_layout.addWidget(self.input)

        self.list = QListWidget()
        self.list.setObjectName("PaletteList")
        self.list.itemActivated.connect(self._run_item)
        self.list.setUniformItemSizes(True)
        panel_layout.addWidget(self.list)

        hint = QLabel("↑↓ move    ↵ open    esc close")
        hint.setObjectName("PaletteHint")
        hint.setAlignment(Qt.AlignmentFlag.AlignRight)
        panel_layout.addWidget(hint)

        outer.addWidget(self.panel)
        self.resize(620, 430)

    # -- data ---------------------------------------------------------------

    def set_entries(self, entries):
        """entries: iterable of (label, hint, action_id, group)."""
        self._entries = list(entries)
        self.input.clear()
        self._refilter("")

    def open_centered(self, parent: QWidget | None = None):
        host = parent or self.parentWidget()
        if host is not None:
            geo = host.geometry()
            self.move(geo.center().x() - self.width() // 2,
                      geo.center().y() - self.height() // 2)
        self.input.clear()
        self._refilter("")
        self.show()
        self.input.setFocus()

    # -- filtering ----------------------------------------------------------

    def _score(self, needle: str, haystack: str) -> int:
        """Cheap subsequence score: consecutive runs and a prefix win."""
        if not needle:
            return 1
        hay = haystack.lower()
        if hay.startswith(needle):
            return 1000 - len(hay)
        idx = hay.find(needle)
        if idx >= 0:
            return 600 - idx - len(hay)
        pos, score = 0, 0
        for ch in needle:
            found = hay.find(ch, pos)
            if found < 0:
                return -1
            score += 10 if found == pos else 1
            pos = found + 1
        return score

    def _refilter(self, text: str):
        needle = text.strip().lower()
        self.list.clear()
        scored = []
        for label, hint, action_id, group in self._entries:
            s = self._score(needle, f"{label} {hint} {group}")
            if s >= 0:
                scored.append((s, label, hint, action_id, group))
        scored.sort(key=lambda t: (-t[0], t[1].lower()))
        for _s, label, hint, action_id, group in scored[:60]:
            item = QListWidgetItem(f"{label}    ·  {group}")
            item.setData(Qt.ItemDataRole.UserRole, action_id)
            item.setToolTip(hint)
            self.list.addItem(item)
        if self.list.count():
            self.list.setCurrentRow(0)

    # -- actions ------------------------------------------------------------

    def _run_item(self, item: QListWidgetItem):
        action_id = item.data(Qt.ItemDataRole.UserRole)
        self.hide()
        if action_id:
            self.activated.emit(str(action_id))

    def _run_current(self):
        item = self.list.currentItem()
        if item is not None:
            self._run_item(item)

    def keyPressEvent(self, event):  # noqa: N802
        if event.key() == Qt.Key.Key_Escape:
            self.hide()
            return
        if event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Up):
            self.list.setFocus()
            self.list.keyPressEvent(event)
            self.input.setFocus()
            return
        super().keyPressEvent(event)


class VideoDetailsDialog(QDialog):
    """Everything the app knows about one video, in one sheet.

    Read-only - the actions it offers (play / open folder / copy path) are
    delegated back to the main window through signals.
    """

    play_requested = pyqtSignal(str)
    open_requested = pyqtSignal(str)
    copy_requested = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Video details")
        self.setModal(True)
        self.setMinimumWidth(760)
        self._title = ""

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 16)
        root.setSpacing(16)

        head = QHBoxLayout()
        head.setSpacing(18)

        self.thumb = QLabel()
        self.thumb.setObjectName("DetailThumb")
        self.thumb.setFixedSize(304, 171)
        self.thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        head.addWidget(self.thumb, 0, Qt.AlignmentFlag.AlignTop)

        col = QVBoxLayout()
        col.setSpacing(7)
        self.title_lbl = QLabel("—")
        self.title_lbl.setObjectName("DetailTitle")
        self.title_lbl.setWordWrap(True)
        self.sub_lbl = QLabel("")
        self.sub_lbl.setObjectName("DetailSub")
        self.sub_lbl.setWordWrap(True)
        self.chips_lbl = QLabel("")
        self.chips_lbl.setObjectName("DetailChips")
        self.chips_lbl.setWordWrap(True)
        self.pbar = QProgressBar()
        self.pbar.setTextVisible(False)
        self.pbar.setFixedHeight(6)
        self.pbar.setRange(0, 100)

        col.addWidget(self.title_lbl)
        col.addWidget(self.sub_lbl)
        col.addWidget(self.chips_lbl)
        col.addSpacing(4)
        col.addWidget(self.pbar)
        col.addStretch(1)
        head.addLayout(col, 1)
        root.addLayout(head)

        self._grid = QGridLayout()
        self._grid.setHorizontalSpacing(20)
        self._grid.setVerticalSpacing(9)
        self._grid.setColumnStretch(0, 0)
        self._grid.setColumnStretch(1, 1)
        host = QWidget()
        host.setLayout(self._grid)
        root.addWidget(host)

        btns = QHBoxLayout()
        btns.setSpacing(8)
        self.btn_copy = QPushButton("Copy path")
        self.btn_open = QPushButton("📁  Open folder")
        self.btn_play = QPushButton("▶  Play")
        self.btn_play.setProperty("class", "primary")
        self.btn_close = QPushButton("Close")
        self.btn_copy.clicked.connect(lambda: self.copy_requested.emit(self._title))
        self.btn_open.clicked.connect(lambda: self.open_requested.emit(self._title))
        self.btn_play.clicked.connect(lambda: self.play_requested.emit(self._title))
        self.btn_close.clicked.connect(self.hide)
        btns.addWidget(self.btn_copy)
        btns.addWidget(self.btn_open)
        btns.addStretch(1)
        btns.addWidget(self.btn_close)
        btns.addWidget(self.btn_play)
        root.addLayout(btns)

    def set_data(self, data: dict):
        """data: title, subtitle, chips, progress, rows[(key, value)], thumb(QPixmap|None)"""
        self._title = data.get("title", "")
        self.title_lbl.setText(data.get("display") or self._title)
        self.sub_lbl.setText(data.get("subtitle", ""))
        self.chips_lbl.setText("   ".join(data.get("chips", [])))
        self.pbar.setValue(int(data.get("progress", 0) or 0))

        pixmap = data.get("thumb")
        if pixmap is not None and not pixmap.isNull():
            self.thumb.setPixmap(pixmap)
        else:
            self.thumb.clear()
            self.thumb.setText("No preview captured yet")

        while self._grid.count():
            item = self._grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        for i, (key, value) in enumerate(data.get("rows", [])):
            k = QLabel(key.upper())
            k.setObjectName("DetailKey")
            v = QLabel(str(value))
            v.setObjectName("DetailValue")
            v.setWordWrap(True)
            v.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self._grid.addWidget(k, i, 0, Qt.AlignmentFlag.AlignTop)
            self._grid.addWidget(v, i, 1)

    def open_centered(self, parent=None):
        host = parent or self.parentWidget()
        # Size to the content (long paths wrap), capped so it never exceeds the
        # screen. A hard cap clipped the LOCATION row.
        self.setFixedHeight(min(self.sizeHint().height(), 860))
        self.setMinimumWidth(760)
        if host is not None:
            geo = host.geometry()
            self.move(geo.center().x() - self.width() // 2,
                      max(0, geo.center().y() - self.height() // 2))
        self.show()
