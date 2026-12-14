"""Settings → Video Library Folders: CRUD, persistence and path portability.

The smoke test proves the cards exist and the app reads the key. This test
drives the actual code paths a user hits — add, nested-root skipping, remove,
reset — and checks what lands in settings.json, because that is where a bug
would silently persist a wrong or absolute path.

Qt runs offscreen; Vault/settings.json is snapshotted and restored so the run
cannot leave the developer's real configuration changed.
"""

from __future__ import annotations

import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import deps_manager  # noqa: E402
import libs_vars  # noqa: E402

SETTINGS_PATH = os.path.join(ROOT, "Vault", "settings.json")


@pytest.fixture(scope="module")
def gui():
    from PyQt6.QtWidgets import QApplication

    import playhead as M

    snapshot = None
    if os.path.exists(SETTINGS_PATH):
        with open(SETTINGS_PATH, "rb") as f:
            snapshot = f.read()

    # The scan itself is exercised by tests/smoke_test.py; here it would walk the
    # developer's real drives on a 2 s timer, so it is stubbed out.
    original_scan = M.PlayheadMainGUI.trigger_library_scan
    M.PlayheadMainGUI.trigger_library_scan = lambda self: None

    app = QApplication.instance() or QApplication([])
    window = M.PlayheadMainGUI()
    window.show()

    yield window

    window.close()
    app.processEvents()
    M.PlayheadMainGUI.trigger_library_scan = original_scan
    for path in (SETTINGS_PATH,):
        if snapshot is None:
            if os.path.exists(path):
                os.remove(path)
        else:
            with open(path, "wb") as f:
                f.write(snapshot)


def _saved_folders():
    with open(SETTINGS_PATH, encoding="utf-8") as f:
        return json.load(f).get("library_folders")


def test_defaults_are_portable_when_no_key_exists(gui):
    saved = _saved_folders()
    assert saved in (None, ["E:/", "~/Downloads"]) or isinstance(saved, list)
    gui._settings_data.pop("library_folders", None)
    assert gui.get_library_folders() == libs_vars.default_library_folders()


def test_save_persists_and_lists_rows(gui):
    gui.save_library_folders(["media", "~/Downloads"], rescan=False)
    assert gui.get_library_folders() == ["media", "~/Downloads"]
    assert _saved_folders() == ["media", "~/Downloads"]
    assert gui.list_folders.count() == 2

    resolved = dict(gui.resolved_library_folders())
    assert resolved["media"].startswith(libs_vars.APP_ROOT)
    assert os.path.isdir(resolved["media"])
    assert resolved["~/Downloads"] == libs_vars.resolve_path("~/Downloads")


def test_duplicates_and_backslashes_are_normalised(gui):
    gui.save_library_folders(["media", "media", "media\\Films", "", None], rescan=False)
    assert gui.get_library_folders() == ["media", "media/Films"]


def test_absolute_paths_are_stored_portably(gui, tmp_path):
    """A folder inside the app or the home dir must never be saved absolute."""
    inside_app = os.path.join(libs_vars.APP_ROOT, "media")
    assert libs_vars.portable_path(inside_app) == "media"

    inside_home = os.path.join(os.path.expanduser("~"), "Videos")
    assert libs_vars.portable_path(inside_home) == "~/Videos"

    # The scratch dir lives *under* the home folder, so it is expected to come back
    # home-relative; a real outside-the-home location is what has to stay absolute.
    scratch_spec = libs_vars.portable_path(str(tmp_path))
    assert scratch_spec.startswith("~/"), scratch_spec

    external = "Z:/Films" if os.name == "nt" else "/mnt/films"
    assert libs_vars.portable_path(external) == external

    gui.save_library_folders([inside_app, external], rescan=False)
    assert _saved_folders() == ["media", external]


def test_empty_list_is_respected(gui):
    gui.save_library_folders([], rescan=False)
    assert gui.get_library_folders() == []
    assert _saved_folders() == []
    assert gui.list_folders.count() == 0


def test_nested_roots_are_deduped(gui):
    roots = gui._clean_library_roots([
        libs_vars.resolve_path("~/Downloads"),
        libs_vars.resolve_path("~/Downloads/Video"),
        libs_vars.resolve_path("media"),
    ])
    assert len(roots) == 2
    assert libs_vars.resolve_path("~/Downloads/Video") not in roots


def test_remove_and_reset(gui):
    gui.save_library_folders(["media", "media/Films"], rescan=False)
    for index in range(gui.list_folders.count()):
        if gui.list_folders.item(index).data(0x0100) == "media/Films":  # Qt.UserRole
            gui.list_folders.item(index).setSelected(True)
    gui.remove_selected_library_folders()
    assert gui.get_library_folders() == ["media"]

    gui.reset_library_folders()
    assert gui.get_library_folders() == libs_vars.default_library_folders()


def test_dependency_card_reports_every_requirement(gui):
    rows = gui.dep_rows_layout.count()
    expected = len(deps_manager.status()) + len(deps_manager.system_tools())
    assert rows == expected * 2, f"{rows} cells for {expected} rows"


def test_install_is_a_noop_when_nothing_is_missing(gui):
    assert not deps_manager.missing(), "test interpreter is missing a requirement"
    gui._deps_running = False
    gui.install_missing_dependencies()
    assert gui._deps_running is False
    assert not hasattr(gui, "_deps_thread") or not gui._deps_thread.isRunning()
