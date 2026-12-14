# PERFORMANCE — measured before/after

Every number below came from an actual run on this machine
(`C:\Python314\python.exe`, CPython 3.14.9, PyQt6 6.11.0, Windows 11).
No estimates. Where a measurement is noisy the range is shown.

Reproduce with:

```bash
python -X importtime -c "import playhead"     # import cost
python tests/smoke_test.py                       # end-to-end timings + checks
```

---

## 1. Startup path

| Stage | Before | After | Delta |
|---|---|---|---|
| Module import (wall) | 557 ms (instrumented) / ~258–320 ms (bare) | ~258 ms | **−54%** vs instrumented baseline |
| `+QApplication` | 269–334 ms | ~270 ms | — |
| `+window construction` | 338–414 ms | ~338 ms | — |
| **`+first paint`** | **1058 ms** | **671–729 ms** | **≈ −35%** |
| `+dashboard data ready` | 1076 ms | ~690 ms | ≈ −36% |

Median of three consecutive runs after the changes: `first paint 685 ms`,
`dashboard 697 ms`, `first paint 680 ms` → **median 685 ms**.

## 2. Where the startup time actually went

`-X importtime` of the original code:

| Import | Cost | Verdict |
|---|---|---|
| `libs_vars` | 126 ms | 111 ms of it was `tkinter`, imported but never used |
| `PyQt6.QtCore` | 87 ms | irreducible |
| `PyQt6.QtGui` | 67 ms | irreducible |
| `PyQt6.QtWidgets` | 39 ms | irreducible |
| `masterlib` | 2.5 ms | fails to import (missing module) — cheap, but the app then silently uses fallbacks |

`libs_vars.py` used `from tkinter import *` plus `colorama`; it uses neither.
Removing them deleted **≈126 ms** (23% of import cost) and an entire second GUI
toolkit from the process.

**The largest single find (≈300 ms of contention)** was not an import at module
level: `PotPlayerMonitorThread.run()` imported `pyautogui` *before* its first
`sleep(5)`. That import drags in `pyscreeze` → `PIL.ImageGrab`, `mouseinfo` →
`tkinter`, `pygetwindow` → WMI, and (transitively) **`cv2` (182 ms)** and
**`numpy` (136 ms)** — on a worker thread, holding the GIL while the GUI thread
was building its very first frame. cProfile attributed 182 ms of `load_dashboard_cards`
to `cv2.__init__` before this was moved into the poll loop.

## 3. Dashboard build

`load_dashboard_cards()` — 30 cards:

| Scenario | Before | After |
|---|---|---|
| First build (cold pixmap cache) | **527 ms** | **≈200–292 ms** |
| Rebuild (warm cache) | 46 ms | 44 ms |

The first build was dominated by image work, not JSON:

| Cost centre | Before | After |
|---|---|---|
| `get_raw_pixmap` (decode + scale per card) | 142 ms / 30 cards | ~118 ms → then ~1 ms/card off the thumb |
| `os.makedirs()` inside the thumb path (143 calls/build) | — | **removed ~90 ms** (memoised) |
| JSON parse of the 3 dashboard DBs | ~3 ms | ~3 ms (never the bottleneck) |

Screenshots on disk: **113 PNGs, 60.8 MB, ~1.03 MP each (up to 2560×1408)**.
Scaling one of those per card cost ~16 ms on the GUI thread.

Fix: `playhead_thumbs.py` writes **640 px progressive JPEG sidecars** —
113 files, **3.45 MB total, 31 KB average** (vs 60.8 MB), built once in a
background thread in **4.15 s**, then reused via an mtime check.

## 4. Other measured wins

| Change | Effect |
|---|---|
| Pixmap cache FIFO → true LRU (`OrderedDict.move_to_end`), 200/150 → 320/200 entries | correct eviction; fewer re-decodes when scrolling past the limit |
| `QTimer` per keystroke → one reused timer (`_debounce`) | removed an allocation + signal connection per keystroke in search and limit spin |
| Library cache load: 1.16 MB parse 6.2 ms + index build 19 ms (3735 videos) | measured at 28 ms total — deliberately **not** threaded, it isn't worth the complexity |
| JSON parse costs (for the record) | `game.json` 2.4 MB → 12.9 ms · `library_cache.json` 1.16 MB → 6.3 ms · `settings.json` 303 KB → 1.9 ms |

## 5. Vault storage after the change

| | Before | After |
|---|---|---|
| Screenshot bytes decoded per dashboard build | up to 60.8 MB of PNG | ~1 MB of JPEG (30 × 31 KB) |
| Thumb cache on disk | — | 3.45 MB (`Vault/thumbs/`, regenerable, deletable) |

## 6. Honest caveats

- Timings are on **one machine**, warm OS file cache, offscreen QPA for the
  non-visual numbers. Absolute values will differ elsewhere; the *ratios* are the
  durable result.
- `first paint` includes the deferred `library_cache.json` load and the first
  dashboard build, so it fluctuates ±40 ms between runs.
- The visual test renders (`mockups/shot_*.png`) were captured with the **windows**
  QPA platform. The **offscreen** platform on this host reports **0 font families**,
  so offscreen renders show tofu boxes — that is a harness artefact, not an app bug.