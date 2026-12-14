"""
INCLUDES THE DIRECTORY AND ALL MASTER IMPORTED MODULES

Every path in this repo is declared once, portably, in ``PATH_SPECS``:

    'Vault/settings.json'          → relative to the app folder (APP_ROOT)
    '~/Downloads'                  → relative to the user's home folder
    '%LOCALAPPDATA%/Temp'          → environment-variable form
    ('~/Desktop', '~/OneDrive/Desktop')   → first candidate that exists wins
    ['Vault/input.txt', ...]       → a real collection, each item resolved

Three layers resolve over each other, lowest first:

    1. ``PATH_SPECS`` below (the portable defaults)
    2. ``paths.json`` in the app folder — optional, overrides any key, gitignored
    3. ``PLAYHEAD_<KEY>`` environment variable, e.g. PLAYHEAD_HDD=D:/
       (the older ``GODSEYE_<KEY>`` names are still read as a fallback)

``resolve_path`` turns a spec into the absolute path the OS needs, so every
existing consumer of ``all_file_paths`` keeps working unchanged.
``portable_path`` is the inverse: it is what user-chosen folders are saved as
(Settings → Library Folders), so a config written on this machine still makes
sense on the next one.

The only values that can end up absolute are things that genuinely cannot be
relative: another drive (``E:/``), a third-party install, or a folder the user
picks outside the app and their home folder. Nothing in the source hardcodes a
developer's user name any more.
"""

import json
import os
import re
from collections import defaultdict

global console
global fancy_print  # for rich console.print() compatibility -> backwards compatibility
global global_database
global nsfw
global project_movie
global backupLogs


nsfw = [False]
project_movie = []

global_database = defaultdict(list)
backupLogs = []


get_file = os.path.split(os.path.abspath(__file__))
LOCAL: str = get_file[0]  # app folder: every relative path below hangs off this
APP_ROOT: str = LOCAL
HOME: str = os.path.expanduser("~")

# Optional per-machine overrides, kept out of source control.
PATHS_OVERRIDES_FILE: str = os.path.join(APP_ROOT, "paths.json")
_ENV_PREFIX = "PLAYHEAD_"
# Pre-rename prefix, still honoured so existing shell setups keep working.
_LEGACY_ENV_PREFIX = "GODSEYE_"


# ───────────────────────────── portable path specs ─────────────────────────────

PATH_SPECS = {
    "Database": "Vault/database.json",
    "Video Window Capture": "Vault/videos.json",
    "Settings": "Vault/settings.json",
    "Logs": "Vault/logs.json",
    "Explicit Keywords": "Vault/explicit_keywords.txt",
    "Web Search": "search.json",
    "Downloads Folder": "~/Downloads",
    "Videos Folder": "~/Downloads/Video",
    "ToDo": "Vault/todo.json",
    "Journal": "Vault/journal.json",
    "Game": "Vault/game.json",
    # Whole external drive. Override with paths.json {"HDD": "D:/"} or PLAYHEAD_HDD.
    "HDD": "E:/",
    "Browsing History": "Vault/history.txt",
    "Local Temp": "%LOCALAPPDATA%/Temp",
    "Windows Temp": "%SystemRoot%/Temp",
    "Screenshots Folder": ("~/Pictures/Screenshots", "~/OneDrive/Pictures/Screenshots"),
    "Desktop": ("~/Desktop", "~/OneDrive/Desktop"),
    "Logo": "logo.txt",
    # Legacy CLI backup target. Override with PLAYHEAD_CODE_VAULT instead of editing this.
    "Code Vault": "D:/Python/CompetitiveProgramming/Portable/UserFiles/Python/Backup",
    "Shorts": "Vault/shorts.json",
    "Fifa Settings": ("~/OneDrive/Documents/FIFA 23/fifasetup.ini", "~/Documents/FIFA 23/fifasetup.ini"),
    # Third-party tool install. Override with PLAYHEAD_LIBRE_HARDWARE_MONITOR.
    "Libre Hardware Monitor": "D:/Softwares/Games/LibreHardwareMonitor/LibreHardwareMonitor-net472",
    "Video Timeline Image": "images/testScr.png",
    "PotPlayer Buttons": "images/buttons.png",
    "PotPlayer timecode": "images/timecode.png",
    "Video timecode logs": "Vault/timecode.json",
    "Temp File Record": "Vault/tempFile.json",
    "tvRemoverLater": "Vault/tvRemoverLater.json",
    "CP": [
        "Vault/input.txt",
        "Vault/output.txt",
        "Vault/ac.txt",
    ],
    "Key": "Vault/filekey.key",
    "Encrypted Names": "Vault/encrypted_names.json",
    "Explicit Videos": "Vault/explicit_videos.json",
    "Last seen screenshot": "images/screenshots",
    "Last seen screenshot video names": "Vault/lssvn.json",
    "Ignore Good Words": "Vault/ignore_good_words.txt",
    "Trash": "Vault/trash_video_files.json",
    "Garbage JSON": "Vault/garbage/garbage.json",
    "Random Video": "Vault/config.json",
    "Pickle": {
        "database": "Vault/pickle_database.pkl",
        "pass": {
            "pass": "Vault/pass/pass.pkl",
            "pass status": "Vault/pass/flag.pkl",
        },
    },
    # Legacy list only — the GUI reads its roots from settings.json now.
    "Possible Video Locations": ["~/Downloads"],
    "P+ dir": "E:/Hash Files",
    "P+ size": "Vault/p_names.json",
    "Backup": [
        "Vault/videos.json",
        "Vault/lssvn.json",
        "Vault/timecode.json",
    ],
    "SplashScreenFolder": "images/Splash",
}

# Default roots for the media scanner when settings.json has no library_folders
# key yet. The first one is app-relative and is created on demand.
DEFAULT_LIBRARY_FOLDERS = ["media", "~/Downloads"]


def _env_name(key: str) -> str:
    return _ENV_PREFIX + re.sub(r"[^A-Za-z0-9]+", "_", key).strip("_").upper()


def _legacy_env_name(key: str) -> str:
    """The pre-rename environment variable name for a spec key."""
    return _LEGACY_ENV_PREFIX + re.sub(r"[^A-Za-z0-9]+", "_", key).strip("_").upper()


def load_path_overrides() -> dict:
    """Read ``paths.json`` from the app folder. Missing / broken file → {}."""
    if not os.path.isfile(PATHS_OVERRIDES_FILE):
        return {}
    try:
        with open(PATHS_OVERRIDES_FILE, "r", encoding="utf-8") as f:
            loaded = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(loaded, dict):
        return {}
    return {
        k: v for k, v in loaded.items()
        if isinstance(k, str) and isinstance(v, (str, list, tuple, dict))
    }


def _resolved_specs() -> dict:
    overrides = load_path_overrides()
    out = {}
    for key, default in PATH_SPECS.items():
        value = overrides.get(key, default)
        env_value = os.environ.get(_env_name(key)) or os.environ.get(_legacy_env_name(key))
        if env_value:
            value = env_value
        out[key] = value
    return out


def _resolve_one(value, base=None):
    """One spec value → one absolute path (or None for empty)."""
    if value is None:
        return None
    if not isinstance(value, str):
        value = str(value)
    text = value.strip().strip('"').strip("'")
    if not text:
        return None
    text = os.path.expandvars(text)
    text = os.path.expanduser(text)
    if not os.path.isabs(text):
        text = os.path.join(base or APP_ROOT, text)
    return os.path.normpath(text)


def resolve_path(spec, base=None):
    """Resolve a portable path spec to absolute form.

    str            → the path
    tuple of str   → first candidate that exists on disk, else the first one
    list of str    → a collection, every item resolved independently
    dict           → same, values resolved recursively
    """
    if isinstance(spec, dict):
        return {k: resolve_path(v, base) for k, v in spec.items()}
    if isinstance(spec, list):
        return [resolve_path(item, base) for item in spec]
    if isinstance(spec, tuple):
        resolved = []
        for candidate in spec:
            path = _resolve_one(candidate, base)
            if path and path not in resolved:
                resolved.append(path)
        for path in resolved:
            if os.path.exists(path):
                return path
        return resolved[0] if resolved else None
    return _resolve_one(spec, base)


def _is_under(path: str, parent: str) -> str | None:
    try:
        if path == parent:
            return "."
        if os.path.commonpath([path, parent]) == parent:
            return os.path.relpath(path, parent)
    except (ValueError, OSError):  # different drives / odd input
        return None
    return None


def portable_path(path, base=None) -> str | None:
    """Inverse of :func:`resolve_path`: absolute path → the shortest portable spec.

    Inside the app folder → ``Vault/settings.json`` style relative path.
    Inside the user's home  → ``~/Downloads`` style.
    Anywhere else (another drive, a network share) → kept absolute, because
    there is no honest relative form for it.
    """
    if path is None:
        return None
    text = os.path.expandvars(os.path.expanduser(str(path).strip()))
    if not text:
        return None
    full = os.path.abspath(text)
    base = os.path.abspath(base or APP_ROOT)
    rel = _is_under(full, base)
    if rel is not None:
        return "." if rel == "." else rel.replace("\\", "/")
    rel = _is_under(full, os.path.abspath(HOME))
    if rel is not None:
        return "~" if rel == "." else "~/" + rel.replace("\\", "/")
    return full.replace("\\", "/")


def default_library_folders() -> list[str]:
    """Portable specs the media scanner starts with on a fresh install."""
    return list(DEFAULT_LIBRARY_FOLDERS)


# ─────────────────────────────── resolved paths ───────────────────────────────

all_file_specs = _resolved_specs()
all_file_paths = {key: resolve_path(value) for key, value in all_file_specs.items()}


video_formats = ['webm', 'mkv', 'flv', 'vob', 'mng', 'avi', 'ts', 'mov', 'mpeg', 'wmv', 'mp4', 'mpg', '3gp']

all_file_formats = {
    'Image': ['png', 'jpg', 'svg', 'webp', 'ico', 'gif'],
    'Video': video_formats,
    'Documents': ['doc', 'pdf', 'xml', 'docx'],
    'Torrent': ['torrent'],
    'Subtitle': ['srt'],
    'Programs': ['exe', 'msi', 'py'],
    'Compressed': ['zip', 'rar'],
    'Audio': ['mp3']
}
