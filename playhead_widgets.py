"""Playhead component set — the visual building blocks of the revamped UI.

Each component deliberately exposes the attribute names the existing update
methods in `playhead.py` already use (`img_label`, `name_label`, `meta_label`,
`pbar`, `btn_play`, ...), so the rendering logic did not have to be rewritten
around a new contract — only the composition changed.

Components
----------
VideoCard   16:9 poster card with flush progress line, hover border, action row.
ListRow     Compact 64 px row: thumbnail, title, progress, actions.
HeroBanner  Cinematic "continue watching" panel with a blurred backdrop.
Segmented   Pill container for the grid/list toggle.
"""

from __future__ import annotations

from PyQt6.QtCore import QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

import playhead_theme as T

__all__ = ["VideoCard", "ListRow", "HeroBanner", "Segmented", "make_icon_button"]


_ICON_FONTS = ("Segoe Fluent Icons", "Segoe MDL2 Assets")


def icon_font(pixel_size: int = 12):
    """A monochrome icon font that actually obeys the text colour.

    Emoji glyphs render from Segoe UI Emoji in their own colours and ignore QSS
    `color`, so the card bar uses Segoe Fluent Icons codepoints instead.
    """
    from PyQt6.QtGui import QFontDatabase

    fams = set(QFontDatabase.families())
    fam = next((f for f in _ICON_FONTS if f in fams), None)
    f = QFont(fam or "Segoe UI")
    f.setPixelSize(pixel_size)
    return f


# Segoe Fluent Icons / MDL2 codepoints
GLYPH_FOLDER = "\ue8b7"
GLYPH_INFO = "\ue946"
GLYPH_DELETE = "\ue74d"


def make_icon_button(glyph: str, size: int = 28, tooltip: str = "") -> QPushButton:
    btn = QPushButton(glyph)
    btn.setProperty("class", "secondary")
    btn.setFixedSize(size, size)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    if tooltip:
        btn.setToolTip(tooltip)
    return btn


class _Thumb(QLabel):
    """16:9 image surface that paints its own placeholder when empty."""

    def __init__(self, w: int, h: int, radius: int = T.R_THUMB, parent=None):
        super().__init__(parent)
        self._radius = radius
        self._glyph = "🎬"
        self.setFixedSize(w, h)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setScaledContents(False)

    def paintEvent(self, a0):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, self.width(), self.height()), self._radius, self._radius)

        px = self.pixmap()
        if px is not None and not px.isNull():
            p.setClipPath(path)
            scaled = px.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            p.drawPixmap(
                (self.width() - scaled.width()) // 2,
                (self.height() - scaled.height()) // 2,
                scaled,
            )
            p.setClipping(False)
            # hairline edge so bright frames don't bleed into the card
            p.setPen(QPen(QColor(255, 255, 255, 20), 1))
            p.drawPath(path)
        else:
            p.fillPath(path, QColor(0, 0, 0, 90))
            p.setPen(QPen(QColor(255, 255, 255, 16), 1))
            p.drawPath(path)
            p.setPen(QPen(QColor(255, 255, 255, 46)))
            f = QFont("Segoe UI Emoji", int(self.height() * 0.24))
            p.setFont(f)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self._glyph)
        p.end()

    def set_image(self, pixmap):
        self.setPixmap(pixmap if pixmap is not None else QPixmap())
        self.update()


CARD_RATIO = 0.70        # card height as a fraction of its width

# Live-tunable card appearance. The Settings tab writes these through
# `set_card_appearance`; painting reads them on every frame, so a change shows
# up without rebuilding the grid.
THUMB_ZOOM = 1.10        # thumbnail crop tightness (1.0 = exact cover fit)
UP_SHIFT = 5             # px the crop is lifted, keeping the subject above the scrim
SCRIM_START = 0.30       # where the fade begins, as a fraction of card height
SCRIM_DEPTH = 0.55       # scrim luminance multiplier (< 1 = darker, deeper shadow)

ZOOM_MIN, ZOOM_MAX = 1.00, 1.35
SCRIM_START_MIN, SCRIM_START_MAX = 0.10, 0.62
SCRIM_DEPTH_MIN, SCRIM_DEPTH_MAX = 0.20, 1.00


def set_card_appearance(zoom=None, scrim_start=None, scrim_depth=None) -> dict:
    """Update the live card appearance knobs; returns the full applied state.

    Values are clamped to their sane ranges so a bad settings.json can never
    squeeze the fade off the card or scale the thumbnail to nothing.
    """
    global THUMB_ZOOM, SCRIM_START, SCRIM_DEPTH
    if zoom is not None:
        THUMB_ZOOM = min(ZOOM_MAX, max(ZOOM_MIN, float(zoom)))
    if scrim_start is not None:
        SCRIM_START = min(SCRIM_START_MAX, max(SCRIM_START_MIN, float(scrim_start)))
    if scrim_depth is not None:
        SCRIM_DEPTH = min(SCRIM_DEPTH_MAX, max(SCRIM_DEPTH_MIN, float(scrim_depth)))
    return {
        "zoom": THUMB_ZOOM,
        "scrim_start": SCRIM_START,
        "scrim_depth": SCRIM_DEPTH,
    }


def card_appearance() -> dict:
    return {
        "zoom": THUMB_ZOOM,
        "scrim_start": SCRIM_START,
        "scrim_depth": SCRIM_DEPTH,
    }


class _Bleed(QLabel):
    """Full-bleed backdrop.

    The card owns the geometry: this widget always covers the whole card, paints
    its pixmap with `KeepAspectRatioByExpanding` (centre-cropped, never letterboxed)
    clipped to the card radius, and is transparent to the mouse so clicks reach
    the card underneath.
    """

    def __init__(self, card, radius: int = T.R_CARD):
        super().__init__(card)
        self._card = card
        self._radius = radius
        self._scale_key = None
        self._scale_px = None
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setScaledContents(False)

    # The legacy resize paths call these; the card's own geometry must win.
    def setFixedSize(self, *args):  # noqa: N802
        return

    def resize(self, *args):  # noqa: D401
        return

    def size(self):
        return self._card.size()

    def rect(self):
        return self._card.rect()

    def paintEvent(self, a0):  # noqa: N802
        w, h = self._card.width(), self._card.height()
        if w <= 0 or h <= 0:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, w, h), self._radius, self._radius)
        p.setClipPath(path)

        px = self.pixmap()
        if px is not None and not px.isNull():
            # Repaints are frequent (hover, scroll); scaling every frame for every
            # card costs real milliseconds, so cache the last cover-crop.
            key = (px.cacheKey(), w, h, round(THUMB_ZOOM, 3))
            if key != self._scale_key:
                self._scale_key = key
                # THUMB_ZOOM crops tighter than the card (subject reads larger),
                # UP_SHIFT lifts the crop so the subject clears the bottom scrim.
                self._scale_px = px.scaled(
                    QSize(int(w * THUMB_ZOOM), int(h * THUMB_ZOOM)),
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                )
            scaled = self._scale_px or px
            p.drawPixmap(
                (w - scaled.width()) // 2,
                (h - scaled.height()) // 2 - UP_SHIFT,
                scaled,
            )
        else:
            p.fillPath(path, QColor(255, 255, 255, 8))
            p.setPen(QPen(QColor(255, 255, 255, 46)))
            f = QFont("Segoe UI Emoji", max(14, int(h * 0.13)))
            p.setFont(f)
            p.drawText(
                QRectF(0, 0, w, h * 0.55),
                int(Qt.AlignmentFlag.AlignCenter),
                "🎬",
            )

        p.setClipping(False)
        p.setPen(QPen(QColor(255, 255, 255, 16), 1))
        p.drawPath(path)
        p.end()

    def set_image(self, pixmap):
        self.setPixmap(pixmap if pixmap is not None else QPixmap())
        self.update()


class _Scrim(QWidget):
    """Vertical fade: keeps the top of the frame readable and dissolves the
    image into the card surface at the bottom, where the text and buttons sit."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.base = QColor(12, 13, 17)

    def set_base(self, color):
        c = QColor(color) if not isinstance(color, QColor) else color
        if c.isValid():
            self.base = c
            self.update()

    def paintEvent(self, a0):  # noqa: N802
        w, h = self.width(), self.height()
        if w <= 0 or h <= 0:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, w, h), T.R_CARD, T.R_CARD)
        p.setClipPath(path)

        # Darkened base: the scrim must read as a deep shadow, not a tinted wash.
        # SCRIM_DEPTH scales luminance, so 0.55 is the tuned default and lower
        # values push the card toward pure black.
        r = int(self.base.red() * SCRIM_DEPTH)
        g = int(self.base.green() * SCRIM_DEPTH)
        b = int(self.base.blue() * SCRIM_DEPTH)

        # SCRIM_START is the height (as a fraction of the card) where the fade
        # begins; everything below ramps to fully opaque over the next 44% of the
        # card so the bottom band is always solid enough to hide the player chrome.
        start = min(0.90, max(0.02, SCRIM_START))
        solid = min(0.96, start + 0.44)
        span = max(0.001, solid - start)
        clear_at = min(start * 0.4, 0.22)

        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0.00, QColor(0, 0, 0, 42))                       # faint top vignette for card edge definition
        grad.setColorAt(clear_at, QColor(0, 0, 0, 0))                    # clear focal zone
        grad.setColorAt(start, QColor(r, g, b, 30))                      # fade begins here
        grad.setColorAt(start + span * 0.36, QColor(r, g, b, 110))       # deep veil behind the title
        grad.setColorAt(start + span * 0.72, QColor(r, g, b, 195))       # near-solid behind meta
        grad.setColorAt(solid, QColor(r, g, b, 255))                     # solid, above the dock
        grad.setColorAt(1.00, QColor(r, g, b, 255))                      # 100% masks native player scrub bars!
        p.fillPath(path, QBrush(grad))
        p.end()


class VideoCard(QFrame):
    """Poster card: the frame is the image.

    The thumbnail covers the entire card, a scrim fades it into the card surface
    at the bottom, and the title / progress / actions float on top. Attribute
    names are unchanged (`img_label`, `name_label`, `pbar`, `btn_play`, ...) so
    the existing render path keeps working.
    """

    bleed = True

    def __init__(self, width: int, parent=None):
        super().__init__(parent)
        self.setObjectName("DashboardCard")
        self._ready = False
        self._width = width
        self.loaded_thumbnail_path = None
        self.loaded_thumbnail_mtime = 0

        self.img_label = _Bleed(self)
        self._scrim = _Scrim(self)

        self._overlay = QWidget(self)
        lay = QVBoxLayout(self._overlay)
        lay.setContentsMargins(10, 4, 10, 8)
        lay.setSpacing(3)
        lay.addStretch(1)

        self.name_label = QLabel("", self._overlay)
        self.name_label.setWordWrap(True)
        self.name_label.setMaximumHeight(34)
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignLeft)
        self.name_label.setStyleSheet(
            "color:#ffffff; font-size:12px; font-weight:700;"
            "background:transparent; border:none; margin:0px; padding:0px;"
        )
        lay.addWidget(self.name_label)

        self.meta_label = QLabel("", self._overlay)
        self.meta_label.setStyleSheet(
            "color:rgba(255,255,255,0.74); font-size:10px; font-weight:500;"
            "background:transparent; border:none; margin:0px; padding:0px;"
        )
        lay.addWidget(self.meta_label)

        # Denser second line, only when the dashboard's Details toggle is on.
        self.detail_label = QLabel("", self._overlay)
        self.detail_label.setStyleSheet(
            "color:rgba(255,255,255,0.50); font-size:9.5px;"
            "background:transparent; border:none; margin:0px; padding:0px;"
        )
        self.detail_label.hide()
        lay.addWidget(self.detail_label)

        self.pbar = QProgressBar(self._overlay)
        self.pbar.setTextVisible(False)
        self.pbar.setFixedHeight(3)
        self.pbar.setStyleSheet(
            "QProgressBar{max-height:3px;min-height:3px;border:0;"
            "background:rgba(255,255,255,0.18);border-radius:1.5px;margin:1px 0px;}"
            "QProgressBar::chunk{border-radius:1.5px;}"
        )
        lay.addWidget(self.pbar)

        # ── compact floating action dock capsule ─────────────────────────────
        self.action_dock = QFrame(self._overlay)
        self.action_dock.setObjectName("CardActionDock")
        dock_lay = QHBoxLayout(self.action_dock)
        dock_lay.setContentsMargins(4, 3, 4, 3)
        dock_lay.setSpacing(4)

        self.btn_play = QPushButton("▸ Play", self.action_dock)
        self.btn_play.setObjectName("CardPlayBtn")
        self.btn_play.setFixedHeight(24)
        self.btn_play.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_play.setToolTip("Play this video in PotPlayer")
        dock_lay.addWidget(self.btn_play, 1)

        self.btn_fav = make_icon_button("☆", 24, "Add / remove favourite")
        self.btn_folder = make_icon_button(GLYPH_FOLDER, 24, "Open containing folder")
        self.btn_info = make_icon_button(GLYPH_INFO, 24, "Video details")
        self.btn_delete = make_icon_button(GLYPH_DELETE, 24, "Remove from history records")

        ico = icon_font(12)
        for b in (self.btn_fav, self.btn_folder, self.btn_info, self.btn_delete):
            b.setObjectName("CardActionBtn")
            b.setFixedSize(24, 24)
            if b is not self.btn_fav:
                b.setFont(ico)
            dock_lay.addWidget(b)
        lay.addWidget(self.action_dock)

        self.setFixedWidth(width)
        self._lock_height()
        self._ready = True

    # ── geometry ──────────────────────────────────────────────────────────────
    def resizeEvent(self, a0):  # noqa: N802
        super().resizeEvent(a0)
        r = self.rect()
        self.img_label.setGeometry(r)
        self._scrim.setGeometry(r)
        self._overlay.setGeometry(r)
        self.img_label.lower()
        self._scrim.raise_()
        self._overlay.raise_()

    def setFixedWidth(self, w: int):  # noqa: N802
        # keep the backdrop in sync when the size slider moves
        super().setFixedWidth(w)
        if getattr(self, "_ready", False):
            self._width = w
            self._lock_height()

    def _resize_thumb(self):
        self._lock_height()

    def _lock_height(self):
        """Height is a ratio of the width, but never less than the overlay needs.

        Full-bleed means the text sits *inside* the image, so the card has to be
        tall enough for image + title + meta + bar + button. Pinning it also keeps
        a two-line title from making one card taller than its neighbours.
        """
        w = max(80, self._width)
        block = 20 + 13 + 3 + 30 + 3 * 3               # title + meta + bar + dock + spacing
        if self.detail_label.isVisible():
            block += 13 + 3
        floor = block + 12 + 25                        # margins + visible thumbnail top
        self.setFixedHeight(max(int(w * CARD_RATIO), floor))

    # ── theme hook ────────────────────────────────────────────────────────────
    def set_scrim_color(self, color):
        self._scrim.set_base(color)

    # convenience used by the new render path
    def set_progress(self, pct: int):
        self.pbar.setValue(max(0, min(100, int(pct))))

    def set_meta_text(self, text: str):
        self.meta_label.setText(text)

    def set_title_text(self, text: str):
        self.name_label.setText(text)


class ListRow(QFrame):
    """Compact row: thumb, title, progress text, thin bar, actions."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("DashboardListRow")
        self.setFixedHeight(66)

        root = QHBoxLayout(self)
        root.setContentsMargins(10, 8, 12, 8)
        root.setSpacing(12)

        self.img_label = _Thumb(84, 47, 8, self)
        root.addWidget(self.img_label)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(3)

        self.title_lbl = QLabel("", self)
        self.title_lbl.setStyleSheet("color:rgba(255,255,255,0.92); font-size:12.5px; font-weight:600;")
        self.prog_lbl = QLabel("", self)
        self.prog_lbl.setStyleSheet("color:rgba(255,255,255,0.56); font-size:10.5px;")

        text_col.addStretch()
        text_col.addWidget(self.title_lbl)
        text_col.addWidget(self.prog_lbl)
        text_col.addStretch()
        root.addLayout(text_col, 1)

        self.fav_lbl = QLabel("", self)
        self.fav_lbl.setFixedWidth(16)
        self.fav_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self.fav_lbl)

        self.pbar = QProgressBar(self)
        self.pbar.setTextVisible(False)
        self.pbar.setFixedSize(96, 4)
        self.pbar.setStyleSheet("QProgressBar{max-height:4px;min-height:4px;border-radius:2px;}"
                                "QProgressBar::chunk{border-radius:2px;}")
        root.addWidget(self.pbar)

        self.btn_play = make_icon_button("▶", 30, "Play")
        self.btn_folder = make_icon_button("📁", 30, "Open folder")
        self.btn_info = make_icon_button("ⓘ", 30, "Video details")
        self.btn_delete = make_icon_button("🗑", 30, "Remove from history records")
        for b in (self.btn_play, self.btn_folder, self.btn_info, self.btn_delete):
            root.addWidget(b)

    def set_favourite(self, is_fav: bool, accent: str):
        self.fav_lbl.setText("★" if is_fav else "")
        self.fav_lbl.setStyleSheet(
            f"color:{accent}; font-size:14px; background:transparent;" if is_fav else "background:transparent;"
        )


class Segmented(QFrame):
    """Pill container that visually groups the grid/list toggle buttons."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Segmented")
        self.setStyleSheet(
            "#Segmented { background-color: rgba(255,255,255,0.035);"
            " border: 1px solid rgba(255,255,255,0.07); border-radius: 11px; }"
        )
        self._lay = QHBoxLayout(self)
        self._lay.setContentsMargins(3, 3, 3, 3)
        self._lay.setSpacing(2)

    def add(self, widget: QWidget):
        self._lay.addWidget(widget)


class HeroBanner(QFrame):
    """Cinematic continue-watching panel: backdrop, scrim, title, ring, actions."""

    play_requested = pyqtSignal(str)
    open_requested = pyqtSignal(str)

    def __init__(self, ring_factory=None, parent=None):
        super().__init__(parent)
        self.setObjectName("HeroCard")
        self.setFixedHeight(158)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._title = ""
        self._backdrop = None
        self._radius = T.R_HERO
        self._accent = QColor("#a78bfa")
        self._bg = QColor("#12121e")

        root = QHBoxLayout(self)
        root.setContentsMargins(26, 22, 22, 22)
        root.setSpacing(20)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(6)

        self.kicker = QLabel("CONTINUE WATCHING", self)
        self.kicker.setObjectName("HeroKicker")

        self.title_label = QLabel("—", self)
        self.title_label.setObjectName("HeroTitle")

        meta_row = QHBoxLayout()
        meta_row.setContentsMargins(0, 0, 0, 0)
        meta_row.setSpacing(8)
        self.meta_label = QLabel("", self)
        self.meta_label.setObjectName("HeroMeta")
        self.chip = QLabel("", self)
        self.chip.setObjectName("HeroChip")
        self.chip.hide()
        meta_row.addWidget(self.chip, 0, Qt.AlignmentFlag.AlignVCenter)
        meta_row.addWidget(self.meta_label, 0, Qt.AlignmentFlag.AlignVCenter)
        meta_row.addStretch(1)

        text_col.addWidget(self.kicker)
        text_col.addWidget(self.title_label)
        text_col.addLayout(meta_row)
        text_col.addStretch(1)
        root.addLayout(text_col, 1)

        self.ring = ring_factory(self) if ring_factory else QWidget(self)
        root.addWidget(self.ring, 0, Qt.AlignmentFlag.AlignVCenter)

        self.play_btn = QPushButton("▶  Resume", self)
        self.play_btn.setObjectName("HeroPlay")
        self.play_btn.setFixedHeight(38)
        self.play_btn.setMinimumWidth(124)
        self.play_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.play_btn.clicked.connect(lambda: self.play_requested.emit(self._title))
        root.addWidget(self.play_btn, 0, Qt.AlignmentFlag.AlignVCenter)

        self.open_btn = QPushButton("📁", self)
        self.open_btn.setObjectName("HeroIcon")
        self.open_btn.setFixedSize(38, 38)
        self.open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_btn.clicked.connect(lambda: self.open_requested.emit(self._title))
        root.addWidget(self.open_btn, 0, Qt.AlignmentFlag.AlignVCenter)

    # -- theming ------------------------------------------------------------

    def apply_theme(self, theme: dict):
        self._accent = QColor(theme["accent"])
        self._bg = QColor(theme["card_bg"])
        set_color = getattr(self.ring, "setColor", None)
        if callable(set_color):
            set_color(theme["accent"])
        self.update()

    def set_backdrop(self, path_or_pixmap):
        if path_or_pixmap is None:
            self._backdrop = None
        elif isinstance(path_or_pixmap, QPixmap):
            self._backdrop = path_or_pixmap
        else:
            pm = QPixmap(str(path_or_pixmap))
            self._backdrop = pm if not pm.isNull() else None
        self.update()

    def set_entry(self, title: str, meta: str, progress: int, chip: str = "", display: str = ""):
        if title != self._title:
            self._title = title
            shown = display or title
            shown = shown if len(shown) <= 68 else shown[:65] + "…"
            self.title_label.setText(shown)
            self.title_label.setToolTip(title)
        if chip:
            self.chip.setText(chip)
            self.chip.show()
        else:
            self.chip.hide()
        self.meta_label.setText(meta)
        set_value = getattr(self.ring, "setValue", None)
        if callable(set_value):
            set_value(progress)
        # an empty ring on "not played yet" is just visual noise
        self.ring.setVisible(progress > 0)
        self.play_btn.setEnabled(bool(title))

    def clear(self):
        self._title = ""
        self._backdrop = None
        self.title_label.setText("Nothing watched yet")
        self.meta_label.setText("Play something in PotPlayer and it will appear here.")
        self.chip.hide()
        set_value = getattr(self.ring, "setValue", None)
        if callable(set_value):
            set_value(0)
        self.play_btn.setEnabled(False)
        self.update()

    # -- painting -----------------------------------------------------------

    def paintEvent(self, a0):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, self._radius, self._radius)
        p.setClipPath(path)
        p.fillPath(path, self._bg)

        if self._backdrop is not None and not self._backdrop.isNull():
            scaled = self._backdrop.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            p.setOpacity(0.55)
            p.drawPixmap((self.width() - scaled.width()) // 2,
                         (self.height() - scaled.height()) // 2, scaled)
            p.setOpacity(1.0)

        # left-to-right scrim so the copy always stays legible
        grad = QLinearGradient(0, 0, self.width() * 0.95, 0)
        c0 = QColor(self._bg)
        c0.setAlpha(252)
        c1 = QColor(self._bg)
        c1.setAlpha(24)
        grad.setColorAt(0.0, c0)
        grad.setColorAt(0.58, c0)
        grad.setColorAt(1.0, c1)
        p.fillRect(self.rect(), grad)

        accent_wash = QColor(self._accent)
        accent_wash.setAlpha(26)
        tint = QLinearGradient(0, 0, self.width() * 0.55, self.height())
        tint.setColorAt(0.0, accent_wash)
        tint.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillRect(self.rect(), tint)

        # bottom vignette so the copy never sits on a bright video frame
        vign = QLinearGradient(0, self.height() * 0.45, 0, self.height())
        vign.setColorAt(0.0, QColor(0, 0, 0, 0))
        vign.setColorAt(1.0, QColor(0, 0, 0, 90))
        p.fillRect(self.rect(), vign)

        p.setClipping(False)
        p.setPen(QPen(QColor(255, 255, 255, 26), 1))
        p.drawPath(path)
        p.end()
