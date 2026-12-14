# Playhead

A PyQt6 desktop app that watches PotPlayer in the background and turns your media
habit into a browsable library: watch history, per-video timecodes/progress, a
thumbnail dashboard, a TV-series hub with autoplay-next, favourites, themes and a
crash-safe JSON vault.

> Renamed from `GodsEye` / `MovieHQ_GUI` in v2.1.0. The window, the launcher and the
> package are all **Playhead** now; `Vault/` keeps your existing data untouched.

## Run it

```bash
run.bat                      # first run installs the libraries, then opens the app
```

`run.bat` finds Python 3.10+, checks the imports the app needs, installs anything
missing through `tools/install_deps.py`, and starts the window without a console.

By hand:

```bash
py -3 tools/install_deps.py  # install / verify every library
py -3 playhead.py            # run the app
```

`python` on PATH may point at a different interpreter — the app needs the one with
PyQt6 installed (verified against CPython 3.14 + PyQt6 6.11).

### Dependencies

* `requirements.txt` is the single source of truth; `pip install -r requirements.txt`
  still works if you prefer plain pip.
* `tools/install_deps.py` installs only what is missing, retries with `--user`
  when site-packages is not writable, and verifies afterwards. It is safe to
  re-run. `--check` reports without installing, `--venv` builds `.venv` first,
  `--all` reinstalls everything.
* **Settings → 🐍 Python Dependencies** shows the same status inside the app and
  installs missing packages with one click, into the interpreter that is running
  the window. Restart afterwards to load them.
* Tesseract-OCR is a separate binary (only the PotPlayer timecode OCR needs it);
  the card reports whether it is on PATH.

CLI-only extras (unused by the GUI) are in `requirements-cli.txt`.

## Folders it reads

Nothing in the source hardcodes a personal path. Every path is declared once in
`libs_vars.PATH_SPECS` in one of three portable forms:

| Form | Example | Meaning |
|---|---|---|
| relative | `Vault/settings.json`, `media` | inside the app folder |
| home-relative | `~/Downloads` | inside your user folder |
| variable | `%LOCALAPPDATA%/Temp` | expanded at runtime |

**Settings → 📁 Video Library Folders** is where the scanner roots live: add a
folder with the picker, type a path by hand (`media/Films`, `~/Videos`,
`%USERPROFILE%/Videos`, `E:/Films`), remove one, or reset to the defaults
(`media/` + `~/Downloads`). Choices are stored back in `settings.json` in portable
form, so a folder inside the app or your home folder is remembered as `media/...`
or `~/...` rather than an absolute path. Only a folder outside both (another
drive, a network share) is stored absolute, because there is no honest relative
form for it. Every change rescans automatically.

Two override layers exist for machines that differ from the defaults:

* `paths.json` next to the app — any key from `PATH_SPECS`, e.g. `{"HDD": "D:/"}`
* environment variables, e.g. `PLAYHEAD_HDD=D:/` (pre-rename `GODSEYE_HDD` still works)

## What it does

| Area | Behaviour |
|---|---|
| Tracking | A worker polls the active window every 5 s; when PotPlayer is focused it records title, timecode and a screenshot |
| Dashboard | Full-bleed image cards — the thumbnail covers the whole card and fades into the surface at the bottom, with title, progress and actions floating on top |
| TV Series | Episodes grouped by series/season with per-series progress and autoplay-next |
| Library | Recursive scan of the folders set in Settings → Video Library Folders, indexed into `Vault/library_cache.json` |
| Tools | Themes, library folders, Python dependency installer, backup interval, log cleanup, gesture autoplay (tap Right-Ctrl 5×) |
| Details | `ⓘ` on any card or row opens a sheet with size, location, resolution, duration, fps, season/episode, watch progress |
| View controls | Columns (Auto/2–6), card size, dense detail line, hide-finished, sort, grid/list — all persisted |
| Keyboard | `Ctrl+K` command palette · `Ctrl+F` search |

## Data lives in `Vault/`

`videos.json` (history), `timecode.json`, `lssvn.json` (screenshot names),
`settings.json`, `favorites.json`, `library_cache.json`, plus `Vault/Backup/`
(rotating snapshots written by the backup worker) and `Vault/thumbs/`
(regenerable 640 px thumbnail sidecars).

Writes are atomic (`temp → fsync → os.replace`), so a crash mid-save cannot
truncate a database.

**`Vault/filekey.key`, `Vault/history.txt` and `Vault/pass/` are personal data** —
they are gitignored; do not commit them.

## Layout

```
playhead.py       the app (entry point)
playhead_theme.py         design system: tokens + the complete stylesheet
playhead_widgets.py       VideoCard, ListRow, HeroBanner, Segmented
playhead_ui.py            progress ring, Ctrl+K palette, detail sheet, Win11 chrome
playhead_thumbs.py        disk thumbnail cache + warmer thread
playhead_meta.py          resolution/duration probing (OpenCV) + disk cache
libs_vars.py         portable path specs + resolve_path/portable_path
deps_manager.py      dependency inventory/installer (stdlib only)
run.bat              launcher: find Python, install what is missing, start the app
tools/install_deps.py  CLI installer (`--check`, `--venv`, `--all`)
tools/backup_app.py    source snapshot / restore into Backup/backup_<stamp>/
masterlib.py         dead module - see IMPROVEMENTS.md
hq.py                CLI, cannot import (depends on masterlib)
tests/smoke_test.py  46-check offscreen end-to-end smoke test (it prints its own check count)
```

## Backups

`tools/backup_app.py` snapshots the source tree before risky edits:

```bash
py -3 tools/backup_app.py              # snapshot now, keep the 10 newest
py -3 tools/backup_app.py --with-assets
py -3 tools/backup_app.py --list
py -3 tools/backup_app.py --restore Backup/backup_20261214_235649
```

Each snapshot carries `manifest.json` (sizes + sha256 per file) and is the only
thing the rotator will delete — older hand-made folders in `Backup/` are left
alone. `Vault/` is never included; it has its own rotating worker inside the app.

## Tests

```bash
py -3 tests/smoke_test.py            # offscreen, exit 0/1
py -3 tests/smoke_test.py --visible  # real window
```

## Performance

See `PERFORMANCE.md` for before/after measurements and `IMPROVEMENTS.md` for the
audit findings and what was deliberately left alone.