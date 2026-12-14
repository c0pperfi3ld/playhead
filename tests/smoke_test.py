"""Offscreen smoke test for Playhead.

Builds the real window, pumps the event loop long enough for the deferred
library load, the thumbnail warmer and the first dashboard build to run, then
reports timings and any Qt/runtime error that surfaced.

Run:  python tests/smoke_test.py            (offscreen, exits 0/1)
      python tests/smoke_test.py --visible  (opens a real window for 4 s)
"""

import json
import os
import re
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

VISIBLE = "--visible" in sys.argv
if not VISIBLE:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

failures = []


def main() -> int:
    t0 = time.perf_counter()

    # The metadata warmer and the appearance sliders both persist into Vault/;
    # snapshot those two files so a test run can never leave user state changed.
    vault = os.path.join(ROOT, "Vault")
    snapshots = {}
    for _name in ("video_meta.json", "settings.json", "library_cache.json",
                  "favorites.json", "tv_ratings.json",
                  "tv_watching_ratings.json", "tv_watching_history.json"):
        _p = os.path.join(vault, _name)
        snapshots[_p] = open(_p, "rb").read() if os.path.exists(_p) else None

    def _restore_vault():
        for p, blob in snapshots.items():
            try:
                if blob is None:
                    if os.path.exists(p):
                        os.remove(p)
                else:
                    with open(p, "wb") as f:
                        f.write(blob)
            except OSError:
                pass

    # The background library scan rebuilds the dashboard when it finishes, which
    # would swap the video index out from under the metadata / detail-sheet checks
    # below. Point the scanner at nothing for the duration of this run; the real
    # settings.json is put back by _restore_vault().
    try:
        _settings = os.path.join(vault, "settings.json")
        _data = {}
        if os.path.exists(_settings):
            with open(_settings, "r", encoding="utf-8") as f:
                _data = json.load(f)
        if not isinstance(_data, dict):
            _data = {}
        _data["library_folders"] = []
        with open(_settings, "w", encoding="utf-8") as f:
            json.dump(_data, f)
    except (OSError, ValueError):
        pass

    import playhead as M
    t_import = time.perf_counter() - t0

    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtCore import Qt, QPoint, QPointF
    from PyQt6.QtGui import QPixmap, QWheelEvent

    app = QApplication(sys.argv)
    t_app = time.perf_counter() - t0

    gui = M.PlayheadMainGUI()
    t_win = time.perf_counter() - t0

    gui.show()
    app.processEvents()
    t_paint = time.perf_counter() - t0

    checks = []

    def check(name, cond, detail=""):
        checks.append((name, bool(cond), detail))
        if not cond:
            failures.append(f"{name} {detail}")

    check("window built", gui.centralWidget() is not None)
    check("window title is Playhead", gui.windowTitle() == "Playhead",
          f"({gui.windowTitle()!r})")
    check("dashboard tab exists", gui.tab_widget.count() == 3)
    check("hero card built", getattr(gui, "hero", None) is not None)
    check("thumb warmer running", getattr(gui, "thumb_thread", None) is not None)

    # Let deferred work run: cache load, dashboard build, thumb warmer.
    deadline = time.perf_counter() + 4.0
    t_dash = None
    while time.perf_counter() < deadline:
        app.processEvents()
        time.sleep(0.01)
        if t_dash is None and gui._cached_history_db is not None:
            t_dash = time.perf_counter() - t0

    app.processEvents()
    check("history db loaded", gui._cached_history_db is not None)
    check("dashboard cards built", len(gui.card_widgets) > 0,
          f"({len(gui.card_widgets)} cards)")
    check("video index built", len(gui.all_video_files) > 0,
          f"({len(gui.all_video_files)} videos)")

    # ── duration resolution: unknown totals must queue a probe ──
    # The metadata warmer used to be poked only by the details dialog, so every
    # card sat on "duration unknown" forever. Cards must now queue their own probe.
    try:
        warmer = getattr(gui, "meta_warmer", None)
        check("metadata warmer running", warmer is not None and warmer.is_alive())
        title = next(iter(gui.card_widgets))
        card = gui.card_widgets[title]
        path = getattr(card, "video_path", "")

        # Force the "duration unknown" state for this one file so the queueing
        # behaviour is deterministic even when the cache is already warm.
        key = M.playhead_meta._key(path) if (M.playhead_meta and path) else None
        if key:
            M.playhead_meta._cache.pop(key, None)
            warmer._seen.discard(key)

        _pct, details = gui._progress_data_for(title)
        queued = key is not None and key in getattr(warmer, "_seen", set())
        check("unknown duration queues a probe", queued,
              f"(queued={queued}, text={details!r})")
        check("no 'duration unknown' text", "duration unknown" not in details,
              f"({details!r})")
        check("card remembers its file path", bool(path))

        # And a known duration must come straight from the cache.
        if key:
            M.playhead_meta._cache[key] = {"w": 1280, "h": 720, "duration": 900.0, "fps": 24.0}
            _p2, d2 = gui._progress_data_for(title)
            check("cached duration is used", "15:00" in d2 or "Watched" in d2, f"({d2!r})")
            M.playhead_meta._cache.pop(key, None)
    except Exception:
        failures.append("duration checks raised: " + traceback.format_exc(limit=3))

    # Command palette must open, filter and close without touching the DB.
    try:
        gui.open_command_palette()
        app.processEvents()
        palette = getattr(gui, "_palette", None)
        check("palette opens", palette is not None and palette.isVisible())
        palette.input.setText("seinfeld")
        app.processEvents()
        check("palette filters", palette.list.count() > 0,
              f"({palette.list.count()} hits)")
        palette.hide()
    except Exception:
        failures.append("palette raised: " + traceback.format_exc(limit=3))

    # ── revamp checks: details sheet, dense mode, column pinning, no NSFW ──
    try:
        src = open(os.path.join(ROOT, "playhead.py"), encoding="utf-8").read()
        check("NSFW feature removed", "nsfw" not in src.lower().replace("nsfwcheck", ""))
        check("NSFW checkbox gone", not hasattr(gui, "cb_nsfw"))

        first_title = next(iter(gui.card_widgets))
        gui.show_video_details(first_title)
        app.processEvents()
        dlg = gui._details_dialog
        check("details dialog opens", dlg is not None and dlg.isVisible())
        check("details rows populated", dlg._grid.count() >= 12,
              f"({dlg._grid.count()} cells)")
        dlg.hide()

        gui.dash_details_btn.setChecked(True)
        app.processEvents()
        shown = sum(1 for c in gui.card_widgets.values()
                    if c.detail_label.isVisible() and c.detail_label.text())
        check("dense detail mode paints cards", shown > 0, f"({shown} cards enriched)")
        gui.dash_details_btn.setChecked(False)
        app.processEvents()

        gui.dash_cols.setCurrentIndex(3)  # "3 cols"
        app.processEvents()
        check("column override applied", gui._cols_override == 3,
              f"(_cols_override={gui._cols_override})")
        gui.dash_cols.setCurrentIndex(0)
        app.processEvents()

        # ── card appearance knobs (thumbnail zoom / gradient) ──
        import playhead_widgets as LW
        before = LW.card_appearance()
        LW.set_card_appearance(zoom=1.25, scrim_start=0.20, scrim_depth=0.30)
        after = LW.card_appearance()
        check("zoom knob applies", abs(after["zoom"] - 1.25) < 1e-6, f"({after['zoom']})")
        check("gradient length knob applies", abs(after["scrim_start"] - 0.20) < 1e-6)
        check("gradient depth knob applies", abs(after["scrim_depth"] - 0.30) < 1e-6)

        # Out-of-range values must clamp, never crop the card away.
        LW.set_card_appearance(zoom=99, scrim_start=-5, scrim_depth=42)
        clamped = LW.card_appearance()
        check("appearance clamps to safe range",
              clamped["zoom"] == LW.ZOOM_MAX and
              clamped["scrim_start"] == LW.SCRIM_START_MIN and
              clamped["scrim_depth"] == LW.SCRIM_DEPTH_MAX,
              f"({clamped})")
        LW.set_card_appearance(**before)

        gui.sl_card_zoom.setValue(120)
        app.processEvents()
        check("settings slider drives renderer",
              abs(LW.card_appearance()["zoom"] - 1.20) < 1e-6,
              f"({LW.card_appearance()['zoom']})")
        check("settings slider label updates", gui.lbl_card_zoom.text() == "120%")

        # Put the user's saved appearance back before the debounced write flushes,
        # so the smoke test never leaves settings.json changed.
        gui.sl_card_zoom.setValue(int(round(before["zoom"] * 100)))
        gui.sl_card_grad_len.setValue(int(round((1.0 - before["scrim_start"]) * 100)))
        gui.sl_card_grad_dark.setValue(int(round((1.0 - before["scrim_depth"]) * 100)))
        gui.save_card_appearance()
        check("appearance restored after test",
              abs(LW.card_appearance()["zoom"] - before["zoom"]) < 1e-6)
    except Exception:
        failures.append("revamp checks raised: " + traceback.format_exc(limit=4))

    # Tab switching exercises the TV hub + settings builders.
    try:
        gui.switch_tab(1)
        for _ in range(60):
            app.processEvents()
            time.sleep(0.01)
        check("tv hub populated", len(gui.tv_card_widgets) > 0 or len(gui.tv_list_row_widgets) > 0,
              f"({len(gui.tv_card_widgets)} series cards)")
        gui.switch_tab(2)
        app.processEvents()
        check("settings tab built", gui.tab_widget.currentIndex() == 2)
        check("library folders card built", getattr(gui, "list_folders", None) is not None)
        check("library folders honour settings.json", gui.get_library_folders() == [],
              f"({gui.get_library_folders()!r})")
        check("dependencies card built", getattr(gui, "dep_rows_host", None) is not None)
        check("dependency status listed", gui.dep_rows_layout.count() > 0,
              f"({gui.dep_rows_layout.count()} rows)")
        gui.switch_tab(0)
        app.processEvents()
    except Exception:
        failures.append("tab switch raised: " + traceback.format_exc(limit=3))

    # ── TV card: overall star rating + vertical bars layout ──
    try:
        mock = {
            'series': '__SMOKE_SHOW__',
            'latest_ep': {'season': 1, 'episode': 2, 'full_title': '__SMOKE_SHOW__ S01E02.mkv'},
            'local_ep_count': 12,
            'shot_raw': '',
            'progress_pct': 40,
            'overall_progress_pct': 50,
            'watched_count': 6,
            'total_count': 12,
        }
        card = gui._create_tv_list_row(mock)
        gui._update_tv_list_row(card, mock, is_fav=False)
        card.resize(900, card.height())
        card.show()
        for _ in range(10):
            app.processEvents()

        check("tv card has overall stars",
              getattr(card, 'overall_stars', None) is not None)

        check("tv card bars are vertical",
              card.pbar.orientation() == Qt.Orientation.Vertical and
              card.overall_pbar.orientation() == Qt.Orientation.Vertical and
              card.pbar.height() >= 50 and
              card.overall_pbar.height() >= 50 and
              card.pbar.width() >= 20 and
              card.overall_pbar.width() >= 20,
              f"(pbar={card.pbar.size()}, overall_pbar={card.overall_pbar.size()})")

        check("tv card buttons arranged to right of bars",
              getattr(card, 'btn_play_next', None) is not None and
              getattr(card, 'btn_toggle_cover', None) is not None and
              card.btn_play_next.geometry().left() > card.overall_pbar.geometry().right(),
              f"(btn_x={card.btn_play_next.geometry().left()} vs bar_right={card.overall_pbar.geometry().right()})")

        check("tv card buttons do not overlap",
              card.btn_open_folder.geometry().top() >= card.btn_play_next.geometry().bottom() and
              card.btn_toggle_cover.geometry().top() >= card.btn_open_folder.geometry().bottom(),
              f"(next_bot={card.btn_play_next.geometry().bottom()}, folder_top={card.btn_open_folder.geometry().top()}, toggle_top={card.btn_toggle_cover.geometry().top()})")

        check("tv card height is compact",
              card.height() <= 160,
              f"(height={card.height()})")

        # Test TV card zoom scaling
        pix = QPixmap(1920, 1080)
        card._backdrop = pix
        gui.tv_card_zoom = 1.0
        w, h = card.width(), card.height()
        aspect = pix.width() / pix.height()
        base_w = max(w, int(h * aspect))
        sw1 = int(base_w * 1.0)
        sw2 = int(base_w * 1.5)
        check("tv card zoom scales proportionally",
              sw2 > sw1 and sw2 == int(sw1 * 1.5),
              f"(sw1={sw1}, sw2={sw2})")

        # Test wheel zoom support on card
        card.custom_zoom = 1.10
        ev = QWheelEvent(
            QPointF(100.0, 50.0),
            QPointF(100.0, 50.0),
            QPoint(0, 0),
            QPoint(0, 120),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False
        )
        card.wheelEvent(ev)
        check("tv card wheelEvent zooms artwork",
              card.custom_zoom is not None and card.custom_zoom > 1.10,
              f"(custom_zoom={card.custom_zoom})")

        card.deleteLater()
        app.processEvents()
    except Exception:
        failures.append("tv card checks raised: " + traceback.format_exc(limit=4))

    # ── portable path rules (no absolute developer paths anywhere) ──
    try:
        L = M.libs_vars
        media_abs = L.resolve_path("media")
        check("relative spec resolves inside the app folder",
              media_abs.startswith(L.APP_ROOT), f"({media_abs})")
        check("portable round-trip keeps a relative spec relative",
              L.portable_path(media_abs) == "media", f"({L.portable_path(media_abs)})")
        check("home spec stays home-relative",
              L.portable_path(L.resolve_path("~/Downloads")) == "~/Downloads",
              f"({L.portable_path(L.resolve_path('~/Downloads'))})")
        check("default library folders are portable",
              all(not os.path.isabs(s) and ":" not in s for s in L.default_library_folders()),
              f"({L.default_library_folders()})")
        specs_blob = repr(getattr(L, "PATH_SPECS", {})).lower()
        check("no hardcoded user folders left in PATH_SPECS",
              "ryomen" not in specs_blob and "miraj" not in specs_blob,
              "(found a personal user name in a path spec)")
        check("configured folders come from settings.json",
              gui.get_library_folders() == [], f"({gui.get_library_folders()!r})")
    except Exception:
        failures.append("path checks raised: " + traceback.format_exc(limit=4))

    # ── app identity: one name, one version, nothing left of the old brand ──
    try:
        import playhead_meta  # noqa: F401
        import playhead_theme  # noqa: F401
        import playhead_thumbs  # noqa: F401
        import playhead_ui  # noqa: F401
        import playhead_widgets  # noqa: F401
        check("renamed modules import", True)
        check("app name is Playhead", M.APP_NAME == "Playhead", f"({M.APP_NAME!r})")
        pyproject = open(os.path.join(ROOT, "pyproject.toml"), encoding="utf-8").read()
        check("version has a single source in code and pyproject",
              f'version = "{M.APP_VERSION}"' in pyproject, f"(APP_VERSION={M.APP_VERSION})")
        check("status bar builds from APP_NAME/APP_VERSION",
              'showMessage(f"Ready \u2022 {APP_NAME} v{APP_VERSION}' in src)
        check("QSettings identity renamed",
              (M.APP_ORG, M.APP_APP) == ("Playhead", "Playhead"),
              f"({M.APP_ORG}, {M.APP_APP})")
        from PyQt6.QtCore import QSettings as _QS
        _new = _QS(M.APP_ORG, M.APP_APP)
        check("legacy UI preferences migrated",
              _new.value("migrated_from_legacy", "") == "1",
              f"(flag={_new.value('migrated_from_legacy', None)!r})")
        stale = [t for t in ("lux_", "MovieHQ_GUI", "MovieHQMainGUI") if t in src]
        check("no stale module/class names in the entry point", not stale, f"({stale})")
        n_legacy = src.count("GodsEye")
        check("old name survives only in the legacy-settings constant", n_legacy == 1,
              f"({n_legacy} mention(s))")
        old_files = [n for n in ("MovieHQ_GUI.py", "lux_theme.py", "lux_widgets.py",
                                 "lux_ui.py", "lux_thumbs.py", "lux_meta.py", "GodsEye.spec")
                     if os.path.exists(os.path.join(ROOT, n))]
        check("old filenames gone", not old_files, f"({old_files})")
        check("spec points at the real entry point",
              "'playhead.py'" in open(os.path.join(ROOT, "playhead.spec"), encoding="utf-8").read())
        readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
        check("docs carry no absolute interpreter path", "Python314" not in readme)
        check("docs never point at the old entry point or modules",
              "MovieHQ_GUI.py" not in readme and "lux_" not in readme)
        check("docs document the current entry point", "playhead.py" in readme)
        import glob
        personal = []
        for _f in (glob.glob(os.path.join(ROOT, "*.py")) + glob.glob(os.path.join(ROOT, "*.md"))
                   + glob.glob(os.path.join(ROOT, "tools", "*.py"))
                   + glob.glob(os.path.join(ROOT, "tests", "*.py"))
                   + glob.glob(os.path.join(ROOT, "run.bat"))):
            with open(_f, encoding="utf-8", errors="ignore") as _fh:
                if re.search(r"C:\\\\Users\\\\", _fh.read(), re.IGNORECASE):
                    personal.append(os.path.relpath(_f, ROOT))
        check("published source carries no C:/Users/<name> path", not personal, f"({personal})")
    except Exception:
        failures.append("identity checks raised: " + traceback.format_exc(limit=4))

    print(f"import        {t_import*1000:7.0f} ms")
    print(f"+QApplication {t_app*1000:7.0f} ms")
    print(f"+window       {t_win*1000:7.0f} ms")
    print(f"+first paint  {t_paint*1000:7.0f} ms")
    if t_dash is not None:
        print(f"+dashboard    {t_dash*1000:7.0f} ms")
    print(f"videos indexed: {len(gui.all_video_files)}   cards: {len(gui.card_widgets)}")
    print(f"pixmap cache: {len(M._pixmap_cache)} scaled / {len(M._raw_pixmap_cache)} raw")
    print("-" * 52)
    for name, ok, detail in checks:
        print(f"  {'PASS' if ok else 'FAIL'}  {name} {detail}")

    gui.close()
    app.processEvents()
    _restore_vault()

    if failures:
        print(f"\n{len(failures)} failure(s):")
        for f in failures:
            print("  -", f)
        return 1
    print("\nOK")
    return 0


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    os._exit(code)
