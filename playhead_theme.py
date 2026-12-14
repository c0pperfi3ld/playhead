"""Playhead design system — tokens + one complete stylesheet.

The app previously carried ~230 lines of QSS inline inside `get_qss_style()`.
This module is that stylesheet rebuilt as a design system:

  * every surface, radius, border and type size comes from a named token, so the
    nine themes keep working without touching the QSS
  * object names the app already uses (``DashboardCard``, ``TvListRow``, ...) are
    all covered, plus the new hero band and command palette
  * no images, no external assets — a plain Qt stylesheet string

`build_qss(theme)` is the only public entry point the app needs.
"""

from __future__ import annotations

# ── geometry ────────────────────────────────────────────────────────────────────
R_CARD = 16
R_HERO = 20
R_PANEL = 14
R_INPUT = 11
R_BTN = 10
R_ROW = 12
R_THUMB = 12

SIDEBAR_W = 232
GUTTER = 22
CARD_SPACING = 16

FONT = "'Inter', 'DM Sans', 'Segoe UI Variable', 'Segoe UI', 'Segoe UI Emoji'"
FONT_MONO = "'Cascadia Mono', 'Consolas', 'Courier New'"


def _rgba(hex_color: str, alpha: float) -> str:
    """#rrggbb → rgba(r,g,b,a). Passes through anything already rgba()."""
    h = hex_color.strip()
    if not h.startswith("#") or len(h) < 7:
        return hex_color
    r, g, b = int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)
    return f"rgba({r},{g},{b},{alpha})"


def card_surface(t: dict, acrylic: bool = False) -> str:
    """The colour a card fades into - the same surface the QSS paints."""
    return _rgba(t["card_bg"], 0.86) if acrylic else t["card_bg"]


def build_qss(t: dict, acrylic: bool = False) -> str:
    acc = t["accent"]
    hov = t["accent_hover"]
    pre = t["accent_pressed"]
    tp = t["text_primary"]
    ts = t["text_secondary"]
    tm = t["text_muted"]
    pe = t["progress_end"]
    con = t["console_text"]

    # Surfaces. Hairlines are always alpha-white so they read correctly on every
    # theme; solid fills come from the theme so the palettes stay distinguishable.
    bg = _rgba(t["bg"], 0.92) if acrylic else t["bg"]
    side = _rgba(t["sidebar_bg"], 0.88) if acrylic else t["sidebar_bg"]
    card = _rgba(t["card_bg"], 0.86) if acrylic else t["card_bg"]
    card_h = t["card_hover_bg"]
    inp = t["input_bg"]

    hair = "rgba(255,255,255,0.07)"
    hair_strong = "rgba(255,255,255,0.13)"
    wash = "rgba(255,255,255,0.035)"
    wash_h = "rgba(255,255,255,0.06)"
    accent_wash = _rgba(acc, 0.14)


    return f"""
/* ═══════════════════════════════ base ═══════════════════════════════ */
QWidget {{
    background-color: transparent;
    color: {tp};
    font-family: {FONT};
    font-size: 13px;
}}
QMainWindow, #RootSurface {{ background-color: {bg}; }}
QToolTip {{
    background-color: {t['card_bg']};
    color: {tp};
    border: 1px solid {hair_strong};
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 11.5px;
}}
QWidget:focus {{ outline: none; }}

/* ═══════════════════════════════ sidebar ════════════════════════════ */
#Sidebar {{
    background-color: {side};
    border-right: 1px solid {hair};
}}
#SidebarLogo {{
    color: {tp};
    letter-spacing: 7px;
    font-size: 21px;
    font-weight: 800;
    padding-left: 2px;
}}
#SidebarSubLogo {{
    color: {tm};
    letter-spacing: 4px;
    font-size: 8px;
    font-weight: 700;
}}
#SidebarDivider {{ background-color: {hair}; border: none; }}
#SidebarNavLabel {{
    color: {tm};
    letter-spacing: 2.6px;
    font-size: 9px;
    font-weight: 700;
    padding-left: 2px;
}}
#SidebarStats {{
    color: {tm};
    background-color: {wash};
    border: 1px solid {hair};
    border-radius: 10px;
    padding: 9px 8px;
    font-size: 10.5px;
}}

#SidebarButton {{
    background-color: transparent;
    color: {ts};
    border: 1px solid transparent;
    border-radius: {R_BTN}px;
    padding: 0 12px;
    min-height: 38px;
    text-align: left;
    font-size: 12.5px;
    font-weight: 600;
}}
#SidebarButton:hover {{
    background-color: {wash};
    color: {tp};
    border: 1px solid {hair};
}}
#SidebarButton:checked {{
    background-color: {accent_wash};
    color: {acc};
    border: 1px solid {_rgba(acc, 0.34)};
    font-weight: 700;
}}

/* ═══════════════════════════════ tabs ═══════════════════════════════ */
QTabWidget::pane {{ border: none; background: transparent; }}
QTabBar {{ background: transparent; }}
QTabBar::tab {{ background: transparent; border: none; padding: 0; }}

/* ═══════════════════════════════ typography ═════════════════════════ */
QLabel {{ color: {tp}; background: transparent; font-size: 13px; }}
QLabel[role="page-title"] {{
    font-size: 23px;
    font-weight: 800;
    letter-spacing: -0.4px;
}}
QLabel[role="section"] {{
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 2px;
    color: {tm};
}}
QLabel[role="muted"] {{ color: {tm}; font-size: 11px; }}

/* ═══════════════════════════════ inputs ═════════════════════════════ */
QLineEdit {{
    background-color: {inp};
    color: {tp};
    border: 1px solid {hair};
    border-radius: {R_INPUT}px;
    padding: 9px 14px;
    font-size: 12.5px;
    selection-background-color: {acc};
    selection-color: #0b0b10;
}}
QLineEdit:hover {{ border-color: {hair_strong}; }}
QLineEdit:focus {{
    border: 1px solid {_rgba(acc, 0.65)};
    background-color: {card};
}}

QComboBox {{
    background-color: {inp};
    color: {ts};
    border: 1px solid {hair};
    border-radius: {R_INPUT}px;
    padding: 7px 12px;
    font-size: 12px;
    min-height: 18px;
}}
QComboBox:hover {{ border-color: {hair_strong}; color: {tp}; }}
QComboBox:focus {{ border-color: {_rgba(acc, 0.65)}; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox::down-arrow {{
    width: 0; height: 0;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid {tm};
    margin-right: 8px;
}}
QComboBox QAbstractItemView {{
    background-color: {card};
    color: {tp};
    border: 1px solid {hair_strong};
    border-radius: {R_INPUT}px;
    padding: 6px;
    outline: none;
    selection-background-color: {accent_wash};
    selection-color: {acc};
}}

QSpinBox {{
    background-color: {inp};
    color: {ts};
    border: 1px solid {hair};
    border-radius: {R_INPUT}px;
    padding: 7px 6px 7px 12px;
    font-size: 12px;
}}
QSpinBox:focus {{ border-color: {_rgba(acc, 0.65)}; color: {tp}; }}
QSpinBox::up-button, QSpinBox::down-button {{
    width: 16px; border: none; background: transparent;
}}
QSpinBox::up-arrow {{
    width: 0; height: 0; margin-bottom: 2px;
    border-left: 3px solid transparent; border-right: 3px solid transparent;
    border-bottom: 4px solid {tm};
}}
QSpinBox::down-arrow {{
    width: 0; height: 0; margin-top: 2px;
    border-left: 3px solid transparent; border-right: 3px solid transparent;
    border-top: 4px solid {tm};
}}

/* ═══════════════════════════════ buttons ════════════════════════════ */
QPushButton {{
    background-color: {wash};
    color: {tp};
    border: 1px solid {hair};
    border-radius: {R_BTN}px;
    padding: 7px 14px;
    font-size: 12px;
    font-weight: 600;
}}
QPushButton:hover {{
    background-color: {wash_h};
    border-color: {hair_strong};
}}
QPushButton:pressed {{ background-color: rgba(0,0,0,0.28); padding-top: 8px; }}
QPushButton:disabled {{ color: {tm}; background-color: transparent; border-color: {hair}; }}

QPushButton[class="primary"] {{
    background-color: {acc};
    color: #0b0b10;
    border: none;
    font-weight: 800;
}}
QPushButton[class="primary"]:hover {{ background-color: {hov}; }}
QPushButton[class="primary"]:pressed {{ background-color: {pre}; }}

QPushButton[class="ghost"] {{
    background-color: transparent;
    border: 1px solid transparent;
    color: {ts};
}}
QPushButton[class="ghost"]:hover {{ background-color: {wash}; color: {tp}; }}

QPushButton[class="secondary"] {{
    background-color: transparent;
    border: 1px solid {hair};
    color: {ts};
    padding: 0;
    font-size: 13px;
}}
QPushButton[class="secondary"]:hover {{
    background-color: {wash};
    border-color: {_rgba(acc, 0.5)};
    color: {acc};
}}

/* segmented grid/list control */
#ViewToggleBtn {{
    background-color: transparent;
    color: {tm};
    border: none;
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 11.5px;
    font-weight: 700;
}}
#ViewToggleBtn:hover {{ color: {tp}; }}
#ViewToggleBtn:checked {{
    background-color: {card};
    color: {acc};
}}

/* ═══════════════════════════════ progress ═══════════════════════════ */
QProgressBar:horizontal {{
    background-color: {wash};
    border: none;
    border-radius: 3px;
    color: transparent;
    min-height: 5px;
    max-height: 5px;
    text-align: center;
}}
QProgressBar:vertical {{
    background-color: {wash};
    border: none;
    border-radius: 4px;
    color: transparent;
    text-align: center;
}}
QProgressBar::chunk {{
    border-radius: 3px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 {acc}, stop:1 {pe});
}}

/* ═══════════════════════════════ scrollbars ═════════════════════════ */
QScrollArea {{ border: none; background: transparent; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 2px 2px 2px 0;
}}
QScrollBar::handle:vertical {{
    background: rgba(255,255,255,0.11);
    border-radius: 4px;
    min-height: 36px;
    margin: 0 2px;
}}
QScrollBar::handle:vertical:hover {{ background: {_rgba(acc, 0.6)}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; border: none; background: none; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{ height: 0; }}

/* ═══════════════════════════════ tables ═════════════════════════════ */
QTableWidget {{
    background-color: {side};
    alternate-background-color: {card};
    color: {tp};
    gridline-color: transparent;
    border: 1px solid {hair};
    border-radius: {R_PANEL}px;
    font-size: 12px;
    selection-background-color: transparent;
}}
QTableWidget::item {{
    padding: 9px 12px;
    border-bottom: 1px solid {hair};
}}
QTableWidget::item:selected {{
    background-color: {accent_wash};
    color: {acc};
}}
QListWidget {{
    background-color: {side};
    color: {tp};
    border: 1px solid {hair};
    border-radius: {R_PANEL}px;
    font-size: 12px;
    outline: 0;
    padding: 2px;
}}
QListWidget::item {{
    padding: 7px 10px;
    border-bottom: 1px solid {hair};
}}
QListWidget::item:selected {{
    background-color: {accent_wash};
    color: {acc};
}}
QHeaderView::section {{
    background-color: transparent;
    color: {tm};
    padding: 11px 12px;
    border: none;
    border-bottom: 1px solid {hair_strong};
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 1.6px;
}}
QTableCornerButton::section {{ background: transparent; border: none; }}

/* ═══════════════════════════════ checkbox / switch ══════════════════ */
QCheckBox {{
    color: {ts};
    font-size: 12.5px;
    spacing: 10px;
}}
QCheckBox:hover {{ color: {tp}; }}
QCheckBox::indicator {{
    width: 34px;
    height: 18px;
    border-radius: 9px;
    border: 1px solid {hair_strong};
    background-color: {wash};
}}
QCheckBox::indicator:hover {{ border-color: {_rgba(acc, 0.55)}; }}
QCheckBox::indicator:checked {{
    background-color: {acc};
    border-color: {acc};
}}

/* ═══════════════════════════════ slider ═════════════════════════════ */
QSlider::groove:horizontal {{
    height: 3px;
    background: {hair_strong};
    border-radius: 2px;
}}
QSlider::sub-page:horizontal {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {acc}, stop:1 {pe});
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: {tp};
    border: none;
    width: 12px;
    height: 12px;
    margin: -5px 0;
    border-radius: 6px;
}}
QSlider::handle:horizontal:hover {{ background: {hov}; }}

/* ═══════════════════════════════ console ════════════════════════════ */
QTextEdit {{
    background-color: {_rgba(t['bg'], 0.6)};
    color: {con};
    border: 1px solid {hair};
    border-radius: {R_PANEL}px;
    padding: 12px;
    font-family: {FONT_MONO};
    font-size: 11.5px;
    selection-background-color: {_rgba(acc, 0.4)};
}}

/* ═══════════════════════════════ frames / cards ═════════════════════ */
#ContentFrame {{
    background-color: {card};
    border: 1px solid {hair};
    border-radius: {R_PANEL}px;
}}

#DashboardCard {{
    background-color: {card};
    border: 1px solid {hair};
    border-radius: {R_CARD}px;
}}
#DashboardCard:hover {{
    background-color: {card_h};
    border: 1px solid {_rgba(acc, 0.5)};
}}

#DashboardListRow {{
    background-color: {card};
    border: 1px solid {hair};
    border-radius: {R_ROW}px;
}}
#DashboardListRow:hover {{
    background-color: {card_h};
    border: 1px solid {_rgba(acc, 0.45)};
}}

#TvCard {{
    background-color: {card};
    border: 1px solid {hair};
    border-radius: {R_CARD}px;
}}
#TvCard:hover {{
    background-color: {card_h};
    border: 1px solid {_rgba(acc, 0.5)};
}}
#DashboardCard[fav="true"] {{ border: 1px solid {_rgba(acc, 0.55)}; }}
#TvCard[fav="true"] {{ border: 1px solid {_rgba(acc, 0.55)}; }}
#DashboardListRow[fav="true"] {{ border: 1px solid {_rgba(acc, 0.4)}; }}

#TvListRow {{
    background-color: {card};
    border: 1px solid {hair};
    border-radius: {R_ROW}px;
}}
#TvListRow:hover {{
    background-color: {card_h};
    border: 1px solid {_rgba(acc, 0.45)};
}}

/* ═══════════════════════════════ badges / chips ═════════════════════ */
#DashboardCountBadge, #LibraryCountBadge, #TvCountBadge, #FavoritesCountBadge {{
    background-color: {wash};
    color: {ts};
    border: 1px solid {hair};
    border-radius: 9px;
    padding: 3px 10px;
    font-size: 10.5px;
    font-weight: 700;
}}
#TvCountBadge {{ color: {pe}; }}
#FavoritesCountBadge {{ color: {acc}; }}

/* ═══════════════════════════════ status bar ═════════════════════════ */
QStatusBar {{
    background-color: {side};
    color: {tm};
    border-top: 1px solid {hair};
    font-size: 10.5px;
    padding: 2px 14px;
}}
QStatusBar::item {{ border: none; }}

/* ═══════════════════════════════ hero band ══════════════════════════ */
#HeroCard {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0.6,
                stop:0 {accent_wash}, stop:0.45 {card}, stop:1 {card});
    border: 1px solid {hair_strong};
    border-radius: {R_HERO}px;
}}
#HeroCard:hover {{ border: 1px solid {_rgba(acc, 0.55)}; }}
#HeroKicker {{
    color: {acc};
    font-size: 9px;
    font-weight: 800;
    letter-spacing: 3.2px;
}}
#HeroTitle {{ color: {tp}; font-size: 19px; font-weight: 800; letter-spacing: -0.3px; }}
#HeroMeta {{ color: {ts}; font-size: 11.5px; }}
#HeroChip {{
    color: {ts};
    background-color: {wash};
    border: 1px solid {hair};
    border-radius: 8px;
    padding: 3px 9px;
    font-size: 10px;
    font-weight: 700;
}}
#HeroPlay {{
    background-color: {acc};
    color: #0b0b10;
    border: none;
    border-radius: 10px;
    padding: 0 20px;
    font-size: 12px;
    font-weight: 800;
}}
#HeroPlay:hover {{ background-color: {hov}; }}
#HeroPlay:pressed {{ background-color: {pre}; }}
#HeroPlay:disabled {{ background-color: {wash}; color: {tm}; }}
#HeroIcon {{
    background-color: {wash};
    color: {ts};
    border: 1px solid {hair};
    border-radius: 10px;
    padding: 0;
    font-size: 14px;
}}
#HeroIcon:hover {{ border-color: {_rgba(acc, 0.6)}; color: {acc}; }}

/* ═══════════════════════════════ command palette ════════════════════ */
#PalettePanel {{
    background-color: {side};
    border: 1px solid {hair_strong};
    border-radius: {R_PANEL}px;
}}
#PaletteInput {{
    background: transparent;
    border: none;
    border-bottom: 1px solid {hair};
    border-radius: 0;
    padding: 12px 8px;
    font-size: 15px;
    color: {tp};
}}
#PaletteInput:focus {{ border-bottom: 1px solid {_rgba(acc, 0.7)}; background: transparent; }}
#PaletteList {{
    background: transparent;
    border: none;
    outline: none;
    font-size: 12.5px;
}}
#PaletteList::item {{
    padding: 10px 12px;
    border-radius: 9px;
    color: {ts};
}}
#PaletteList::item:selected {{
    background-color: {accent_wash};
    color: {acc};
}}
#PaletteHint {{ color: {tm}; font-size: 10px; letter-spacing: 0.5px; }}

/* ═══════════════════════════════ misc ═══════════════════════════════ */
#SkeletonBar {{
    background-color: {wash};
    border-radius: 6px;
    border: none;
}}

/* ═══════════════════════════════ detail sheet ═══════════════════════ */
#DetailThumb {{
    background-color: rgba(255,255,255,0.04);
    border: 1px solid {hair};
    border-radius: 12px;
    color: {tm};
    font-size: 11px;
}}
#DetailTitle {{ font-size: 19px; font-weight: 800; letter-spacing: -0.3px; }}
#DetailSub   {{ color: {ts}; font-size: 11.5px; }}
#DetailChips {{ color: {acc}; font-size: 10.5px; font-weight: 700; letter-spacing: 0.7px; }}
#DetailKey {{
    color: {tm};
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 1.5px;
    padding-top: 2px;
}}
#DetailValue {{ color: {tp}; font-size: 12px; }}

/* ══════════════════ full-bleed cards: light action bar ═════════════════ */
/* ═══════════════ Floating Action Dock & Polished Glass Buttons ════════════════ */
QFrame#CardActionDock {{
    background-color: rgba(12, 14, 20, 0.62);
    border: 1px solid rgba(255, 255, 255, 0.16);
    border-top: 1px solid rgba(255, 255, 255, 0.32);
    border-radius: 9px;
}}

/* Play Button: polished illuminated pill with specular bevel highlight */
QPushButton#CardPlayBtn {{
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(255, 255, 255, 0.32),
        stop:0.48 rgba(255, 255, 255, 0.18),
        stop:1 rgba(255, 255, 255, 0.10));
    color: #ffffff;
    border: 1px solid rgba(255, 255, 255, 0.45);
    border-top: 1px solid rgba(255, 255, 255, 0.85);
    border-radius: 6px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.5px;
    padding: 0px 8px;
}}
QPushButton#CardPlayBtn:hover {{
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 {hov},
        stop:1 {acc});
    border: 1px solid #ffffff;
    border-top: 1px solid #ffffff;
    color: #ffffff;
}}
QPushButton#CardPlayBtn:pressed {{
    background-color: {pre};
    border: 1px solid {acc};
    color: #ffffff;
}}
QPushButton#CardPlayBtn:focus {{ border: 1px solid #ffffff; }}

/* Action chips: polished micro-machined glass squircle buttons */
QPushButton#CardActionBtn {{
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(255, 255, 255, 0.18),
        stop:1 rgba(255, 255, 255, 0.08));
    border: 1px solid rgba(255, 255, 255, 0.28);
    border-top: 1px solid rgba(255, 255, 255, 0.75);
    border-radius: 6px;
    color: #ffffff;
    font-size: 11.5px;
    font-weight: 700;
    padding: 0px;
}}
QPushButton#CardActionBtn:hover {{
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(255, 255, 255, 0.42),
        stop:1 rgba(255, 255, 255, 0.22));
    border: 1px solid #ffffff;
    border-top: 1px solid #ffffff;
    color: #ffffff;
}}
QPushButton#CardActionBtn:pressed {{
    background-color: rgba(255, 255, 255, 0.55);
    color: #ffffff;
}}
QPushButton#CardActionBtn:focus {{ border: 1px solid #ffffff; }}

/* The frame IS the image: no padding, hairline only */
QFrame#DashboardCard {{
    background-color: {card};
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 16px;
    padding: 0px;
}}
QFrame#DashboardCard:hover {{
    background-color: {card_h};
    border: 1px solid {acc};
}}

"""
