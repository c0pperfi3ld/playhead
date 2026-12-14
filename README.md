<h1 align="center">Playhead</h1>

<p align="center">
  <em>Watches PotPlayer alongside you — and remembers what you watched, where you stopped, and what to play next.</em><br>
  A local-first media library tracker for Windows: watch history, timecodes, a cover-art dashboard and a TV-series hub in one PyQt6 window.
</p>

<p align="center">
  <img alt="version" src="https://img.shields.io/badge/version-v2.1.0-7C5CFF?style=flat-square">
  <img alt="python" src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="PyQt6" src="https://img.shields.io/badge/UI-PyQt6%206.11-41CD52?style=flat-square&logo=qt&logoColor=white">
  <img alt="platform" src="https://img.shields.io/badge/platform-Windows%2011-0078D4?style=flat-square&logo=windows11&logoColor=white">
  <img alt="data" src="https://img.shields.io/badge/data-100%25%20local-FF4D8D?style=flat-square">
  <img alt="tests" src="https://img.shields.io/badge/tests-smoke%20%2B%20pytest-8A2BE2?style=flat-square">
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#what-it-does">Features</a> ·
  <a href="#folders-it-reads">Configuration</a> ·
  <a href="#your-data-stays-yours">Privacy</a> ·
  <a href="#tests">Tests</a> ·
  <a href="#project-layout">Layout</a>
</p>

---

Playhead runs beside PotPlayer and quietly writes down what you play: the title, the
timecode you reached, and a screenshot for the thumbnail. From that it builds a library
you can actually browse — full-bleed cover cards, progress rings, per-series continuity —
without a server, an account, or a single byte leaving your machine.

> [!NOTE]
> **Renamed in v2.1.0.** This project used to be called `GodsEye` and `MovieHQ_GUI`.
> The window, the launcher, the package and the environment variables are all **Playhead**
> now, and your existing `Vault/` data plus UI preferences are migrated automatically the
> first time the renamed build starts — nothing is reset.

## Highlights

| | |
|---|---|
| **Zero-config tracking** | A worker polls the focused window every 5 s; when PotPlayer is in front it records title, timecode and a screenshot. No plugin, no hooking, no playback interruption. |
| **The dashboard is the point** | Thumbnails cover the whole card and fade into the surface at the bottom, so title, progress and actions float over artwork instead of sitting in a grid of boxes. |
| **Portable by construction** | No personal path is hardcoded anywhere. Every location is declared once in `libs_vars.PATH_SPECS` and stored back in relative form, so the folder can move. |
| **Crash-safe vault** | Every write is `temp → fsync → os.replace`. Pulling the plug mid-save cannot truncate a database. |
| **Self-healing dependencies** | The launcher installs what is missing on first run, and **Settings → Python Dependencies** repairs the interpreter in one click. |
| **Recoverable by design** | `tools/backup_app.py` snapshots the source tree with a sha256 manifest and restores it on demand. |

## Quick start

```bash
run.bat
```

`run.bat` finds Python 3.10+, checks the imports the app needs, installs anything missing
through `tools/install_deps.py`, and starts the window without a console. Double-click it
on a fresh machine and that is the whole setup.

Prefer to drive it yourself:

```bash
py -3 tools/install_deps.py   # install / verify every library
py -3 playhead.py             # run the app
```

> [!TIP]
> `python` on `PATH` may point at a different interpreter. Playhead needs one with PyQt6
> installed — it is verified against **CPython 3.14 + PyQt6 6.11**.

<details>
<summary><b>Dependencies in detail</b></summary>

<br>

* `requirements.txt` is the single source of truth — `pip install -r requirements.txt` still works if you prefer plain pip.
* `tools/install_deps.py` installs only what is missing, retries with `--user` when site-packages is not writable, and verifies afterwards. It is safe to re-run.

  | Flag | Effect |
  |---|---|
  | `--check` | report status without installing |
  | `--venv` | build `.venv` first, install into it |
  | `--all` | reinstall everything |

* **Settings → Python Dependencies** shows the same inventory inside the app and installs
  missing packages with one click, into the interpreter running the window. Restart to load them.
* Tesseract-OCR is a separate binary needed only for PotPlayer timecode OCR; the panel
  reports whether it is on `PATH`.
* CLI-only extras that the GUI never imports live in `requirements-cli.txt`.

</details>

## What it does

| Area | Behaviour |
|---|---|
| **Tracking** | Polls the active window every 5 s; while PotPlayer is focused it records title, timecode and a screenshot |
| **Dashboard** | Full-bleed image cards with title, progress and actions layered over the artwork |
| **TV Series** | Episodes grouped by series and season, with per-series progress and autoplay-next |
| **Library** | Recursive scan of your chosen folders, indexed into `Vault/library_cache.json` |
| **Details** | `ⓘ` on any card or row opens a sheet with size, location, resolution, duration, fps, season/episode and watch progress |
| **View controls** | Columns (Auto/2–6), card size, dense detail line, hide-finished, sort, grid/list — all persisted |
| **Tools** | Themes, library folders, dependency installer, backup interval, log cleanup, gesture autoplay (tap `Right-Ctrl` 5×) |
| **Keyboard** | `Ctrl+K` command palette · `Ctrl+F` search |

## Folders it reads

Nothing in the source hardcodes a personal path. Every path is declared once in
`libs_vars.PATH_SPECS` in one of three portable forms:

| Form | Example | Meaning |
|---|---|---|
| relative | `Vault/settings.json`, `media` | inside the app folder |
| home-relative | `~/Downloads` | inside your user folder |
| variable | `%LOCALAPPDATA%/Temp` | expanded at runtime |

**Settings → Video Library Folders** is where the scanner roots live. Add a folder with the
picker, type a path by hand (`media/Films`, `~/Videos`, `%USERPROFILE%/Videos`, `E:/Films`),
remove one, or reset to the defaults (`media/` + `~/Downloads`).

Choices are stored back in `settings.json` in portable form, so a folder inside the app or
your home folder is remembered as `media/...` or `~/...` rather than an absolute path. Only a
folder outside both — another drive, a network share — is stored absolute, because there is
no honest relative form for it. Every change triggers a rescan.

Two override layers exist for machines that differ from the defaults:

| Layer | Example |
|---|---|
| `paths.json` next to the app | `{"HDD": "D:/"}` — any key from `PATH_SPECS` |
| Environment variable | `PLAYHEAD_HDD=D:/` (the pre-rename `GODSEYE_HDD` is still read) |

## Your data stays yours

Everything lives in `Vault/`, as plain JSON you can read, diff and back up:

| File | Contents |
|---|---|
| `videos.json` | watch history |
| `timecode.json` | per-video position |
| `lssvn.json` | screenshot names |
| `settings.json` | your configuration |
| `favorites.json`, `library_cache.json` | starred items, scan index |
| `Vault/Backup/` | rotating snapshots written by the in-app worker |
| `Vault/thumbs/` | regenerable 640 px thumbnail sidecars |

Writes are atomic (`temp → fsync → os.replace`), so a crash mid-save cannot truncate a database.

> [!WARNING]
> `Vault/filekey.key`, `Vault/history.txt` and `Vault/pass/` are personal data. They are
> gitignored — never commit them, and never publish `Vault/` wholesale.

## Tests

```bash
py -3 tests/smoke_test.py             # offscreen end-to-end run, exit 0/1
py -3 tests/smoke_test.py --visible   # open a real window for a few seconds
py -3 -m pytest tests/ -q             # library-folder settings round-trip
```

The smoke test builds the real window, pumps the event loop through the deferred library
load, thumbnail warmer and first dashboard build, then reports timings and any Qt error that
surfaced. It prints its own check count and snapshots/restores the `Vault/` files it touches,
so a test run cannot leave your state changed.

## Project layout

<details>
<summary><b>File by file</b></summary>

<br>

```
playhead.py               the app (entry point)
playhead_theme.py         design system: tokens + the complete stylesheet
playhead_widgets.py       VideoCard, ListRow, HeroBanner, Segmented
playhead_ui.py            progress ring, Ctrl+K palette, detail sheet, Win11 chrome
playhead_thumbs.py        disk thumbnail cache + warmer thread
playhead_meta.py          resolution/duration probing (OpenCV) + disk cache
libs_vars.py              portable path specs + resolve_path / portable_path
deps_manager.py           dependency inventory and installer (stdlib only)
run.bat                   launcher: find Python, install what is missing, start the app
tools/install_deps.py     CLI installer (--check, --venv, --all)
tools/backup_app.py       source snapshot / restore into Backup/backup_<stamp>/
tests/smoke_test.py       offscreen end-to-end smoke test
tests/test_settings_paths.py  settings round-trip unit tests
masterlib.py              dead module — see IMPROVEMENTS.md
hq.py                     CLI, cannot import (depends on masterlib)
```

</details>

## Backups

`tools/backup_app.py` snapshots the source tree before risky edits:

```bash
py -3 tools/backup_app.py                             # snapshot now, keep the 10 newest
py -3 tools/backup_app.py --with-assets               # include images/ and media samples
py -3 tools/backup_app.py --list                      # list snapshots
py -3 tools/backup_app.py --restore Backup/backup_<stamp>   # restore one
```

Each snapshot carries `manifest.json` (sizes + sha256 per file) and is the only thing the
rotator will delete — older hand-made folders in `Backup/` are left alone. `Vault/` is never
included; it has its own rotating worker inside the app.

## Further reading

* [`PERFORMANCE.md`](PERFORMANCE.md) — before/after measurements for the thumbnail cache, import cost and window build.
* [`IMPROVEMENTS.md`](IMPROVEMENTS.md) — the audit findings, the refactors, and what was deliberately left alone.

---

<p align="center">
  <sub>Built with PyQt6 for Windows. Your library, your machine, your files.</sub>
</p>
