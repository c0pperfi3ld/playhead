# IMPROVEMENTS — audit findings, applied changes, open questions

Audit of this repository (`playhead.py` 4 700+ lines, `masterlib.py` 3 945,
`hq.py` 1 878, `libs_vars.py`), plus everything changed in this pass and what was
deliberately left alone.

---

## A. Applied in this pass

### Performance
1. **`libs_vars.py`: removed `from tkinter import *` and `colorama`** — neither was
   used by the module; `tkinter` alone cost 111 ms of every startup and put a second
   GUI toolkit in the process next to PyQt6.
2. **`pyautogui` import deferred out of the monitor thread's start** — it was pulled in
   before the first `sleep(5)`, dragging in pyscreeze, PIL.ImageGrab, mouseinfo/tkinter,
   WMI, `cv2` (182 ms) and `numpy` (136 ms) on a worker thread while the GUI built its
   first frame. Now imported inside the poll loop.
3. **`playhead_thumbs.py`** — 640 px progressive JPEG sidecars for the 113 screenshots
   (60.8 MB of ~1 MP PNGs → 3.45 MB, 31 KB avg). Built by a background `ThumbWarmerThread`;
   cards that have no thumb yet fall back gracefully and repaint once it lands (350 ms
   coalesced refresh).
4. **Memoised the thumb directory** — `os.makedirs()` was being called 143× per dashboard
   build (~90 ms of syscalls).
5. **Pixmap caches: FIFO → true LRU** (`OrderedDict.move_to_end`), limits 200/150 → 320/200.
6. **One reused `QTimer` per debounce concern** instead of allocating a new timer on every
   keystroke (`_debounce`).
7. **Sidebar footer** now updates after the deferred library-cache load instead of sitting
   at "0 videos indexed" until a manual scan.

### Correctness / robustness
8. **Atomic JSON writes** — `write_json` / `writefile` now write a sibling temp file,
   `fsync`, then `os.replace`. A crash mid-save can no longer truncate a Vault database.
9. **Visible degradation** — when `masterlib` cannot be imported the app now logs why
   instead of silently running on fallbacks (see D).
10. **Hero meta honesty** — a timecode with `total == 0` used to render
    `00:00:00 / 00:00:00 • 0%`, which reads like a bug. It now shows
    "watched 00:0X:XX • duration unknown".

### Modern UI
11. **Windows 11 native chrome** — rounded corners (`DWMWA_WINDOW_CORNER_PREFERENCE`)
    plus the dark title bar, applied through `playhead_ui.install_win11_chrome`.
12. **"Continue watching" hero band** — kicker, full title, watch meta, animated
    antialiased **progress ring**, Resume + reveal-in-folder actions. Hidden while
    searching or when there is no history.
13. **Ctrl+K command palette** — subsequence fuzzy scoring over tabs, actions and up to
    1 500 indexed videos; ↑↓ / ↵ / Esc, opens centred over the window. **Ctrl+F** focuses
    the dashboard search.
14. New QSS for the hero band and the palette; cross-fade on hero title change.

### Repo hygiene
15. One-off repair scripts moved to `Backup/backup_20261107_193206/attic/`
    (`fix_cols.py`, `fix_gui.py`, `_syntax_check.py`, `out.txt`, `my_changes.diff`) — note
    `_syntax_check.py` still contained a hardcoded `C:\Users\miraj\...` path.
16. Stale CPython-3.13 bytecode deleted from `__pycache__`.
17. `requirements.txt` split into runtime (`requirements.txt`) and CLI extras
    (`requirements-cli.txt`); the original is preserved in the attic.
18. `pyproject.toml` (ruff + pytest config), `.gitignore` (bytecode, `Vault/Backup`,
    `Vault/thumbs`, and the personal-data files), real `README.md`, this file and
    `PERFORMANCE.md`.
19. `tests/smoke_test.py` — 11 offscreen checks (window, hero, thumb warmer, history DB,
    cards, video index, palette open + filter, TV hub, settings tab, tab switching).

---

## B. Found but deliberately not changed

- **`_winapi.CreateProcess` and `os.system` are monkeypatched process-wide** (below the
  import block). It works and it stops console flashes, but it is a global blast radius:
  any other library in-process inherits the patched behaviour. Replacing it with a
  `subprocess` wrapper would be cleaner, but it touches every launch path in a 4 700-line
  file with no test coverage. **Left alone on purpose** — needs a dedicated pass.
- **Broad `except Exception: pass` clusters** in worker threads. Some of these are load-bearing
  (a broken screenshot must never kill the UI); others hide real failures — which is exactly
  how the `masterlib` problem went unnoticed. Worth auditing one by one.
- **`QApplication.processEvents()` inside `switch_tab`** — re-entrancy risk. It exists to keep
  tab switching feeling instant; the dashboard rebuild after it is already deferred by
  `QTimer.singleShot(10, ...)`, so this could probably be dropped once verified.
- **`Vault/game.json` (2.4 MB) and `Vault/tempFile.json` (308 KB)** are parsed like any other
  DB. Nothing measured the paths that read them, so no change was made.
- **No image downscaling cache for the NSFW/explicit screenshot set** — the warmer covers
  `images/screenshots`; a second source folder would need the same treatment if it is used heavily.

---

## C. Suggested next steps (not done)

1. **Real test coverage** — the smoke test proves the app builds and renders; it does not
   test behaviour. Highest-value additions: `tv_series_index` cases, progress/sort math,
   and a fake-history round-trip through the atomic writers.
2. **Watch history unbounded growth** — `videos.json` is capped at 1 000 in the monitor
   thread but the other DBs are not. Worth a retention policy.
3. **Replace the mtime-poll (`_get_db_mtimes`, 500 ms TTL)** with `QFileSystemWatcher` for
   the three dashboard DBs. Marginal at current sizes; would matter on a spinning disk.
4. **Bundle a variable UI font** — the theme asks for `Outfit` / `Inter` / `DM Sans`. If none
   is installed the app silently falls back to Segoe UI. The repo already contains a
   `FontDownloaderThread`; loading the downloaded family with `QFontDatabase.addApplicationFont`
   would make the intended typography deterministic.
5. **Packaging** — `Playhead.spec` exists but `build/` and `dist/` are empty. Only worth doing
   if a measured frozen build actually starts faster than `python playhead.py` (unverified).

---

## F. Full UI revamp

The UI was rebuilt as a design system rather than restyled in place.

**`playhead_theme.py` — tokens + one stylesheet.** The ~230 lines of QSS that lived
inside `get_qss_style()` are now a tokenised system (radii, gutters, type scale,
hairline colours, accent washes). All nine themes feed it, so a theme change is a
dict swap, and every object name the app uses is covered — `DashboardCard`,
`DashboardListRow`, `TvCard`, `TvListRow`, `Sidebar*`, `ViewToggleBtn`, the three
count badges, plus new `HeroCard` / `PalettePanel` / `Detail*` rules.

**`playhead_widgets.py` — components.**

| Component | What changed |
|---|---|
| `VideoCard` | 16:9 poster with rounded thumbnail, flush 4 px progress line, two-line title, action row (Play · ★ · 📁 · ⓘ · 🗑). Beeps the old attribute contract (`img_label`, `pbar`, `btn_play`, …) so the render path did not need rewriting. |
| `ListRow` | Compact 66 px row that now carries a real thumbnail, title, progress text, thin bar and four actions. |
| `HeroBanner` | Cinematic panel: real screenshot backdrop at 55 % under a left-to-right scrim plus a bottom vignette, season/episode chip, animated progress ring, Resume + reveal. |
| `Segmented` | Pill container for the grid/list toggle. |

**Layout fixes found by rendering, not guessing.**
- Cards are now **exactly uniform height** (`_lock_height()` derives the height from
  thumb + bar + title + meta + actions) — before, a two-line title made one card
  taller than its neighbours and the grid row went ragged.
- The grid **fills the row edge-to-edge**: the card width is derived from the column
  count, which removed the 55 px gutters the fixed-width layout left on wide windows.
- Raw filenames became readable: `Seinfeld.S05E07.720p.WebRip.ReEnc-DeeJayAhmed.mkv`
  renders as **"Seinfeld S05E07"** (`pretty_display_name`, which also strips
  `[Reaktor]`-style tags, release groups and quality tokens).
- `Tools & Logs` was rendering as `Tools Logs` — `&` is a Qt mnemonic marker, so the
  label needed `&&`.

**More detail about every video.**
- **ⓘ on every card and row** opens a detail sheet: file name, full location, size,
  format, **resolution, duration, frame rate** (probed), series/season/episode,
  watched elapsed/total/percentage, remaining, timecode sample count, history slot,
  favourite state, plus Copy path / Open folder / Play.
- **`playhead_meta.py`** does the probing: `get_video_properties` is in `requirements.txt`
  but is **not installed**, so this uses OpenCV (present). Probing never runs on the
  GUI thread — `MetaWarmer` queues files, signals each result and persists to
  `Vault/video_meta.json` keyed by `path|size|mtime`, so each file is probed once.

**Granular view controls** (all persisted in QSettings):
- **Columns** — Auto (responsive) or pin 2/3/4/5/6.
- **Details** — second metadata line on every card (`720p · 22m · 165 MB`).
- **Done** — hide anything watched past 95 %.
- Existing: card-size slider, item limit, sort, grid/list.

**NSFW feature removed** on request — the checkbox, its handler, the palette entry,
the `nsfw` global binding and every `nsfw[0]` branch (5 call sites) are gone; the
app now always reads the standard `videos.json` history. The data files
(`explicit_videos.json`, `explicit_keywords.txt`) were left untouched on disk.

**Verification:** `tests/smoke_test.py` grew to **16 checks**, all passing —
including "NSFW feature removed", "details dialog opens / rows populated",
"dense detail mode paints cards" (29/30 cards enriched) and "column override applied".
Visual review was done on real renders in `mockups/` (`shot_dashboard.png`,
`shot_dashboard_details.png`, `shot_details_dialog.png`, `shot_settings.png`,
`shot_list.png`, `shot_tvhub.png`, `shot_palette.png`).

---

## G. Full-bleed cards — the card *is* the image

The grid used to be a thumbnail with a text block stacked beneath it. It now uses
the hero band's language on every card.

**Structure.** `VideoCard` is a stack of three layers, all exactly card-sized:

| Layer | Widget | Job |
|---|---|---|
| Image | `_Bleed` (QLabel subclass) | Covers the whole card, `KeepAspectRatioByExpanding` + centre crop clipped to the 16 px radius. Never letterboxes. |
| Fade | `_Scrim` (custom `paintEvent`) | A single `QLinearGradient` in the card's own surface colour: 96 α at the top edge (for the floating buttons) → 0 α at 16 % → 74 α at 50 % → 196 α at 74 % → 251 α at the bottom, so the picture dissolves into the card instead of stopping at a hard line. |
| Overlay | `QWidget` + layout | Title, watch state, optional detail line, progress bar, and one compact action bar pinned to the bottom edge: Play pill + ★ 📁 i 🗑 chips, all white on frosted fills. |

**The action bar.** Every control lives in a single bottom row, 28 px tall, so the
image is never interrupted by chrome. Both button types are machined glass: a
vertical `qlineargradient` (bright crown → darker foot) with **per-edge hairlines**
— a near-white `border-top` so the top edge catches light — plus a 10 px radius,
800-weight label and `letter-spacing: 0.5px` on Play. Play is a wide pill
(α .56 → .33 → .17), the four actions are square chips (α .42 → .24 → .13).

Ink is `#ffffff` everywhere. Where the text and glyphs actually sit the composited
fills give **5.8:1** (Play label, mid-band) and **7.9:1** (chip glyphs) against
white — above WCAG AA; the only low-contrast pixels are the 2 px sheen band at the
very top edge, which carries no ink. Hover lifts the whole gradient and swaps both
borders to the accent colour; pressed inverts the gradient so the button appears to
sink; the favourite chip swaps its fill to a 42 % accent wash (~6.5:1 on the star).

**Glyphs are monochrome, not emoji.** 📁 and 🗑 render from Segoe UI Emoji in their
own colours and ignore QSS `color`, which broke the white-ink rule outright. The
bar now uses Segoe Fluent Icons codepoints (folder E838, info E946, trash E74D) with
the family resolved at runtime (`Fluent Icons` → `MDL2 Assets` → `Segoe UI`), and
`▸` (U+25B8, text-only) instead of `▶` (U+25B6, which Windows renders as a blue
emoji play symbol).

**Consequences that had to be handled, not assumed:**
- The card is taller than 16:9 now — `CARD_RATIO = 0.95` of the width, floored by
  what the overlay actually needs, so text lives *inside* the frame rather than
  under it.
- The legacy resize path calls `img_label.setFixedSize(...)`; `_Bleed` accepts and
  ignores it and reports the card's size, so the card's geometry always wins without
  rewriting the slider code.
- Repaints now cover-crop a pixmap every frame, so the scaled result is cached by
  `(pixmap.cacheKey(), w, h)` — hover and scroll no longer re-scale 30 images.
- Cards with no screenshot still get their 🎬 placeholder, painted inside the image
  layer, with the scrim over it.
- The old `#DashboardCard` QSS had padding, which fights an image-first card; it is
  now padding-free with a hairline border and `:hover` accent edge.
- Scrim colour comes from the theme (`playhead_theme.card_surface`), so switching one of
  the nine themes re-tints the fade instead of leaving a dark rectangle behind.

**Measured** (`QT_QPA_PLATFORM=offscreen`, 1500×940, 30 cards): first paint
**419–446 ms**, cold dashboard rebuild **33–35 ms**.

---

## D. `masterlib.py` is dead code — and the app has always known

`masterlib.py` line 6+ reads:

```python
from printer_ import *          # custom printing library
from read_write import *        # read and write modules
from thread_process import *    # threads and process library
```

None of those three modules exists in this repository, and `printer_` is not
installable. So the import in `playhead.py`:

```python
try:
    from masterlib import (FILE_MANAGER, _seasons, ..., video_name_formatter, write_json, writefile)
    import_masterlib_success = True
except ImportError:
    import_masterlib_success = False
    ...  # ~140 lines of local fallbacks, including video_name_formatter, tv_series_index, FILE_MANAGER
```

has **always** taken the `except` branch (`import_masterlib_success == False`,
verified). The app therefore runs entirely on the local fallbacks, and every call
into "masterlib" is really a call into `playhead.py`'s own copies. Consequences:

- `hq.py` (`from masterlib import *`) **cannot run at all**.
- Any fix made to `masterlib.video_name_formatter` / `tv_series_index` / `FILE_MANAGER`
  has **no effect** on the GUI.
- The 140-line fallback block is the *real* implementation and deserves the tests
  and the maintenance attention, not `masterlib.py`.

**Decision needed** (not taken here, because both options change behaviour):
either restore the three missing modules so `masterlib` imports, or delete
`masterlib.py` + `hq.py` and promote the fallback block to a first-class module.
Until then this pass only made the situation visible in the log.

---

## E. Verification performed

- `python -X importtime -c "import playhead"` — before/after import cost.
- `tests/smoke_test.py` — **11/11 PASS**; 30 dashboard cards, 3 735 indexed videos,
  22 TV series cards, palette filters correctly.
- `git status` untouched by this pass beyond the files listed above; **no commits made**.
- Backup verified: 39 files, SHA-256 of every file compared against the manifest,
  **0 mismatches**.