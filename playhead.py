import os
import sys
import warnings

# Suppress Qt/Windows QPA DPI warnings and COM initialization conflicts
if os.name == 'nt':
    sys.coinit_flags = 2  # COINIT_APARTMENTTHREADED (STA) to match Qt OleInitialize
    os.environ["QT_LOGGING_RULES"] = "qt.qpa.window.warning=false"
    warnings.filterwarnings("ignore")

# Constants for responsive grid layout
CARD_MIN_WIDTH = 200  # Minimum width of a card in pixels
CARD_SPACING = 14    # Spacing used in QGridLayout
import hashlib
import json
import re
import subprocess
import threading
import time
import typing
from typing import Any
import urllib.request
from collections import OrderedDict, defaultdict, deque
from datetime import datetime
from functools import lru_cache

# Suppress flashing cmd windows for all background processes (including pytesseract) on Windows.
# By hooking the underlying _winapi.CreateProcess, we guarantee that no subprocess can ever
# bypass the CREATE_NO_WINDOW flag, even if they cache imports or override kwargs.
if os.name == 'nt':
    import _winapi
    _orig_CreateProcess = _winapi.CreateProcess

    def _patched_CreateProcess(*args, **kwargs):
        list_args = list(args)
        if len(list_args) >= 9:
            list_args[5] |= 0x08000000  # CREATE_NO_WINDOW
            si = list_args[8]
            if si is None:
                si = subprocess.STARTUPINFO()
            si.dwFlags |= 1  # subprocess.STARTF_USESHOWWINDOW
            si.wShowWindow = 0  # subprocess.SW_HIDE
            list_args[8] = si
        return _orig_CreateProcess(*list_args, **kwargs)
    
    _winapi.CreateProcess = _patched_CreateProcess

    _original_system = os.system
    def _patched_system(cmd):
        try:
            return subprocess.run(cmd, shell=True, capture_output=True, creationflags=0x08000000).returncode
        except Exception:
            return -1
    os.system = _patched_system

# Acrylic backdrop structures for Windows API
if os.name == 'nt':
    import ctypes
    class AccentPolicy(ctypes.Structure):
        _fields_ = [
            ("AccentState", ctypes.c_int),
            ("AccentFlags", ctypes.c_int),
            ("GradientColor", ctypes.c_int),
            ("AnimationId", ctypes.c_int)
        ]

    class WindowCompositionAttributeData(ctypes.Structure):
        _fields_ = [
            ("Attribute", ctypes.c_int),
            ("Data", ctypes.c_void_p),
            ("SizeOfData", ctypes.c_size_t)
        ]

# Import PyQt6 components
from PyQt6.QtCore import (
    QEasingCurve,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QSettings,
    QSize,
    Qt,
    QThread,
    QTimer,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetricsF,
    QImage,
    QKeySequence,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
    QPixmap,
    QShortcut,
)
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QStatusBar,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

# Add the directory containing this script to sys.path so we can import masterlib/libs_vars from anywhere
SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.append(SCRIPT_DIR)

# 1. Import libs_vars (contains file paths)
try:
    import libs_vars
    all_file_paths = libs_vars.all_file_paths
    video_formats = set(libs_vars.video_formats)
    LOCAL = libs_vars.LOCAL
    import_libs_vars_success = True
except ImportError:
    import_libs_vars_success = False
    LOCAL = os.path.dirname(os.path.realpath(__file__))
    video_formats = {'webm', 'mkv', 'flv', 'vob', 'mng', 'avi', 'ts', 'mov', 'mpeg', 'wmv', 'mp4', 'mpg', '3gp'}
    all_file_paths = {
        'Video Window Capture': os.path.join(LOCAL, 'Vault', 'videos.json'),
        'Video timecode logs': os.path.join(LOCAL, 'Vault', 'timecode.json'),
        'Last seen screenshot video names': os.path.join(LOCAL, 'Vault', 'lssvn.json'),
        'Last seen screenshot': os.path.join(LOCAL, 'images', 'screenshots'),
        'Explicit Videos': os.path.join(LOCAL, 'Vault', 'explicit_videos.json'),
        'Explicit Keywords': os.path.join(LOCAL, 'Vault', 'explicit_keywords.txt'),
        'Ignore Good Words': os.path.join(LOCAL, 'Vault', 'ignore_good_words.txt'),
        'PotPlayer timecode': os.path.join(LOCAL, 'images', 'timecode.png'),
        'PotPlayer Buttons': os.path.join(LOCAL, 'images', 'buttons.png'),
        'Possible Video Locations': [os.path.join(LOCAL, 'Downloads'), os.path.join(LOCAL, 'Downloads', 'Video')],
        'Backup': [
            os.path.join(LOCAL, 'Vault', 'videos.json'),
            os.path.join(LOCAL, 'Vault', 'lssvn.json'),
            os.path.join(LOCAL, 'Vault', 'timecode.json')
        ]
    }

    class _LibsVarsFallback:
        """Minimal stand-in so Settings → Library Folders still works without libs_vars."""

        LOCAL = LOCAL
        APP_ROOT = LOCAL

        @staticmethod
        def resolve_path(spec, base=None):
            if isinstance(spec, list):
                return [_LibsVarsFallback.resolve_path(s, base) for s in spec]
            text = os.path.expandvars(os.path.expanduser(str(spec).strip()))
            if not os.path.isabs(text):
                text = os.path.join(base or LOCAL, text)
            return os.path.normpath(text)

        @staticmethod
        def portable_path(path, base=None):
            if not path:
                return path
            full = os.path.abspath(str(path))
            base = os.path.abspath(base or LOCAL)
            try:
                if os.path.commonpath([full, base]) == base:
                    rel = os.path.relpath(full, base)
                    return '.' if rel == '.' else rel.replace('\\', '/')
            except ValueError:
                pass
            home = os.path.expanduser('~')
            try:
                if os.path.commonpath([full, os.path.abspath(home)]) == os.path.abspath(home):
                    rel = os.path.relpath(full, os.path.abspath(home))
                    return '~' if rel == '.' else '~/' + rel.replace('\\', '/')
            except ValueError:
                pass
            return full.replace('\\', '/')

        @staticmethod
        def default_library_folders():
            return ['media', '~/Downloads']

    libs_vars = _LibsVarsFallback()

# 1b. Thumbnail sidecar cache — turns a 1 MP PNG decode per card into a ~35 KB
# JPEG decode. See playhead_thumbs.py for the measurements behind this.
try:
    import playhead_thumbs
except ImportError:  # pragma: no cover - keeps the app running without Pillow
    playhead_thumbs = None

# Modern UI primitives (hero band, progress ring, Ctrl+K palette, Win11 chrome)
try:
    import playhead_ui
except ImportError:  # pragma: no cover
    playhead_ui = None

# Design system (tokens + full stylesheet) and the component set built on it
try:
    import playhead_theme
    import playhead_widgets
except ImportError:  # pragma: no cover
    playhead_theme = None
    playhead_widgets = None

# Lazy resolution/duration probing (OpenCV) with a disk cache
try:
    import playhead_meta
except ImportError:  # pragma: no cover
    playhead_meta = None

# Dependency inventory/installer shared with tools/install_deps.py (stdlib only)
try:
    import deps_manager
except ImportError:  # pragma: no cover
    deps_manager = None

APP_NAME = "Playhead"
APP_VERSION = "2.1.0"
APP_ORG = "Playhead"          # QSettings organisation
APP_APP = "Playhead"          # QSettings application name
# Where pre-rename builds kept UI prefs; read once so the rename does not reset them.
_LEGACY_SETTINGS = ("GodsEye", "MovieHQ")

VAULT_DIR = os.path.join(LOCAL, 'Vault')
TV_POSTERS_DIR = os.path.join(VAULT_DIR, 'tv_posters')
TV_CUSTOM_POSTERS_FILE = os.path.join(VAULT_DIR, 'tv_custom_posters.json')


def load_custom_tv_posters() -> dict:
    if os.path.exists(TV_CUSTOM_POSTERS_FILE):
        try:
            with open(TV_CUSTOM_POSTERS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception:
            return {}
    return {}


def save_custom_tv_poster(series_name: str, image: QImage) -> str:
    os.makedirs(TV_POSTERS_DIR, exist_ok=True)
    posters = load_custom_tv_posters()
    safe_name = re.sub(r'[^a-zA-Z0-9_\-]', '_', series_name).strip('_')[:40] or "series"
    hash_suffix = hashlib.md5(series_name.encode('utf-8')).hexdigest()[:8]
    filename = f"{safe_name}_{hash_suffix}.png"
    filepath = os.path.join(TV_POSTERS_DIR, filename)
    image.save(filepath, "PNG")
    posters[series_name] = filepath
    try:
        with open(TV_CUSTOM_POSTERS_FILE, 'w', encoding='utf-8') as f:
            json.dump(posters, f, indent=2)
    except Exception as e:
        print(f"Error saving custom poster mapping: {e}")
    return filepath


def remove_custom_tv_poster(series_name: str):
    posters = load_custom_tv_posters()
    if series_name in posters:
        path = posters.pop(series_name)
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except Exception:
            pass
        try:
            with open(TV_CUSTOM_POSTERS_FILE, 'w', encoding='utf-8') as f:
                json.dump(posters, f, indent=2)
        except Exception:
            pass


TV_POSTER_OFFSETS_FILE = os.path.join(VAULT_DIR, 'tv_poster_offsets.json')


def load_tv_poster_offsets() -> dict:
    if os.path.exists(TV_POSTER_OFFSETS_FILE):
        try:
            with open(TV_POSTER_OFFSETS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception:
            return {}
    return {}


def save_tv_poster_offset(series_name: str, dx: float, dy: float, zoom: typing.Optional[float] = None):
    offsets = load_tv_poster_offsets()
    if zoom is not None:
        offsets[series_name] = [round(float(dx), 1), round(float(dy), 1), round(float(zoom), 3)]
    else:
        existing = offsets.get(series_name, [])
        if len(existing) > 2 and existing[2] is not None:
            offsets[series_name] = [round(float(dx), 1), round(float(dy), 1), round(float(existing[2]), 3)]
        else:
            offsets[series_name] = [round(float(dx), 1), round(float(dy), 1)]
    try:
        with open(TV_POSTER_OFFSETS_FILE, 'w', encoding='utf-8') as f:
            json.dump(offsets, f, indent=2)
    except Exception:
        pass

# 2. Import masterlib (contains utility functions)
try:
    from masterlib import (
        FILE_MANAGER,
        _seasons,
        _seasons_v2,
        image_text_detect,
        readfile,
        tv_series_index,
        video_name_formatter,
        write_json,
        writefile,
    )
    import_masterlib_success = True
except ImportError:
    import_masterlib_success = False
    
    def readfile(filename):
        if not os.path.exists(filename):
            return {} if filename.endswith('.json') else []
        if filename.endswith('.json'):
            with open(filename, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            with open(filename, 'r', encoding='utf-8') as f:
                return [line.strip() for line in f]
                
    def write_json(filename, data):
        """Atomic JSON write — a crash mid-write must never corrupt a Vault DB.

        Written to a sibling temp file, fsync'd, then os.replace()'d. On Windows
        os.replace is atomic for same-volume paths, so readers see either the old
        file or the new one, never a truncated one.
        """
        directory = os.path.dirname(filename)
        if directory:
            os.makedirs(directory, exist_ok=True)
        tmp = f"{filename}.{os.getpid()}.{threading.get_ident()}.tmp"
        try:
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, filename)
        except Exception:
            try:
                if os.path.exists(tmp):
                    os.remove(tmp)
            except OSError:
                pass
            raise

    def writefile(filename, data):
        directory = os.path.dirname(filename)
        if directory:
            os.makedirs(directory, exist_ok=True)
        if filename.endswith('.json'):
            write_json(filename, {i: v for i, v in enumerate(data)})
        else:
            tmp = f"{filename}.{os.getpid()}.{threading.get_ident()}.tmp"
            try:
                with open(tmp, 'w', encoding='utf-8') as f:
                    f.writelines(f"{item}\n" for item in data)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp, filename)
            except Exception:
                try:
                    if os.path.exists(tmp):
                        os.remove(tmp)
                except OSError:
                    pass
                raise

    @lru_cache(maxsize=2048)
    def video_name_formatter(string):
        qualities = ['720p', '1080p', '360p', '240p', '480p']
        for q in qualities:
            idx = string.lower().find(q)
            if idx != -1:
                return string[:max(0, idx - 1)]
        return string

    _FALLBACK_TV_PATTERNS = [
        re.compile(r"s(\d{1,2})[._\s-]*e(\d{1,4})", re.IGNORECASE),
        re.compile(r"(?:^|[\s._\-\[\(])(\d{1,2})[._\s-]*x[._\s-]*(\d{1,4})(?:[\s._\-\]\)]|$)", re.IGNORECASE),
        re.compile(r"(?:season|series)[._\s-]*(\d{1,2})[._\s-]*(?:ep|episode)[._\s-]*(\d{1,4})", re.IGNORECASE),
        re.compile(r"(?:^|[\s._\-\[\(])(?:s|season)[._\s-]*(\d{1,2})[._\s-]+(\d{1,4})(?:[\s._\-\]\)]|$)", re.IGNORECASE),
        re.compile(r"(?:^|[\s._\-\[\(])(?:ep|episode|e)[._\s-]*(\d{1,4})(?:[\s._\-\]\)]|$)", re.IGNORECASE),
        re.compile(r"(?:^|[\s._\-\[\(])(?:part|pt)[._\s-]*(\d{1,4})(?:[\s._\-\]\)]|$)", re.IGNORECASE),
    ]

    @lru_cache(maxsize=4096)
    def tv_series_index(name):
        if not name:
            return [None, None, None, None]
        clean_name = os.path.basename(name) if ('/' in name or '\\' in name) else name
        for pat in _FALLBACK_TV_PATTERNS:
            ans = pat.search(clean_name)
            if ans:
                groups = ans.groups()
                span = ans.span()
                pattern_str = ans.group()
                if len(groups) == 2:
                    season = str(int(groups[0])).zfill(2)
                    episode = str(int(groups[1])).zfill(2)
                elif len(groups) == 1:
                    season = "01"
                    episode = str(int(groups[0])).zfill(2)
                else:
                    continue
                return [span, pattern_str, season, episode]

        if '/' in name or '\\' in name:
            parts = os.path.normpath(name).split(os.sep)
            if len(parts) >= 3:
                parent_folder = parts[-2]
                grandparent_folder = parts[-3]
                season_match = re.search(r"(?:season|s)[._\s-]*(\d{1,2})", parent_folder, re.IGNORECASE)
                if season_match:
                    season = str(int(season_match.group(1))).zfill(2)
                    ep_match = re.search(r"(?:^|[\s._\-\[\(])(\d{1,3})(?:[\s._\-\]\)]|$)", clean_name)
                    if ep_match:
                        episode = str(int(ep_match.group(1))).zfill(2)
                        return [(0, len(clean_name)), clean_name, season, episode, grandparent_folder]

        return [None, None, None, None]

    def _seasons():
        nums = []
        for i in range(1, 16):
            for j in range(1, 51):
                nums.append(f"S{str(i).zfill(2)}E{str(j).zfill(2)}")
        return nums

    def _seasons_v2():
        nums = []
        for i in range(1, 16):
            for j in range(1, 51):
                nums.append(f"S{str(i).zfill(2)}.E{str(j).zfill(2)}")
        return nums

    class FILE_MANAGER:
        def __init__(self, _dir='.', exception_dir=[]):
            self.dir = _dir
            self.file_info = []
            self.only_video_files = []
            self.exception_dir = exception_dir
            self.list_files_walk()

        def list_files_walk(self):
            for root, _, files in os.walk(self.dir):
                for file in files:
                    ext = file.split('.')[-1].lower()
                    if ext in video_formats:
                        full_path = os.path.join(root, file)
                        try:
                            size_bytes = os.path.getsize(full_path)
                            size_mb = size_bytes / (1024 * 1024)
                        except:
                            size_mb = 0
                        constructed = [
                            full_path,      # 0: file name with directory
                            size_mb,        # 1: size in MB
                            ext,            # 2: extension
                            file,           # 3: original filename
                            root,           # 4: directory
                            0               # 5: index
                        ]
                        self.only_video_files.append(constructed)

        def only_video(self):
            return self.only_video_files

    def image_text_detect(_path):
        try:
            import pytesseract
            from PIL import Image
            return pytesseract.image_to_string(Image.open(_path)).strip()
        except Exception:
            return ""

# Define timecode capture helpers locally
def detect_image_and_capture_timecode():
    pass # Deprecated by optimized version

def get_potplayer_timecode() -> list:
    """Reads the captured timecode screenshot and performs OCR to extract elapsed and total duration."""
    timecode_path = all_file_paths.get("PotPlayer timecode", "")
    if not os.path.exists(timecode_path):
        return [0, 0, 0]
    try:
        extracted_text = image_text_detect(timecode_path)
        if '/' in extracted_text:
            parts = extracted_text.split('/')
            curr_str = parts[0].strip()
            total_str = parts[1].strip()
            
            def parse_time_str(t_str):
                parts_list = list(map(int, t_str.split(':')))
                if len(parts_list) == 3:
                    return parts_list[0] * 3600 + parts_list[1] * 60 + parts_list[2]
                elif len(parts_list) == 2:
                    return parts_list[0] * 60 + parts_list[1]
                return 0
                
            elapsed = parse_time_str(curr_str)
            total = parse_time_str(total_str)
            remaining = total - elapsed
            return [total, elapsed, remaining]
    except Exception:
        pass
    return [0, 0, 0]

# Safe, thread-safe database operations to prevent file corruption.
# IMPORTANT: db_lock is an RLock (reentrant) because FavoritesManager.toggle()
# holds the lock while calling _save() which also acquires it, and the UI
# thread sometimes re-enters the lock during nested lookups. A plain Lock()
# would deadlock the moment the user clicks a bookmark button.
db_lock = threading.RLock()

_db_cache = {}

def safe_readfile(filename):
    with db_lock:
        try:
            mtime = os.path.getmtime(filename)
            if filename in _db_cache and _db_cache[filename][1] == mtime:
                return _db_cache[filename][0]
        except OSError:
            mtime = 0
        data = readfile(filename)
        _db_cache[filename] = (data, mtime)
        return data

def safe_write_json(filename, data):
    with db_lock:
        write_json(filename, data)
        try:
            _db_cache[filename] = (data, os.path.getmtime(filename))
        except OSError:
            pass

def safe_writefile(filename, data):
    with db_lock:
        writefile(filename, data)
        try:
            _db_cache[filename] = (data, os.path.getmtime(filename))
        except OSError:
            pass
    # NOTE: cross-thread UI invalidation is intentionally NOT done here.
    # Background threads (monitor thread, cleanup worker) MUST NOT touch
    # Qt widgets directly — that's an instant crash on Windows.
    # The UI's mtime cache has a 500ms TTL (see _get_db_mtimes), which is
    # short enough that the next UI refresh sees the new file within half
    # a second. Acceptable lag for a 5-second poll loop.

def safe_read_many(*filenames):
    """Read multiple JSON files under a single lock acquisition.

    Each call to safe_readfile acquires and releases the global lock, which
    becomes a contention bottleneck when the dashboard / TV hub refresh and
    read 3 JSON files back-to-back. This helper takes the lock once and
    parses all files in one shot — cutting lock overhead by ~3x.
    """
    with db_lock:
        return tuple(safe_readfile(f) for f in filenames)

# Lazy-loaded modules (imported only in their respective threads to optimize startup speed)
pyautogui = None
keyboard = None


# ─── Constants for FILE_MANAGER list indices ───
FM_PATH = 0       # Full file path
FM_SIZE = 1       # Size in MB (float)
FM_EXT = 2        # Extension string
FM_FILENAME = 3   # Original filename
FM_DIR = 4        # Directory path
FM_INDEX = 5      # File counter index


# ─── Full Theme Definitions ───────────────────────────────────────────────────
THEMES = {
    'Deep Space': {
        'name': 'Deep Space', 'emoji': '🌌',
        'bg': '#0f0f1e', 'sidebar_bg': '#12122a', 'card_bg': '#14142c',
        'card_hover_bg': '#1a1a36', 'input_bg': '#16162e',
        'text_primary': '#e2e2f0', 'text_secondary': '#8888aa', 'text_muted': '#5a5a7a',
        'border': '#1e1e3a', 'border_bright': '#2a2a4a',
        'accent': '#a78bfa', 'accent_hover': '#c4b5fd', 'accent_pressed': '#8b5cf6',
        'translucent': 'rgba(167,139,250,0.15)', 'translucent_low': 'rgba(167,139,250,0.07)',
        'console_text': '#06d6a0', 'progress_end': '#06d6a0',
    },
    'Dracula': {
        'name': 'Dracula', 'emoji': '🧛',
        'bg': '#282a36', 'sidebar_bg': '#21222c', 'card_bg': '#2d2f3f',
        'card_hover_bg': '#363848', 'input_bg': '#22233a',
        'text_primary': '#f8f8f2', 'text_secondary': '#6272a4', 'text_muted': '#44475a',
        'border': '#44475a', 'border_bright': '#555880',
        'accent': '#bd93f9', 'accent_hover': '#d5befe', 'accent_pressed': '#9d74e0',
        'translucent': 'rgba(189,147,249,0.15)', 'translucent_low': 'rgba(189,147,249,0.07)',
        'console_text': '#50fa7b', 'progress_end': '#ff79c6',
    },
    'Tokyo Night': {
        'name': 'Tokyo Night', 'emoji': '🌃',
        'bg': '#1a1b26', 'sidebar_bg': '#16161e', 'card_bg': '#1f2035',
        'card_hover_bg': '#252640', 'input_bg': '#1e2030',
        'text_primary': '#c0caf5', 'text_secondary': '#565f89', 'text_muted': '#414868',
        'border': '#292e42', 'border_bright': '#363b54',
        'accent': '#7aa2f7', 'accent_hover': '#a9c2fb', 'accent_pressed': '#5a85f5',
        'translucent': 'rgba(122,162,247,0.15)', 'translucent_low': 'rgba(122,162,247,0.07)',
        'console_text': '#73daca', 'progress_end': '#bb9af7',
    },
    'Nord': {
        'name': 'Nord', 'emoji': '❄️',
        'bg': '#2e3440', 'sidebar_bg': '#272c36', 'card_bg': '#3b4252',
        'card_hover_bg': '#434c5e', 'input_bg': '#353c4a',
        'text_primary': '#eceff4', 'text_secondary': '#81a1c1', 'text_muted': '#4c566a',
        'border': '#3b4252', 'border_bright': '#4c566a',
        'accent': '#88c0d0', 'accent_hover': '#8fbcbb', 'accent_pressed': '#5e81ac',
        'translucent': 'rgba(136,192,208,0.15)', 'translucent_low': 'rgba(136,192,208,0.07)',
        'console_text': '#a3be8c', 'progress_end': '#b48ead',
    },
    'Catppuccin': {
        'name': 'Catppuccin', 'emoji': '🌸',
        'bg': '#1e1e2e', 'sidebar_bg': '#181825', 'card_bg': '#24273a',
        'card_hover_bg': '#2a2d4a', 'input_bg': '#1e2030',
        'text_primary': '#cdd6f4', 'text_secondary': '#a6adc8', 'text_muted': '#585b70',
        'border': '#313244', 'border_bright': '#45475a',
        'accent': '#cba6f7', 'accent_hover': '#d9c0fc', 'accent_pressed': '#b48ef0',
        'translucent': 'rgba(203,166,247,0.15)', 'translucent_low': 'rgba(203,166,247,0.07)',
        'console_text': '#a6e3a1', 'progress_end': '#89dceb',
    },
    'Gruvbox': {
        'name': 'Gruvbox', 'emoji': '🎨',
        'bg': '#282828', 'sidebar_bg': '#1d2021', 'card_bg': '#32302f',
        'card_hover_bg': '#3c3836', 'input_bg': '#2d2a27',
        'text_primary': '#ebdbb2', 'text_secondary': '#a89984', 'text_muted': '#665c54',
        'border': '#3c3836', 'border_bright': '#504945',
        'accent': '#d79921', 'accent_hover': '#fabd2f', 'accent_pressed': '#b57614',
        'translucent': 'rgba(215,153,33,0.15)', 'translucent_low': 'rgba(215,153,33,0.07)',
        'console_text': '#b8bb26', 'progress_end': '#8ec07c',
    },
    'One Dark': {
        'name': 'One Dark', 'emoji': '⚫',
        'bg': '#282c34', 'sidebar_bg': '#21252b', 'card_bg': '#2d3139',
        'card_hover_bg': '#363c46', 'input_bg': '#2a2f37',
        'text_primary': '#abb2bf', 'text_secondary': '#5c6370', 'text_muted': '#4b5263',
        'border': '#3a3f4b', 'border_bright': '#4b5263',
        'accent': '#61afef', 'accent_hover': '#85c1f5', 'accent_pressed': '#3d8dcc',
        'translucent': 'rgba(97,175,239,0.15)', 'translucent_low': 'rgba(97,175,239,0.07)',
        'console_text': '#56b6c2', 'progress_end': '#c678dd',
    },
    'Aura': {
        'name': 'Aura', 'emoji': '🔮',
        'bg': '#151026', 'sidebar_bg': '#110d20', 'card_bg': '#1c1532',
        'card_hover_bg': '#241b3f', 'input_bg': '#161127',
        'text_primary': '#edecee', 'text_secondary': '#a39ec4', 'text_muted': '#6d698a',
        'border': '#2c224c', 'border_bright': '#3d306b',
        'accent': '#a277ff', 'accent_hover': '#be9eff', 'accent_pressed': '#824dff',
        'translucent': 'rgba(162,119,255,0.15)', 'translucent_low': 'rgba(162,119,255,0.07)',
        'console_text': '#61ffca', 'progress_end': '#ff6767',
    },
    'Cyberpunk': {
        'name': 'Cyberpunk', 'emoji': '🤖',
        'bg': '#0d0e15', 'sidebar_bg': '#07070a', 'card_bg': '#141622',
        'card_hover_bg': '#1d2030', 'input_bg': '#0f1019',
        'text_primary': '#00f0ff', 'text_secondary': '#abafc6', 'text_muted': '#5d617e',
        'border': '#1d2030', 'border_bright': '#00f0ff',
        'accent': '#f92672', 'accent_hover': '#ff5f9e', 'accent_pressed': '#c2004f',
        'translucent': 'rgba(249,38,114,0.15)', 'translucent_low': 'rgba(249,38,114,0.07)',
        'console_text': '#00f0ff', 'progress_end': '#e6db74',
    },
    'Synthwave': {
        'name': 'Synthwave', 'emoji': '🌴',
        'bg': '#2b213a', 'sidebar_bg': '#241b30', 'card_bg': '#342947',
        'card_hover_bg': '#403357', 'input_bg': '#261e33',
        'text_primary': '#f0eff5', 'text_secondary': '#b3a1e0', 'text_muted': '#725c9c',
        'border': '#473961', 'border_bright': '#fede5d',
        'accent': '#ff7edb', 'accent_hover': '#ffa6e9', 'accent_pressed': '#e050bb',
        'translucent': 'rgba(255,126,219,0.15)', 'translucent_low': 'rgba(255,126,219,0.07)',
        'console_text': '#fede5d', 'progress_end': '#2febde',
    },
    'Rose Pine': {
        'name': 'Rose Pine', 'emoji': '🌹',
        'bg': '#191724', 'sidebar_bg': '#1f1d2e', 'card_bg': '#26233a',
        'card_hover_bg': '#312f45', 'input_bg': '#1f1d2e',
        'text_primary': '#e0def4', 'text_secondary': '#908caa', 'text_muted': '#6e6a86',
        'border': '#2a2837', 'border_bright': '#403d52',
        'accent': '#ebbcba', 'accent_hover': '#f5e0df', 'accent_pressed': '#d39694',
        'translucent': 'rgba(235,188,186,0.15)', 'translucent_low': 'rgba(235,188,186,0.07)',
        'console_text': '#9ccfd8', 'progress_end': '#c4a7e7',
    },
    'Everforest': {
        'name': 'Everforest', 'emoji': '🌲',
        'bg': '#2d353b', 'sidebar_bg': '#232a2e', 'card_bg': '#343f44',
        'card_hover_bg': '#3d4b50', 'input_bg': '#2b3339',
        'text_primary': '#d3c6aa', 'text_secondary': '#9da9a0', 'text_muted': '#7a8478',
        'border': '#3d4b50', 'border_bright': '#47565c',
        'accent': '#a7c080', 'accent_hover': '#bdcfa4', 'accent_pressed': '#8fa868',
        'translucent': 'rgba(167,192,128,0.15)', 'translucent_low': 'rgba(167,192,128,0.07)',
        'console_text': '#dbbc7f', 'progress_end': '#7fbbb3',
    },
    'Monokai Pro': {
        'name': 'Monokai Pro', 'emoji': '🥥',
        'bg': '#2d2a2e', 'sidebar_bg': '#221f22', 'card_bg': '#3a363b',
        'card_hover_bg': '#464147', 'input_bg': '#252225',
        'text_primary': '#fcfcfa', 'text_secondary': '#939290', 'text_muted': '#72706e',
        'border': '#464147', 'border_bright': '#ffd866',
        'accent': '#ffd866', 'accent_hover': '#ffe494', 'accent_pressed': '#d2ad35',
        'translucent': 'rgba(255,216,102,0.15)', 'translucent_low': 'rgba(255,216,102,0.07)',
        'console_text': '#a9dc76', 'progress_end': '#ff6188',
    },
    'Horizon': {
        'name': 'Horizon', 'emoji': '🌅',
        'bg': '#1c1e26', 'sidebar_bg': '#16171d', 'card_bg': '#232530',
        'card_hover_bg': '#2b2e3c', 'input_bg': '#1a1c22',
        'text_primary': '#e2e4e9', 'text_secondary': '#8a91a5', 'text_muted': '#656c7d',
        'border': '#2e313f', 'border_bright': '#3d4257',
        'accent': '#e95678', 'accent_hover': '#ec728f', 'accent_pressed': '#b83453',
        'translucent': 'rgba(233,86,120,0.15)', 'translucent_low': 'rgba(233,86,120,0.07)',
        'console_text': '#fab795', 'progress_end': '#25b2bc',
    },
    'Solarized Dark': {
        'name': 'Solarized Dark', 'emoji': '☀️',
        'bg': '#002b36', 'sidebar_bg': '#00212b', 'card_bg': '#073642',
        'card_hover_bg': '#0a4454', 'input_bg': '#00212b',
        'text_primary': '#93a1a1', 'text_secondary': '#586e75', 'text_muted': '#475b62',
        'border': '#073642', 'border_bright': '#586e75',
        'accent': '#2aa198', 'accent_hover': '#3abfb4', 'accent_pressed': '#1b7d75',
        'translucent': 'rgba(42,161,152,0.15)', 'translucent_low': 'rgba(42,161,152,0.07)',
        'console_text': '#859900', 'progress_end': '#d33682',
    },
    'Night Owl': {
        'name': 'Night Owl', 'emoji': '🦉',
        'bg': '#011627', 'sidebar_bg': '#0b1015', 'card_bg': '#0b2942',
        'card_hover_bg': '#0e3555', 'input_bg': '#01121f',
        'text_primary': '#d6deeb', 'text_secondary': '#7fdbca', 'text_muted': '#5f7e97',
        'border': '#1d3b53', 'border_bright': '#7fdbca',
        'accent': '#82aaff', 'accent_hover': '#add7ff', 'accent_pressed': '#5786eb',
        'translucent': 'rgba(130,170,255,0.15)', 'translucent_low': 'rgba(130,170,255,0.07)',
        'console_text': '#ecc48d', 'progress_end': '#ecc48d',
    },
    'Ayu Dark': {
        'name': 'Ayu Dark', 'emoji': '🪵',
        'bg': '#0f1419', 'sidebar_bg': '#0a0e12', 'card_bg': '#151b22',
        'card_hover_bg': '#1d242e', 'input_bg': '#0a0e12',
        'text_primary': '#e6b450', 'text_secondary': '#5c6773', 'text_muted': '#3e4b59',
        'border': '#1d242e', 'border_bright': '#e6b450',
        'accent': '#ffb454', 'accent_hover': '#ffd19a', 'accent_pressed': '#cc8424',
        'translucent': 'rgba(255,180,84,0.15)', 'translucent_low': 'rgba(255,180,84,0.07)',
        'console_text': '#7fd962', 'progress_end': '#f07178',
    },
    'Oceanic Next': {
        'name': 'Oceanic Next', 'emoji': '🌊',
        'bg': '#1b2b34', 'sidebar_bg': '#162229', 'card_bg': '#343d46',
        'card_hover_bg': '#4f5b66', 'input_bg': '#162229',
        'text_primary': '#d8dee9', 'text_secondary': '#65737e', 'text_muted': '#4f5b66',
        'border': '#4f5b66', 'border_bright': '#65737e',
        'accent': '#6699cc', 'accent_hover': '#8fa8cc', 'accent_pressed': '#4d7aa3',
        'translucent': 'rgba(102,153,204,0.15)', 'translucent_low': 'rgba(102,153,204,0.07)',
        'console_text': '#99c794', 'progress_end': '#ec5f67',
    },
    'Dracula Eclipse': {
        'name': 'Dracula Eclipse', 'emoji': '🌑',
        'bg': '#121214', 'sidebar_bg': '#0a0a0c', 'card_bg': '#1a1a1f',
        'card_hover_bg': '#24242b', 'input_bg': '#0e0e10',
        'text_primary': '#f8f8f2', 'text_secondary': '#6272a4', 'text_muted': '#383a48',
        'border': '#282830', 'border_bright': '#bd93f9',
        'accent': '#bd93f9', 'accent_hover': '#d5befe', 'accent_pressed': '#9d74e0',
        'translucent': 'rgba(189,147,249,0.15)', 'translucent_low': 'rgba(189,147,249,0.07)',
        'console_text': '#50fa7b', 'progress_end': '#ff79c6',
    },
    'Carbon': {
        'name': 'Carbon', 'emoji': '🔋',
        'bg': '#161616', 'sidebar_bg': '#0c0c0c', 'card_bg': '#262626',
        'card_hover_bg': '#353535', 'input_bg': '#1a1a1a',
        'text_primary': '#f4f4f4', 'text_secondary': '#8d8d8d', 'text_muted': '#525252',
        'border': '#353535', 'border_bright': '#f4f4f4',
        'accent': '#78a9ff', 'accent_hover': '#a6c8ff', 'accent_pressed': '#4589ff',
        'translucent': 'rgba(120,169,255,0.15)', 'translucent_low': 'rgba(120,169,255,0.07)',
        'console_text': '#42be65', 'progress_end': '#be95ff',
    },
}

# ─── Pixmap Cache for thumbnails ───
# Two-tier cache: path → original QPixmap, (path,w,h) → scaled QPixmap
_pixmap_cache = OrderedDict()      # (path, w, h, smooth) → (scaled pixmap, mtime)
_raw_pixmap_cache = OrderedDict()  # path → (raw QPixmap, mtime)
MAX_PIXMAP_CACHE = 320
MAX_RAW_CACHE = 200

# Callback set by the main window: called with a source image path when its
# thumbnail is missing, so a worker can build it off the GUI thread.
_thumb_request_hook = None


def set_thumb_request_hook(fn):
    global _thumb_request_hook
    _thumb_request_hook = fn


def _lookup(cache, key, current_mtime):
    """LRU-aware cache probe. Promotes hits, drops stale entries."""
    entry = cache.get(key)
    if entry is None:
        return None
    value, cached_mtime = entry
    if cached_mtime != current_mtime:
        cache.pop(key, None)
        return None
    cache.move_to_end(key)
    return value


def _store(cache, key, value, current_mtime, limit):
    cache[key] = (value, current_mtime)
    cache.move_to_end(key)
    while len(cache) > limit:
        cache.popitem(last=False)  # evict least-recently-used


def get_raw_pixmap(path):
    """Returns the original unscaled pixmap, cached."""
    try:
        current_mtime = os.path.getmtime(path)
    except OSError:
        current_mtime = 0

    hit = _lookup(_raw_pixmap_cache, path, current_mtime)
    if hit is not None:
        return hit

    px = QPixmap(path)
    if px.isNull():
        return None
    _store(_raw_pixmap_cache, path, px, current_mtime, MAX_RAW_CACHE)
    return px


def get_cached_pixmap(path, target_size, smooth=True):
    """Returns a scaled pixmap from cache, or loads and caches it.

    Prefers the disk thumbnail sidecar when one is fresh: a screenshot is a
    ~1 MP PNG, so scaling it directly costs ~16 ms per card versus <1 ms for the
    640 px JPEG sidecar. The scaled result is memoised either way.
    """
    thumb = None
    if playhead_thumbs is not None:
        thumb = playhead_thumbs.thumb_if_fresh(path, VAULT_DIR)

    if thumb is None and playhead_thumbs is not None and _thumb_request_hook is not None:
        try:
            too_big = os.path.getsize(path) >= playhead_thumbs.MIN_SOURCE_BYTES
        except OSError:
            too_big = False
        if too_big:
            # Let the caller paint a placeholder now; the worker will signal a
            # refresh once the cheap version exists.
            _thumb_request_hook(path)
            return None

    source = thumb or path
    try:
        current_mtime = os.path.getmtime(source)
    except OSError:
        current_mtime = 0

    mode = Qt.TransformationMode.SmoothTransformation if smooth else Qt.TransformationMode.FastTransformation
    cache_key = (source, target_size.width(), target_size.height(), smooth)
    hit = _lookup(_pixmap_cache, cache_key, current_mtime)
    if hit is not None:
        return hit

    raw = get_raw_pixmap(source)
    if raw is None:
        return None

    scaled = raw.scaled(target_size, Qt.AspectRatioMode.KeepAspectRatioByExpanding, mode)
    _store(_pixmap_cache, cache_key, scaled, current_mtime, MAX_PIXMAP_CACHE)
    return scaled


# Helper function to resolve screenshot paths dynamically
def resolve_pixmap_source(path):
    """Map a screenshot path to the file the pixmap cache actually keys on."""
    if playhead_thumbs is not None:
        thumb = playhead_thumbs.thumb_if_fresh(path, VAULT_DIR)
        if thumb:
            return thumb
    return path


def resolve_screenshot_path(path):
    if not path:
        return ""
    if os.path.exists(path):
        return path
    # Extract the basename
    base = os.path.basename(path)
    # Resolve relative to LOCAL
    local_path = os.path.join(LOCAL, 'images', 'screenshots', base)
    if os.path.exists(local_path):
        return local_path
    return ""


def format_size_mb(size_mb):
    """Format file size in human-readable form."""
    if size_mb >= 1024:
        return f"{size_mb / 1024:.1f} GB"
    elif size_mb >= 1:
        return f"{size_mb:.0f} MB"
    else:
        return f"{size_mb * 1024:.0f} KB"


def optimized_detect_image_and_capture_timecode(active_window) -> bool:
    """Locates the play buttons of PotPlayer only within the active window area to prevent lag"""
    if not pyautogui:
        return False
    _buttons = all_file_paths["PotPlayer Buttons"]
    _path = all_file_paths["PotPlayer timecode"]
    
    # Get active window rect
    try:
        left, top, width, height = active_window.left, active_window.top, active_window.width, active_window.height
        
        # The control bar of PotPlayer is always at the bottom of the window
        # Restrict search to bottom 120 pixels of the active window
        search_region = (left, top + height - 120, width, 120)
        
        # Locate buttons in search region
        buttons_location = pyautogui.locateOnScreen(_buttons, region=search_region, confidence=0.8)
        if buttons_location:
            _buttons_width = 163
            _buttons_height = 41
            _startX = int(buttons_location.left + _buttons_width)
            _startY = int(buttons_location.top) + 5
            _endX = _buttons_width - 46
            _endY = _buttons_height - 5
            
            # Take screenshot of the timecode region
            pyautogui.screenshot(_path, region=(_startX, _startY, _endX, _endY))
            return True
    except Exception:
        pass
    return False


# ─── Background Threads ───

class ThumbWarmerThread(QThread):
    """Builds missing screenshot thumbnails off the GUI thread.

    Two phases: one sweep of the screenshots directory (so anything the
    dashboard asks for later is already cheap), then an idle loop that serves
    on-demand requests from cards whose thumbnail did not exist yet.
    """
    thumbs_ready = pyqtSignal(int)

    def __init__(self, src_dir, vault_dir, parent=None):
        super().__init__(parent)
        self.src_dir = src_dir
        self.vault_dir = vault_dir
        self.running = True
        self._pending = set()
        self._cond = threading.Condition()

    def request(self, path):
        with self._cond:
            self._pending.add(path)
            self._cond.notify()

    def stop(self):
        self.running = False
        with self._cond:
            self._cond.notify()

    def run(self):
        if playhead_thumbs is None:
            return
        try:
            made = playhead_thumbs.warm_directory(
                self.src_dir, self.vault_dir,
                on_ready=lambda _p: self.thumbs_ready.emit(1),
                should_stop=lambda: not self.running,
            )
            if made:
                self.thumbs_ready.emit(made)
        except Exception:
            pass

        while self.running:
            with self._cond:
                if not self._pending:
                    self._cond.wait(timeout=0.5)
                    continue
                path = self._pending.pop()
            if not self.running:
                break
            if playhead_thumbs.ensure_thumb(path, self.vault_dir):
                self.thumbs_ready.emit(1)


class FontDownloaderThread(QThread):
    """Downloads DM Sans font files from CDN to local fonts directory in background"""
    download_finished = pyqtSignal()
    log_signal = pyqtSignal(str)

    def run(self):
        font_dir = os.path.join(LOCAL, 'fonts', 'DM_Sans')
        os.makedirs(font_dir, exist_ok=True)
        
        fonts = {
            'DMSans-Regular.ttf': 'https://cdn.jsdelivr.net/fontsource/fonts/dm-sans@latest/latin-400-normal.ttf',
            'DMSans-Medium.ttf': 'https://cdn.jsdelivr.net/fontsource/fonts/dm-sans@latest/latin-500-normal.ttf',
            'DMSans-Bold.ttf': 'https://cdn.jsdelivr.net/fontsource/fonts/dm-sans@latest/latin-700-normal.ttf'
        }
        
        needs_download = False
        for name in fonts:
            path = os.path.join(font_dir, name)
            if not os.path.exists(path) or os.path.getsize(path) == 0:
                needs_download = True
                break
                
        if needs_download:
            self.log_signal.emit("📥 Downloading DM Sans fonts in background...")
            for name, url in fonts.items():
                path = os.path.join(font_dir, name)
                if not os.path.exists(path) or os.path.getsize(path) == 0:
                    try:
                        req = urllib.request.Request(
                            url, 
                            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
                        )
                        with urllib.request.urlopen(req, timeout=15) as response, open(path, 'wb') as out_file:
                            out_file.write(response.read())
                    except Exception as e:
                        self.log_signal.emit(f"⚠ Failed to download font {name}: {e!s}")
            self.log_signal.emit("✅ DM Sans fonts downloaded successfully.")
        
        self.download_finished.emit()


class LibraryScannerThread(QThread):
    """Scans configured video locations in the background to avoid UI freezing"""
    scan_completed = pyqtSignal(list)
    log_signal = pyqtSignal(str)

    def __init__(self, locations, parent=None):
        super().__init__(parent)
        self.locations = locations

    def run(self):
        self.log_signal.emit("📂 Starting media library scan...")
        all_videos = []
        
        ignored_dirs = {
            '$recycle.bin', '$system.volume.information', 'system volume information',
            'appdata', 'node_modules', '.git', '.idea', '.vscode', '__pycache__',
            'tmp', 'temp', 'windows', 'program files', 'program files (x86)',
            'library/application support'
        }
        
        file_counter = 0
        
        for loc in self.locations:
            if not os.path.exists(loc):
                self.log_signal.emit(f"⚠ Location not found: {loc}")
                continue
            self.log_signal.emit(f"🔍 Scanning: {loc}")
            try:
                # Optimized walk that ignores system and metadata folders
                for root, dirs, files in os.walk(loc):
                    # Filter directories in-place to skip scanning ignored folders completely
                    dirs[:] = [d for d in dirs if d.lower() not in ignored_dirs and not d.startswith('.')]
                    
                    for file in files:
                        ext = file.split('.')[-1].lower()
                        if ext in video_formats:
                            full_path = os.path.join(root, file)
                            try:
                                size_bytes = os.path.getsize(full_path)
                                size_mb = size_bytes / (1024 * 1024)
                            except Exception:
                                size_mb = 0.0
                                
                            constructed = [
                                full_path,      # 0: file name with directory
                                size_mb,        # 1: size in MB
                                ext,            # 2: extension
                                file,           # 3: original filename
                                root,           # 4: directory
                                file_counter    # 5: index
                            ]
                            all_videos.append(constructed)
                            file_counter += 1
            except Exception as e:
                self.log_signal.emit(f"❌ Error scanning {loc}: {e!s}")
        
        self.log_signal.emit(f"✅ Scan complete. Found {len(all_videos)} video files.")
        self.scan_completed.emit(all_videos)


class PotPlayerMonitorThread(QThread):
    """Monitors the active window for PotPlayer to update logs and timecode"""
    log_signal = pyqtSignal(str)
    video_updated_signal = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.running = True
        self.no_capture = False

    def set_capture_paused(self, val):
        self.no_capture = val
        self.log_signal.emit(f"{'⏸' if val else '▶'} Real-time monitoring {'Paused' if val else 'Resumed'}.")

    def run(self):
        global pyautogui
        self.log_signal.emit("🎯 Real-time PotPlayer monitoring thread started.")

        while self.running:
            time.sleep(5)  # captures every 5 seconds
            if not self.running:
                break

            # Import pyautogui here, not at thread start: it pulls in pyscreeze,
            # mouseinfo/tkinter, WMI and (transitively) cv2 + numpy — about 300 ms
            # of module execution that used to fight the GUI thread for the GIL
            # during the very first frame. Now the UI paints before this runs.
            if pyautogui is None:
                try:
                    import pyautogui as _pag
                    pyautogui = _pag
                except ImportError:
                    pass

            if self.no_capture:
                continue

            try:
                # Get active window title using pyautogui
                window_title = pyautogui.getActiveWindowTitle() if pyautogui else ""
                if not window_title:
                    continue

                if window_title.endswith('PotPlayer'):
                    self.log_signal.emit(f"🎬 Active playback: {window_title[:60]}...")
                    
                    # Read current history database
                    video_dir = all_file_paths["Video Window Capture"]
                    temp_history = safe_readfile(video_dir)
                    
                    # Convert dictionary to ordered list (JSON format: {"0": "title", "1": "title"})
                    history_list = []
                    if isinstance(temp_history, dict):
                        sorted_keys = sorted(temp_history.keys(), key=lambda x: int(x) if x.isdigit() else 9999)
                        history_list = [temp_history[k] for k in sorted_keys]
                    elif isinstance(temp_history, list):
                        history_list = temp_history
                        
                    # Remove duplicates of this title to move it to the end (latest)
                    if window_title in history_list:
                        history_list.remove(window_title)
                    history_list.append(window_title)
                    
                    # Cap history size (e.g., 1000 records)
                    if len(history_list) > 1000:
                        history_list = history_list[-1000:]
                        
                    # Save history
                    safe_writefile(video_dir, history_list)
                    
                    # Extract plain filename (remove " - PotPlayer" suffix, 12 chars)
                    clean_filename = window_title[:-12] if window_title.endswith("- PotPlayer") else window_title
                    
                    # Capture timecode and screenshot
                    try:
                        import pygetwindow as gw
                        active_win = gw.getActiveWindow()
                        if active_win and 'PotPlayer' in active_win.title:
                            # Take screenshot of video window for thumbnail
                            screenshot_folder = all_file_paths["Last seen screenshot"]
                            os.makedirs(screenshot_folder, exist_ok=True)
                            screenshot_path = os.path.join(screenshot_folder, f"{clean_filename}.png")
                            
                            try:
                                if active_win.width > 0 and active_win.height > 0:
                                    pyautogui.screenshot(screenshot_path, region=(active_win.left, active_win.top, active_win.width, active_win.height))
                                    
                                    # Store in screenshot database
                                    ss_db = safe_readfile(all_file_paths["Last seen screenshot video names"])
                                    ss_db[clean_filename] = screenshot_path
                                    safe_write_json(all_file_paths["Last seen screenshot video names"], ss_db)
                            except Exception as e:
                                self.log_signal.emit(f"⚠ Thumbnail failed: {e!s}")

                            # Try to capture timecode
                            try:
                                success = optimized_detect_image_and_capture_timecode(active_win)
                                if success:
                                    timecode = get_potplayer_timecode()
                                    
                                    timecode_db = safe_readfile(all_file_paths["Video timecode logs"])
                                    if clean_filename in timecode_db:
                                        if len(timecode_db[clean_filename]) >= 50:
                                            timecode_db[clean_filename].pop(0)
                                        timecode_db[clean_filename].append(timecode)
                                    else:
                                        timecode_db[clean_filename] = [timecode]
                                        
                                    safe_write_json(all_file_paths["Video timecode logs"], timecode_db)
                                    self.log_signal.emit(f"📊 Progress: {timecode[1]}s / {timecode[0]}s")
                            except Exception:
                                pass  # Silent - timecode capture is optional
                            
                    except Exception:
                        pass  # Silent - screenshot process is optional
                        
                    # Emit update signal
                    self.video_updated_signal.emit()
                    
            except Exception:
                # Silently catch window focus changes or import errors
                pass


class KeyboardGestureThread(QThread):
    """Listens for rapid presses of Right Ctrl in the background to launch next episode"""
    gesture_detected = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.running = True
        self.last_presses = deque(maxlen=5)

    def run(self):
        global keyboard
        if keyboard is None:
            try: import keyboard as _kbd; keyboard = _kbd
            except ImportError: pass
            
        if not keyboard:
            return
            
        def on_key_event(event):
            if not self.running:
                return
            if event.name == 'right ctrl' and event.event_type == 'down':
                curr_time = time.time()
                self.last_presses.append(curr_time)
                if len(self.last_presses) == 5:
                    # Check if all 5 presses occurred within 3 seconds
                    if self.last_presses[-1] - self.last_presses[0] < 3.0:
                        self.last_presses.clear()
                        self.gesture_detected.emit()

        keyboard.hook(on_key_event)
        while self.running:
            time.sleep(1)
        keyboard.unhook_all()


class BackupWorkerThread(QThread):
    """Periodically creates advanced backups of critical files without blocking the GUI."""
    backup_status_signal = pyqtSignal(str)

    def __init__(self, parent=None, interval_minutes=60, max_backups=15):
        super().__init__(parent)
        self.running = True
        self.interval_minutes = interval_minutes
        self.max_backups = max_backups
        self.last_backup_time = time.time()
        
        # Files to backup
        self.files_to_backup = [
            os.path.join(LOCAL, 'Vault', 'videos.json'),
            os.path.join(LOCAL, 'Vault', 'lssvn.json'),
            os.path.join(LOCAL, 'Vault', 'timecode.json'),
            os.path.join(LOCAL, 'Vault', 'settings.json'),
            os.path.join(LOCAL, 'Vault', 'database.json'),
            os.path.join(LOCAL, 'Vault', 'logs.json')
        ]
        self.backup_folder = os.path.join(LOCAL, 'Vault', 'Backup')

    def set_interval(self, minutes):
        self.interval_minutes = minutes
        # Immediately trigger backup if the new interval has already passed
        if time.time() - self.last_backup_time >= self.interval_minutes * 60:
            self.perform_backup()
            self.last_backup_time = time.time()

    def set_max_backups(self, count):
        """Set the cap on how many backup folders to keep. Trims excess immediately."""
        try:
            count = max(1, int(count))
        except (TypeError, ValueError):
            return
        self.max_backups = count
        # Trim right away so user sees the effect immediately
        try:
            if os.path.isdir(self.backup_folder):
                all_backups = sorted(
                    [d for d in os.listdir(self.backup_folder) if d.startswith('backup_')]
                )
                if len(all_backups) > self.max_backups:
                    import shutil as _sh
                    for old in all_backups[:-self.max_backups]:
                        try:
                            _sh.rmtree(os.path.join(self.backup_folder, old))
                        except Exception:
                            pass
        except Exception:
            pass

    def run(self):
        while self.running:
            # Sleep in small chunks so we can terminate quickly
            for _ in range(10):
                if not self.running: return
                time.sleep(0.5)
            
            # Check if interval has passed
            if time.time() - self.last_backup_time >= self.interval_minutes * 60:
                self.perform_backup()
                self.last_backup_time = time.time()

    def perform_backup(self):
        import shutil
        if not os.path.exists(self.backup_folder):
            try:
                os.makedirs(self.backup_folder, exist_ok=True)
            except Exception:
                pass
                
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest_folder = os.path.join(self.backup_folder, f"backup_{timestamp}")
        
        try:
            os.makedirs(dest_folder, exist_ok=True)
            success_count = 0
            for f in self.files_to_backup:
                if os.path.exists(f):
                    try:
                        shutil.copy2(f, dest_folder)
                        success_count += 1
                    except Exception:
                        pass
            
            # Cleanup old backups (keep last max_backups — user-configurable in Settings)
            all_backups = sorted([d for d in os.listdir(self.backup_folder) if d.startswith('backup_')])
            if len(all_backups) > self.max_backups:
                for old in all_backups[:-self.max_backups]:
                    try:
                        shutil.rmtree(os.path.join(self.backup_folder, old))
                    except Exception:
                        pass
                        
            self.backup_status_signal.emit(f"Advanced backup completed: {success_count} files stored safely.")
        except Exception as e:
            self.backup_status_signal.emit(f"Backup failed: {e!s}")

    def stop(self):
        self.running = False


class DependencyInstallThread(QThread):
    """Runs ``pip install`` for the missing packages on a worker thread.

    Uses the interpreter that is running this window (``sys.executable``), so a
    successful install is the same environment the next launch will use.
    """
    log_signal = pyqtSignal(str)
    done_signal = pyqtSignal(int, int)  # exit code, packages attempted

    def __init__(self, packages, parent=None):
        super().__init__(parent)
        self.packages = list(packages)

    def run(self):
        rc = 1
        try:
            if deps_manager is None:
                self.log_signal.emit("❌ deps_manager.py is missing from the app folder.")
            else:
                rc = deps_manager.install(packages=self.packages,
                                          log=lambda line: self.log_signal.emit(line))
        except Exception as exc:  # noqa: BLE001 - a pip failure must not kill the thread loop
            self.log_signal.emit(f"❌ Install failed: {exc}")
            rc = 1
        self.done_signal.emit(rc, len(self.packages))


# ─── Favorites Manager ───

_QUALITY_TOKEN_RE = re.compile(
    r"\b(2160p|1080p|720p|576p|480p|360p|4k|uhd|webrip|web-?dl|web|bluray|blu-ray|brrip|bdrip|hdtv"
    r"|dvdrip|x265|x264|h\.?264|h\.?265|hevc|avc|aac|ac3|dts|ddp?5\.1|10-?bit|8-?bit|dual-?audio"
    r"|multi|reenc|proper|repack|remux|extended|uncut)\b",
    re.IGNORECASE,
)


def pretty_display_name(name: str) -> str:
    """Humanise a raw media filename for display.

    "Seinfeld.S05E07.720p.WebRip.ReEnc-DeeJayAhmed.mkv" -> "Seinfeld S05E07"
    " [Reaktor] Death Note - E16 [1080p][x265]"       -> "Death Note - E16"

    History entries arrive as raw PotPlayer window titles, so without this the
    hero band and every card led with film-release noise instead of a name.
    """
    if not name:
        return ""
    base = name[:-12] if name.endswith("- PotPlayer") else name
    base = os.path.basename(base)
    base = os.path.splitext(base)[0]
    base = re.sub(r"\[[^\]]*\]", " ", base)              # [Reaktor], [1080p]
    base = base.replace("_", " ").replace(".", " ")
    m = _QUALITY_TOKEN_RE.search(base)
    if m and m.start() > 2:
        base = base[:m.start()]
    base = re.sub(r"[-\u2013\u2014]+\s*$", "", base)
    base = re.sub(r"\s+", " ", base).strip(" -\u2013\u2014\u00b7")
    return base or os.path.basename(name)


class FavoritesManager:
    """Manages favorited video titles and custom favouriteness ratings (0-10).

    All mutations are guarded by db_lock so the monitor thread and the UI
    can read/write the favorites file concurrently without trampling each other.
    """
    def __init__(self):
        self.favorites_path = os.path.join(LOCAL, 'Vault', 'favorites.json')
        self.ratings_path = os.path.join(LOCAL, 'Vault', 'tv_ratings.json')
        self.watching_path = os.path.join(LOCAL, 'Vault', 'tv_watching_ratings.json')
        self.history_path = os.path.join(LOCAL, 'Vault', 'tv_watching_history.json')
        self._favorites = set()
        self._ratings = {}
        self._watching = {}
        self._watch_history = {}
        self._load()

    def _load(self):
        try:
            if os.path.exists(self.favorites_path):
                data = safe_readfile(self.favorites_path)
                if isinstance(data, dict):
                    self._favorites = set(data.values())
                elif isinstance(data, list):
                    self._favorites = set(data)
        except Exception:
            self._favorites = set()

        try:
            if os.path.exists(self.ratings_path):
                rdata = safe_readfile(self.ratings_path)
                if isinstance(rdata, dict):
                    self._ratings = {k: int(v) for k, v in rdata.items() if str(v).isdigit()}
        except Exception:
            self._ratings = {}

        try:
            if os.path.exists(self.watching_path):
                wdata = safe_readfile(self.watching_path)
                if isinstance(wdata, dict):
                    self._watching = {k: int(v) for k, v in wdata.items() if str(v).isdigit()}
        except Exception:
            self._watching = {}

        try:
            if os.path.exists(self.history_path):
                hdata = safe_readfile(self.history_path)
                if isinstance(hdata, dict):
                    for k, v in hdata.items():
                        if isinstance(v, list):
                            self._watch_history[k] = [int(x) for x in v if str(x).lstrip('-').isdigit()][-8:]
        except Exception:
            self._watch_history = {}

    def _save(self):
        try:
            os.makedirs(os.path.dirname(self.favorites_path), exist_ok=True)
            with db_lock:
                write_json(self.favorites_path, {str(i): v for i, v in enumerate(self._favorites)})
                write_json(self.ratings_path, self._ratings)
                write_json(self.watching_path, self._watching)
                write_json(self.history_path, self._watch_history)
        except Exception:
            pass

    def get_rating(self, title):
        if not title:
            return 0
        if title in self._ratings:
            return self._ratings[title]
        # If it's bookmarked as favorite but no explicit rating set, default to 5
        return 5 if title in self._favorites else 0

    def set_rating(self, title, rating_val):
        if not title:
            return 0
        rating_val = max(0, min(10, int(rating_val)))
        with db_lock:
            if rating_val > 0:
                self._ratings[title] = rating_val
                self._favorites.add(title)
            else:
                self._ratings.pop(title, None)
                self._favorites.discard(title)
            self._save()
        return rating_val

    # ── Watching (episode/session) rating — deliberately separate from the
    #    overall rating so clicking these stars never bookmarks or re-sorts.
    def get_watching_rating(self, title):
        if not title:
            return 0
        return int(self._watching.get(title, 0) or 0)

    def set_watching_rating(self, title, rating_val):
        if not title:
            return 0
        rating_val = max(0, min(10, int(rating_val)))
        with db_lock:
            if rating_val > 0:
                self._watching[title] = rating_val
                hist = self._watch_history.setdefault(title, [])
                if not hist or hist[-1] != rating_val:
                    hist.append(rating_val)
                    del hist[:-8]
            else:
                self._watching.pop(title, None)
            self._save()
        return rating_val

    def get_watching_history(self, title, fallback=0):
        """Recent watching-star values as 0-10 ints.

        Returns [] when the series has never been rated while watching, so the
        widget can show an honest "RATE TO TRACK" state. Previously this
        fabricated ``[overall, overall]`` — a flat line derived from an
        unrelated number, which read to the user as a broken graph.
        """
        hist = list(self._watch_history.get(title) or [])
        cur = self.get_watching_rating(title)
        if cur > 0 and (not hist or hist[-1] != cur):
            hist.append(cur)
        if not hist:
            return []
        if len(hist) < 2:
            hist = [hist[0], hist[0]]
        return hist[-8:]

    def toggle(self, title):
        with db_lock:
            if title in self._favorites or self.get_rating(title) > 0:
                self._favorites.discard(title)
                self._ratings.pop(title, None)
            else:
                self._favorites.add(title)
                self._ratings[title] = 5
            self._save()
            return title in self._favorites

    def is_favorite(self, title):
        return title in self._favorites or self.get_rating(title) > 0

    def count(self):
        with db_lock:
            return len(self._favorites)


# ─── Main Application ───

def hex_to_rgba(hex_str, alpha=0.65):
    hex_str = hex_str.strip().lstrip('#')
    if len(hex_str) == 3:
        hex_str = ''.join([c*2 for c in hex_str])
    try:
        r = int(hex_str[0:2], 16)
        g = int(hex_str[2:4], 16)
        b = int(hex_str[4:6], 16)
        return f"rgba({r}, {g}, {b}, {alpha})"
    except Exception:
        return f"rgba(20, 20, 30, {alpha})"


class StarRatingWidget(QWidget):
    """5-star interactive rating widget (★ ★ ★ ★ ★) replacing rating sliders.

    Features:
    - 5 clickable/hoverable stars (each star = 2 points, 0-10 total)
    - Gold (#ffd166) active fill, subtle muted fill when inactive
    - Live hover preview highlighting stars 1..k as mouse hovers
    - Score label (e.g. '8/10' or '0/10')
    - Emits rating_changed(int)
    - Compatibility methods: value(), setValue(), maximum(), setRange(), blockSignals()
    """
    rating_changed = pyqtSignal(int)

    def __init__(self, current_rating=0, parent=None, compact=False):
        super().__init__(parent)
        self._rating = max(0, min(10, int(current_rating)))
        self._hover_star = 0
        self._compact = bool(compact)
        self._cell = 15 if self._compact else 19
        self._h = 18 if self._compact else 22
        self._stars_w = self._cell * 5
        self._star_font = QFont("Segoe UI Symbol", 11 if self._compact else 13)
        self._score_font = QFont("Outfit", 9 if self._compact else 10, QFont.Weight.Bold)
        self._score_x = self._stars_w + 3
        # Width the score column from the WIDEST value ("10/10"), measured with the
        # exact font paintEvent draws with. The old hardcoded 26/36 was narrower than
        # the glyphs, and Qt clips drawText to this rect *and* the widget at
        # setFixedWidth -- so the trailing "0" of 10/10 was being cut off.
        _fm = QFontMetricsF(self._score_font)
        # +14, not a hairline margin: QFontMetricsF reports the advance, but the
        # painter's rasterised glyphs run a little wider (hinting/Kerning), so a
        # tight fit still clipped the final "0". The padding absorbs that.
        self._score_w = int(max(_fm.horizontalAdvance("10/10"),
                                _fm.boundingRect("10/10").width())) + 14
        self.setFixedHeight(self._h)
        self.setFixedWidth(self._score_x + self._score_w + 2)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def rating(self) -> int:
        return self._rating

    def value(self) -> int:
        return self._rating

    def maximum(self) -> int:
        return 10

    def setRange(self, lo: int, hi: int):
        pass

    def setValue(self, val: int):
        self.set_rating(val)

    def set_rating(self, val: int):
        self._rating = max(0, min(10, int(val)))
        self.update()

    def mouseMoveEvent(self, a0):
        if a0 is None:
            return
        event: typing.Any = a0
        pos = event.position() if hasattr(event, 'position') else event.pos()
        x = pos.x()
        if x <= self._stars_w + 4:
            star_idx = min(5, max(1, int(x // self._cell) + 1))
            if self._hover_star != star_idx:
                self._hover_star = star_idx
                self.update()
        else:
            if self._hover_star != 0:
                self._hover_star = 0
                self.update()
        super().mouseMoveEvent(a0)

    def leaveEvent(self, a0):
        self._hover_star = 0
        self.update()
        if a0 is not None:
            super().leaveEvent(a0)

    def mousePressEvent(self, a0):
        if a0 is None:
            return
        event: typing.Any = a0
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position() if hasattr(event, 'position') else event.pos()
            x = pos.x()
            if x <= self._stars_w + 6:
                star_idx = min(5, max(1, int(x // self._cell) + 1))
                new_rating = star_idx * 2
                if self._rating == new_rating:
                    new_rating = 0
                self._rating = new_rating
                self.update()
                self.rating_changed.emit(self._rating)
                event.accept()
                return
        super().mousePressEvent(a0)

    def paintEvent(self, a0):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        active_stars = self._hover_star if self._hover_star > 0 else (self._rating + 1) // 2
        gold = QColor("#ffd166")
        dim = QColor(255, 255, 255, 48)
        h = self._h

        p.setFont(self._star_font)
        for i in range(1, 6):
            x = (i - 1) * self._cell
            p.setPen(gold if i <= active_stars else dim)
            p.drawText(QRectF(x, 0, self._cell - 1, h), Qt.AlignmentFlag.AlignCenter, "★")

        score_val = (self._hover_star * 2) if self._hover_star > 0 else self._rating
        p.setFont(self._score_font)
        # Derive the draw rect from the widget's REAL width, not just the metric
        # estimate: if "Outfit" ever resolves to a different fallback family the
        # glyph run can be wider than QFontMetricsF predicted at construction time,
        # and drawText clips to its rect. Using the live width makes that impossible.
        _sw = max(self._score_w, self.width() - self._score_x - 2)
        if score_val > 0:
            p.setPen(gold)
            p.drawText(QRectF(self._score_x, 0, _sw, h),
                       Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, f"{score_val}/10")
        else:
            p.setPen(QColor(255, 255, 255, 65))
            p.drawText(QRectF(self._score_x, 0, _sw, h),
                       Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, "0/10")
        p.end()


class ElidedLabel(QLabel):
    """QLabel that never inflates the layout's minimum width.

    A plain QLabel reports its *full text width* as minimumSizeHint, so a long
    episode filename ("Last: S05E10 • <70-char-name>.mkv") forced
    TvSeriesWideCard.minimumSizeHint() to ~874px and pushed the rank graph out
    past the card's right edge, where it was painted but never visible.

    This clamps the minimum to 1px, caps the hint, and elides with "…" so the
    text degrades gracefully instead of shoving neighbours off-screen.
    """

    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self._full = text or ""
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self._apply_elide()
        self.setToolTip(self._full)

    def minimumSizeHint(self):
        return QSize(1, super().minimumSizeHint().height())

    def sizeHint(self):
        s = super().sizeHint()
        return QSize(min(s.width(), 240), s.height())

    def setText(self, t):
        self._full = t or ""
        self._apply_elide()

    def fullText(self) -> str:
        return self._full

    def resizeEvent(self, a0):
        self._apply_elide()
        super().resizeEvent(a0)

    def _apply_elide(self):
        fm = self.fontMetrics()
        w = self.width() - 2
        if w <= 0:
            super().setText(self._full)
            return
        super().setText(fm.elidedText(self._full, Qt.TextElideMode.ElideRight, w))


class StarRankGraphWidget(QWidget):
    """Compact landscape rank + smooth watching-star fluctuation sparkline.

    Sits directly above the two progress bars, right-aligned to them.

    Points are 0-10 ints (the watching-star scale) mapped onto a FIXED 0..10
    vertical scale. Auto-scaling min/max was the bug: with flat data such as
    [8, 8] every point collapsed to norm=0.5, so an 8/10 scored draw sat at 50%
    height and looked like a broken widget. 0..10 means 8/10 always sits at 80%.

    A Catmull-Rom -> cubic Bezier conversion gives real tangents (no corners).
    When there is no rating history yet the widget draws an explicit
    "RATE TO TRACK" state instead of fabricating a flat line.
    """

    H_PAD_TOP = 5.0
    H_PAD_BOT = 5.0

    def __init__(self, rank: int = 0, points: list[float] | None = None, parent=None):
        super().__init__(parent)
        self.rank = int(rank or 0)
        self.points = [float(v) for v in points] if points else []
        self.setFixedWidth(140)
        # Grows to fill whatever vertical room the card hands it (graph_row owns
        # the column stretch), so the trend reads at full height instead of a strip.
        self.setMinimumHeight(70)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._is_hovered = False
        self._tip()

    # ── data ────────────────────────────────────────────────────────────────
    @property
    def has_data(self) -> bool:
        """True once at least one watching star has actually been set."""
        return any(v > 0 for v in self.points)

    def _tip(self):
        if not self.has_data:
            self.setToolTip("No watching rating yet — rate stars while watching to build a trend")
            return
        cur = self.points[-1] if self.points else 0
        trend = " → ".join(f"{v / 2.0:.1f}" for v in self.points)
        rank_txt = f"Viewing rank #{self.rank}" if self.rank > 0 else "Unranked"
        self.setToolTip(f"{rank_txt} — watching stars now {cur / 2.0:.1f}/5\nTrend: {trend}")

    def enterEvent(self, a0):
        self._is_hovered = True
        self.update()
        if a0 is not None:
            super().enterEvent(a0)

    def leaveEvent(self, a0):
        self._is_hovered = False
        self.update()
        if a0 is not None:
            super().leaveEvent(a0)

    def set_data(self, rank: int, points: list[float]):
        self.rank = int(rank or 0)
        pts = [float(v) for v in (points or [])]
        self.points = pts if pts else []
        self._tip()
        self.update()

    # ── curve ───────────────────────────────────────────────────────────────
    def _curve_path(self, coords: list, gx: float, gy: float, gw: float, gh: float) -> QPainterPath:
        """Catmull-Rom -> cubic Bezier. Emits CurveTo elements, never a polyline.

        Kept separate from paintEvent so smoothness can be asserted on the path
        structure itself (element types), which is render- and vision-independent.
        """
        path = QPainterPath(coords[0])
        n = len(coords)
        if n < 2:
            return path
        for i in range(n - 1):
            p0 = coords[max(0, i - 1)]
            p1, p2 = coords[i], coords[i + 1]
            p3 = coords[min(n - 1, i + 2)]
            c1x = p1.x() + (p2.x() - p0.x()) / 6.0
            c1y = p1.y() + (p2.y() - p0.y()) / 6.0
            c2x = p2.x() - (p3.x() - p1.x()) / 6.0
            c2y = p2.y() - (p3.y() - p1.y()) / 6.0
            # Clamp control points so a sharp rating jump cannot overshoot the capsule.
            c1y = max(gy + 1.0, min(gy + gh - 1.0, c1y))
            c2y = max(gy + 1.0, min(gy + gh - 1.0, c2y))
            path.cubicTo(QPointF(c1x, c1y), QPointF(c2x, c2y), p2)
        return path

    # ── paint ───────────────────────────────────────────────────────────────
    def paintEvent(self, a0):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        w, h = self.width(), self.height()
        gold = QColor("#ffd166")
        accent = QColor("#a78bfa")
        line_col = gold if self._is_hovered else accent

        # Capsule
        p.setPen(QPen(QColor(255, 255, 255, 26 if self._is_hovered else 18), 1))
        p.setBrush(QColor(255, 255, 255, 16 if self._is_hovered else 10))
        p.drawRoundedRect(QRectF(0.5, 0.5, w - 1, h - 1), 7, 7)

        # Rank badge — "—" when unranked, never a contradictory #N
        p.setFont(QFont("Outfit", 9, QFont.Weight.Bold))
        p.setPen(gold if self.rank > 0 else QColor(255, 255, 255, 90))
        p.drawText(QRectF(7, 0, 24, h),
                   Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                   f"#{self.rank}" if self.rank > 0 else "—")

        pts = self.points

        # Delta text (right)
        if self.has_data and len(pts) >= 2:
            diff = (pts[-1] - pts[0]) / 2.0
            if diff > 0.05:
                d_str, d_col = f"▲{diff:.1f}", QColor("#4ade80")
            elif diff < -0.05:
                d_str, d_col = f"▼{abs(diff):.1f}", QColor("#f87171")
            else:
                d_str, d_col = f"{pts[-1] / 2.0:.1f}★", gold
        else:
            d_str, d_col = "", gold
        if d_str:
            p.setFont(QFont("Outfit", 8, QFont.Weight.Bold))
            p.setPen(d_col)
            p.drawText(QRectF(w - 38, 0, 32, h),
                       Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, d_str)

        # Plot box
        gx = 32.0
        gw = float(w - 32 - 42)
        gy = self.H_PAD_TOP
        gh = float(h) - self.H_PAD_TOP - self.H_PAD_BOT
        if gw < 12 or gh < 6:
            p.end()
            return

        # ── Empty state: no fabricated flat line ──
        if not self.has_data:
            baseline = gy + gh
            dash = QPainterPath()
            dash.moveTo(gx, baseline)
            dash.lineTo(gx + gw, baseline)
            p.setPen(QPen(QColor(255, 255, 255, 34), 1, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(dash)
            p.setFont(QFont("Outfit", 7, QFont.Weight.Bold))
            p.setPen(QColor(255, 255, 255, 78))
            p.drawText(QRectF(gx, gy, gw, gh),
                       Qt.AlignmentFlag.AlignCenter, "RATE TO TRACK")
            p.end()
            return

        baseline_val = 10.0
        n = len(pts)
        coords = []
        for i, val in enumerate(pts):
            cx = gx + (i / max(1, n - 1)) * gw
            norm = max(0.0, min(1.0, val / baseline_val))
            # keep the stroke fully inside the capsule
            cy = gy + gh - (norm * gh)
            cy = max(gy + 1.0, min(gy + gh - 1.0, cy))
            coords.append(QPointF(cx, cy))

        # Catmull-Rom → cubic Bezier (see _curve_path)
        path = self._curve_path(coords, gx, gy, gw, gh)

        # Area fill follows the same curve
        baseline = gy + gh
        area = QPainterPath(path)
        area.lineTo(coords[-1].x(), baseline)
        area.lineTo(coords[0].x(), baseline)
        area.closeSubpath()

        area_grad = QLinearGradient(0, gy, 0, baseline)
        c_top = QColor(line_col)
        c_top.setAlpha(64)
        c_bot = QColor(line_col)
        c_bot.setAlpha(0)
        area_grad.setColorAt(0.0, c_top)
        area_grad.setColorAt(1.0, c_bot)
        p.setPen(Qt.PenStyle.NoPen)
        p.fillPath(area, area_grad)

        # Reference ticks at 0/5/10 so the scale is readable
        ticks = QPainterPath()
        for ref in (0.0, 0.5, 1.0):
            ry = gy + gh - ref * gh
            ticks.moveTo(gx, ry)
            ticks.lineTo(gx + gw, ry)
        p.setPen(QPen(QColor(255, 255, 255, 22), 1, Qt.PenStyle.DotLine))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(ticks)

        # Smooth stroke
        p.setPen(QPen(line_col, 2.0, Qt.PenStyle.SolidLine,
                      Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)

        # End node = "now"
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(gold)
        p.drawEllipse(coords[-1], 2.4, 2.4)
        p.end()


class TvSeriesWideCard(QFrame):
    """Wide continue-watching style card for the TV series tab.

    Features:
    - Single left-to-middle gradient artwork (no dual/inset thumbnails)
    - Draggable & pannable artwork: click and drag with mouse (left/right/up/down) to adjust framing
    - Customizable image zoom factor and horizontal gradient blend width via Settings
    - Right-half formatted controls: Badges, Star bookmark, 5-Star Rating Widget, Series Title,
      Last Watched Episode info, Progress Bars, and Action Buttons (Next, Replay, Folder, Cover)
    - Full custom poster support: clipboard paste (Ctrl+V), URL import, reset to default
    """

    def __init__(self, series_name: str, main_window, parent=None):
        super().__init__(parent)
        self.series_name = series_name
        self.main_window = main_window
        self.setObjectName("TvSeriesWideCard")
        self.setFixedHeight(140)
        self.setMinimumWidth(420)   # guard: never collapse narrow enough to clip the 140px graph + bars
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.setMouseTracking(True)

        self._radius = 12
        self._backdrop = None
        self._is_fav = False
        self._is_hovered = False
        self._accent = QColor("#a78bfa")
        self._bg = QColor("#12121e")
        self.has_custom_poster = False
        self.img_label = None
        # Both poster sources are held at once so the card can flip between the
        # episode screenshot and the user's pasted cover without re-scanning.
        self._thumb_pixmap = None
        self._custom_pixmap = None
        self._show_custom = True
        self._poster_cache_key = None
        self.btn_toggle_cover: Any = None

        # Pan offset (dx, dy) and optional per-card zoom
        offset_info = self.main_window.get_tv_poster_offset(self.series_name)
        self.offset_x = offset_info[0]
        self.offset_y = offset_info[1]
        self.custom_zoom = offset_info[2] if len(offset_info) > 2 else None
        self._is_dragging_thumb = False
        self._drag_start_pos = None
        self._drag_start_offset = (0.0, 0.0)

        # UI element references
        self.star_rating: Any = None
        self.rating_slider: Any = None
        self.star_btn: Any = None
        self.title_lbl: Any = None
        self.meta_lbl: Any = None
        self.last_lbl: Any = None
        self.pbar: Any = None
        self.ep_pct_lbl: Any = None
        self.overall_meta_lbl: Any = None
        self.overall_pbar: Any = None
        self.ov_pct_lbl: Any = None
        self.btn_play_next: Any = None
        self.btn_play_latest: Any = None
        self.btn_open_folder: Any = None
        self.btn_paste_cover: Any = None
        self.side_graph: Any = None

    def enterEvent(self, event):
        self._is_hovered = True
        self.update()
        if event is not None:
            super().enterEvent(event)

    def leaveEvent(self, a0):
        self._is_hovered = False
        self._is_dragging_thumb = False
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.update()
        if a0 is not None:
            super().leaveEvent(a0)

    def mousePressEvent(self, a0):
        if a0 is None:
            return
        event: Any = a0
        if event.button() == Qt.MouseButton.LeftButton:
            grad_len = float(getattr(self.main_window, 'tv_card_grad_len', 0.52))
            w_grad = int(self.width() * grad_len)
            pos = event.position() if hasattr(event, 'position') else event.pos()
            if pos.x() <= w_grad and self._backdrop is not None:
                self._is_dragging_thumb = True
                self._drag_start_pos = pos
                self._drag_start_offset = (float(self.offset_x), float(self.offset_y))
                self.setCursor(Qt.CursorShape.ClosedHandCursor)
                event.accept()
                return
        super().mousePressEvent(a0)

    def mouseMoveEvent(self, a0):
        if a0 is None:
            return
        event: Any = a0
        pos = event.position() if hasattr(event, 'position') else event.pos()
        grad_len = float(getattr(self.main_window, 'tv_card_grad_len', 0.52))
        w_grad = int(self.width() * grad_len)
        if self._is_dragging_thumb and self._drag_start_pos is not None:
            dx = pos.x() - self._drag_start_pos.x()
            dy = pos.y() - self._drag_start_pos.y()
            self.offset_x = self._drag_start_offset[0] + dx
            self.offset_y = self._drag_start_offset[1] + dy
            self.update()
            event.accept()
            return
        elif pos.x() <= w_grad and self._backdrop is not None:
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)
        super().mouseMoveEvent(a0)

    def mouseReleaseEvent(self, a0):
        if a0 is None:
            return
        event: Any = a0
        if event.button() == Qt.MouseButton.LeftButton and self._is_dragging_thumb:
            self._is_dragging_thumb = False
            self.setCursor(Qt.CursorShape.OpenHandCursor)
            self.main_window.save_tv_poster_offset(self.series_name, self.offset_x, self.offset_y, self.custom_zoom)
            event.accept()
            return
        super().mouseReleaseEvent(a0)

    def wheelEvent(self, a0):
        if a0 is None:
            return
        event: Any = a0
        pos = event.position() if hasattr(event, 'position') else event.pos()
        grad_len = float(getattr(self.main_window, 'tv_card_grad_len', 0.52))
        w_grad = int(self.width() * grad_len)
        # If cursor is over the artwork region or Ctrl is pressed, zoom the artwork
        is_over_art = pos.x() <= w_grad and self._backdrop is not None
        is_ctrl = bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)
        if (is_over_art or is_ctrl) and self._backdrop is not None:
            delta = event.angleDelta().y()
            if delta != 0:
                current_zoom = self.custom_zoom if self.custom_zoom is not None else float(getattr(self.main_window, 'tv_card_zoom', 1.10))
                step = 0.05 if delta > 0 else -0.05
                new_zoom = round(max(1.0, min(2.5, current_zoom + step)), 2)
                self.custom_zoom = new_zoom
                self.main_window.save_tv_poster_offset(self.series_name, self.offset_x, self.offset_y, new_zoom)
                self.update()
                event.accept()
                return
        super().wheelEvent(a0)

    def keyPressEvent(self, a0):
        if a0 is None:
            return
        event: Any = a0
        if event.key() == Qt.Key.Key_V and bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier):
            self.main_window.paste_custom_poster_from_clipboard(self.series_name)
            event.accept()
            return
        super().keyPressEvent(a0)

    def contextMenuEvent(self, a0):
        if a0 is None:
            return
        event: Any = a0
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #161626;
                color: #e2e2f0;
                border: 1px solid rgba(255,255,255,0.12);
                border-radius: 8px;
                padding: 4px;
            }
            QMenu::item {
                padding: 6px 20px 6px 10px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: rgba(167, 139, 250, 0.25);
                color: #ffffff;
            }
        """)
        action_paste = menu.addAction("📋 Paste Cover from Clipboard (Ctrl+V)")
        action_url = menu.addAction("🌐 Paste Image from URL...")
        menu.addSeparator()
        action_zoom_in = menu.addAction("🔍 Zoom In (Wheel Up)")
        action_zoom_out = menu.addAction("🔍 Zoom Out (Wheel Down)")
        action_reset_pos = menu.addAction("↔ Reset Artwork Position & Zoom")
        action_reset = None
        if self.has_custom_poster:
            menu.addSeparator()
            action_reset = menu.addAction("↺ Reset to Default Thumbnail")

        chosen = menu.exec(event.globalPos())
        if chosen == action_paste:
            self.main_window.paste_custom_poster_from_clipboard(self.series_name)
        elif chosen == action_url:
            self.main_window.prompt_custom_poster_url(self.series_name)
        elif chosen == action_zoom_in:
            cz = self.custom_zoom if self.custom_zoom is not None else float(getattr(self.main_window, 'tv_card_zoom', 1.10))
            self.custom_zoom = round(min(2.5, cz + 0.10), 2)
            self.main_window.save_tv_poster_offset(self.series_name, self.offset_x, self.offset_y, self.custom_zoom)
            self.update()
        elif chosen == action_zoom_out:
            cz = self.custom_zoom if self.custom_zoom is not None else float(getattr(self.main_window, 'tv_card_zoom', 1.10))
            self.custom_zoom = round(max(1.0, cz - 0.10), 2)
            self.main_window.save_tv_poster_offset(self.series_name, self.offset_x, self.offset_y, self.custom_zoom)
            self.update()
        elif chosen == action_reset_pos:
            self.offset_x = 0.0
            self.offset_y = 0.0
            self.custom_zoom = None
            self.main_window.save_tv_poster_offset(self.series_name, 0.0, 0.0, None)
            self.update()
        elif action_reset and chosen == action_reset:
            self.main_window.reset_custom_poster(self.series_name)

    # ── poster sources ──────────────────────────────────────────────────────
    def set_poster_sources(self, thumb=None, custom=None):
        """Record BOTH available posters and pick the one currently in effect."""
        self._thumb_pixmap = thumb
        self._custom_pixmap = custom
        self._apply_poster()

    def _apply_poster(self):
        use_custom = self._show_custom and self._custom_pixmap is not None
        self._backdrop = self._custom_pixmap if use_custom else self._thumb_pixmap
        self.has_custom_poster = self._custom_pixmap is not None
        btn = getattr(self, 'btn_toggle_cover', None)
        if btn is not None:
            btn.setEnabled(self._custom_pixmap is not None and self._thumb_pixmap is not None)
            btn.setText("🖼  Shot" if use_custom else "🖼  Cover")
        self.update()

    def toggle_poster(self) -> bool:
        """Flip between the pasted cover and the episode thumbnail.

        Returns False when there is nothing to flip to, so the caller can tell
        the user instead of silently doing nothing.
        """
        if self._custom_pixmap is None or self._thumb_pixmap is None:
            return False
        self._show_custom = not self._show_custom
        self._apply_poster()
        return True

    def paintEvent(self, a0):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, self._radius, self._radius)
        p.setClipPath(path)
        p.fillPath(path, self._bg)

        # Configurable appearance knobs from Settings or per-card zoom
        zoom = self.custom_zoom if self.custom_zoom is not None else float(getattr(self.main_window, 'tv_card_zoom', 1.10))
        grad_len = float(getattr(self.main_window, 'tv_card_grad_len', 0.52))
        zoom = max(1.0, min(2.5, zoom))
        grad_len = max(0.30, min(0.85, grad_len))

        w = self.width()
        h = self.height()
        w_grad = int(w * grad_len)

        # 1-4. Artwork, dissolved to FULLY TRANSPARENT.
        # Painting the artwork and then covering it with an opaque scrim only works
        # if the scrim colour matches the card background exactly, and it bands
        # wherever the ramp's slope jumps (the old 0.92->1.0 plateau). Instead the
        # artwork is built on its own layer and masked to alpha 0, so the card bg
        # beneath simply shows through. A transparent edge cannot show a seam.
        if self._backdrop is not None and not self._backdrop.isNull():
            orig_w = self._backdrop.width()
            orig_h = self._backdrop.height()
            aspect = orig_w / max(1, orig_h)

            base_w = max(w, int(h * aspect))
            base_h = int(base_w / aspect)

            scaled_w = int(base_w * zoom)
            scaled_h = int(base_h * zoom)

            scaled = self._backdrop.scaled(
                scaled_w,
                scaled_h,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )

            art = QPixmap(w, h)
            art.fill(Qt.GlobalColor.transparent)
            ap = QPainter(art)
            ap.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            ap.drawPixmap(int(self.offset_x),
                          (h - scaled.height()) // 2 + int(self.offset_y),
                          scaled)

            # Vignette + accent wash belong to the artwork layer so they get masked
            # with it -- otherwise they would tint the metadata column too.
            vign = QLinearGradient(0, h * 0.35, 0, h)
            vign.setColorAt(0.0, QColor(0, 0, 0, 0))
            vign.setColorAt(1.0, QColor(0, 0, 0, 95))
            ap.fillRect(QRectF(0, 0, w, h), vign)

            accent_wash = QColor(self._accent)
            accent_wash.setAlpha(18)
            tint = QLinearGradient(0, 0, w_grad * 0.70, h)
            tint.setColorAt(0.0, accent_wash)
            tint.setColorAt(1.0, QColor(0, 0, 0, 0))
            ap.fillRect(QRectF(0, 0, w, h), tint)

            # Eased alpha ramp ending at exactly 0 (no opaque plateau), so the
            # artwork fades out gradually and nothing past w_grad is drawn at all.
            mask = QLinearGradient(0, 0, max(1, w_grad), 0)
            mask.setColorAt(0.00, QColor(255, 255, 255, 255))
            mask.setColorAt(0.34, QColor(255, 255, 255, 232))
            mask.setColorAt(0.56, QColor(255, 255, 255, 178))
            mask.setColorAt(0.74, QColor(255, 255, 255, 108))
            mask.setColorAt(0.88, QColor(255, 255, 255, 44))
            mask.setColorAt(0.96, QColor(255, 255, 255, 10))
            mask.setColorAt(1.00, QColor(255, 255, 255, 0))
            ap.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
            ap.fillRect(QRectF(0, 0, w, h), mask)
            ap.end()

            p.drawPixmap(0, 0, art)

        # 5. Border
        p.setClipping(False)
        if self._is_fav:
            border_pen = QPen(self._accent, 1.5)
        elif self._is_hovered:
            hov_c = QColor(self._accent)
            hov_c.setAlpha(170)
            border_pen = QPen(hov_c, 1.2)
        else:
            border_pen = QPen(QColor(255, 255, 255, 22), 1.0)
        p.setPen(border_pen)
        p.drawPath(path)
        p.end()


def _qsettings():
    """QSettings for Playhead, importing the pre-rename values once.

    Renaming the app would otherwise silently reset every stored UI preference
    (theme, accent, card zoom, columns, window geometry), so the old keys are
    copied across the first time the renamed build runs.
    """
    settings = QSettings(APP_ORG, APP_APP)
    try:
        if settings.value("migrated_from_legacy", "") != "1":
            legacy = QSettings(*_LEGACY_SETTINGS)
            for key in legacy.allKeys():
                if not settings.contains(key):
                    settings.setValue(key, legacy.value(key))
            settings.setValue("migrated_from_legacy", "1")
            settings.sync()
    except Exception:
        pass
    return settings


class PlayheadMainGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.acrylic_enabled = False
        self.load_theme()                   # Load persisted theme from settings.json
        self.acrylic_enabled = False        # force solid background
        self.window_opacity = 1.0           # force completely solid window
        self._dash_view = 'grid'            # 'grid' or 'list'
        self.all_video_files = []
        self._video_index_exact = {}        # filename_lower → path  (O(1) lookup)
        self._video_index_base  = {}        # base_lower    → path
        self.threads = []
        self.favorites = FavoritesManager()
        
        # Performance/cache states
        self.card_widgets = {}
        self.list_row_widgets = {}          # list-view row cache
        self.current_cards_order = []
        # TV Hub caches (grid view = cards, list view = rows)
        self.tv_card_widgets = {}           # series_name -> grid card frame
        self.tv_list_row_widgets = {}       # series_name -> list row frame
        self.current_tv_order = []          # current series order rendered

        # State tracking flags & DB cache
        self._search_timer = None
        self._limit_timer = None
        self._dashboard_dirty = True
        self._library_table_dirty = True
        self._tv_hub_drawn = False
        _sd = getattr(self, '_settings_data', {})
        if not isinstance(_sd, dict):
            _sd = {}
        self._tv_view = str(_sd.get('tv_view', 'list'))
        try:
            self._tv_sort_mode = int(_sd.get('tv_sort_mode', 0))
        except (ValueError, TypeError):
            self._tv_sort_mode = 0
        self._thumb_card_width = 240        # current card width for resize
        # Granular view controls (persisted): column override, dense detail line,
        # hide finished items.
        _vs = _qsettings()
        self._cols_override = int(_vs.value("view/columns", 0) or 0)
        self._show_details = str(_vs.value("view/details", "false")).lower() == "true"
        self._hide_completed = str(_vs.value("view/hide_completed", "false")).lower() == "true"
        self._details_dialog = None

        self._last_db_mtimes = (0, 0, 0)
        self._cached_history_db = None
        self._cached_timecodes_db = None
        self._cached_screenshots_db = None
        self._tv_groups_cache = None        # cache for TV series grouping
        
        
        self.init_ui()
        settings = _qsettings()
        if settings.value("geometry"):
            self.restoreGeometry(settings.value("geometry"))
        if settings.value("windowState"):
            self.restoreState(settings.value("windowState"))

        self.apply_accent_palette()
        self.setWindowOpacity(self.window_opacity)
        self.start_background_workers()

    def showEvent(self, event):
        super().showEvent(event)
        self.apply_acrylic_effect(self.acrylic_enabled)

    def apply_acrylic_effect(self, enable):
        if os.name != 'nt':
            return
        hwnd = int(self.winId())
        # Enforce solid background without translucent composition attributes to eliminate DWM repaint flashes
        try:
            if playhead_ui is not None:
                playhead_ui.install_win11_chrome(hwnd)
                return
            DWMWA_USE_IMMERSIVE_DARK_MODE = 20
            dark_mode = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd,
                DWMWA_USE_IMMERSIVE_DARK_MODE,
                ctypes.byref(dark_mode),
                ctypes.sizeof(dark_mode)
            )
        except Exception:
            pass

    def _get_db_mtimes(self):
        """Return (history_mtime, timecodes_mtime, screenshots_mtime) — cached for 0.5s.

        `_get_db_mtimes` is invoked from many hot paths (resize, sort change,
        search, favorite toggle). Each call hits the filesystem. Memoize the
        result for 500 ms so a burst of events only triggers one round of stat()s.
        """
        now = time.monotonic()
        cached_mtimes = getattr(self, '_db_mtimes_cache', None)
        cached_at    = getattr(self, '_db_mtimes_at', 0.0)
        if cached_mtimes is not None and (now - cached_at) < 0.5:
            return cached_mtimes

        video_dir = all_file_paths["Video Window Capture"]
        tc_path = all_file_paths["Video timecode logs"]
        ss_path = all_file_paths["Last seen screenshot video names"]

        # Fast path: avoid the 3 stat calls when we already know all 3 files
        # are present — common after the first call.
        m1 = os.path.getmtime(video_dir) if os.path.exists(video_dir) else 0
        m2 = os.path.getmtime(tc_path) if os.path.exists(tc_path) else 0
        m3 = os.path.getmtime(ss_path) if os.path.exists(ss_path) else 0
        result = (m1, m2, m3)
        self._db_mtimes_cache = result
        self._db_mtimes_at    = now
        return result

    def _invalidate_db_mtimes(self):
        """Force the next _get_db_mtimes() call to re-stat the files."""
        self._db_mtimes_cache = None
        self._db_mtimes_at = 0.0

    # ── Theme persistence ─────────────────────────────────────────────────────

    def load_theme(self):
        self.theme = THEMES['Deep Space']
        self.acrylic_enabled = True
        self._settings_data = {}  # Cache for other initialization steps
        settings_path = os.path.join(LOCAL, 'Vault', 'settings.json')
        if os.path.exists(settings_path):
            try:
                self._settings_data = safe_readfile(settings_path)
                if not isinstance(self._settings_data, dict):
                    self._settings_data = {}
                name = self._settings_data.get('theme', 'Deep Space')
                if name in THEMES:
                    self.theme = THEMES[name]
                self.acrylic_enabled = bool(self._settings_data.get('acrylic_enabled', True))
            except Exception:
                pass
        self.load_card_appearance()

    # ── Card appearance (thumbnail zoom / scrim) ──────────────────────────────

    def load_card_appearance(self):
        """Apply persisted zoom / scrim knobs to the live card renderer."""
        data = getattr(self, '_settings_data', None) or {}
        try:
            self.tv_card_zoom = float(data.get('tv_card_zoom', 1.10))
        except (ValueError, TypeError):
            self.tv_card_zoom = 1.10
        try:
            self.tv_card_grad_len = float(data.get('tv_card_grad_len', 0.52))
        except (ValueError, TypeError):
            self.tv_card_grad_len = 0.52

        if playhead_widgets is None:
            return
        try:
            playhead_widgets.set_card_appearance(
                zoom=data.get('card_zoom'),
                scrim_start=data.get('card_scrim_start'),
                scrim_depth=data.get('card_scrim_depth'),
            )
        except Exception:
            pass

    def save_card_appearance(self, zoom=None, scrim_start=None, scrim_depth=None):
        """Persist one or more appearance knobs and repaint live cards."""
        self._settings_data = getattr(self, '_settings_data', None) or {}
        if playhead_widgets is not None:
            applied = playhead_widgets.set_card_appearance(zoom, scrim_start, scrim_depth)
            self._settings_data.update({
                'card_zoom': round(applied['zoom'], 3),
                'card_scrim_start': round(applied['scrim_start'], 3),
                'card_scrim_depth': round(applied['scrim_depth'], 3),
            })
        if hasattr(self, 'tv_card_zoom'):
            self._settings_data['tv_card_zoom'] = round(float(self.tv_card_zoom), 3)
        if hasattr(self, 'tv_card_grad_len'):
            self._settings_data['tv_card_grad_len'] = round(float(self.tv_card_grad_len), 3)

        settings_path = os.path.join(LOCAL, 'Vault', 'settings.json')
        try:
            data = safe_readfile(settings_path)
            if not isinstance(data, dict):
                data = {}
            data.update(self._settings_data)
            safe_write_json(settings_path, data)
        except Exception:
            pass
        self._repaint_card_appearance()

    def _repaint_card_appearance(self):
        """Repaint every live card in place - no grid rebuild, no data reload."""
        all_cards = (
            list(getattr(self, 'card_widgets', {}).values())
            + list(getattr(self, 'tv_card_widgets', {}).values())
            + list(getattr(self, 'tv_list_row_widgets', {}).values())
        )
        for card in all_cards:
            try:
                if hasattr(card, 'img_label') and card.img_label is not None:
                    card.img_label._scale_key = None
                    card.img_label.update()
                if hasattr(card, '_scrim'):
                    card._scrim.update()
                card.update()
            except RuntimeError:
                continue

    def _save_tv_sort_mode(self, index: int):
        """Save TV sort mode to settings.json so it is remembered across app launches."""
        self._settings_data = getattr(self, '_settings_data', None) or {}
        self._tv_sort_mode = index
        self._settings_data['tv_sort_mode'] = index
        settings_path = os.path.join(LOCAL, 'Vault', 'settings.json')
        try:
            data = safe_readfile(settings_path)
            if not isinstance(data, dict):
                data = {}
            data['tv_sort_mode'] = index
            safe_write_json(settings_path, data)
        except Exception:
            pass

    def get_tv_poster_offset(self, series_name: str) -> tuple[float, float, Any]:
        offsets = getattr(self, '_tv_poster_offsets_cache', None)
        if offsets is None:
            self._tv_poster_offsets_cache = load_tv_poster_offsets()
            offsets = self._tv_poster_offsets_cache
        val = offsets.get(series_name, [0.0, 0.0])
        dx, dy = 0.0, 0.0
        z = None
        try:
            dx = float(val[0])
            dy = float(val[1])
            if len(val) > 2 and val[2] is not None:
                z = float(val[2])
        except (IndexError, TypeError, ValueError):
            pass
        return dx, dy, z

    def save_tv_poster_offset(self, series_name: str, dx: float, dy: float, zoom: Any = None):
        if not hasattr(self, '_tv_poster_offsets_cache') or self._tv_poster_offsets_cache is None:
            self._tv_poster_offsets_cache = load_tv_poster_offsets()
        if zoom is not None:
            self._tv_poster_offsets_cache[series_name] = [round(float(dx), 1), round(float(dy), 1), round(float(zoom), 3)]
        else:
            existing = self._tv_poster_offsets_cache.get(series_name, [])
            if len(existing) > 2 and existing[2] is not None:
                self._tv_poster_offsets_cache[series_name] = [round(float(dx), 1), round(float(dy), 1), round(float(existing[2]), 3)]
            else:
                self._tv_poster_offsets_cache[series_name] = [round(float(dx), 1), round(float(dy), 1)]
        save_tv_poster_offset(series_name, dx, dy, zoom)

    def get_potplayer_remembered_positions(self) -> dict:
        """Fetch exact playback positions saved by PotPlayer in Windows registry."""
        try:
            import winreg
        except ImportError:      # non-Windows / stripped runtime
            return {}
        positions = {}
        for sub in ['PotPlayerMini64', 'PotPlayer64', 'PotPlayerMini', 'PotPlayer']:
            try:
                k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"Software\Daum\{sub}\RememberFiles")
                num_vals = winreg.QueryInfoKey(k)[1]
                for i in range(num_vals):
                    n, v, t = winreg.EnumValue(k, i)
                    if isinstance(v, str) and '=' in v:
                        pos_str, path = v.split('=', 1)
                        try:
                            ms = int(pos_str)
                            sec = ms / 1000.0
                            positions[path.lower()] = sec
                            positions[os.path.basename(path).lower()] = sec
                        except ValueError:
                            pass
            except OSError:
                pass
        return positions

    def _rank_badge_text(self, series_name: str) -> str:
        """Small label describing why this series sits at its current rank."""
        w = self.favorites.get_watching_rating(series_name)
        if w <= 0:
            return "Not rated yet — rate while watching to rank"
        return f"Ranked by watching stars • {w / 2.0:.1f}/5"

    def _save_tv_view_mode(self, mode: str):
        """Save TV view mode (list/grid) to settings.json so it is remembered across app launches."""
        self._settings_data = getattr(self, '_settings_data', None) or {}
        self._settings_data['tv_view'] = mode
        settings_path = os.path.join(LOCAL, 'Vault', 'settings.json')
        try:
            data = safe_readfile(settings_path)
            if not isinstance(data, dict):
                data = {}
            data['tv_view'] = mode
            safe_write_json(settings_path, data)
        except Exception:
            pass

    def save_theme(self, theme_name):
        self.theme = THEMES[theme_name]
        settings_path = os.path.join(LOCAL, 'Vault', 'settings.json')
        try:
            data = safe_readfile(settings_path)
            if not isinstance(data, dict):
                data = {}
            data['theme'] = theme_name
            safe_write_json(settings_path, data)
        except Exception:
            pass

    def save_acrylic_enabled(self, val):
        self.acrylic_enabled = val
        settings_path = os.path.join(LOCAL, 'Vault', 'settings.json')
        try:
            data = safe_readfile(settings_path)
            if not isinstance(data, dict):
                data = {}
            data['acrylic_enabled'] = val
            safe_write_json(settings_path, data)
        except Exception:
            pass

    def _load_window_opacity(self):
        return 1.0

    def _save_window_opacity(self, value):
        self.window_opacity = 1.0

    def apply_accent_palette(self):
        t = self.theme
        pal = QPalette()
        pal.setColor(QPalette.ColorRole.Window,          QColor(t['bg']))
        pal.setColor(QPalette.ColorRole.WindowText,      QColor(t['text_primary']))
        pal.setColor(QPalette.ColorRole.Base,            QColor(t['input_bg']))
        pal.setColor(QPalette.ColorRole.AlternateBase,   QColor(t['card_bg']))
        pal.setColor(QPalette.ColorRole.ToolTipBase,     QColor(t['card_bg']))
        pal.setColor(QPalette.ColorRole.ToolTipText,     QColor(t['text_primary']))
        pal.setColor(QPalette.ColorRole.Text,            QColor(t['text_primary']))
        pal.setColor(QPalette.ColorRole.Button,          QColor(t['card_bg']))
        pal.setColor(QPalette.ColorRole.ButtonText,      QColor(t['text_primary']))
        pal.setColor(QPalette.ColorRole.BrightText,      QColor(t['accent']))
        pal.setColor(QPalette.ColorRole.Link,            QColor(t['accent']))
        pal.setColor(QPalette.ColorRole.Highlight,       QColor(t['accent']))
        pal.setColor(QPalette.ColorRole.HighlightedText, QColor(t['bg']))
        QApplication.instance().setPalette(pal)

    def apply_full_theme(self):
        """Rebuild QSS + palette and refresh all live data views."""
        self.setStyleSheet(self.get_qss_style())
        self.apply_accent_palette()
        if getattr(self, 'hero', None) is not None:
            self.hero.apply_theme(self.theme)
        if playhead_theme is not None:
            scrim = playhead_theme.card_surface(self.theme, getattr(self, 'acrylic_enabled', False))
            for _c in list(getattr(self, 'card_widgets', {}).values()):
                if hasattr(_c, 'set_scrim_color'):
                    _c.set_scrim_color(scrim)
        # Invalidate card caches so they re-render with new theme colors
        self.card_widgets.clear()
        self.list_row_widgets.clear()
        self.tv_card_widgets.clear()
        self.tv_list_row_widgets.clear()
        self.current_cards_order = []
        self.current_tv_order = []
        self._dashboard_dirty = True
        self._tv_groups_cache = None
        self.load_dashboard_cards()
        self.load_tv_hub()
        if hasattr(self, 'status_bar'):
            self.status_bar.showMessage(f"Theme: {self.theme['name']}", 3000)

    def select_theme(self, theme_name):
        self.save_theme(theme_name)
        self._update_theme_cards()
        self.apply_full_theme()

    def _update_theme_cards(self):
        if not hasattr(self, '_theme_card_btns'):
            return
        for name, btn in self._theme_card_btns.items():
            selected = (name == self.theme['name'])
            btn.setProperty('selected', selected)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    # ── QSS stylesheet (full theme-aware) ─────────────────────────────────────

    def get_qss_style(self):
        """Return the Playhead design-system stylesheet for the active theme.

        The ~230 lines of inline QSS that used to live here now live in
        playhead_theme.py as a tokenised system, so all nine themes share one
        stylesheet and every object name stays covered.
        """
        if playhead_theme is None:  # pragma: no cover - defensive
            return ""
        return playhead_theme.build_qss(self.theme, getattr(self, 'acrylic_enabled', False))

    def init_ui(self):
        # Window setup
        self.setWindowTitle("Playhead")
        self.setMinimumSize(1150, 780)
        self.setStyleSheet(self.get_qss_style())
        
        # Main widget & layout
        main_widget = QWidget(self)
        self.setCentralWidget(main_widget)
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Left Sidebar Panel
        sidebar = QFrame(self)
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(220)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(16, 28, 16, 28)
        sidebar_layout.setSpacing(8)
        
        # Sidebar Logo with gradient effect via label
        logo_container = QWidget(self)
        logo_container_layout = QVBoxLayout(logo_container)
        logo_container_layout.setContentsMargins(0, 0, 0, 0)
        logo_container_layout.setSpacing(2)
        
        logo = QLabel("Playhead", self)
        logo.setObjectName("SidebarLogo")
        logo.setFont(QFont("Outfit", 26, QFont.Weight.Bold))
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_container_layout.addWidget(logo)
        

        
        sidebar_layout.addWidget(logo_container)
        sidebar_layout.addSpacing(20)
        
        # Divider
        divider = QFrame(self)
        divider.setFixedHeight(1)
        divider.setObjectName("SidebarDivider")
        sidebar_layout.addWidget(divider)
        sidebar_layout.addSpacing(12)

        # Sidebar nav label
        nav_label = QLabel("NAVIGATION", self)
        nav_label.setObjectName("SidebarNavLabel")
        nav_label.setFont(QFont("Inter", 9, QFont.Weight.Bold))
        sidebar_layout.addWidget(nav_label)
        sidebar_layout.addSpacing(6)

        # Sidebar Buttons
        self.btn_dashboard = QPushButton("  🏠   Dashboard", self)
        self.btn_dashboard.setToolTip("Dashboard — View your recently watched video history")
        self.btn_tv_hub = QPushButton("  📺   TV Series", self)
        self.btn_tv_hub.setToolTip("TV Series Hub — Group episodes and autoplay the next one")
        self.btn_settings = QPushButton("  ⚙   Tools && Logs", self)
        self.btn_settings.setToolTip("Tools & Settings — Configure tracking, theme, and database cleanup")
        self.sidebar_buttons = [self.btn_dashboard, self.btn_tv_hub, self.btn_settings]
        for btn in self.sidebar_buttons:
            btn.setObjectName("SidebarButton")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            sidebar_layout.addWidget(btn)
            
        sidebar_layout.addStretch()
        
        # Sidebar footer stats
        self.sidebar_stats = QLabel("📊 0 videos indexed", self)
        self.sidebar_stats.setObjectName("SidebarStats")
        self.sidebar_stats.setFont(QFont("Inter", 9))
        self.sidebar_stats.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sidebar_layout.addWidget(self.sidebar_stats)

        # Connect Sidebar Buttons
        self.btn_dashboard.clicked.connect(lambda: self.switch_tab(0))
        self.btn_tv_hub.clicked.connect(lambda: self.switch_tab(1))
        self.btn_settings.clicked.connect(lambda: self.switch_tab(2))
        
        self.btn_dashboard.setChecked(True)

        # Content Area with Tab Widget (Hidden Header)
        self.tab_widget = QTabWidget()
        self.tab_widget.tabBar().hide()
        self.tab_widget.setObjectName("ContentTabs")

        # Initialize Tabs
        self.tab_dashboard = QWidget(self)
        self.tab_tv_hub = QWidget(self)
        self.tab_settings = QWidget(self)


        self.setup_dashboard_tab()
        self.setup_tv_hub_tab()
        self.setup_settings_tab()


        self.tab_widget.addTab(self.tab_dashboard, "Dashboard")
        self.tab_widget.addTab(self.tab_tv_hub, "TV Hub")
        self.tab_widget.addTab(self.tab_settings, "Settings")

        # Assemble Main Layout
        main_layout.addWidget(sidebar)
        main_layout.addWidget(self.tab_widget, 1)
        
        # Status Bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage(f"Ready • {APP_NAME} v{APP_VERSION}   ·   Ctrl+K for commands")

        # Keyboard: Ctrl+K palette, Ctrl+F search
        _sc_palette = QShortcut(QKeySequence("Ctrl+K"), self)
        _sc_palette.activated.connect(self.open_command_palette)
        _sc_search = QShortcut(QKeySequence("Ctrl+F"), self)
        _sc_search.activated.connect(self._focus_search)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Throttle layout reflow on window resize to prevent event spam (Master Optimization)
        if not hasattr(self, '_resize_timer'):
            self._resize_timer = QTimer(self)
            self._resize_timer.setSingleShot(True)
            self._resize_timer.timeout.connect(self._do_resize_reflow)
        self._resize_timer.start(150)  # 150ms debounce

    def _do_resize_reflow(self):
        if hasattr(self, 'tab_widget'):
            idx = self.tab_widget.currentIndex()
            if idx == 0 and getattr(self, '_dash_view', 'grid') == 'grid':
                self.current_cards_order = None
                self._dashboard_dirty = True
                self.load_dashboard_cards()
            elif idx == 1 and getattr(self, '_tv_view', 'grid') == 'grid':
                self.current_tv_order = []
                self._tv_hub_drawn = False
                self._tv_groups_cache = None
                self.load_tv_hub()

    def switch_tab(self, index):
        for idx, btn in enumerate(self.sidebar_buttons):
            btn.setChecked(idx == index)
        self.tab_widget.setCurrentIndex(index)
        self.tab_widget.update()
        self.update()
        QApplication.processEvents()
        
        # Load tab contents on the next event loop tick to ensure instant tab switching visual response
        if index == 0:
            QTimer.singleShot(10, self.load_dashboard_cards)
        elif index == 1:
            QTimer.singleShot(10, self.load_tv_hub)

    def _load_library_on_switch(self):
        if getattr(self, '_library_table_dirty', True):
            self.populate_library_table(self.all_video_files)
            self._library_table_dirty = False

    # ── Video details ─────────────────────────────────────────────────────────

    def _video_path_and_size(self, title):
        """Resolve the on-disk file for a history title without touching the disk twice."""
        raw = title[:-12] if title.endswith("- PotPlayer") else title
        entry = getattr(self, '_video_meta_index', {}).get(os.path.basename(raw).lower())
        if entry:
            return entry[0], entry[1]
        try:
            path = self.find_local_video_path(title) or ""
        except Exception:
            path = ""
        return path, None

    def _progress_data_for(self, clean_title):
        """Progress percentage + one-line watch summary for a video title.

        Total runtime is resolved from the captured timecodes first, then from the
        OpenCV metadata cache. When neither knows it, a probe is queued so the card
        can be refreshed in place once the real duration lands - that is what keeps
        cards from being stuck on "duration unknown" forever, since the metadata
        warmer is otherwise only ever poked by the details dialog.
        """
        timecodes = getattr(self, '_cached_timecodes_db', None) or {}
        progress_pct = 0
        watch_details = "Watched in PotPlayer"

        tcs = timecodes.get(clean_title)
        if not tcs and clean_title.endswith("- PotPlayer"):
            tcs = timecodes.get(clean_title[:-12].strip())

        total, elapsed = 0, 0
        if tcs and isinstance(tcs, list) and len(tcs) > 0:
            latest = tcs[-1]
            if isinstance(latest, (list, tuple)) and len(latest) >= 2:
                total, elapsed = latest[0], latest[1]

        # If total duration was not captured by OCR, consult playhead_meta
        if total <= 0:
            path = ""
            if playhead_meta is not None:
                path, _ = self._video_path_and_size(clean_title)
            if path:
                meta = playhead_meta.meta_for(path)
                if meta and meta.get("duration", 0) > 0:
                    total = int(meta["duration"])
                else:
                    warmer = getattr(self, 'meta_warmer', None)
                    if warmer is not None:
                        warmer.request(path)

        # If elapsed is 0 but we have tick history, estimate from tick count (~5s per tick)
        if elapsed <= 0 and tcs and len(tcs) > 0:
            elapsed = min(total if total > 0 else 99999, len(tcs) * 5)

        if total > 0 and elapsed > 0:
            progress_pct = int(min(100, max(5, (elapsed / total) * 100)))
            e_fmt = '%H:%M:%S' if total >= 3600 else '%M:%S'
            elapsed_str = time.strftime(e_fmt, time.gmtime(max(0, elapsed)))
            total_str = time.strftime(e_fmt, time.gmtime(max(0, total)))
            watch_details = f"{elapsed_str} / {total_str}  •  {progress_pct}%"
        elif elapsed > 0:
            elapsed_str = time.strftime('%M:%S', time.gmtime(max(0, elapsed)))
            watch_details = f"{elapsed_str} watched"
        elif total > 0 and playhead_meta is not None:
            dur_str = playhead_meta.format_duration(total)
            watch_details = f"Watched  •  {dur_str}"
        elif tcs:
            watch_details = f"Watched  •  {len(tcs)} sessions"
        else:
            watch_details = "In Watch History"

        return progress_pct, watch_details

    def _apply_meta_result(self, path):
        """Enrich whatever is on screen once a metadata probe lands."""
        if self._details_dialog is not None and self._details_dialog.isVisible():
            if self._details_path == path:
                self.show_video_details(self._details_title)

        for title, card in list(getattr(self, 'card_widgets', {}).items()) + \
                list(getattr(self, 'list_row_widgets', {}).items()):
            if getattr(card, 'video_path', None) != path:
                continue
            try:
                pct, details = self._progress_data_for(title)
                if hasattr(card, 'set_progress'):
                    card.set_progress(pct)
                    card.set_meta_text(details)
                else:  # list rows expose a plain label + bar
                    card.prog_lbl.setText(details)
                    card.pbar.setValue(max(0, min(100, pct)))
                if getattr(self, '_show_details', False) and hasattr(card, 'detail_label'):
                    bits = self._detail_bits(title)
                    card.detail_label.setText("  ·  ".join(bits) if bits else "")
            except RuntimeError:
                continue

    def _detail_bits(self, title):
        """Compact one-line metadata used by the 'Details' card mode."""
        path, size_mb = self._video_path_and_size(title)
        bits = []
        if playhead_meta is not None and path:
            meta = playhead_meta.meta_for(path)
            if meta:
                q = playhead_meta.quality_label(meta.get("w", 0), meta.get("h", 0))
                if q:
                    bits.append(q)
                dur = playhead_meta.format_duration(meta.get("duration", 0))
                if dur:
                    bits.append(dur)
        if size_mb:
            bits.append(format_size_mb(size_mb))
        return bits

    def show_video_details(self, title):
        """Open the detail sheet for one video."""
        if playhead_ui is None:
            return
        path, size_mb = self._video_path_and_size(title)
        if playhead_meta is not None and path and playhead_meta.meta_for(path) is None:
            if getattr(self, 'meta_warmer', None) is not None:
                self.meta_warmer.request(path)

        self._details_title = title
        self._details_path = path
        if self._details_dialog is None:
            self._details_dialog = playhead_ui.VideoDetailsDialog(self)
            self._details_dialog.setStyleSheet(self.get_qss_style())
            self._details_dialog.play_requested.connect(self.play_card_video)
            self._details_dialog.open_requested.connect(self.explore_card_folder)
            self._details_dialog.copy_requested.connect(self._copy_video_path_lock)

        t = self.theme
        pretty = pretty_display_name(title)
        timecodes = getattr(self, '_cached_timecodes_db', None) or {}
        history = getattr(self, '_cached_history_db', None) or {}
        shots = getattr(self, '_cached_screenshots_db', None) or {}

        rows = []
        rows.append(("File name", os.path.basename(path) if path else "not found on disk"))
        rows.append(("Location", os.path.dirname(path) if path else "—"))
        if size_mb:
            rows.append(("Size", format_size_mb(size_mb)))
        ext = os.path.splitext(path)[1].lstrip(".").upper() if path else ""
        if ext:
            rows.append(("Format", ext))

        meta = playhead_meta.meta_for(path) if (playhead_meta is not None and path) else None
        if meta:
            q = playhead_meta.quality_label(meta.get("w", 0), meta.get("h", 0))
            rows.append(("Resolution", f"{meta.get('w', 0)} x {meta.get('h', 0)}" + (f"   ({q})" if q else "")))
            dur = playhead_meta.format_duration(meta.get("duration", 0))
            if dur:
                rows.append(("Duration", dur))
            if meta.get("fps"):
                rows.append(("Frame rate", f"{meta['fps']} fps"))
        elif path:
            rows.append(("Resolution", "probing in background…"))

        try:
            idx = tv_series_index(title)
            if idx and len(idx) >= 4 and idx[2] and idx[3]:
                rows.append(("Series", f"Season {int(idx[2])}, Episode {int(idx[3])}"))
        except Exception:
            pass

        tc = timecodes.get(title)
        progress = 0
        if tc and len(tc[-1]) >= 3 and tc[-1][0] > 0:
            total, elapsed = tc[-1][0], tc[-1][1]
            progress = int(min(100, max(0, elapsed / total * 100)))
            rows.append(("Watched", f"{time.strftime('%H:%M:%S', time.gmtime(max(0, elapsed)))} of "
                                    f"{time.strftime('%H:%M:%S', time.gmtime(max(0, total)))}   ({progress}%)"))
            if tc[-1][2]:
                rows.append(("Remaining", time.strftime('%H:%M:%S', time.gmtime(max(0, tc[-1][2])))))
            rows.append(("Timecode samples", f"{len(tc)}"))
        else:
            rows.append(("Watched", "never played" if not tc else "not enough data"))

        position = None
        if isinstance(history, dict):
            for k, v in history.items():
                if v == title:
                    position = k
        elif isinstance(history, list) and title in history:
            position = history.index(title)
        if position is not None:
            rows.append(("History slot", f"#{position}"))

        rows.append(("Favourite", "yes" if self.favorites.is_favorite(title) else "no"))

        thumb = None
        shot = shots.get(title) or shots.get(title + " - PotPlayer") or ""
        resolved = resolve_screenshot_path(shot)
        if resolved:
            thumb = get_cached_pixmap(resolved, self._details_dialog.thumb.size())

        chips = [pretty_display_name(title)]
        if meta:
            q = playhead_meta.quality_label(meta.get("w", 0), meta.get("h", 0))
            if q:
                chips.append(q)
        if ext:
            chips.append(ext)
        if size_mb:
            chips.append(format_size_mb(size_mb))

        self._details_dialog.set_data({
            "title": title,
            "display": pretty,
            "subtitle": title,
            "chips": chips,
            "progress": progress,
            "rows": rows,
            "thumb": thumb,
        })
        self._details_dialog.open_centered(self)

    def _copy_video_path_lock(self, title):
        path, _size = self._video_path_and_size(title)
        if not path:
            return
        try:
            import pyperclip
            pyperclip.copy(path)
            self._safe_notify("success", "Path copied", path, 2500)
        except Exception:
            self._safe_notify("error", "Copy failed", "pyperclip unavailable", 3000)

    # ── Granular view controls ───────────────────────────────────────────────

    def _remember_view(self):
        vs = _qsettings()
        vs.setValue("view/columns", self._cols_override)
        vs.setValue("view/details", "true" if self._show_details else "false")
        vs.setValue("view/hide_completed", "true" if self._hide_completed else "false")

    def _on_columns_changed(self, index):
        self._cols_override = int(index)
        self.current_cards_order = []
        self._dashboard_dirty = True
        self._remember_view()
        self.load_dashboard_cards()

    def _on_details_toggled(self, checked):
        self._show_details = bool(checked)
        self._remember_view()
        self.current_cards_order = []
        self._dashboard_dirty = True
        self.load_dashboard_cards()

    def _on_hide_completed_toggled(self, checked):
        self._hide_completed = bool(checked)
        self._remember_view()
        self.current_cards_order = []
        self._dashboard_dirty = True
        self.load_dashboard_cards()

    # ── Ctrl+K command palette ────────────────────────────────────────────────

    def open_command_palette(self):
        """Fuzzy launcher over tabs, actions and every indexed video."""
        if playhead_ui is None:
            return
        if getattr(self, '_palette', None) is None:
            self._palette = playhead_ui.CommandPalette(self)
            self._palette.activated.connect(self._on_palette_action)
            self._palette.setStyleSheet(self.get_qss_style())
        self._palette.set_entries(self._palette_entries())
        self._palette.open_centered(self)

    def _palette_entries(self):
        entries = [
            ("Go to Dashboard", "Recent watch history", "tab:0", "Navigate"),
            ("Go to TV Series", "Series hub and autoplay", "tab:1", "Navigate"),
            ("Go to Tools & Logs", "Settings, theme, cleanup", "tab:2", "Navigate"),
            ("Rescan library", "Re-index video files on disk", "act:scan", "Action"),
            ("Switch grid or list", "Change the dashboard layout", "act:view", "Action"),
            ("Next TV episode", "Play the next episode now", "act:next", "Action"),
            ("Clean up logs", "Open the cleanup tools", "tab:2", "Action"),
        ]
        for item in self.all_video_files[:1500]:
            if isinstance(item, (list, tuple)) and len(item) > FM_FILENAME:
                name = item[FM_FILENAME]
            else:
                name = str(item)
            if name:
                entries.append((name, "", f"play:{name}", "Video"))
        return entries

    def _on_palette_action(self, action_id):
        if action_id.startswith("tab:"):
            self.switch_tab(int(action_id[4:]))
        elif action_id == "act:scan":
            self.trigger_library_scan()
        elif action_id == "act:view":
            self._set_dash_view('list' if getattr(self, '_dash_view', 'grid') == 'grid' else 'grid')
        elif action_id == "act:next":
            self.play_next_tv_show_episode()
        elif action_id.startswith("play:"):
            self.play_card_video(action_id[5:])

    # --- TAB SETUP FUNCTIONS ---

    def setup_dashboard_tab(self):
        layout = QVBoxLayout(self.tab_dashboard)
        layout.setContentsMargins(28, 30, 28, 20)
        layout.setSpacing(14)

        # Header Row
        header_layout = QHBoxLayout()
        header_title = QLabel("Dashboard", self)
        header_title.setFont(QFont("Outfit", 22, QFont.Weight.Bold))
        header_title.setStyleSheet("")
        
        # Video count badge
        self.dash_count_label = QLabel("0 videos", self)
        self.dash_count_label.setObjectName("DashboardCountBadge")
        self.dash_count_label.setFont(QFont("Inter", 10))
        
        header_layout.addWidget(header_title)
        header_layout.addSpacing(10)
        header_layout.addWidget(self.dash_count_label)
        header_layout.addStretch()
        
        # Sort dropdown
        self.dash_sort = QComboBox()
        self.dash_sort.addItems(["Recent First", "Oldest First", "Most Watched", "Favorites First"])
        self.dash_sort.setFixedWidth(150)
        self.dash_sort.currentIndexChanged.connect(self._on_sort_changed)
        header_layout.addWidget(self.dash_sort)
        header_layout.addSpacing(8)

        # Search bar
        self.dash_search = QLineEdit()
        self.dash_search.setPlaceholderText("🔍 Search watched videos...")
        self.dash_search.textChanged.connect(self._on_search_changed)
        self.dash_search.setFixedWidth(240)
        header_layout.addWidget(self.dash_search)
        header_layout.addSpacing(8)

        # Item limit selector
        self.dash_limit_spin = QSpinBox()
        self.dash_limit_spin.setRange(1, 500)
        self.dash_limit_spin.setValue(30)
        self.dash_limit_spin.setFixedWidth(72)
        self.dash_limit_spin.setToolTip("Max items to show on dashboard")
        self.dash_limit_spin.valueChanged.connect(self._on_limit_changed)
        header_layout.addWidget(self.dash_limit_spin)
        header_layout.addSpacing(8)

        # Thumbnail resize slider
        thumb_lbl = QLabel("🖼", self)
        thumb_lbl.setToolTip("Resize thumbnails")
        thumb_lbl.setStyleSheet("color: #888; border: none; font-size: 14px;")
        self.thumb_size_slider = QSlider(Qt.Orientation.Horizontal)
        self.thumb_size_slider.setRange(140, 360)
        self.thumb_size_slider.setValue(240)
        self.thumb_size_slider.setFixedWidth(100)
        self.thumb_size_slider.setToolTip("Resize thumbnail cards")
        self.thumb_size_slider.valueChanged.connect(self._on_thumb_size_changed)
        header_layout.addWidget(thumb_lbl)
        header_layout.addWidget(self.thumb_size_slider)
        header_layout.addSpacing(8)

        # Columns: Auto keeps the responsive fill, 2-6 pins an exact count.
        self.dash_cols = QComboBox()
        self.dash_cols.addItems(["Auto cols", "2 cols", "3 cols", "4 cols", "5 cols", "6 cols"])
        self.dash_cols.setFixedWidth(92)
        self.dash_cols.setToolTip("Pin the number of grid columns, or let the window decide")
        self.dash_cols.setCurrentIndex(self._cols_override if 0 <= self._cols_override <= 6 else 0)
        self.dash_cols.currentIndexChanged.connect(self._on_columns_changed)
        header_layout.addWidget(self.dash_cols)
        header_layout.addSpacing(6)

        # Dense detail line under each card title
        self.dash_details_btn = QPushButton("ⓘ Details")
        self.dash_details_btn.setObjectName("ViewToggleBtn")
        self.dash_details_btn.setCheckable(True)
        self.dash_details_btn.setChecked(self._show_details)
        self.dash_details_btn.setFixedWidth(84)
        self.dash_details_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.dash_details_btn.setToolTip("Show resolution, duration and size on every card")
        self.dash_details_btn.toggled.connect(self._on_details_toggled)
        header_layout.addWidget(self.dash_details_btn)
        header_layout.addSpacing(6)

        # Hide finished items
        self.dash_hide_done = QPushButton("✓ Done")
        self.dash_hide_done.setObjectName("ViewToggleBtn")
        self.dash_hide_done.setCheckable(True)
        self.dash_hide_done.setChecked(self._hide_completed)
        self.dash_hide_done.setFixedWidth(74)
        self.dash_hide_done.setCursor(Qt.CursorShape.PointingHandCursor)
        self.dash_hide_done.setToolTip("Hide videos you have watched to the end")
        self.dash_hide_done.toggled.connect(self._on_hide_completed_toggled)
        header_layout.addWidget(self.dash_hide_done)
        header_layout.addSpacing(8)

        # View toggle buttons (grid/list)
        self.dash_grid_btn = QPushButton("⊞ Grid", self)
        self.dash_grid_btn.setObjectName("ViewToggleBtn")
        self.dash_grid_btn.setCheckable(True)
        self.dash_grid_btn.setChecked(True)
        self.dash_grid_btn.setFixedWidth(68)
        self.dash_grid_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.dash_grid_btn.setToolTip("Thumbnail grid view")
        
        self.dash_list_btn = QPushButton("☰ List", self)
        self.dash_list_btn.setObjectName("ViewToggleBtn")
        self.dash_list_btn.setCheckable(True)
        self.dash_list_btn.setFixedWidth(68)
        self.dash_list_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.dash_list_btn.setToolTip("Compact list view")
        
        self.dash_grid_btn.clicked.connect(lambda: self._set_dash_view('grid'))
        self.dash_list_btn.clicked.connect(lambda: self._set_dash_view('list'))
        header_layout.addWidget(self.dash_grid_btn)
        header_layout.addWidget(self.dash_list_btn)
        # end of dashboard header
        
        layout.addLayout(header_layout)

        # ── Hero band: the most recent watch, front and centre ──
        self.hero = None
        if playhead_widgets is not None and playhead_ui is not None:
            self.hero = playhead_widgets.HeroBanner(
                ring_factory=lambda parent: playhead_ui.ProgressRing(58, 6, parent),
                parent=self,
            )
            self.hero.play_requested.connect(self.play_card_video)
            self.hero.open_requested.connect(self.explore_card_folder)
            self.hero.apply_theme(self.theme)
            self.hero.clear()
            self.hero.hide()
            layout.addWidget(self.hero)

        # Stacked scroll areas: grid and list
        from PyQt6.QtWidgets import QStackedWidget
        self._dash_stack = QStackedWidget()
        
        # --- Grid page ---
        grid_page = QWidget(self)
        grid_page_layout = QVBoxLayout(grid_page)
        grid_page_layout.setContentsMargins(0, 0, 0, 0)
        scroll_area_grid = QScrollArea()
        scroll_area_grid.setWidgetResizable(True)
        scroll_area_grid.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.grid_container = QWidget(self)
        self.grid_container.setStyleSheet("background: transparent;")
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setHorizontalSpacing(14)
        self.grid_layout.setVerticalSpacing(8)
        self.grid_layout.setContentsMargins(0, 0, 8, 0)
        scroll_area_grid.setWidget(self.grid_container)
        grid_page_layout.addWidget(scroll_area_grid)
        
        # --- List page ---
        list_page = QWidget(self)
        list_page_layout = QVBoxLayout(list_page)
        list_page_layout.setContentsMargins(0, 0, 0, 0)
        scroll_area_list = QScrollArea()
        scroll_area_list.setWidgetResizable(True)
        scroll_area_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.dash_list_container = QWidget(self)
        self.dash_list_container.setStyleSheet("background: transparent;")
        self.dash_list_vbox = QVBoxLayout(self.dash_list_container)
        self.dash_list_vbox.setSpacing(4)
        self.dash_list_vbox.setContentsMargins(0, 0, 8, 0)
        self.dash_list_vbox.addStretch()
        scroll_area_list.setWidget(self.dash_list_container)
        list_page_layout.addWidget(scroll_area_list)
        
        self._dash_stack.addWidget(grid_page)   # index 0 = grid
        self._dash_stack.addWidget(list_page)   # index 1 = list
        layout.addWidget(self._dash_stack)

    def _set_dash_view(self, mode):
        self._dash_view = mode
        self.dash_grid_btn.setChecked(mode == 'grid')
        self.dash_list_btn.setChecked(mode == 'list')
        self._dash_stack.setCurrentIndex(0 if mode == 'grid' else 1)
        # Clear caches to force re-render in new view
        self.current_cards_order = []
        self.load_dashboard_cards()

    def _set_tv_view(self, mode):
        """Switch TV Series tab between grid and list view."""
        self._tv_view = mode
        self._save_tv_view_mode(mode)
        if hasattr(self, 'tv_grid_btn'):
            self.tv_grid_btn.setChecked(mode == 'grid')
        if hasattr(self, 'tv_list_btn'):
            self.tv_list_btn.setChecked(mode == 'list')
        if hasattr(self, '_tv_stack'):
            self._tv_stack.setCurrentIndex(0 if mode == 'grid' else 1)
        # Force re-render
        self.current_tv_order = []
        self._tv_hub_drawn = False
        self._tv_groups_cache = None
        self.load_tv_hub()

    def setup_all_videos_tab(self):
        layout = QVBoxLayout(self.tab_all_videos)
        layout.setContentsMargins(28, 30, 28, 20)
        layout.setSpacing(16)

        # Header Row
        header_layout = QHBoxLayout()
        header_title = QLabel("Media Library", self)
        header_title.setFont(QFont("Outfit", 24, QFont.Weight.Bold))
        
        self.lib_count_label = QLabel("0 files", self)
        self.lib_count_label.setObjectName("LibraryCountBadge")
        self.lib_count_label.setFont(QFont("Inter", 11))
        
        self.lib_search = QLineEdit()
        self.lib_search.setPlaceholderText("🔍 Search local library...")
        self.lib_search.textChanged.connect(self._on_lib_search_changed)
        self.lib_search.setFixedWidth(260)
        
        self.btn_scan = QPushButton("🔄 Scan Directories", self)
        self.btn_scan.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_scan.setFixedWidth(150)
        self.btn_scan.setToolTip("Scan configured directories for new video files")
        self.btn_scan.clicked.connect(self.trigger_library_scan)

        header_layout.addWidget(header_title)
        header_layout.addSpacing(12)
        header_layout.addWidget(self.lib_count_label)
        header_layout.addStretch()
        header_layout.addWidget(self.lib_search)
        header_layout.addSpacing(8)
        header_layout.addWidget(self.btn_scan)
        layout.addLayout(header_layout)

        # Table for videos
        self.lib_table = QTableWidget()
        self.lib_table.setColumnCount(4)
        self.lib_table.setHorizontalHeaderLabels(["Video Name", "Size", "Directory", "Actions"])
        self.lib_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.lib_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.lib_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        self.lib_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.lib_table.setColumnWidth(1, 90)
        self.lib_table.setColumnWidth(2, 260)
        self.lib_table.setColumnWidth(3, 76)
        self.lib_table.setAlternatingRowColors(True)
        self.lib_table.verticalHeader().setVisible(False)
        self.lib_table.verticalHeader().setDefaultSectionSize(28)
        self.lib_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.lib_table.setShowGrid(False)
        self.lib_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        
        layout.addWidget(self.lib_table)

    def setup_tv_hub_tab(self):
        layout = QVBoxLayout(self.tab_tv_hub)
        layout.setContentsMargins(28, 30, 28, 20)
        layout.setSpacing(16)

        self._tv_view = getattr(self, '_tv_view', 'list')

        # Header Row
        header_layout = QHBoxLayout()
        header_title = QLabel("TV Series Hub", self)
        header_title.setFont(QFont("Outfit", 24, QFont.Weight.Bold))

        self.tv_count_label = QLabel("0 shows", self)
        self.tv_count_label.setObjectName("TvCountBadge")
        self.tv_count_label.setFont(QFont("Inter", 11))

        header_layout.addWidget(header_title)
        header_layout.addSpacing(12)
        header_layout.addWidget(self.tv_count_label)
        header_layout.addStretch()

        # Sort combo
        tv_sort_lbl = QLabel("Sort:", self)
        tv_sort_lbl.setStyleSheet("color: #888; font-size: 11px; border: none;")
        self.tv_sort_combo = QComboBox()
        self.tv_sort_combo.addItems(["Highest Rated", "Recently Watched", "A → Z", "Z → A", "Most Episodes", "Least Episodes"])
        self.tv_sort_combo.setFixedWidth(150)
        curr_sort = max(0, min(5, getattr(self, '_tv_sort_mode', 0)))
        self.tv_sort_combo.blockSignals(True)
        self.tv_sort_combo.setCurrentIndex(curr_sort)
        self.tv_sort_combo.blockSignals(False)
        self.tv_sort_combo.currentIndexChanged.connect(self._on_tv_sort_changed)
        header_layout.addWidget(tv_sort_lbl)
        header_layout.addSpacing(4)
        header_layout.addWidget(self.tv_sort_combo)
        header_layout.addSpacing(8)

        # View toggle buttons (grid/list) — same UX as the dashboard
        self.tv_grid_btn = QPushButton("⊞ Grid", self)
        self.tv_grid_btn.setObjectName("ViewToggleBtn")
        self.tv_grid_btn.setCheckable(True)
        self.tv_grid_btn.setChecked(self._tv_view == 'grid')
        self.tv_grid_btn.setFixedWidth(68)
        self.tv_grid_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.tv_grid_btn.setToolTip("Series grid view")

        self.tv_list_btn = QPushButton("☰ List", self)
        self.tv_list_btn.setObjectName("ViewToggleBtn")
        self.tv_list_btn.setCheckable(True)
        self.tv_list_btn.setChecked(self._tv_view == 'list')
        self.tv_list_btn.setFixedWidth(68)
        self.tv_list_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.tv_list_btn.setToolTip("Series list view — wide gradient cards")

        self.tv_grid_btn.clicked.connect(lambda: self._set_tv_view('grid'))
        self.tv_list_btn.clicked.connect(lambda: self._set_tv_view('list'))
        header_layout.addWidget(self.tv_grid_btn)
        header_layout.addWidget(self.tv_list_btn)

        layout.addLayout(header_layout)

        # Stacked widget: grid page (QGridLayout) and list page (QVBoxLayout)
        from PyQt6.QtWidgets import QStackedWidget
        self._tv_stack = QStackedWidget()

        # --- Grid page ---
        grid_page = QWidget(self)
        grid_page_layout = QVBoxLayout(grid_page)
        grid_page_layout.setContentsMargins(0, 0, 0, 0)
        scroll_area_grid = QScrollArea()
        scroll_area_grid.setWidgetResizable(True)
        scroll_area_grid.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tv_grid_container = QWidget(self)
        self.tv_grid_container.setStyleSheet("background: transparent;")
        self.tv_grid_layout = QGridLayout(self.tv_grid_container)
        self.tv_grid_layout.setSpacing(14)
        self.tv_grid_layout.setContentsMargins(0, 0, 8, 0)
        scroll_area_grid.setWidget(self.tv_grid_container)
        grid_page_layout.addWidget(scroll_area_grid)

        # --- List page ---
        list_page = QWidget(self)
        list_page_layout = QVBoxLayout(list_page)
        list_page_layout.setContentsMargins(0, 0, 0, 0)
        scroll_area_list = QScrollArea()
        scroll_area_list.setWidgetResizable(True)
        scroll_area_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tv_list_container = QWidget(self)
        self.tv_list_container.setStyleSheet("background: transparent;")
        self.tv_list_vbox = QVBoxLayout(self.tv_list_container)
        self.tv_list_vbox.setSpacing(14)
        self.tv_list_vbox.setContentsMargins(0, 0, 8, 12)
        self.tv_list_vbox.addStretch()
        scroll_area_list.setWidget(self.tv_list_container)
        list_page_layout.addWidget(scroll_area_list)

        self._tv_stack.addWidget(grid_page)   # index 0 = grid
        self._tv_stack.addWidget(list_page)   # index 1 = list
        self._tv_stack.setCurrentIndex(1 if self._tv_view == 'list' else 0)
        layout.addWidget(self._tv_stack)


    # ── Library folders (Settings → 📁 Video Library Folders) ────────────────

    def get_library_folders(self):
        """Portable specs of every folder the media scanner reads.

        ``settings.json`` wins; a config that has never had the key falls back to
        the portable defaults, and an *empty* list is respected (the user really
        did remove every folder).
        """
        data = getattr(self, '_settings_data', None)
        if not isinstance(data, dict):
            data = {}
        if 'library_folders' in data:
            raw = data.get('library_folders')
        else:
            raw = libs_vars.default_library_folders()
        if not isinstance(raw, list):
            raw = []
        specs = []
        for item in raw:
            if isinstance(item, str):
                text = item.strip().replace('\\', '/')
                if text and text not in specs:
                    specs.append(text)
        return specs

    def resolved_library_folders(self):
        """[(portable spec, absolute path)] for every configured folder."""
        pairs = []
        for spec in self.get_library_folders():
            try:
                pairs.append((spec, libs_vars.resolve_path(spec)))
            except Exception:
                pairs.append((spec, None))
        return pairs

    def save_library_folders(self, specs, rescan=True):
        """Persist the folder list in its shortest portable form, then rescan.

        Normalising here (not in each caller) is what keeps the promise that a
        folder inside the app or the home folder is *never* written to
        settings.json as an absolute path, whichever way it was entered.
        """
        clean = []
        for item in specs or []:
            if not isinstance(item, str):
                continue
            text = item.strip().replace('\\', '/')
            if not text:
                continue
            expanded = os.path.expandvars(os.path.expanduser(text))
            if os.path.isabs(expanded):
                try:
                    text = libs_vars.portable_path(expanded) or text
                except Exception:  # noqa: BLE001 - keep what the user typed
                    pass
            if text and text not in clean:
                clean.append(text)

        self._settings_data = getattr(self, '_settings_data', None) or {}
        self._settings_data['library_folders'] = clean

        settings_path = os.path.join(LOCAL, 'Vault', 'settings.json')
        try:
            data = safe_readfile(settings_path)
            if not isinstance(data, dict):
                data = {}
            data['library_folders'] = clean
            safe_write_json(settings_path, data)
        except Exception as exc:  # noqa: BLE001 - config write must never crash the UI
            self.append_log(f"⚠ Could not save library folders: {exc}")

        self._rebuild_folder_list()
        self.append_log("📁 Library folders: " + (", ".join(clean) if clean else "none configured"))
        if rescan:
            self.trigger_library_scan()

    def _rebuild_folder_list(self):
        widget = getattr(self, 'list_folders', None)
        if widget is None:
            return
        widget.clear()
        pairs = self.resolved_library_folders()
        for spec, resolved in pairs:
            exists = bool(resolved) and os.path.isdir(resolved)
            icon = '✔' if exists else '⚠'
            item = QListWidgetItem(f"{icon}  {spec}      {resolved or '?'}")
            item.setData(Qt.ItemDataRole.UserRole, spec)
            item.setToolTip(
                f"{spec}\n{resolved or '(cannot resolve)'}\n\n"
                + ("Folder found on disk." if exists else "Folder does not exist yet - the scanner will skip it.")
            )
            if not exists:
                item.setForeground(QColor('#f59e0b'))
            widget.addItem(item)

        summary = getattr(self, 'lbl_folder_summary', None)
        if summary is not None:
            missing = sum(1 for _s, r in pairs if not (r and os.path.isdir(r)))
            count = len(getattr(self, 'all_video_files', None) or [])
            parts = [f"{len(pairs)} folder{'s' if len(pairs) != 1 else ''}"]
            if missing:
                parts.append(f"{missing} missing")
            parts.append(f"{count} videos indexed")
            summary.setText("  ·  ".join(parts))

    def add_library_folder(self):
        start = libs_vars.resolve_path('~/Downloads') or LOCAL
        chosen = QFileDialog.getExistingDirectory(
            self, "Add a folder the library scanner should read", start,
            QFileDialog.Option.ShowDirsOnly | QFileDialog.Option.DontResolveSymlinks)
        if not chosen:
            return
        spec = libs_vars.portable_path(chosen)
        specs = self.get_library_folders()
        if spec in specs:
            self.append_log(f"📁 Already in the list: {spec}")
            return
        specs.append(spec)
        self.save_library_folders(specs)

    def add_library_path_manual(self):
        text, ok = QInputDialog.getText(
            self, "Add library path",
            "Type a folder. Relative paths start at the app folder.\n\n"
            "Examples:\n"
            "  media\n"
            "  media/Films\n"
            "  ~/Downloads\n"
            "  %USERPROFILE%/Videos\n"
            "  E:/Films\n",
            text="media")
        if not ok or not text.strip():
            return
        spec = text.strip().replace('\\', '/')
        try:
            resolved = libs_vars.resolve_path(spec)
        except Exception as exc:  # noqa: BLE001
            self.append_log(f"⚠ '{spec}' could not be resolved: {exc}")
            return
        if not resolved:
            self.append_log(f"⚠ '{spec}' is empty after resolving.")
            return
        if not os.path.isdir(resolved):
            if os.path.isabs(os.path.expandvars(os.path.expanduser(spec))):
                self.append_log(f"⚠ Not a folder: {resolved}")
                return
            answer = QMessageBox.question(
                self, "Create folder?",
                f"'{spec}' resolves to\n{resolved}\n\nThat folder does not exist. Create it now?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes)
            if answer != QMessageBox.StandardButton.Yes:
                return
            try:
                os.makedirs(resolved, exist_ok=True)
            except Exception as exc:  # noqa: BLE001
                self.append_log(f"⚠ Could not create {resolved}: {exc}")
                return
        specs = self.get_library_folders()
        if spec in specs:
            self.append_log(f"📁 Already in the list: {spec}")
            return
        specs.append(spec)
        self.save_library_folders(specs)

    def remove_selected_library_folders(self):
        widget = getattr(self, 'list_folders', None)
        if widget is None:
            return
        selected = {item.data(Qt.ItemDataRole.UserRole) for item in widget.selectedItems()}
        if not selected:
            self.append_log("📁 Select a folder row first, then press Remove.")
            return
        specs = [spec for spec in self.get_library_folders() if spec not in selected]
        self.save_library_folders(specs)

    def reset_library_folders(self):
        self.save_library_folders(libs_vars.default_library_folders())

    def _clean_library_roots(self, locations):
        """Drop roots that sit inside another root, so nothing is walked twice."""
        unique = []
        for path in locations:
            if path and path not in unique:
                unique.append(path)
        kept = []
        for path in sorted(unique, key=lambda p: (len(p), p)):
            nested_under = None
            for parent in kept:
                try:
                    if os.path.commonpath([path, parent]) == parent:
                        nested_under = parent
                        break
                except ValueError:  # different drives - cannot be nested
                    continue
            if nested_under is None:
                kept.append(path)
            else:
                self.append_log(f"📁 Skipping {path} - already covered by {nested_under}")
        return kept

    # ── Python dependencies (Settings → 🐍 Python Dependencies) ──────────────

    def _clear_dep_rows(self):
        layout = getattr(self, 'dep_rows_layout', None)
        if layout is None:
            return
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _refresh_dependency_status(self):
        host = getattr(self, 'dep_rows_host', None)
        if host is None:
            return
        self._clear_dep_rows()
        layout = self.dep_rows_layout

        if deps_manager is None:
            note = QLabel("deps_manager.py is missing from the app folder — reinstall the source or run tools/install_deps.py.", self)
            note.setWordWrap(True)
            note.setStyleSheet("border: none; color: #f59e0b; font-size: 12px;")
            layout.addWidget(note, 0, 0, 1, 2)
            self.lbl_dep_summary.setText("dependency checker unavailable")
            return

        rows = deps_manager.status()
        ok = 0
        for index, row in enumerate(rows):
            name = QLabel(row['name'], self)
            name.setStyleSheet("border: none; font-size: 12px;")
            if row['ok']:
                ok += 1
                state = QLabel(f"✔  {row['version']}", self)
                state.setStyleSheet("border: none; font-size: 11px; font-weight: 600; color: #34d399;")
            else:
                state = QLabel(f"✖  missing  ({row['spec'] or 'any'})", self)
                state.setStyleSheet("border: none; font-size: 11px; font-weight: 600; color: #f59e0b;")
                state.setToolTip(f"pip install \"{row['requirement']}\"")
            layout.addWidget(name, index, 0)
            layout.addWidget(state, index, 1)

        offset = len(rows)
        for tool_index, tool in enumerate(deps_manager.system_tools()):
            name = QLabel(tool['name'], self)
            name.setStyleSheet("border: none; font-size: 12px;")
            name.setToolTip(tool['hint'])
            if tool['ok']:
                state = QLabel("✔  found", self)
                state.setStyleSheet("border: none; font-size: 11px; font-weight: 600; color: #34d399;")
            else:
                state = QLabel("✖  not installed (optional)", self)
                state.setStyleSheet("border: none; font-size: 11px; font-weight: 600; color: #f59e0b;")
                state.setToolTip(tool['hint'])
            layout.addWidget(name, offset + tool_index, 0)
            layout.addWidget(state, offset + tool_index, 1)

        summary = f"{ok}/{len(rows)} Python packages  ·  Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}  ·  {sys.executable}"
        self.lbl_dep_summary.setText(summary)
        self.lbl_dep_summary.setToolTip(summary)
        if hasattr(self, 'btn_dep_install'):
            any_missing = ok < len(rows)
            self.btn_dep_install.setEnabled(any_missing and not self._deps_running)

    def install_missing_dependencies(self):
        if deps_manager is None:
            self.append_log("❌ deps_manager.py is missing — cannot install anything.")
            return
        if getattr(self, '_deps_running', False):
            self.append_log("⏳ An install is already running.")
            return
        rows = deps_manager.missing()
        if not rows:
            self.append_log("🐍 Nothing to install — every Python package is present.")
            self._refresh_dependency_status()
            return

        packages = [row['requirement'] for row in rows]
        self._deps_running = True
        if hasattr(self, 'btn_dep_install'):
            self.btn_dep_install.setEnabled(False)
            self.btn_dep_install.setText(f"⏳ Installing {len(packages)}…")
        self.append_log(f"🐍 Installing {len(packages)} missing package(s): {', '.join(row['name'] for row in rows)}")
        self.append_log(f"🐍 Target interpreter: {sys.executable}")

        thread = DependencyInstallThread(packages, self)
        thread.log_signal.connect(self.append_log)
        thread.done_signal.connect(self._on_dependencies_installed)
        thread.start()
        self.threads.append(thread)
        self._deps_thread = thread

    def _on_dependencies_installed(self, returncode, attempted):
        self._deps_running = False
        if hasattr(self, 'btn_dep_install'):
            self.btn_dep_install.setText("⬇ Install missing")
        if returncode == 0:
            self.append_log(f"✅ Dependency install finished ({attempted} package(s)). Restart the app to load newly installed libraries.")
        else:
            self.append_log("❌ Dependency install failed — the pip output above says why. Re-running is safe.")
        self._refresh_dependency_status()

    # ── Settings cards: folders + dependencies ───────────────────────────────

    def _build_library_folders_card(self, parent_layout, theme):
        t = theme
        frame = QFrame(self)
        frame.setStyleSheet(f"QFrame {{ background-color: {t['card_bg']}; border-radius: 12px; border: 1px solid {t['border']}; }}")
        inner = QVBoxLayout(frame)
        inner.setContentsMargins(20, 16, 20, 18)
        inner.setSpacing(10)

        title = QLabel("📁 Video Library Folders", self)
        title.setFont(QFont("Inter", 13, QFont.Weight.Bold))
        title.setStyleSheet("border: none;")
        inner.addWidget(title)

        desc = QLabel(
            "Every folder the scanner reads, recursively. Paths are stored portably: relative to the "
            "app folder (media/…), relative to your home folder (~/…), or with %VARIABLES%. Only a "
            "folder outside both (another drive, a network share) stays absolute. Changes rescan "
            "automatically.", self)
        desc.setStyleSheet(f"color: {t['text_secondary']}; font-size: 11px; border: none;")
        desc.setWordWrap(True)
        inner.addWidget(desc)

        self.list_folders = QListWidget(self)
        self.list_folders.setObjectName("LibraryFolderList")
        self.list_folders.setMinimumHeight(92)
        self.list_folders.setMaximumHeight(150)
        self.list_folders.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.list_folders.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list_folders.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.list_folders.setToolTip("Double-click a row to copy its path. Ctrl/Shift-click to select several.")
        inner.addWidget(self.list_folders)

        self.lbl_folder_summary = QLabel("", self)
        self.lbl_folder_summary.setStyleSheet(f"color: {t['text_secondary']}; font-size: 11px; border: none;")
        self.lbl_folder_summary.setMinimumWidth(0)
        self.lbl_folder_summary.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        inner.addWidget(self.lbl_folder_summary)

        grid = QGridLayout()
        grid.setSpacing(8)

        def _mk(text, tip, slot):
            button = QPushButton(text, self)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setFixedHeight(32)
            button.setMinimumWidth(0)
            button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            button.setProperty("class", "secondary")
            button.setToolTip(tip)
            button.clicked.connect(slot)
            return button

        grid.addWidget(_mk("➕ Add Folder…", "Pick any folder on any drive. It is stored in portable form.",
                           self.add_library_folder), 0, 0)
        grid.addWidget(_mk("⌨ Add Path…", "Type a relative path (media/Films), a home path (~/Downloads) or a full path.",
                           self.add_library_path_manual), 0, 1)
        grid.addWidget(_mk("➖ Remove", "Stop scanning the selected folder(s). Files are never deleted.",
                           self.remove_selected_library_folders), 1, 0)
        grid.addWidget(_mk("↺ Reset", "Back to the portable defaults: media/ + ~/Downloads.",
                           self.reset_library_folders), 1, 1)
        grid.addWidget(_mk("🔄 Rescan now", "Re-index every configured folder right away.",
                           self.trigger_library_scan), 1, 2)
        for column in range(3):
            grid.setColumnStretch(column, 1)
        inner.addLayout(grid)

        parent_layout.addWidget(frame)
        self._rebuild_folder_list()

    def _build_dependencies_card(self, parent_layout, theme):
        t = theme
        frame = QFrame(self)
        frame.setStyleSheet(f"QFrame {{ background-color: {t['card_bg']}; border-radius: 12px; border: 1px solid {t['border']}; }}")
        inner = QVBoxLayout(frame)
        inner.setContentsMargins(20, 16, 20, 18)
        inner.setSpacing(10)

        title = QLabel("🐍 Python Dependencies", self)
        title.setFont(QFont("Inter", 13, QFont.Weight.Bold))
        title.setStyleSheet("border: none;")
        inner.addWidget(title)

        desc = QLabel(
            "Libraries listed in requirements.txt. The installer uses the interpreter that is running "
            "this window, so a successful install lands in the same place the next launch reads. "
            "PyQt6 itself cannot be installed from here — on a fresh machine run run.bat or "
            "tools/install_deps.py first.", self)
        desc.setStyleSheet(f"color: {t['text_secondary']}; font-size: 11px; border: none;")
        desc.setWordWrap(True)
        inner.addWidget(desc)

        self.dep_rows_host = QWidget(self)
        self.dep_rows_host.setStyleSheet("background: transparent;")
        self.dep_rows_layout = QGridLayout(self.dep_rows_host)
        self.dep_rows_layout.setContentsMargins(0, 4, 0, 4)
        self.dep_rows_layout.setHorizontalSpacing(14)
        self.dep_rows_layout.setVerticalSpacing(3)
        self.dep_rows_layout.setColumnStretch(0, 1)
        self.dep_rows_layout.setColumnStretch(1, 0)
        inner.addWidget(self.dep_rows_host)

        self.lbl_dep_summary = QLabel("", self)
        self.lbl_dep_summary.setStyleSheet(f"color: {t['text_secondary']}; font-size: 11px; border: none;")
        self.lbl_dep_summary.setMinimumWidth(0)
        self.lbl_dep_summary.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        inner.addWidget(self.lbl_dep_summary)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)

        self.btn_dep_refresh = QPushButton("↻ Re-check", self)
        self.btn_dep_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_dep_refresh.setFixedHeight(32)
        self.btn_dep_refresh.setProperty("class", "secondary")
        self.btn_dep_refresh.setToolTip("Read installed versions again (no network).")
        self.btn_dep_refresh.clicked.connect(self._refresh_dependency_status)

        self.btn_dep_install = QPushButton("⬇ Install missing", self)
        self.btn_dep_install.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_dep_install.setFixedHeight(32)
        self.btn_dep_install.setProperty("class", "secondary")
        self.btn_dep_install.setToolTip("pip install every missing package into the running interpreter.")
        self.btn_dep_install.clicked.connect(self.install_missing_dependencies)

        buttons.addWidget(self.btn_dep_refresh)
        buttons.addWidget(self.btn_dep_install)
        buttons.addStretch(1)
        inner.addLayout(buttons)

        parent_layout.addWidget(frame)
        self._deps_running = False
        self._refresh_dependency_status()

    def setup_settings_tab(self):
        layout = QVBoxLayout(self.tab_settings)
        layout.setContentsMargins(28, 30, 28, 20)
        layout.setSpacing(14)

        # Wrap everything in a scroll area so it doesn't overflow
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_widget = QWidget(self)
        scroll_widget.setStyleSheet("background: transparent;")
        scroll_layout = QVBoxLayout(scroll_widget)
        scroll_layout.setSpacing(14)
        scroll_layout.setContentsMargins(0, 0, 8, 0)
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)

        # Header Row
        header_title = QLabel("Tools & Settings", self)
        header_title.setFont(QFont("Outfit", 22, QFont.Weight.Bold))
        scroll_layout.addWidget(header_title)

        # ── Theme Selector Frame ──────────────────────────────────────────────
        theme_frame = QFrame(self)
        t = self.theme
        theme_frame.setStyleSheet(f"QFrame {{ background-color: {t['card_bg']}; border-radius: 12px; border: 1px solid {t['border']}; }}")
        theme_inner = QVBoxLayout(theme_frame)
        theme_inner.setContentsMargins(20, 16, 20, 18)
        theme_inner.setSpacing(12)

        theme_title = QLabel("🎨 Application Theme", self)
        theme_title.setFont(QFont("Inter", 13, QFont.Weight.Bold))
        theme_title.setStyleSheet("border: none;")
        theme_inner.addWidget(theme_title)

        theme_desc = QLabel("Choose a colour scheme that suits your taste. Changes take effect immediately.", self)
        theme_desc.setStyleSheet(f"color: {t['text_secondary']}; font-size: 11px; border: none;")
        theme_desc.setWordWrap(True)
        theme_inner.addWidget(theme_desc)

        theme_grid = QGridLayout()
        theme_grid.setSpacing(10)
        self._theme_card_btns = {}
        col = 0
        for name, td in THEMES.items():
            btn = QPushButton(f"{td['emoji']}  {name}")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setCheckable(True)
            btn.setChecked(name == self.theme['name'])
            btn.setFixedHeight(36)
            selected = (name == self.theme['name'])
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {'rgba(167,139,250,0.15)' if selected else td['card_bg']};
                    color: {td['accent'] if selected else td['text_primary']};
                    border: 1.5px solid {td['accent'] if selected else td['border']};
                    border-radius: 8px;
                    font-size: 12px; font-weight: 600;
                    padding: 4px 12px;
                    text-align: left;
                }}
                QPushButton:hover {{
                    border-color: {td['accent']};
                    background-color: {td['translucent_low']};
                    color: {td['accent_hover']};
                }}
            """)
            btn.clicked.connect(lambda checked, n=name: self.select_theme(n))
            theme_grid.addWidget(btn, col // 4, col % 4)
            self._theme_card_btns[name] = btn
            col += 1
        theme_inner.addLayout(theme_grid)
        scroll_layout.addWidget(theme_frame)

        # ── Card Appearance Frame ─────────────────────────────────────────────
        appearance_frame = QFrame(self)
        appearance_frame.setStyleSheet(f"QFrame {{ background-color: {t['card_bg']}; border-radius: 12px; border: 1px solid {t['border']}; }}")
        app_inner = QVBoxLayout(appearance_frame)
        app_inner.setContentsMargins(20, 16, 20, 18)
        app_inner.setSpacing(10)

        app_title = QLabel("🖼 Card Appearance", self)
        app_title.setFont(QFont("Inter", 13, QFont.Weight.Bold))
        app_title.setStyleSheet("border: none;")
        app_inner.addWidget(app_title)

        app_desc = QLabel("Tune how the poster cards crop their thumbnail and how far the dark gradient reaches. "
                          "Changes preview instantly across every visible card.", self)
        app_desc.setStyleSheet(f"color: {t['text_secondary']}; font-size: 11px; border: none;")
        app_desc.setWordWrap(True)
        app_inner.addWidget(app_desc)

        current = playhead_widgets.card_appearance() if playhead_widgets is not None else {"zoom": 1.10, "scrim_start": 0.30, "scrim_depth": 0.55}

        # Debounced write: dragging a slider repaints live but only the last
        # resting value is persisted to settings.json.
        self._appearance_save_timer = QTimer(self)
        self._appearance_save_timer.setSingleShot(True)
        self._appearance_save_timer.timeout.connect(self.save_card_appearance)

        def _slider_style():
            return (f"QSlider::groove:horizontal {{ height: 4px; background: {t['translucent_low']};"
                    f" border-radius: 2px; }}"
                    f"QSlider::sub-page:horizontal {{ background: {t['accent']}; border-radius: 2px; }}"
                    f"QSlider::handle:horizontal {{ width: 14px; height: 14px; margin: -6px 0;"
                    f" border-radius: 7px; background: {t['accent']}; border: 1px solid {t['card_bg']}; }}"
                    f"QSlider::handle:horizontal:hover {{ background: {t['accent_hover']}; }}")

        def _add_slider(label_text, tip, lo, hi, value, val_fmt):
            row = QHBoxLayout()
            name_lbl = QLabel(label_text, self)
            name_lbl.setStyleSheet("border: none; font-size: 12px;")
            name_lbl.setToolTip(tip)
            name_lbl.setMinimumWidth(150)
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(lo, hi)
            slider.setValue(value)
            slider.setStyleSheet(_slider_style())
            slider.setCursor(Qt.CursorShape.PointingHandCursor)
            val_lbl = QLabel(val_fmt(value), self)
            val_lbl.setFixedWidth(56)
            val_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            val_lbl.setStyleSheet(f"border: none; font-size: 12px; font-weight: 600; color: {t['accent']};")
            row.addWidget(name_lbl)
            row.addWidget(slider, 1)
            row.addWidget(val_lbl)
            app_inner.addLayout(row)
            return slider, val_lbl

        def _zoom_fmt(v):
            return f"{v}%"

        def _len_fmt(v):
            return f"{v}%"

        def _dark_fmt(v):
            return f"{v}%"

        self.sl_card_zoom, self.lbl_card_zoom = _add_slider(
            "Thumbnail zoom",
            "Crops the thumbnail tighter so the subject reads larger. 100% = the whole frame.",
            100, int(playhead_widgets.ZOOM_MAX * 100) if playhead_widgets is not None else 135,
            int(round(current["zoom"] * 100)), _zoom_fmt)

        self.sl_card_grad_len, self.lbl_card_grad_len = _add_slider(
            "Gradient length",
            "How much of the card height the dark fade covers, counted from the bottom. "
            "Higher = the shadow climbs further up and hides more of the image.",
            30, 90, int(round((1.0 - current["scrim_start"]) * 100)), _len_fmt)

        self.sl_card_grad_dark, self.lbl_card_grad_dark = _add_slider(
            "Gradient darkness",
            "How deep the shadow gets at the bottom of the card. 0% = card surface, 100% = pure black.",
            0, 80, int(round((1.0 - current["scrim_depth"]) * 100)), _dark_fmt)

        current_tv_zoom = int(round(getattr(self, 'tv_card_zoom', 1.10) * 100))
        current_tv_grad = int(round(getattr(self, 'tv_card_grad_len', 0.52) * 100))

        self.sl_tv_zoom, self.lbl_tv_zoom = _add_slider(
            "TV Card artwork zoom",
            "Crops and scales the TV series card artwork. 100% = unzoomed fit.",
            100, 200, current_tv_zoom, _zoom_fmt)

        self.sl_tv_grad_len, self.lbl_tv_grad_len = _add_slider(
            "TV Card gradient width",
            "How far across the card width the image and gradient fade reach. Default is 52%.",
            35, 75, current_tv_grad, _len_fmt)

        def _apply_appearance():
            if playhead_widgets is not None:
                z = self.sl_card_zoom.value() / 100.0
                length = self.sl_card_grad_len.value() / 100.0
                dark = self.sl_card_grad_dark.value() / 100.0
                playhead_widgets.set_card_appearance(zoom=z, scrim_start=1.0 - length, scrim_depth=1.0 - dark)
                self.lbl_card_zoom.setText(_zoom_fmt(self.sl_card_zoom.value()))
                self.lbl_card_grad_len.setText(_len_fmt(self.sl_card_grad_len.value()))
                self.lbl_card_grad_dark.setText(_dark_fmt(self.sl_card_grad_dark.value()))

            if hasattr(self, 'sl_tv_zoom'):
                self.tv_card_zoom = self.sl_tv_zoom.value() / 100.0
                self.lbl_tv_zoom.setText(_zoom_fmt(self.sl_tv_zoom.value()))
            if hasattr(self, 'sl_tv_grad_len'):
                self.tv_card_grad_len = self.sl_tv_grad_len.value() / 100.0
                self.lbl_tv_grad_len.setText(_len_fmt(self.sl_tv_grad_len.value()))

            self._repaint_card_appearance()
            self._appearance_save_timer.start(400)

        for _sl in (
            self.sl_card_zoom,
            self.sl_card_grad_len,
            self.sl_card_grad_dark,
            self.sl_tv_zoom,
            self.sl_tv_grad_len,
        ):
            _sl.valueChanged.connect(lambda _v: _apply_appearance())

        reset_row = QHBoxLayout()
        reset_row.addStretch(1)
        btn_reset_appearance = QPushButton("Reset to default")
        btn_reset_appearance.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_reset_appearance.setFixedHeight(30)
        btn_reset_appearance.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {t['text_secondary']};
                border: 1px solid {t['border']}; border-radius: 7px;
                font-size: 11px; font-weight: 600; padding: 0 14px;
            }}
            QPushButton:hover {{ color: {t['accent']}; border-color: {t['accent']}; }}
        """)

        def _reset_appearance():
            self.sl_card_zoom.setValue(110)
            self.sl_card_grad_len.setValue(70)
            self.sl_card_grad_dark.setValue(45)
            if hasattr(self, 'sl_tv_zoom'):
                self.sl_tv_zoom.setValue(110)
            if hasattr(self, 'sl_tv_grad_len'):
                self.sl_tv_grad_len.setValue(52)

        btn_reset_appearance.clicked.connect(_reset_appearance)
        reset_row.addWidget(btn_reset_appearance)
        app_inner.addLayout(reset_row)

        scroll_layout.addWidget(appearance_frame)



        # ── Configuration Frame ───────────────────────────────────────────────
        config_frame = QFrame(self)
        config_frame.setStyleSheet(f"QFrame {{ background-color: {t['card_bg']}; border-radius: 12px; border: 1px solid {t['border']}; }}")
        config_layout = QVBoxLayout(config_frame)
        config_layout.setSpacing(12)
        config_layout.setContentsMargins(20, 16, 20, 18)
        
        config_title = QLabel("⚙ Configuration", self)
        config_title.setFont(QFont("Inter", 13, QFont.Weight.Bold))
        config_title.setStyleSheet("border: none;")
        config_layout.addWidget(config_title)


        # Monitor status toggle
        self.cb_monitor = QCheckBox("Enable Active Window Tracking (PotPlayer)")
        self.cb_monitor.setChecked(True)
        self.cb_monitor.setToolTip("Automatically capture playback position and take screenshots every 5 seconds")
        self.cb_monitor.stateChanged.connect(self.toggle_potplayer_monitoring)
        config_layout.addWidget(self.cb_monitor)

        # Gesture control status toggle
        self.cb_gesture = QCheckBox("Enable Keyboard Gesture Autoplay (Tap Right Ctrl x5)")
        self.cb_gesture.setChecked(True)
        self.cb_gesture.setToolTip("Listen in background for rapid right-control taps to trigger the next episode")
        self.cb_gesture.stateChanged.connect(self.toggle_gesture_control)
        config_layout.addWidget(self.cb_gesture)

        # Backup Interval Setting
        backup_layout = QHBoxLayout()
        backup_label = QLabel("Advanced Backup Interval (Minutes):", self)
        backup_label.setStyleSheet("border: none; font-size: 13px;")
        backup_label.setToolTip("How often critical files are saved to the Backup folder.")

        self.spin_backup = QSpinBox()
        self.spin_backup.setRange(1, 1440)
        self.spin_backup.setSingleStep(5)
        self.spin_backup.setFixedWidth(80)
        self.spin_backup.setStyleSheet(f"background-color: {t['translucent_low']}; border: 1px solid {t['border']}; border-radius: 4px; padding: 4px; color: {t['text_primary']};")

        backup_count_label = QLabel("    Backups to Keep:", self)
        backup_count_label.setStyleSheet("border: none; font-size: 13px;")
        backup_count_label.setToolTip("Maximum number of backup folders to retain. Older backups are deleted automatically.")

        self.spin_backup_count = QSpinBox()
        self.spin_backup_count.setRange(1, 100)
        self.spin_backup_count.setSingleStep(1)
        self.spin_backup_count.setFixedWidth(80)
        self.spin_backup_count.setStyleSheet(f"background-color: {t['translucent_low']}; border: 1px solid {t['border']}; border-radius: 4px; padding: 4px; color: {t['text_primary']};")

        current_backup_interval = int(getattr(self, '_settings_data', {}).get('backup_interval_minutes', 60))
        current_backup_count = int(getattr(self, '_settings_data', {}).get('backup_max_count', 15))
        self.spin_backup.setValue(current_backup_interval)
        self.spin_backup_count.setValue(current_backup_count)
        self.spin_backup.valueChanged.connect(self.change_backup_interval)
        self.spin_backup_count.valueChanged.connect(self.change_backup_max_count)

        backup_layout.addWidget(backup_label)
        backup_layout.addWidget(self.spin_backup)
        backup_layout.addWidget(backup_count_label)
        backup_layout.addWidget(self.spin_backup_count)
        backup_layout.addStretch()
        config_layout.addLayout(backup_layout)
        
        scroll_layout.addWidget(config_frame)

        # ── Video library folders (scanner roots, portable paths) ────────────
        self._build_library_folders_card(scroll_layout, t)

        # ── Python dependencies (status + one-click install) ─────────────────
        self._build_dependencies_card(scroll_layout, t)

        # ── Database Actions Frame ────────────────────────────────────────────
        op_frame = QFrame(self)
        op_frame.setStyleSheet(f"QFrame {{ background-color: {t['card_bg']}; border-radius: 12px; border: 1px solid {t['border']}; }}")
        op_layout_inner = QVBoxLayout(op_frame)
        op_layout_inner.setContentsMargins(20, 16, 20, 18)
        op_layout_inner.setSpacing(12)
        
        op_title = QLabel("🧹 Database Actions", self)
        op_title.setFont(QFont("Inter", 13, QFont.Weight.Bold))
        op_title.setStyleSheet("border: none;")
        op_layout_inner.addWidget(op_title)

        op_btn_layout = QHBoxLayout()
        btn_cleanup_timecode = QPushButton("🧹 Clean Timecodes", self)
        btn_cleanup_timecode.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cleanup_timecode.setFixedWidth(150)
        btn_cleanup_timecode.setProperty("class", "secondary")
        btn_cleanup_timecode.setToolTip("Clean up progress entries for missing files")
        btn_cleanup_timecode.clicked.connect(lambda: self.run_log_cleanup("timecode"))
        
        btn_cleanup_screenshots = QPushButton("🖼 Clean Screenshots", self)
        btn_cleanup_screenshots.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cleanup_screenshots.setFixedWidth(150)
        btn_cleanup_screenshots.setProperty("class", "secondary")
        btn_cleanup_screenshots.setToolTip("Delete thumbnails of missing videos")
        btn_cleanup_screenshots.clicked.connect(lambda: self.run_log_cleanup("screenshots"))
        
        btn_slice_episodes = QPushButton("🔪 Slice TV Episodes", self)
        btn_slice_episodes.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_slice_episodes.setFixedWidth(150)
        btn_slice_episodes.setProperty("class", "secondary")
        btn_slice_episodes.setToolTip("Limit stored history to last 5 episodes per TV series")
        btn_slice_episodes.clicked.connect(lambda: self.run_log_cleanup("slicer"))

        op_btn_layout.addWidget(btn_cleanup_timecode)
        op_btn_layout.addWidget(btn_cleanup_screenshots)
        op_btn_layout.addWidget(btn_slice_episodes)
        op_btn_layout.addStretch()
        op_layout_inner.addLayout(op_btn_layout)
        
        scroll_layout.addWidget(op_frame)

        # ── Log Frame ─────────────────────────────────────────────────────────
        log_frame = QFrame(self)
        log_frame.setStyleSheet(f"QFrame {{ background-color: {t['bg']}; border-radius: 12px; border: 1px solid {t['border']}; }}")
        log_inner = QVBoxLayout(log_frame)
        log_inner.setContentsMargins(16, 14, 16, 14)
        log_inner.setSpacing(8)
        
        log_header = QHBoxLayout()
        log_title = QLabel("📋 System Log", self)
        log_title.setFont(QFont("Inter", 13, QFont.Weight.Bold))
        log_title.setStyleSheet("border: none;")
        
        btn_clear_log = QPushButton("Clear", self)
        btn_clear_log.setFixedWidth(70)
        btn_clear_log.setProperty("class", "secondary")
        btn_clear_log.setToolTip("Clear the log console history")
        btn_clear_log.clicked.connect(lambda: self.log_console.clear())
        
        log_header.addWidget(log_title)
        log_header.addStretch()
        log_header.addWidget(btn_clear_log)
        log_inner.addLayout(log_header)

        self.log_console = QTextEdit()
        self.log_console.setReadOnly(True)
        self.log_console.setStyleSheet("border: none; min-height: 180px;")
        log_inner.addWidget(self.log_console)
        
        scroll_layout.addWidget(log_frame)
        scroll_layout.addStretch()


    # --- LOGGING & BACKGROUND THREADS ---

    def _on_opacity_changed(self, value):
        """Real-time opacity update from the Settings slider."""
        opacity = value / 100.0
        self.setWindowOpacity(opacity)
        self._save_window_opacity(opacity)
        if hasattr(self, 'opacity_value_label'):
            self.opacity_value_label.setText(f"{value}%")

    def append_log(self, text):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_console.append(f"<span style='color:#5a5a7a'>[{timestamp}]</span> {text}")
        # Cap log buffer at 500 lines to prevent unbounded memory growth
        doc = self.log_console.document()
        if doc.blockCount() > 500:
            cursor = self.log_console.textCursor()
            cursor.movePosition(cursor.MoveOperation.Start)
            cursor.movePosition(cursor.MoveOperation.Down, cursor.MoveMode.KeepAnchor, doc.blockCount() - 500)
            cursor.removeSelectedText()
            cursor.deletePreviousChar()  # remove orphaned newline
        # Auto scroll to bottom
        scrollbar = self.log_console.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def _safe_notify(self, level, title, message, timeout_ms=4000):
        """Non-blocking notification: log + status bar. NEVER opens a modal popup.

        Used in place of QMessageBox.information/warning/critical so the UI thread
        stays free and the user can keep clicking around.
        """
        icon = {'info': 'ℹ️', 'warn': '⚠️', 'error': '❌', 'ok': '✅'}.get(level, 'ℹ️')
        # Log to console
        self.append_log(f"{icon} {title}: {message}")
        # Show in status bar (auto-dismisses, never blocks)
        if hasattr(self, 'status_bar') and self.status_bar is not None:
            self.status_bar.showMessage(f"{icon} {title}: {message}", timeout_ms)

    def _apply_glow_effect(self, widget, enabled, color_hex=None):
        """Toggle a soft accent-colored glow on a widget via QGraphicsDropShadowEffect.

        Cheap and reuses the same shadow effect across refreshes to avoid
        allocating a new effect object on every state change.
        """
        existing = getattr(widget, '_glow_effect', None)
        if not enabled:
            if existing is not None:
                widget.setGraphicsEffect(None)
                widget._glow_effect = None
            return
        # Resolve glow color from theme accent if not supplied
        if color_hex is None:
            try:
                color_hex = self.theme.get('accent', '#a78bfa')
            except Exception:
                color_hex = '#a78bfa'
        
        qc = QColor(color_hex)
        qc.setAlphaF(0.4) # Softer premium glow
        
        if existing is None:
            glow = QGraphicsDropShadowEffect(widget)
            glow.setBlurRadius(28)
            glow.setOffset(0, 4)
            glow.setColor(qc)
            widget.setGraphicsEffect(glow)
            widget._glow_effect = glow
        else:
            existing.setColor(qc)

    def _load_library_cache_deferred(self):
        self.cache_file = os.path.join(LOCAL, 'Vault', 'library_cache.json')
        if os.path.exists(self.cache_file):
            try:
                cached = safe_readfile(self.cache_file)
                if isinstance(cached, list) and len(cached) > 0:
                    self.all_video_files = cached
                    self._build_video_index()
                    self._library_table_dirty = True
                    self._tv_hub_drawn = False
                    self._tv_groups_cache = None
                    self.append_log(f"📦 Loaded {len(self.all_video_files)} videos from cache.")
                elif isinstance(cached, dict):
                    converted = [v for v in cached.values() if isinstance(v, list)]
                    if converted:
                        self.all_video_files = converted
                        self._build_video_index()
                        self._library_table_dirty = True
                        self._tv_hub_drawn = False
                        self._tv_groups_cache = None
                        self.append_log(f"📦 Loaded {len(converted)} videos from legacy cache.")
            except Exception as e:
                self.append_log(f"⚠ Cache load failed: {e!s}")
        self._update_sidebar_stats()
        self._rebuild_folder_list()

    def _update_sidebar_stats(self):
        """Keep the sidebar footer honest — it used to stay at '0 videos' until a scan."""
        if hasattr(self, 'sidebar_stats'):
            self.sidebar_stats.setText(f"📊 {len(self.all_video_files):,} videos indexed")

    def start_background_workers(self):
        if not import_masterlib_success:
            self.append_log("⚠ masterlib unavailable (needs printer_/read_write/thread_process) — using built-in fallbacks.")
        # Defer heavy JSON load until after the event loop starts, ensuring instant paint
        QTimer.singleShot(0, self._load_library_cache_deferred)

        # 0. Thumbnail warmer — keeps screenshot decoding off the GUI thread and
        # turns 1 MP PNG decodes into ~35 KB JPEG decodes.
        self._thumb_refresh_timer = QTimer(self)
        self._thumb_refresh_timer.setSingleShot(True)
        self._thumb_refresh_timer.timeout.connect(self._on_thumbs_settled)

        self.thumb_thread = ThumbWarmerThread(
            all_file_paths.get("Last seen screenshot", os.path.join(LOCAL, "images", "screenshots")),
            VAULT_DIR,
        )
        self.thumb_thread.thumbs_ready.connect(self._on_thumbs_ready)
        self.thumb_thread.start()
        self.threads.append(self.thumb_thread)
        set_thumb_request_hook(self.thumb_thread.request)

        # 0b. Video metadata warmer (resolution / duration), disk-cached
        self.meta_warmer = None
        if playhead_meta is not None:
            playhead_meta.configure(VAULT_DIR)
            self._meta_results = {}
            def _meta_ready(path, info):
                self._meta_results[path] = info
                # Probing runs on a worker thread; hop to the GUI thread before
                # touching widgets, then enrich the cards/tile showing this file.
                QTimer.singleShot(0, lambda p=path: self._apply_meta_result(p))
            self.meta_warmer = playhead_meta.MetaWarmer(
                on_ready=_meta_ready,
                should_stop=lambda: not self.monitor_thread.running if hasattr(self, 'monitor_thread') else False,
            )
            self.meta_warmer.start()

        # 1. Start PotPlayer active window monitor
        self.monitor_thread = PotPlayerMonitorThread()
        self.monitor_thread.log_signal.connect(self.append_log)
        self.monitor_thread.video_updated_signal.connect(self._mark_dashboard_dirty)
        self.monitor_thread.start()
        self.threads.append(self.monitor_thread)

        # 2. Start Library Directory Scanner with a 2-second delay to keep startup instant
        QTimer.singleShot(2000, self.trigger_library_scan)

        # 3. Start Keyboard Gesture controller
        if keyboard:
            self.gesture_thread = KeyboardGestureThread()
            self.gesture_thread.gesture_detected.connect(self.play_next_tv_show_episode)
            self.gesture_thread.start()
            self.threads.append(self.gesture_thread)
            self.append_log("⌨ Gesture listener active (tap Right Ctrl 5x → Next Episode).")
        else:
            self.append_log("⚠ keyboard module missing: gesture controls disabled.")
            
        # 4. Start Advanced BackupWorkerThread
        backup_interval = int(getattr(self, '_settings_data', {}).get('backup_interval_minutes', 60))
        backup_max_count = int(getattr(self, '_settings_data', {}).get('backup_max_count', 15))
        self.backup_thread = BackupWorkerThread(
            interval_minutes=backup_interval,
            max_backups=backup_max_count,
        )
        self.backup_thread.backup_status_signal.connect(self.append_log)
        self.backup_thread.start()
        self.threads.append(self.backup_thread)
        self.append_log(f"🛡 Advanced backup service running ({backup_interval}m interval).")
        
        # 5. Load dashboard on startup (deferred via event loop to allow UI paint)
        QTimer.singleShot(0, self.load_dashboard_cards)

    def _on_thumbs_ready(self, count):
        """A thumbnail landed off-thread. Coalesce bursts into one repaint."""
        self._thumbs_warmed = getattr(self, '_thumbs_warmed', 0) + max(1, int(count))
        self._thumb_refresh_timer.start(350)

    def _on_thumbs_settled(self):
        """Repaint cards with real art once the thumbnail flood has stopped."""
        idx = self.tab_widget.currentIndex()
        if idx == 0:
            self._dashboard_dirty = True
            self.load_dashboard_cards()
        elif idx == 1 and getattr(self, '_tv_view', 'grid') == 'grid':
            self._tv_hub_drawn = False
            self.load_tv_hub()

    def _mark_dashboard_dirty(self):
        """Mark dashboard for refresh without immediately rebuilding."""
        self._dashboard_dirty = True
        self._cached_history = None
        self._cached_timecodes = None
        self._cached_screenshots = None
        # Drop the mtimes memoization so the next refresh sees the writes
        # that just happened in the monitor thread instead of waiting up to 500 ms.
        self._invalidate_db_mtimes()
        # Only refresh if dashboard tab is currently visible
        if self.tab_widget.currentIndex() == 0:
            self.load_dashboard_cards()

    def _debounce(self, attr, callback, delay):
        """Reuse one QTimer per concern instead of allocating one per keystroke."""
        timer = getattr(self, attr, None)
        if timer is None:
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(callback)
            setattr(self, attr, timer)
        timer.start(delay)
        return timer

    def _on_search_changed(self, text):
        """Debounced search — waits 300ms after last keystroke before rebuilding cards."""
        self._debounce('_search_timer', self.load_dashboard_cards, 300)

    def _focus_search(self):
        """Ctrl+F: jump to the dashboard and focus its search box."""
        self.switch_tab(0)
        if hasattr(self, 'dash_search'):
            self.dash_search.setFocus()
            self.dash_search.selectAll()

    def _on_sort_changed(self, index):
        """Rebuild dashboard when sort changes."""
        self._dashboard_dirty = True
        self.load_dashboard_cards()

    def _on_limit_changed(self, value):
        """Debounced update of dashboard item limit."""
        self._debounce('_limit_timer', self._apply_limit_change, 300)

    def _apply_limit_change(self):
        self._dashboard_dirty = True
        self.current_cards_order = []
        self.load_dashboard_cards()

    def _on_thumb_size_changed(self, value):
        """Debounced slider: fast-scale during drag, smooth-scale after release."""
        self._thumb_card_width = value
        img_w = value - 16
        img_h = int(img_w * 9 / 16)

        # --- Instant fast-scale (no disk I/O, just re-scale cached raw pixmap) ---
        for card in list(self.card_widgets.values()) + list(self.tv_card_widgets.values()):
            card.setFixedWidth(value)
            if not hasattr(card, 'img_label'):
                continue
            card.img_label.setFixedSize(img_w, img_h)
            path = getattr(card, 'loaded_thumbnail_path', None)
            if path:
                cache_entry = _raw_pixmap_cache.get(resolve_pixmap_source(path))
                if cache_entry:
                    raw = cache_entry[0]
                    sz = card.img_label.size()
                    fast_px = raw.scaled(sz, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                         Qt.TransformationMode.FastTransformation)
                    card.img_label.setPixmap(fast_px)

        # --- Schedule a smooth-quality re-render after drag settles (300 ms) ---
        if not hasattr(self, '_thumb_smooth_timer'):
            self._thumb_smooth_timer = QTimer()
            self._thumb_smooth_timer.setSingleShot(True)
            self._thumb_smooth_timer.timeout.connect(self._apply_smooth_thumb_resize)
        self._thumb_smooth_timer.start(300)

    def _apply_smooth_thumb_resize(self):
        """High-quality re-scale of all card thumbnails after slider settles."""
        value = self._thumb_card_width
        img_w = value - 16
        img_h = int(img_w * 9 / 16)
        for card in list(self.card_widgets.values()) + list(self.tv_card_widgets.values()):
            if not hasattr(card, 'img_label'):
                continue
            path = getattr(card, 'loaded_thumbnail_path', None)
            if path:
                sz = card.img_label.size()
                px = get_cached_pixmap(path, sz, smooth=True)
                if px:
                    card.img_label.setPixmap(px)

        # Force a grid flow recalculation with the new card size!
        self.current_cards_order = None
        self._dashboard_dirty = True
        self.load_dashboard_cards()

    def _on_tv_sort_changed(self, index):
        """Re-render TV hub with new sort order and persist setting."""
        self._tv_sort_mode = index
        self._save_tv_sort_mode(index)
        self._tv_hub_drawn = False
        self.load_tv_hub()

    def trigger_library_scan(self):
        if getattr(self, 'scanner_thread', None) is not None and self.scanner_thread.isRunning():
            self.append_log("⏳ A library scan is already running - let it finish first.")
            return
        specs = self.get_library_folders()
        locations = []
        for spec in specs:
            try:
                path = libs_vars.resolve_path(spec)
            except Exception:
                path = None
            if path:
                locations.append(path)
        locations = self._clean_library_roots(locations)
        if not locations:
            self.append_log("📁 No library folders configured - add one in Settings → 📁 Video Library Folders.")
            if hasattr(self, 'btn_scan'):
                self.btn_scan.setEnabled(True)
                self.btn_scan.setText("🔄 Scan Directories")
            return
        if hasattr(self, 'btn_scan'):
            self.btn_scan.setEnabled(False)
            self.btn_scan.setText("⏳ Scanning...")
        self.append_log("📁 Scan roots: " + "  ·  ".join(locations))
        self.scanner_thread = LibraryScannerThread(locations)
        self.scanner_thread.log_signal.connect(self.append_log)
        self.scanner_thread.scan_completed.connect(self.on_library_scan_completed)
        self.scanner_thread.start()
        self.threads.append(self.scanner_thread)

    def on_library_scan_completed(self, videos_list):
        self.all_video_files = videos_list
        self._build_video_index()          # O(1) lookup index
        if hasattr(self, 'btn_scan'):
            self.btn_scan.setEnabled(True)
            self.btn_scan.setText("🔄 Scan Directories")
        self._library_table_dirty = True
        self.sidebar_stats.setText(f"📊 {len(videos_list)} videos indexed")

        # If user is currently on the All Videos tab, populate it immediately
        if hasattr(self, 'lib_table') and self.tab_widget.currentIndex() == 2:
            self.populate_library_table(videos_list)
            self._library_table_dirty = False

        # Save to cache
        try:
            safe_write_json(self.cache_file, videos_list)
            self.append_log("💾 Library cache saved.")
        except Exception as e:
            self.append_log(f"⚠ Cache save failed: {e!s}")

        # Refresh Dashboard — deferred so the scan-completed signal returns
        # immediately and the UI thread stays free for the user's next click.
        self._dashboard_dirty = True
        self._tv_hub_drawn = False
        self._tv_groups_cache = None
        QTimer.singleShot(0, self.load_dashboard_cards)
        QTimer.singleShot(0, self.load_tv_hub)
        self._rebuild_folder_list()

    def _build_video_index(self):
        """Build O(1) lookup dictionaries from the video list after a scan or cache load.

        Index layers:
          _video_index_exact  : filename_lower        → path   (exact match)
          _video_index_base   : filename_lower w/o ext → path   (handles missing ext)
          _video_index_clean  : normalized (no ., _, -) → path   (handles formatted titles)
          _video_index_substr : normalized 4-char prefix → [paths] (handles long titles)
        """
        self._video_index_exact = {}
        self._video_index_base  = {}
        self._video_index_clean = {}
        substr = {}
        for item in self.all_video_files:
            if not isinstance(item, (list, tuple)) or len(item) < 5:
                continue
            path = item[FM_PATH]
            filename_lower = item[FM_FILENAME].lower()
            self._video_index_exact[filename_lower] = path
            base, _ = os.path.splitext(filename_lower)
            if base not in self._video_index_base:
                self._video_index_base[base] = path
            # Normalized index — collapse punctuation that varies between
            # history titles and filesystem names. This single index handles
            # most Pass-3 substring scans in O(1).
            clean = ''.join(c for c in base if c.isalnum())
            if clean and clean not in self._video_index_clean:
                self._video_index_clean[clean] = path
            # Prefix index for the rare case that the clean form has no
            # match — we still avoid a full O(N) scan.
            if len(clean) >= 8:
                key4 = clean[:8]
                substr.setdefault(key4, []).append(path)
        self._video_index_substr = substr
        # filename_lower -> (path, size_mb) so the dense detail line never stats
        self._video_meta_index = {}
        for item in self.all_video_files:
            if isinstance(item, (list, tuple)) and len(item) > FM_SIZE:
                self._video_meta_index[str(item[FM_FILENAME]).lower()] = (item[FM_PATH], item[FM_SIZE])
        # Invalidate the find_local_video_path memo cache whenever the index is rebuilt.
        if not hasattr(self, '_path_lookup_cache'):
            self._path_lookup_cache = {}
        else:
            self._path_lookup_cache.clear()

    def create_list_row_widget(self, clean_title, formatted_name):
        row = playhead_widgets.ListRow(self)
        row.title_lbl.setText(pretty_display_name(formatted_name))
        row.title_lbl.setToolTip(clean_title)
        row.btn_play.clicked.connect(lambda: self.play_card_video(clean_title))
        row.btn_folder.clicked.connect(lambda: self.explore_card_folder(clean_title))
        row.btn_info.clicked.connect(lambda: self.show_video_details(clean_title))
        row.btn_delete.clicked.connect(lambda: self.delete_card_video(clean_title))
        return row

    def update_list_row_widget(self, row_frame, clean_title, is_fav, progress_pct, watch_details):
        acc = self.theme['accent']
        row_frame.set_favourite(is_fav, acc)
        row_frame.prog_lbl.setText(watch_details)
        row_frame.pbar.setValue(progress_pct)
        if getattr(row_frame, 'video_path', None) is None:
            row_frame.video_path = self._video_path_and_size(clean_title)[0] or ""

        if row_frame.property("fav") != is_fav:
            row_frame.setProperty("fav", is_fav)
            row_frame.style().unpolish(row_frame)
            row_frame.style().polish(row_frame)

        # Rows gained a thumbnail in the revamp; resolve it the same way cards do.
        if getattr(row_frame, 'loaded_thumb_path', None) is None:
            shots = getattr(self, '_cached_screenshots_db', None) or {}
            path = shots.get(clean_title) or shots.get(video_name_formatter(clean_title)) or ""
            resolved = resolve_screenshot_path(path)
            if resolved and os.path.exists(resolved):
                pixmap = get_cached_pixmap(resolved, row_frame.img_label.size())
                if pixmap:
                    row_frame.img_label.set_image(pixmap)
                    row_frame.loaded_thumb_path = resolved

    # --- DASHBOARD CARD RENDERING ---

    def create_card_widget(self, clean_title, formatted_name, width=None):
        card = playhead_widgets.VideoCard(width or getattr(self, '_thumb_card_width', 240), self)
        card.name_label.setText(pretty_display_name(formatted_name))
        card.name_label.setToolTip(clean_title)
        card.btn_play.clicked.connect(lambda: self.play_card_video(clean_title))
        card.btn_fav.clicked.connect(lambda: self.toggle_card_favorite(clean_title))
        card.btn_folder.clicked.connect(lambda: self.explore_card_folder(clean_title))
        card.btn_info.clicked.connect(lambda: self.show_video_details(clean_title))
        card.btn_delete.clicked.connect(lambda: self.delete_card_video(clean_title))
        if playhead_theme is not None and hasattr(card, 'set_scrim_color'):
            card.set_scrim_color(playhead_theme.card_surface(self.theme, getattr(self, 'acrylic_enabled', False)))
        return card

    def update_card_widget(self, card, clean_title, is_fav, screenshot_path, progress_pct, watch_details):
        t = self.theme
        acc = t['accent']

        # Favourite state: star glyph + accent edge, applied via a dynamic
        # property so the design-system QSS stays in charge of everything else.
        card.btn_fav.setText("★" if is_fav else "☆")
        card.btn_fav.setStyleSheet(
            f"QPushButton#CardActionBtn{{color:#ffffff;"
            f" border:1px solid {'#ffffff' if is_fav else 'rgba(255,255,255,0.28)'};"
            f" border-top:1px solid {'#ffffff' if is_fav else 'rgba(255,255,255,0.75)'};"
            f" border-radius:6px;"
            f" background:qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {t['accent_hover'] if is_fav else 'rgba(255,255,255,0.18)'}, stop:1 {acc if is_fav else 'rgba(255,255,255,0.08)'});"
            f" font-size:11.5px; font-weight:700; padding:0;}}"
            f"QPushButton#CardActionBtn:hover{{background:{t['accent_hover'] if is_fav else 'rgba(255,255,255,0.38)'};"
            f" color:#ffffff; border-color:#ffffff;}}"
        )
        if card.property("fav") != is_fav:
            card.setProperty("fav", is_fav)
            card.style().unpolish(card)
            card.style().polish(card)

        loaded_path = getattr(card, 'loaded_thumbnail_path', None)
        loaded_mtime = getattr(card, 'loaded_thumbnail_mtime', 0)
        resolved_path = resolve_screenshot_path(screenshot_path)

        if resolved_path and os.path.exists(resolved_path):
            try:
                current_mtime = os.path.getmtime(resolved_path)
            except OSError:
                current_mtime = 0
            if loaded_path != resolved_path or loaded_mtime != current_mtime:
                pixmap = get_cached_pixmap(resolved_path, card.img_label.size())
                if pixmap:
                    card.img_label.set_image(pixmap)
                    card.loaded_thumbnail_path = resolved_path
                    card.loaded_thumbnail_mtime = current_mtime
        elif loaded_path is not None:
            card.img_label.set_image(None)
            card.loaded_thumbnail_path = None

        card.set_progress(progress_pct)
        card.set_meta_text(watch_details)
        # Remember which file this card represents so a late metadata probe can
        # find it again and fill in the real duration without a full rebuild.
        if getattr(card, 'video_path', None) is None:
            card.video_path = self._video_path_and_size(clean_title)[0] or ""

        # Optional dense line: resolution · duration · size · remaining
        if getattr(self, '_show_details', False):
            bits = self._detail_bits(clean_title)
            card.detail_label.setText("  ·  ".join(bits) if bits else "")
            # Always reserved in this mode: hiding it on a card without metadata
            # would make that card 15 px shorter than its neighbours.
            card.detail_label.show()
        else:
            card.detail_label.hide()
        card._lock_height()

    def play_card_video(self, title):
        path = self.find_local_video_path(title)
        self.play_video(path, title)

    def toggle_card_favorite(self, title):
        self._toggle_favorite(title)

    def explore_card_folder(self, title):
        path = self.find_local_video_path(title)
        self.open_containing_folder(path)

    def delete_card_video(self, title):
        path = self.find_local_video_path(title)

        # Defer the modal confirmation so the click handler returns instantly.
        # The actual delete + UI rebuild runs on the next event-loop tick.
        def _confirm_and_delete():
            reply = QMessageBox.question(
                self,
                "Confirm Record Deletion",
                f"Are you sure you want to remove this video from your history records?\n\n{title}\n\n"
                f"The physical file will NOT be deleted. It will be logged in trash records.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
            self._do_delete_card_video(title, path)

        QTimer.singleShot(0, _confirm_and_delete)

    def _do_delete_card_video(self, title, path):
        """Perform the actual deletion work for delete_card_video (deferred to UI idle)."""
        try:
            # 1. Remove from history record (videos.json)
            video_dir = all_file_paths["Video Window Capture"]
            if os.path.exists(video_dir):
                history_data = safe_readfile(video_dir)
                if isinstance(history_data, dict):
                    new_values = []
                    for k in sorted(history_data.keys(), key=lambda x: int(x) if x.isdigit() else 9999):
                        val = history_data[k]
                        if isinstance(val, str):
                            if val != title and val != title + " - PotPlayer":
                                new_values.append(val)
                        elif isinstance(val, list):
                            new_list = [v for v in val if v != title and v != title + " - PotPlayer"]
                            if new_list:
                                new_values.append(new_list)
                    history_data = {str(i): v for i, v in enumerate(new_values)}
                    safe_write_json(video_dir, history_data)
                    self._last_db_mtimes = (0, 0, 0) # Force DB reload
                elif isinstance(history_data, list):
                    new_values = []
                    for val in history_data:
                        if isinstance(val, str):
                            if val != title and val != title + " - PotPlayer":
                                new_values.append(val)
                        elif isinstance(val, list):
                            new_list = [v for v in val if v != title and v != title + " - PotPlayer"]
                            if new_list:
                                new_values.append(new_list)
                    safe_write_json(video_dir, new_values)
                    self._last_db_mtimes = (0, 0, 0) # Force DB reload

            # 2. Log in trash_video_files.json
            trash_file = all_file_paths.get("Trash", os.path.join(LOCAL, 'Vault', 'trash_video_files.json'))
            if os.path.exists(trash_file):
                trash_data = safe_readfile(trash_file)
                if not isinstance(trash_data, dict):
                    trash_data = {}
            else:
                trash_data = {}

            # Use current timestamp as key, and [title] as value
            timestamp_key = str(datetime.now())
            trash_data[timestamp_key] = [title]
            safe_write_json(trash_file, trash_data)

            # 3. Update internal index
            if title.lower() in self._video_index_exact:
                del self._video_index_exact[title.lower()]

            # 4. Remove from all_video_files
            self.all_video_files = [f for f in self.all_video_files if f[0] != path]

            # 5. Remove from favorites if it is there
            if self.favorites.is_favorite(title):
                self.favorites.toggle(title)

            # 6. Trigger refresh — deferred to next tick so the dialog dismisses cleanly first.
            self._dashboard_dirty = True
            self._library_table_dirty = True
            QTimer.singleShot(0, self.load_dashboard_cards)

            if self.tab_widget.currentIndex() == 1:
                self.current_tv_order = []
                self._tv_hub_drawn = False
                self._tv_groups_cache = None
                QTimer.singleShot(0, self.load_tv_hub)

            self.append_log(f"🗑 Removed record: '{title}'. Physical file kept safe.")

        except Exception as e:
            self._safe_notify('error', 'Error', f"Failed to remove record: {e!s}")

    def _calc_max_columns(self, container_width: int) -> int:
        """Calculate maximum number of columns that fit in the given container width.
        Uses the dynamic card width self._thumb_card_width (or default 240) and CARD_SPACING.
        Guarantees at least one column.
        """
        if container_width < 300:
            # Fallback for hidden tabs reporting default QWidget sizes (100px)
            container_width = self.width() - 240
            
        if container_width <= 0:
            return 1
        card_w = getattr(self, '_thumb_card_width', 240)
        max_cols = max(1, (container_width + CARD_SPACING) // (card_w + CARD_SPACING))
        return max_cols

    def load_dashboard_cards(self):
        search_query = self.dash_search.text().lower().strip()
        sort_mode = self.dash_sort.currentIndex() if hasattr(self, 'dash_sort') else 0
        view_mode = getattr(self, '_dash_view', 'grid')

        dash_limit = self.dash_limit_spin.value() if hasattr(self, 'dash_limit_spin') else 30
        m1, m2, m3 = self._get_db_mtimes()
        changed = (
            self._dashboard_dirty or
            m1 != self._last_db_mtimes[0] or
            m2 != self._last_db_mtimes[1] or
            m3 != self._last_db_mtimes[2] or
            search_query != getattr(self, '_last_dash_search', None) or
            sort_mode != getattr(self, '_last_dash_sort', None) or
            view_mode != getattr(self, '_last_dash_view', None) or
            dash_limit != getattr(self, '_last_dash_limit', None)
        )
        if not changed:
            return

        video_dir = all_file_paths["Video Window Capture"]
        # Read all three JSON files in one lock acquisition.
        any_stale = (
            self._cached_history_db is None or m1 != self._last_db_mtimes[0] or
            self._cached_timecodes_db is None or m2 != self._last_db_mtimes[1] or
            self._cached_screenshots_db is None or m3 != self._last_db_mtimes[2]
        )
        if any_stale:
            try:
                history_db, timecodes_db, screenshots_db = safe_read_many(
                    video_dir,
                    all_file_paths["Video timecode logs"],
                    all_file_paths["Last seen screenshot video names"],
                )
                self._cached_history_db    = history_db if isinstance(history_db,    (dict, list)) else {}
                self._cached_timecodes_db  = timecodes_db if isinstance(timecodes_db,  dict) else {}
                self._cached_screenshots_db = screenshots_db if isinstance(screenshots_db, dict) else {}
            except Exception:
                self._cached_history_db    = self._cached_history_db    or {}
                self._cached_timecodes_db  = self._cached_timecodes_db  or {}
                self._cached_screenshots_db = self._cached_screenshots_db or {}

        self._last_db_mtimes = (m1, m2, m3)
        self._last_dash_search = search_query
        self._last_dash_sort = sort_mode
        self._last_dash_view = view_mode
        self._last_dash_limit = dash_limit

        history_db = self._cached_history_db
        timecodes = self._cached_timecodes_db
        screenshots = self._cached_screenshots_db

        history_list = []
        if isinstance(history_db, dict):
            sorted_keys = sorted(history_db.keys(), key=lambda x: int(x) if x.isdigit() else 9999)
            history_list = [history_db[k] for k in sorted_keys]
        elif isinstance(history_db, list):
            history_list = history_db
            
        history_list = history_list[::-1]

        if sort_mode == 1:
            history_list = history_list[::-1]
        elif sort_mode == 2:
            def get_progress(title):
                clean = title[:-12] if title.endswith("- PotPlayer") else title
                clean = video_name_formatter(clean)
                if timecodes.get(clean):
                    tc = timecodes[clean][-1]
                    if len(tc) >= 3 and tc[0] > 0:
                        return tc[1] / tc[0]
                return 0
            history_list.sort(key=get_progress, reverse=True)
        elif sort_mode == 3:
            def fav_sort_key(title):
                clean = title[:-12] if title.endswith("- PotPlayer") else title
                clean = video_name_formatter(clean)
                return (0 if self.favorites.is_favorite(clean) else 1)
            history_list.sort(key=fav_sort_key)

        target_items = []
        dash_limit = self.dash_limit_spin.value() if hasattr(self, 'dash_limit_spin') else 30
        for full_window_title in history_list:
            clean_title = full_window_title[:-12] if full_window_title.endswith("- PotPlayer") else full_window_title
            formatted_name = video_name_formatter(clean_title)

            if search_query and search_query not in formatted_name.lower() and search_query not in clean_title.lower():
                continue

            if self._hide_completed:
                tc = timecodes.get(clean_title)
                if tc and len(tc[-1]) >= 3 and tc[-1][0] > 0 and (tc[-1][1] / tc[-1][0]) >= 0.95:
                    continue

            target_items.append((clean_title, formatted_name))
            if len(target_items) >= dash_limit:
                break

        target_titles = [item[0] for item in target_items]
        row, col = 0, 0

        def _progress_data(clean_title):
            return self._progress_data_for(clean_title)

        # ── Hero band: most recent watch (hidden while searching) ──
        if self.hero is not None:
            if target_items and not search_query:
                hero_title, _hero_name = target_items[0]
                hero_pct, hero_details = _progress_data(hero_title)

                hero_chip = ""
                try:
                    idx = tv_series_index(hero_title)
                    if idx and len(idx) >= 4 and idx[2] and idx[3]:
                        hero_chip = f"S{idx[2]} · E{idx[3]}"
                except Exception:
                    hero_chip = ""

                self.hero.set_entry(hero_title, hero_details, hero_pct, hero_chip,
                                    display=pretty_display_name(hero_title))

                # Cinematic backdrop from the real screenshot (thumb, never the
                # 1 MP original) so the banner reads as "your actual content".
                shots = getattr(self, '_cached_screenshots_db', None) or {}
                shot = shots.get(hero_title) or shots.get(video_name_formatter(hero_title)) or ""
                resolved = resolve_screenshot_path(shot)
                if resolved:
                    src = resolved
                    if playhead_thumbs is not None:
                        src = playhead_thumbs.thumb_if_fresh(resolved, VAULT_DIR) or resolved
                    if src != getattr(self, '_hero_backdrop_path', None):
                        self._hero_backdrop_path = src
                        self.hero.set_backdrop(src)
                self.hero.show()
            else:
                self.hero.hide()

        # ── LIST VIEW ─────────────────────────────────────────────────────────────
        if view_mode == 'list':
            if hasattr(self, 'current_cards_order') and self.current_cards_order == target_titles:
                for clean_title, formatted_name in target_items:
                    row_frame = self.list_row_widgets.get(clean_title)
                    if row_frame:
                        progress_pct, watch_details = _progress_data(clean_title)
                        is_fav = self.favorites.is_favorite(clean_title)
                        self.update_list_row_widget(row_frame, clean_title, is_fav, progress_pct, watch_details)
                self.dash_count_label.setText(f"{len(target_items)} videos")
                return

            for i in reversed(range(self.dash_list_vbox.count())):
                widget = self.dash_list_vbox.itemAt(i).widget()
                if widget is not None:
                    self.dash_list_vbox.removeWidget(widget)
                    widget.hide()

            for clean_title, formatted_name in target_items:
                row_frame = self.list_row_widgets.get(clean_title)
                if not row_frame:
                    row_frame = self.create_list_row_widget(clean_title, formatted_name)
                    self.list_row_widgets[clean_title] = row_frame

                is_fav = self.favorites.is_favorite(clean_title)
                progress_pct, watch_details = _progress_data(clean_title)
                self.update_list_row_widget(row_frame, clean_title, is_fav, progress_pct, watch_details)
                
                row_frame.show()
                self.dash_list_vbox.insertWidget(self.dash_list_vbox.count() - 1, row_frame)

            self.current_cards_order = target_titles
            self.dash_count_label.setText(f"{len(target_items)} videos")
            return

        # ── GRID VIEW ───────────────────────────────────────────────────────────
        # In-place update if list order hasn't changed
        if hasattr(self, 'current_cards_order') and self.current_cards_order == target_titles:
            for clean_title, formatted_name in target_items:
                card = self.card_widgets.get(clean_title)
                if card:
                    progress_pct, watch_details = _progress_data(clean_title)
                    is_fav = self.favorites.is_favorite(clean_title)
                    screenshot_path = screenshots.get(clean_title, "")
                    self.update_card_widget(card, clean_title, is_fav, screenshot_path, progress_pct, watch_details)
            self.dash_count_label.setText(f"{len(target_items)} videos")
            return

        # Reposition items in grid if order has changed
        self.grid_container.setUpdatesEnabled(False)
        for i in reversed(range(self.grid_layout.count())):
            widget = self.grid_layout.itemAt(i).widget()
            if widget is not None:
                self.grid_layout.removeWidget(widget)
                widget.hide()

        max_cols = self._cols_override or self._calc_max_columns(self.grid_container.width())

        # Cards fill the row edge-to-edge. Deriving the width from the column
        # count removes the uneven gutters that a fixed card width leaves on
        # the right-hand side of a wide window.
        base_w = getattr(self, '_thumb_card_width', 240)
        spacing = self.grid_layout.horizontalSpacing() if hasattr(self.grid_layout, 'horizontalSpacing') else 14
        margins = self.grid_layout.contentsMargins()
        avail = self.grid_container.width() - margins.left() - margins.right()
        if max_cols > 1:
            card_w = max(base_w, int((avail - (max_cols - 1) * spacing) / max_cols))
        else:
            card_w = max(base_w, avail)

        for clean_title, formatted_name in target_items:
            card = self.card_widgets.get(clean_title)
            if not card:
                card = self.create_card_widget(clean_title, formatted_name, width=card_w)
                self.card_widgets[clean_title] = card
            elif card.width() != card_w:
                card.setFixedWidth(card_w)

            progress_pct, watch_details = _progress_data(clean_title)
            is_fav = self.favorites.is_favorite(clean_title)
            screenshot_path = screenshots.get(clean_title, "")
            self.update_card_widget(card, clean_title, is_fav, screenshot_path, progress_pct, watch_details)
            
            card.show()
            self.grid_layout.addWidget(card, row, col)
            
            col += 1
            if col >= max_cols:
                col = 0
                row += 1

        self.current_cards_order = target_titles
        self.dash_count_label.setText(f"{len(target_items)} videos")
        self.grid_layout.setRowStretch(row + 1, 1)
        self._dashboard_dirty = False
        self.grid_container.setUpdatesEnabled(True)

    def _toggle_favorite(self, title):
        """Toggle favorite for a video title or TV series name and refresh relevant views.

        The data write is fast (in-memory set + small JSON) but the UI rebuild
        (load_dashboard_cards / load_tv_hub) reads multiple JSON files synchronously
        and can briefly block the UI thread for large libraries. Defer the rebuild
        to the next event-loop tick so the click handler returns instantly.
        """
        self.favorites.toggle(title)
        if not hasattr(self, 'tab_widget'):
            return
        current_idx = self.tab_widget.currentIndex()
        if current_idx == 0:
            QTimer.singleShot(0, self.load_dashboard_cards)
        elif current_idx == 1:
            self.current_tv_order = []
            self._tv_hub_drawn = False
            self._tv_groups_cache = None
            QTimer.singleShot(0, self.load_tv_hub)
        else:
            # Off-screen toggle: still mark dirty so a later switch picks it up.
            self._dashboard_dirty = True
            self.current_tv_order = []
            self._tv_hub_drawn = False
            self._tv_groups_cache = None

    def paste_custom_poster_from_clipboard(self, series_name: str):
        clipboard = QApplication.clipboard()
        if clipboard is None:
            return False
        mime = clipboard.mimeData()
        image = None

        if mime and mime.hasImage():
            qimg = clipboard.image()
            if not qimg.isNull():
                image = qimg

        if image is None and mime and mime.hasUrls():
            for u in mime.urls():
                if u.isLocalFile():
                    local_f = u.toLocalFile()
                    if os.path.exists(local_f):
                        loaded = QImage(local_f)
                        if not loaded.isNull():
                            image = loaded
                            break
                else:
                    url_str = u.toString()
                    if url_str.startswith(('http://', 'https://')):
                        image = self._download_image_url(url_str)
                        if image and not image.isNull():
                            break

        if image is None and mime and mime.hasText():
            text = mime.text().strip()
            if (text.startswith('"') and text.endswith('"')) or (text.startswith("'") and text.endswith("'")):
                text = text[1:-1].strip()
            if text.startswith(('http://', 'https://')):
                image = self._download_image_url(text)
            elif os.path.exists(text) and os.path.isfile(text):
                loaded = QImage(text)
                if not loaded.isNull():
                    image = loaded

        if image is not None and not image.isNull():
            filepath = save_custom_tv_poster(series_name, image)
            _pixmap_cache.clear()
            _raw_pixmap_cache.clear()

            # Real-time update live card widgets in place immediately
            pix = QPixmap.fromImage(image)
            if hasattr(self, 'tv_list_row_widgets'):
                card = self.tv_list_row_widgets.get(series_name)
                if card is not None:
                    card._custom_pixmap = pix
                    card._show_custom = True
                    card._apply_poster()
                    card.loaded_thumbnail_path = filepath
                    try:
                        card.loaded_thumbnail_mtime = os.path.getmtime(filepath)
                    except OSError:
                        card.loaded_thumbnail_mtime = 0
                    card.update()

            if hasattr(self, 'tv_card_widgets'):
                grid_card = self.tv_card_widgets.get(series_name)
                if grid_card is not None and hasattr(grid_card, 'img_label') and grid_card.img_label is not None:
                    grid_card.img_label.setPixmap(pix.scaled(
                        grid_card.img_label.size(),
                        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                        Qt.TransformationMode.SmoothTransformation
                    ))
                    grid_card.img_label.setText("")
                    grid_card.loaded_thumbnail_path = filepath

            self._safe_notify('ok', 'Custom Thumbnail Saved', f"Updated thumbnail for '{series_name}'")
            return True
        else:
            self._safe_notify('warn', 'No Image in Clipboard', 'Please copy an image or image URL from your browser and try again.')
            return False

    def prompt_custom_poster_url(self, series_name: str):
        url, ok = QInputDialog.getText(
            self,
            "Custom Poster URL",
            f"Enter image URL for '{series_name}':"
        )
        if ok and url.strip():
            image = self._download_image_url(url.strip())
            if image and not image.isNull():
                filepath = save_custom_tv_poster(series_name, image)
                _pixmap_cache.clear()
                _raw_pixmap_cache.clear()

                pix = QPixmap.fromImage(image)
                if hasattr(self, 'tv_list_row_widgets'):
                    card = self.tv_list_row_widgets.get(series_name)
                    if card is not None:
                        card._custom_pixmap = pix
                        card._show_custom = True
                        card._apply_poster()
                        card.loaded_thumbnail_path = filepath
                        try:
                            card.loaded_thumbnail_mtime = os.path.getmtime(filepath)
                        except OSError:
                            card.loaded_thumbnail_mtime = 0
                        card.update()

                if hasattr(self, 'tv_card_widgets'):
                    grid_card = self.tv_card_widgets.get(series_name)
                    if grid_card is not None and hasattr(grid_card, 'img_label') and grid_card.img_label is not None:
                        grid_card.img_label.setPixmap(pix.scaled(
                            grid_card.img_label.size(),
                            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                            Qt.TransformationMode.SmoothTransformation
                        ))
                        grid_card.img_label.setText("")
                        grid_card.loaded_thumbnail_path = filepath

                self._safe_notify('ok', 'Custom Thumbnail Saved', f"Updated thumbnail for '{series_name}'")
            else:
                self._safe_notify('error', 'Download Failed', f"Could not load image from '{url.strip()}'")

    def toggle_tv_poster(self, series_name: str):
        """Flip a TV card between its episode thumbnail and the pasted cover."""
        card = None
        if hasattr(self, 'tv_list_row_widgets'):
            card = self.tv_list_row_widgets.get(series_name)
        if card is None:
            self._safe_notify('warn', 'Nothing to Switch',
                              f"No card loaded for '{series_name}' yet.")
            return False
        if card.toggle_poster():
            which = 'cover' if getattr(card, '_show_custom', False) else 'episode thumbnail'
            self._safe_notify('ok', 'Cover Switched', f"Showing {which} for '{series_name}'")
            return True
        self._safe_notify('warn', 'Nothing to Switch',
                          'Paste a custom cover first, and make sure an episode thumbnail exists.')
        return False

    def reset_custom_poster(self, series_name: str):
        remove_custom_tv_poster(series_name)
        _pixmap_cache.clear()
        _raw_pixmap_cache.clear()
        self._safe_notify('ok', 'Poster Reset', f"Reset '{series_name}' to default episode thumbnail")
        self.current_tv_order = []
        self._tv_hub_drawn = False
        self.load_tv_hub()

    def _download_image_url(self, url: str) -> QImage | None:
        try:
            req = urllib.request.Request(
                url,
                headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
            )
            with urllib.request.urlopen(req, timeout=8) as response:
                data = response.read()
                img = QImage()
                if img.loadFromData(data):
                    return img
        except Exception as e:
            print(f"Failed to download image from URL {url}: {e}")
        return None

    def _on_tv_star_clicked(self, series_name: str, card=None):
        self._toggle_favorite(series_name)

    def _on_lib_search_changed(self, text):
        if self._search_timer:
            self._search_timer.stop()
        self._search_timer = QTimer()
        self._search_timer.setSingleShot(True)
        self._search_timer.timeout.connect(self.filter_library_table)
        self._search_timer.start(300)

    def find_local_video_path(self, clean_filename):
        """
        Match a clean filename (window title without ' - PotPlayer') against
        the indexed video library. Most lookups are now O(1) via the
        normalized (_video_index_clean) index plus a memoization cache.

        Returns the first matching path, or "" if nothing matches.
        """
        if not clean_filename:
            return ""

        clean_lower = clean_filename.lower().strip()
        # Memoize: history titles are looked up many times (e.g. per TV
        # series card). This collapses the work to a single dict access.
        cache = getattr(self, '_path_lookup_cache', None)
        if cache is not None and clean_lower in cache:
            return cache[clean_lower]

        clean_base, clean_ext = os.path.splitext(clean_lower)

        # Pass 1: O(1) exact original filename match
        hit = self._video_index_exact.get(clean_lower)
        if hit:
            if cache is not None: cache[clean_lower] = hit
            return hit

        # Pass 2: O(1) base name exact match (handles missing extensions)
        if not clean_ext:
            hit = self._video_index_base.get(clean_base)
            if hit:
                if cache is not None: cache[clean_lower] = hit
                return hit

        # Pass 3: O(1) normalized index — collapses ., _, -, ' '.
        # This handles formatted history titles like "Show.Name.S01E02"
        # matching filesystem files like "Show Name - S01E02.mkv".
        norm_query = ''.join(c for c in clean_base if c.isalnum())
        if norm_query:
            hit = self._video_index_clean.get(norm_query)
            if hit:
                if cache is not None: cache[clean_lower] = hit
                return hit

        # Pass 4: O(K) prefix-bucket scan (K = files with same 8-char prefix).
        # Still avoids the full O(N) walk in 99.9% of cases.
        substr_index = getattr(self, '_video_index_substr', None)
        if substr_index and len(norm_query) >= 8:
            bucket = substr_index.get(norm_query[:8], [])
            for path in bucket:
                if norm_query in path.lower().replace('.', '').replace('_', '').replace('-', '').replace(' ', ''):
                    if cache is not None: cache[clean_lower] = path
                    return path

        # Pass 5: rare fallback — full O(N) walk with normalized comparison.
        for item in self.all_video_files:
            if not isinstance(item, (list, tuple)) or len(item) < 5:
                continue
            item_path = item[FM_PATH]
            item_filename = item[FM_FILENAME].lower()
            item_base, _ = os.path.splitext(item_filename)
            item_norm = ''.join(c for c in item_base if c.isalnum())
            if not item_norm:
                continue
            if norm_query and (norm_query in item_norm or item_norm in norm_query):
                if cache is not None: cache[clean_lower] = item_path
                return item_path
            if clean_lower in str(item_path).lower() or item_filename in clean_lower:
                if cache is not None: cache[clean_lower] = item_path
                return item_path

        if cache is not None: cache[clean_lower] = ""
        return ""

    def play_video(self, file_path, filename):
        # Normalize file path if present
        if file_path:
            file_path = os.path.normpath(file_path)

        if not file_path or not os.path.exists(file_path):
            # Non-blocking: log + status bar instead of modal popup.
            # Defer the manual-locator dialog via QTimer so the click handler
            # returns instantly and the UI thread stays responsive.
            self._safe_notify(
                'warn',
                'File Not Found',
                f"{filename} — opening file picker..."
            )
            self.append_log(f"⚠ File not found: {filename}. Click 'Locate Missing' in the log to relocate it.")

            def _show_locate_dialog():
                reply = QMessageBox.question(
                    self,
                    "File Not Found",
                    f"Could not find the file for:\n\n'{filename}'\n\nWould you like to locate it manually?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply != QMessageBox.StandardButton.Yes:
                    return
                file_filter = "Video Files (*.mp4 *.mkv *.avi *.ts *.webm *.flv *.mov *.wmv *.mpg *.mpeg *.3gp *.vob);;All Files (*)"
                selected_file, _ = QFileDialog.getOpenFileName(self, "Locate Video File", "", file_filter)
                if selected_file:
                    new_path = os.path.normpath(selected_file)
                    self.append_log(f"📎 Manual path: {new_path}")
                    try:
                        os.startfile(new_path)
                        self.status_bar.showMessage(f"Now Playing: {os.path.basename(new_path)}", 5000)
                    except Exception as e:
                        self._safe_notify('error', 'Playback Error', f"{new_path}: {e!s}")
            QTimer.singleShot(0, _show_locate_dialog)
            return

        try:
            self.append_log(f"▶ Playing: {os.path.basename(file_path)}")
            os.startfile(file_path)
            self.status_bar.showMessage(f"Now Playing: {os.path.basename(file_path)}", 5000)
        except Exception as e:
            self._safe_notify('error', 'Playback Error', f"{file_path}: {e!s}")

    def open_containing_folder(self, file_path):
        if not file_path or not os.path.exists(file_path):
            self._safe_notify('warn', 'Directory Error', f"Path could not be resolved: {file_path}")
            return

        try:
            folder = os.path.dirname(file_path)
            self.append_log(f"📂 Opening: {folder}")
            os.startfile(folder)
        except Exception as e:
            self._safe_notify('error', 'Error', f"Error opening directory: {e!s}")

    # --- ALL VIDEOS TABLE POPULATION ---

    def populate_library_table(self, videos_list):
        self.lib_table.setRowCount(0)
        self.lib_table.setSortingEnabled(False)
        self.lib_table.setRowCount(len(videos_list))
        
        for idx, item in enumerate(videos_list):
            if not isinstance(item, (list, tuple)) or len(item) < 5:
                continue
            
            name_item = QTableWidgetItem(str(item[FM_FILENAME]))
            name_item.setToolTip(str(item[FM_PATH]))
            self.lib_table.setItem(idx, 0, name_item)
            
            size_val = item[FM_SIZE]
            size_text = format_size_mb(size_val) if isinstance(size_val, (int, float)) else str(size_val)
            self.lib_table.setItem(idx, 1, QTableWidgetItem(size_text))
            
            self.lib_table.setItem(idx, 2, QTableWidgetItem(str(item[FM_DIR])))
            
            # Compact 2-button action widget (fits 76px column)
            action_widget = QWidget(self)
            action_layout = QHBoxLayout(action_widget)
            action_layout.setContentsMargins(2, 1, 2, 1)
            action_layout.setSpacing(2)
            
            btn_tbl_play = QPushButton("▶", self)
            btn_tbl_play.setFixedSize(28, 22)
            btn_tbl_play.setStyleSheet("padding: 0px;")
            btn_tbl_play.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_tbl_play.setToolTip(f"Play: {item[FM_FILENAME]}")
            btn_tbl_play.clicked.connect(
                lambda checked, p=item[FM_PATH], f=item[FM_FILENAME]: self.play_video(p, f)
            )
            
            btn_tbl_folder = QPushButton("📁", self)
            btn_tbl_folder.setFixedSize(28, 22)
            btn_tbl_folder.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_tbl_folder.setProperty("class", "secondary")
            btn_tbl_folder.setToolTip(f"Open folder: {item[FM_DIR]}")
            btn_tbl_folder.clicked.connect(
                lambda checked, p=item[FM_PATH]: self.open_containing_folder(p)
            )
            
            action_layout.addWidget(btn_tbl_play)
            action_layout.addWidget(btn_tbl_folder)
            
            self.lib_table.setCellWidget(idx, 3, action_widget)
        
        self.lib_table.setSortingEnabled(True)
        self.lib_count_label.setText(f"{len(videos_list)} files")

    def filter_library_table(self):
        query = self.lib_search.text().lower()
        self.lib_table.setUpdatesEnabled(False)
        for row in range(self.lib_table.rowCount()):
            name_item = self.lib_table.item(row, 0)
            if name_item:
                match = query in name_item.text().lower()
                self.lib_table.setRowHidden(row, not match)
        self.lib_table.setUpdatesEnabled(True)

    # --- TV HUB & SEQUENTIAL AUTOPLAY ---

    def load_tv_hub(self):
        m1, m2, m3 = self._get_db_mtimes()
        tv_sort = getattr(self, '_tv_sort_mode', 0)
        changed = (
            not getattr(self, '_tv_hub_drawn', False) or
            self._tv_groups_cache is None or
            m1 != self._last_db_mtimes[0] or
            m2 != self._last_db_mtimes[1] or
            tv_sort != getattr(self, '_last_tv_sort', -1)
        )
        if not changed:
            return

        if not getattr(self, 'all_video_files', None):
            self._load_library_cache_deferred()

        video_dir = all_file_paths["Video Window Capture"]
        # Read all three JSON files under a single lock acquisition when any
        # cache is stale — avoids three sequential lock-release cycles and
        # also dedupes the case where multiple files become stale at once.
        any_stale = (
            self._cached_history_db is None or m1 != self._last_db_mtimes[0] or
            self._cached_timecodes_db is None or m2 != self._last_db_mtimes[1] or
            self._cached_screenshots_db is None or m3 != self._last_db_mtimes[2]
        )
        if any_stale:
            try:
                history_db, timecodes_db, screenshots_db = safe_read_many(
                    video_dir,
                    all_file_paths["Video timecode logs"],
                    all_file_paths["Last seen screenshot video names"],
                )
                self._cached_history_db    = history_db if isinstance(history_db,    (dict, list)) else {}
                self._cached_timecodes_db  = timecodes_db if isinstance(timecodes_db,  dict) else {}
                self._cached_screenshots_db = screenshots_db if isinstance(screenshots_db, dict) else {}
            except Exception:
                self._cached_history_db    = self._cached_history_db    or {}
                self._cached_timecodes_db  = self._cached_timecodes_db  or {}
                self._cached_screenshots_db = self._cached_screenshots_db or {}

        self._last_db_mtimes = (m1, m2, m3)
        self._last_tv_sort = tv_sort

        history_db = self._cached_history_db
        timecodes = self._cached_timecodes_db
        screenshots = self._cached_screenshots_db

        history_list = []
        if isinstance(history_db, dict):
            sorted_keys = sorted(history_db.keys(), key=lambda x: int(x) if x.isdigit() else 9999)
            history_list = [history_db[k] for k in sorted_keys]
        elif isinstance(history_db, list):
            history_list = history_db

        # Build per-series episode groups
        series_groups = defaultdict(list)
        # Also track the most recent history index per series for "Recently Watched" sort
        series_last_idx = {}
        for idx, window_title in enumerate(history_list):
            clean_title = window_title[:-12] if window_title.endswith("- PotPlayer") else window_title
            # full_title = full filename (used as dict key for screenshots/timecodes)
            full_title = clean_title
            # formatted = quality-stripped (used for series/season/episode parsing)
            formatted = video_name_formatter(clean_title)

            match_data = tv_series_index(formatted)
            if match_data[1] is not None:
                span, pattern, season, episode = match_data[:4]
                override_name = match_data[4] if len(match_data) > 4 else None
                if override_name:
                    series_name = override_name
                elif span and span[0] > 0:
                    series_name = formatted[:span[0]]
                else:
                    norm = os.path.normpath(clean_title).replace('/', '\\')
                    parts = [p for p in norm.split('\\') if p]
                    if len(parts) >= 3 and re.match(r'^(?:season|series|s\d|specials)\b', parts[-2], re.IGNORECASE):
                        series_name = parts[-3]
                    elif len(parts) >= 2:
                        series_name = parts[-2]
                    else:
                        series_name = ""

                if series_name.endswith('.') or series_name.endswith(' '):
                    series_name = series_name[:-1]
                series_name = series_name.replace('.', ' ').strip()
                if not series_name:
                    continue

                ep_entry = {
                    'full_title': full_title,
                    'season': int(season),
                    'episode': int(episode),
                    'pattern': pattern,
                }
                series_groups[series_name].append(ep_entry)
                series_last_idx[series_name] = idx  # higher idx = more recent play

        self._tv_groups_cache = series_groups

        # Build per-series "last played" episode — same logic as the Dashboard:
        # scan history in reverse (most recent first) and take the first match per series.
        # Use the FULL clean_title (no formatter) so screenshot/timecode lookups match
        # the keys stored by the monitor thread (full filename, not quality-stripped).
        series_last_ep = {}
        for window_title in reversed(history_list):
            clean_title = window_title[:-12] if window_title.endswith("- PotPlayer") else window_title
            # full_title = full clean title for screenshot/timecode key lookup
            full_title = clean_title
            # formatter-stripped name for series_name extraction (matches scan above)
            formatted_name = video_name_formatter(clean_title)
            match_data = tv_series_index(formatted_name)
            if match_data[1] is None:
                continue
            span, pattern, season, episode = match_data[:4]
            override_name = match_data[4] if len(match_data) > 4 else None
            if override_name:
                series_name = override_name
            else:
                start_idx = span[0]
                series_name = formatted_name[:start_idx]

            if series_name.endswith('.') or series_name.endswith(' '):
                series_name = series_name[:-1]
            series_name = series_name.replace('.', ' ').strip()
            if series_name not in series_last_ep:
                ep_entry = {
                    'full_title': full_title,
                    'season': int(season),
                    'episode': int(episode),
                    'pattern': pattern,
                }
                series_last_ep[series_name] = ep_entry
            # already found the most recent for this series — keep scanning for others

        # Build per-series local-file map in a SINGLE pass over all_video_files.
        # This replaces O(S * N) lookup with a single O(N) pass for maximum efficiency.
        # For each series we collect every (season, episode) pair present in the
        # local folder structure — this includes files in season subfolders.
        import bisect
        local_eps_by_series = {}
        for item in self.all_video_files:
            if not isinstance(item, (list, tuple)) or len(item) < 4:
                continue
            full_path = item[FM_PATH] if len(item) > FM_PATH else item[FM_FILENAME]
            fname = item[FM_FILENAME] if len(item) > FM_FILENAME else os.path.basename(full_path)

            match_data = tv_series_index(full_path if ('/' in full_path or '\\' in full_path) else fname)
            if match_data[1] is None:
                match_data = tv_series_index(fname)
            if match_data[1] is None:
                continue
            span = match_data[0]
            try:
                s_num = int(match_data[2])
                e_num = int(match_data[3])
            except (TypeError, ValueError):
                continue

            override_name = match_data[4] if len(match_data) > 4 else None
            if override_name:
                s_name = override_name
            elif span and span[0] > 0:
                s_name = fname[:span[0]]
            else:
                norm = os.path.normpath(full_path).replace('/', '\\')
                parts = [p for p in norm.split('\\') if p]
                if len(parts) >= 3 and re.match(r'^(?:season|series|s\d|specials)\b', parts[-2], re.IGNORECASE):
                    s_name = parts[-3]
                elif len(parts) >= 2:
                    s_name = parts[-2]
                else:
                    s_name = ""

            s_name = s_name.replace('.', ' ').replace('_', ' ').strip()
            if not s_name:
                continue

            canon_k = re.sub(r'[^a-zA-Z0-9]', '', s_name).lower()
            lower_k = s_name.lower()

            for k in (lower_k, canon_k):
                if k:
                    entry = local_eps_by_series.setdefault(k, {'eps': set(), 'display_name': s_name})
                    entry['eps'].add((s_num, e_num))

        # Filter: only include series where at least one episode exists locally
        valid_series = {}
        for series, episodes in series_groups.items():
            lower_k = series.lower()
            canon_k = re.sub(r'[^a-zA-Z0-9]', '', series).lower()
            local_entry = local_eps_by_series.get(lower_k) or local_eps_by_series.get(canon_k)
            if local_entry and local_entry.get('eps'):
                episodes_sorted = sorted(episodes, key=lambda x: (x['season'], x['episode']))
                valid_series[series] = episodes_sorted
            elif episodes:
                episodes_sorted = sorted(episodes, key=lambda x: (x['season'], x['episode']))
                valid_series[series] = episodes_sorted

        self.tv_count_label.setText(f"{len(valid_series)} shows")

        if not valid_series:
            no_tv_lbl = QLabel("📺  No TV series with local files found in your watch history.", self)
            no_tv_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            no_tv_lbl.setStyleSheet(f"color: {self.theme['text_muted']}; font-size: 14px; padding: 40px;")
            if self._tv_view == 'list':
                # Clear list container first
                for i in reversed(range(self.tv_list_vbox.count())):
                    item = self.tv_list_vbox.itemAt(i)
                    widget = item.widget() if item is not None else None
                    if widget is not None:
                        self.tv_list_vbox.removeWidget(widget)
                        widget.hide()
                self.tv_list_vbox.addStretch()
                self.tv_list_vbox.insertWidget(self.tv_list_vbox.count() - 1, no_tv_lbl)
            else:
                # Clear grid container first
                for i in reversed(range(self.tv_grid_layout.count())):
                    item = self.tv_grid_layout.itemAt(i)
                    widget = item.widget() if item is not None else None
                    if widget is not None:
                        self.tv_grid_layout.removeWidget(widget)
                        widget.hide()
                self.tv_grid_layout.addWidget(no_tv_lbl, 0, 0)
                self.tv_grid_layout.setRowStretch(1, 1)
            self.tv_card_widgets.clear()
            self.tv_list_row_widgets.clear()
            self.current_tv_order = []
            self._tv_hub_drawn = True
            return

        # Sort the valid series
        if tv_sort == 0:    # Highest Rated (default)
            sorted_series = sorted(
                valid_series.items(),
                key=lambda x: (self.favorites.get_rating(x[0]), series_last_idx.get(x[0], 0)),
                reverse=True
            )
        elif tv_sort == 1:  # Recently Watched
            sorted_series = sorted(valid_series.items(), key=lambda x: series_last_idx.get(x[0], 0), reverse=True)
        elif tv_sort == 2:  # A → Z
            sorted_series = sorted(valid_series.items(), key=lambda x: x[0].lower())
        elif tv_sort == 3:  # Z → A
            sorted_series = sorted(valid_series.items(), key=lambda x: x[0].lower(), reverse=True)
        elif tv_sort == 4:  # Most Episodes
            sorted_series = sorted(valid_series.items(), key=lambda x: len(x[1]), reverse=True)
        else:               # Least Episodes
            sorted_series = sorted(valid_series.items(), key=lambda x: len(x[1]))

        t   = self.theme
        acc = t['accent']
        tra = t['translucent']
        tlo = t['translucent_low']
        hov = t['accent_hover']
        cbg = hex_to_rgba(t['card_bg'], 0.65) if getattr(self, 'acrylic_enabled', False) else t['card_bg']
        brd = hex_to_rgba(t['border'], 0.5) if getattr(self, 'acrylic_enabled', False) else t['border']
        ts  = t['text_secondary']
        text_primary = t['text_primary']
        text_muted = t['text_muted']



        # Pre-fetch PotPlayer playback positions from Windows registry for accurate progress bars
        potplayer_positions = self.get_potplayer_remembered_positions()

        # Viewing rank is driven by the WATCHING stars (ties broken by recency),
        # so the rank badge and the fluctuation graph describe the same quantity.
        # Only RATED series participate: ranking an unrated show produced the
        # contradictory "rank #2 / not rated yet" badge.
        _rated = [(s, eps) for s, eps in valid_series.items()
                  if self.favorites.get_watching_rating(s) > 0]
        _rated.sort(
            key=lambda x: (self.favorites.get_watching_rating(x[0]),
                           series_last_idx.get(x[0], 0)),
            reverse=True,
        )
        viewing_ranks = {s: i + 1 for i, (s, _) in enumerate(_rated)}

        series_summaries = []
        for series, episodes in sorted_series:
            latest_ep = series_last_ep.get(series, episodes[-1])  # truly last played, not just highest-numbered
            lower_k = series.lower()
            canon_k = re.sub(r'[^a-zA-Z0-9]', '', series).lower()
            local_data = local_eps_by_series.get(lower_k) or local_eps_by_series.get(canon_k) or {'eps': set()}
            local_eps_sorted = sorted(list(local_data.get('eps', set())))
            local_ep_count = len(local_eps_sorted)

            # Rank + trend come from the real watching-rating history (0-10 ints).
            # rank 0 == unrated, which the widget renders as "—".
            view_rank = viewing_ranks.get(series, 0)
            watch_rating = self.favorites.get_watching_rating(series)
            trend_points = self.favorites.get_watching_history(series)

            # Resolve screenshot for the latest watched episode
            shot_key = latest_ep['full_title']
            shot_raw = screenshots.get(shot_key, "")
            if not shot_raw:
                for k, v in (screenshots or {}).items():
                    if latest_ep['full_title'].lower() in k.lower() or k.lower() in latest_ep['full_title'].lower():
                        shot_raw = v
                        break

            # Per-episode progress on the latest watched episode:
            # 1. Check PotPlayer registry (exact millisecond resume position)
            # 2. Check timecode.json fallback
            progress_pct = 0
            pot_sec = potplayer_positions.get(latest_ep['full_title'].lower()) or potplayer_positions.get(os.path.basename(latest_ep['full_title']).lower())
            
            # Resolve exact local path for probing total duration
            ep_local_path = None
            for item in getattr(self, 'all_video_files', []):
                p = item[FM_PATH] if len(item) > FM_PATH else item[FM_FILENAME]
                fn = item[FM_FILENAME] if len(item) > FM_FILENAME else os.path.basename(p)
                if fn.lower() == os.path.basename(latest_ep['full_title']).lower() or fn.lower() == latest_ep['full_title'].lower():
                    ep_local_path = p
                    break

            if pot_sec and pot_sec > 0 and ep_local_path and os.path.isfile(ep_local_path) and playhead_meta is not None:
                try:
                    probe_data = playhead_meta.probe(ep_local_path)
                    dur = probe_data.get('duration', 0) if isinstance(probe_data, dict) else 0
                    if dur > 0:
                        progress_pct = int(min(100, max(0, round((pot_sec / dur) * 100))))
                except Exception:
                    pass

            if progress_pct == 0 and latest_ep['full_title'] in timecodes:
                tc_list = timecodes[latest_ep['full_title']]
                if tc_list:
                    latest_tc = tc_list[-1]
                    if len(latest_tc) >= 3 and latest_tc[0] > 0:
                        progress_pct = int(min(100, max(0, (latest_tc[1] / latest_tc[0]) * 100)))

            # Distinct episodes played in history
            history_eps_set = set((int(e['season']), int(e['episode'])) for e in episodes)

            # Overall series progress: accurate 1-based episode position and watched counts
            total_count = local_ep_count
            if total_count > 0:
                target_pair = (int(latest_ep['season']), int(latest_ep['episode']))
                if target_pair in local_eps_sorted:
                    ep_pos = local_eps_sorted.index(target_pair) + 1  # 1-based rank (e.g. S01E01 of 10 is 1)
                else:
                    ep_pos = bisect.bisect_right(local_eps_sorted, target_pair)

                watched_count = min(total_count, max(len(history_eps_set.intersection(local_data.get('eps', set()))), ep_pos))
                overall_progress_pct = int(min(100, max(0, round((watched_count / total_count) * 100))))
            else:
                watched_count = len(history_eps_set)
                total_count = watched_count
                overall_progress_pct = 100 if total_count > 0 else 0

            series_summaries.append({
                'series': series,
                'latest_ep': latest_ep,
                'local_ep_count': local_ep_count,
                'shot_raw': shot_raw,
                'progress_pct': progress_pct,
                'overall_progress_pct': overall_progress_pct,
                'watched_count': watched_count,
                'total_count': total_count,
                'viewing_rank': view_rank,
                'rank_trend': trend_points,
            })

        # ── LIST VIEW ────────────────────────────────────────────────────────────
        if self._tv_view == 'list':
            target_order = [s['series'] for s in series_summaries]
            if self.current_tv_order == target_order and self.tv_list_row_widgets:
                # In-place update of favorites and progress
                for s in series_summaries:
                    row_frame = self.tv_list_row_widgets.get(s['series'])
                    if row_frame:
                        self._update_tv_list_row(row_frame, s, is_fav=self.favorites.is_favorite(s['series']))
                self.tv_count_label.setText(f"{len(series_summaries)} shows")
                self._tv_hub_drawn = True
                return

            # Clear and re-render
            while self.tv_list_vbox.count() > 0:
                item = self.tv_list_vbox.takeAt(0)
                widget = item.widget() if item is not None else None
                if widget is not None:
                    widget.deleteLater()
            self.tv_list_row_widgets.clear()

            for s in series_summaries:
                row_frame = self._create_tv_list_row(s)
                is_fav = self.favorites.is_favorite(s['series'])
                self._update_tv_list_row(row_frame, s, is_fav=is_fav)
                row_frame.show()
                self.tv_list_vbox.addWidget(row_frame)
                self.tv_list_row_widgets[s['series']] = row_frame

            self.tv_list_vbox.addStretch()

            self.current_tv_order = target_order
            self.tv_count_label.setText(f"{len(series_summaries)} shows")
            self._tv_hub_drawn = True
            return

        # ── GRID VIEW ────────────────────────────────────────────────────────────
        target_order = [s['series'] for s in series_summaries]
        if self.current_tv_order == target_order and self.tv_card_widgets:
            # In-place update of favorites and progress
            for s in series_summaries:
                card = self.tv_card_widgets.get(s['series'])
                if card:
                    self._update_tv_grid_card(card, s, is_fav=self.favorites.is_favorite(s['series']))
            self.tv_count_label.setText(f"{len(series_summaries)} shows")
            self._tv_hub_drawn = True
            return

        # Clear grid
        self.tv_grid_container.setUpdatesEnabled(False)
        for i in reversed(range(self.tv_grid_layout.count())):
            item = self.tv_grid_layout.itemAt(i)
            widget = item.widget() if item is not None else None
            if widget is not None:
                self.tv_grid_layout.removeWidget(widget)
                widget.hide()

        row, col = 0, 0
        max_cols = self._calc_max_columns(self.tv_grid_container.width())
        for s in series_summaries:
            card = self._create_tv_grid_card(s)
            is_fav = self.favorites.is_favorite(s['series'])
            self._update_tv_grid_card(card, s, is_fav=is_fav)
            card.show()
            self.tv_grid_layout.addWidget(card, row, col)

            col += 1
            if col >= max_cols:
                col = 0
                row += 1
            self.tv_card_widgets[s['series']] = card

        self.tv_grid_layout.setRowStretch(row + 1, 1)
        self.current_tv_order = target_order
        self.tv_count_label.setText(f"{len(series_summaries)} shows")
        self._tv_hub_drawn = True
        self.tv_grid_container.setUpdatesEnabled(True)

    # --- TV HUB WIDGET HELPERS ---

    def _make_tv_fav_button(self, series_name):
        """Create a favorite toggle button styled like the dashboard card's star."""
        btn = QPushButton(self)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFixedSize(28, 28)
        btn.setToolTip("Add/Remove this TV series to/from Favorites")
        btn.clicked.connect(lambda: self._toggle_favorite(series_name))
        return btn

    def _apply_tv_fav_button_style(self, btn, is_fav):
        """Re-style a TV favorite star button based on current favorite state."""
        t   = self.theme
        acc = t['accent']
        hov = t['accent_hover']
        tra = t['translucent']
        btn.setText("★" if is_fav else "☆")
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {tra if is_fav else 'rgba(255, 255, 255, 0.03)'};
                color: {acc if is_fav else '#5a5a7a'};
                border: 1px solid {tra if is_fav else 'rgba(255, 255, 255, 0.08)'};
                font-size: 14px;
                padding: 0px;
                border-radius: 6px;
            }}
            QPushButton:hover {{
                background-color: {tra};
                border-color: {acc};
                color: {hov};
            }}
        """)

    def _create_tv_grid_card(self, summary):
        """Build a TV-series grid card (one card per series)."""
        t   = self.theme
        acc = t['accent']
        cbg = t['card_bg']
        chv = t['card_hover_bg']
        brd = t['border']
        tra = t['translucent']

        card = QFrame(self)
        card.setObjectName("TvCard")
        w = getattr(self, '_thumb_card_width', 240)
        card.setFixedWidth(w)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(8, 8, 8, 10)
        card_layout.setSpacing(6)

        # 16:9 thumbnail
        img_w = w - 16
        img_h = int(img_w * 9 / 16)
        card.img_label = QLabel(self)
        card.img_label.setFixedSize(img_w, img_h)
        card.img_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card.img_label.setStyleSheet("background-color: #0d0d1a; border-radius: 8px; border: none; color: #5a5a7a; font-size: 28px;")
        card.img_label.setText("📺")
        card.loaded_thumbnail_path = None
        card_layout.addWidget(card.img_label)

        # Title row
        title_row = QHBoxLayout()
        title_row.setSpacing(6)
        card.title_lbl = QLabel(summary['series'])
        card.title_lbl.setStyleSheet("color: #e2e2f0; font-size: 13px; font-weight: bold; border: none;")
        card.title_lbl.setWordWrap(True)
        title_row.addWidget(card.title_lbl, 1)
        card_layout.addLayout(title_row)

        # Favouriteness Rating Slider Row
        rating_row = QHBoxLayout()
        rating_row.setSpacing(4)
        card.rating_lbl = QLabel("⭐ 0/10", self)
        card.rating_lbl.setStyleSheet(f"color: {acc}; font-size: 10px; font-weight: bold; border: none;")
        
        card.rating_slider = QSlider(Qt.Orientation.Horizontal)
        card.rating_slider.setRange(0, 10)
        card.rating_slider.setFixedHeight(18)
        card.rating_slider.setToolTip("Adjust Favouriteness Rating (0-10). Highest rated shows sort first in real time.")
        card.rating_slider.setStyleSheet(f"""
            QSlider::groove:horizontal {{
                height: 4px;
                background: {t['translucent_low']};
                border-radius: 2px;
            }}
            QSlider::sub-page:horizontal {{
                background: {acc};
                border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                background: {acc};
                width: 12px;
                height: 12px;
                margin-top: -4px;
                margin-bottom: -4px;
                border-radius: 6px;
            }}
        """)
        rating_row.addWidget(card.rating_lbl)
        rating_row.addSpacing(4)
        rating_row.addWidget(card.rating_slider, 1)
        card_layout.addLayout(rating_row)

        def _on_grid_rating_changed(val, s_name=summary['series'], c=card):
            c.rating_lbl.setText(f"⭐ {val}/10" if val > 0 else "⭐ 0/10")
            self.favorites.set_rating(s_name, val)
            is_f = val > 0
            self._apply_glow_effect(c, is_f, self.theme['accent'])
            if self._tv_sort_mode == 0:
                self._mark_dashboard_dirty()
                if not hasattr(self, '_tv_rating_sort_timer'):
                    self._tv_rating_sort_timer = QTimer(self)
                    self._tv_rating_sort_timer.setSingleShot(True)
                    self._tv_rating_sort_timer.timeout.connect(self.load_tv_hub)
                self._tv_rating_sort_timer.start(50)

        card.rating_slider.valueChanged.connect(_on_grid_rating_changed)

        # Episode badge
        latest_ep = summary['latest_ep']
        last_s = str(latest_ep['season']).zfill(2)
        last_e = str(latest_ep['episode']).zfill(2)
        if summary['local_ep_count'] > 0:
            badge_text = f"S{last_s}E{last_e} • {summary['local_ep_count']} in folder"
        else:
            badge_text = f"S{last_s}E{last_e}"
        card.meta_label = QLabel(badge_text, self)
        card.meta_label.setStyleSheet(f"color: {acc}; font-size: 10px; padding: 2px 8px; background-color: {tra}; border-radius: 8px; border: none;")
        card_layout.addWidget(card.meta_label)

        # Latest-episode progress bar (in-row)
        card.pbar = QProgressBar(self)
        card.pbar.setValue(summary['progress_pct'])
        card.pbar.setStyleSheet("border: none;")
        card_layout.addWidget(card.pbar)

        # Last watched label
        card.last_lbl = QLabel(f"Last: S{last_s}E{last_e} • {latest_ep['full_title'][:40]}")
        card.last_lbl.setStyleSheet(f"color: {t['text_muted']}; font-size: 10px; border: none;")
        card.last_lbl.setToolTip(latest_ep['full_title'])
        card_layout.addWidget(card.last_lbl)

        # Overall series progress — summed across ALL tracked episodes in timecodes
        overall_label = QLabel("Series progress", self)
        overall_label.setStyleSheet(f"color: {t['text_muted']}; font-size: 9px; border: none; padding-top: 2px;")
        card_layout.addWidget(overall_label)
        card.overall_pbar = QProgressBar(self)
        card.overall_pbar.setValue(summary.get('overall_progress_pct', 0))
        card.overall_pbar.setStyleSheet("border: none;")
        card.overall_pbar.setToolTip("Sum of (elapsed / total) for every tracked episode in this series")
        card_layout.addWidget(card.overall_pbar)
        card.overall_meta_lbl = QLabel("")
        card.overall_meta_lbl.setStyleSheet(f"color: {acc}; font-size: 10px; border: none; padding-bottom: 2px;")
        card_layout.addWidget(card.overall_meta_lbl)

        # Buttons row (compact)
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(6)
        card.btn_play_next = QPushButton("⏭ Next", self)
        card.btn_play_next.setCursor(Qt.CursorShape.PointingHandCursor)
        card.btn_play_next.setFixedHeight(26)
        card.btn_play_next.setToolTip("Play the next episode of this series")

        card.btn_play_latest = QPushButton("▶ Replay", self)
        card.btn_play_latest.setCursor(Qt.CursorShape.PointingHandCursor)
        card.btn_play_latest.setFixedHeight(26)
        card.btn_play_latest.setProperty("class", "secondary")
        card.btn_play_latest.setToolTip("Replay the most recently watched episode")

        card.btn_open_folder = QPushButton("📁", self)
        card.btn_open_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        card.btn_open_folder.setFixedSize(28, 26)
        card.btn_open_folder.setProperty("class", "secondary")
        card.btn_open_folder.setToolTip("Open containing folder in File Explorer")

        card.btn_paste_cover = QPushButton("📋", self)
        card.btn_paste_cover.setCursor(Qt.CursorShape.PointingHandCursor)
        card.btn_paste_cover.setFixedSize(28, 26)
        card.btn_paste_cover.setProperty("class", "secondary")
        card.btn_paste_cover.setToolTip("Paste custom thumbnail from clipboard (Ctrl+V)")
        card.btn_paste_cover.clicked.connect(lambda: self.paste_custom_poster_from_clipboard(summary['series']))

        btn_layout.addStretch()
        btn_layout.addWidget(card.btn_play_next)
        btn_layout.addWidget(card.btn_play_latest)
        btn_layout.addWidget(card.btn_open_folder)
        btn_layout.addWidget(card.btn_paste_cover)
        btn_layout.addStretch()
        card_layout.addLayout(btn_layout)

        # Wire actions
        latest_ep = summary['latest_ep']
        card.btn_play_next.clicked.connect(lambda checked, ep_data=latest_ep: self.play_next_episode(ep_data))
        card.btn_play_latest.clicked.connect(
            lambda checked, tt=latest_ep['full_title']: self.play_video(self.find_local_video_path(tt), tt)
        )
        card.btn_open_folder.clicked.connect(
            lambda checked, tt=latest_ep['full_title']: self.open_containing_folder(self.find_local_video_path(tt))
        )

        # Default frame style; _update_tv_grid_card will set themed colors.
        card.setStyleSheet(f"""
            QFrame#TvCard {{
                background-color: {cbg};
                border: 1.5px solid {brd};
                border-radius: 12px;
            }}
            QFrame#TvCard:hover {{
                border: 1.5px solid {acc};
                background-color: {chv};
            }}
        """)

        return card

    def _update_tv_grid_card(self, card, summary, is_fav):
        """Refresh a TV-series grid card with current data + favorite state."""
        t   = self.theme
        acc = t['accent']
        hov = t['accent_hover']
        cbg = t['card_bg']
        chv = t['card_hover_bg']
        brd = t['border']

        # If the series is a favorite, light up the border
        border_color = acc if is_fav else brd
        card.setStyleSheet(f"""
            QFrame#TvCard {{
                background-color: {cbg};
                border: 1.5px solid {border_color};
                border-radius: 12px;
            }}
            QFrame#TvCard:hover {{
                border: 1.5px solid {acc};
                background-color: {chv};
            }}
        """)

        # Glow on bookmarked TV series
        self._apply_glow_effect(card, is_fav, acc)

        rating = self.favorites.get_rating(summary['series'])
        if hasattr(card, 'rating_slider'):
            card.rating_slider.blockSignals(True)
            card.rating_slider.setValue(rating)
            card.rating_slider.blockSignals(False)
            card.rating_lbl.setText(f"⭐ {rating}/10" if rating > 0 else "⭐ 0/10")

        # Thumbnail — only re-load if path changed
        custom_posters = load_custom_tv_posters()
        custom_path = custom_posters.get(summary['series'])
        if custom_path and os.path.exists(custom_path):
            shot_path = custom_path
        else:
            shot_path = resolve_screenshot_path(summary.get('shot_raw', ''))
        loaded_path = getattr(card, 'loaded_thumbnail_path', None)
        loaded_mtime = getattr(card, 'loaded_thumbnail_mtime', 0)
        if shot_path and os.path.exists(shot_path):
            try:
                current_mtime = os.path.getmtime(shot_path)
            except OSError:
                current_mtime = 0
            if loaded_path != shot_path or loaded_mtime != current_mtime:
                pixmap = get_cached_pixmap(shot_path, card.img_label.size())
                if pixmap:
                    card.img_label.setPixmap(pixmap)
                    card.img_label.setText("")
                    card.loaded_thumbnail_path = shot_path
                    card.loaded_thumbnail_mtime = current_mtime
        else:
            if loaded_path is not None or card.img_label.text() != "📺":
                card.img_label.setPixmap(QPixmap())
                card.img_label.setText("📺")
                card.img_label.setStyleSheet(
                    "background-color: #0d0d1a; border-radius: 8px; border: none; "
                    "color: #5a5a7a; font-size: 28px;"
                )
                card.loaded_thumbnail_path = None

        # Latest-episode progress bar
        card.pbar.setValue(summary['progress_pct'])

        # Overall series progress — position of the latest-watched episode
        # in the sorted local file list (across all season subfolders).
        overall_pct = summary.get('overall_progress_pct', 0)
        watched_count = summary.get('watched_count', 0)
        total_count = summary.get('total_count', 0)
        latest_ep = summary.get('latest_ep', {}) or {}
        try:
            latest_s = str(int(latest_ep.get('season', 0))).zfill(2)
            latest_e = str(int(latest_ep.get('episode', 0))).zfill(2)
        except Exception:
            latest_s, latest_e = '00', '00'
        if hasattr(card, 'overall_pbar') and card.overall_pbar is not None:
            card.overall_pbar.setValue(overall_pct)
        if hasattr(card, 'overall_meta_lbl') and card.overall_meta_lbl is not None:
            if total_count > 0 and watched_count > 0:
                card.overall_meta_lbl.setText(
                    f"Up to S{latest_s}E{latest_e} • {watched_count}/{total_count} episodes ({overall_pct}%)"
                )
            elif total_count > 0:
                card.overall_meta_lbl.setText(f"0/{total_count} episodes watched")
            else:
                card.overall_meta_lbl.setText("No episodes in folder")

    def _create_tv_list_row(self, summary):
        """Build a wide continue-watching style card (one per series) with left gradient artwork and right-half controls."""
        series_name = summary['series']
        card = TvSeriesWideCard(series_name, self, parent=self.tv_list_container)

        t = self.theme
        acc = t['accent']
        cbg = t['card_bg']
        tp = t['text_primary']
        ts = t['text_secondary']
        tm = t['text_muted']
        pe = t['progress_end']

        card._bg = QColor(cbg)
        card._accent = QColor(acc)

        root = QHBoxLayout(card)
        root.setContentsMargins(20, 14, 22, 14)
        root.setSpacing(16)

        # ── Left Space: lets the single gradient image dissolve smoothly across the left half ──
        root.addStretch(46)

        # ── Middle Column: series info, title, rating, episode details ──
        info_col = QVBoxLayout()
        info_col.setContentsMargins(0, 0, 0, 0)
        info_col.setSpacing(3)

        # Row 1: Header / Badges / Star
        h_row = QHBoxLayout()
        h_row.setSpacing(8)

        kicker = QLabel("TV SERIES", card)
        kicker.setStyleSheet(f"color: {acc}; font-size: 9px; font-weight: bold; letter-spacing: 1px; border: none; background: transparent;")
        h_row.addWidget(kicker)

        latest_ep = summary['latest_ep']
        try:
            last_s = str(int(latest_ep.get('season', 0))).zfill(2)
            last_e = str(int(latest_ep.get('episode', 0))).zfill(2)
        except Exception:
            last_s, last_e = '01', '01'

        if summary['local_ep_count'] > 0:
            badge_text = f"S{last_s}E{last_e} • {summary['local_ep_count']} in folder"
        else:
            badge_text = f"S{last_s}E{last_e}"
        card.meta_lbl = QLabel(badge_text, card)
        card.meta_lbl.setStyleSheet(f"color: {ts}; font-size: 11px; font-weight: 600; padding: 2px 8px; background: rgba(255,255,255,0.06); border-radius: 4px; border: none;")
        h_row.addWidget(card.meta_lbl)

        card.star_btn = QPushButton("☆", card)
        card.star_btn.setFixedSize(22, 22)
        card.star_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        card.star_btn.setStyleSheet(f"border: none; background: transparent; font-size: 14px; color: {tm};")
        card.star_btn.setToolTip("Toggle favorite bookmark")
        card.star_btn.clicked.connect(lambda checked, s_name=series_name, c=card: self._on_tv_star_clicked(s_name, c))
        h_row.addWidget(card.star_btn)
        h_row.addStretch()
        info_col.addLayout(h_row)

        # Row 2: Series Title
        card.title_lbl = ElidedLabel(series_name, card)
        card.title_lbl.setFont(QFont("Outfit", 14, QFont.Weight.Bold))
        card.title_lbl.setStyleSheet(f"color: {tp}; border: none; background: transparent;")
        card.title_lbl.setToolTip(series_name)
        info_col.addWidget(card.title_lbl)

        # Row 3: Rating — OVERALL only
        card.overall_stars = StarRatingWidget(self.favorites.get_rating(series_name), card, compact=True)
        card.rating_slider = card.overall_stars  # legacy alias kept for _update_tv_list_row
        card.star_rating = card.overall_stars

        def _on_overall_rating_changed(val, s_name=series_name, c=card):
            self.favorites.set_rating(s_name, val)
            is_f = val > 0
            if hasattr(c, 'star_btn'):
                c.star_btn.setText("⭐" if is_f else "☆")
                c.star_btn.setStyleSheet(f"border: none; background: transparent; font-size: 14px; color: {'#ffd166' if is_f else self.theme['text_muted']};")
            self._apply_glow_effect(c, is_f, self.theme['accent'])
            if self._tv_sort_mode == 0:
                self._mark_dashboard_dirty()
                if not hasattr(self, '_tv_rating_sort_timer'):
                    self._tv_rating_sort_timer = QTimer(self)
                    self._tv_rating_sort_timer.setSingleShot(True)
                    self._tv_rating_sort_timer.timeout.connect(self.load_tv_hub)
                self._tv_rating_sort_timer.start(750)

        card.overall_stars.rating_changed.connect(_on_overall_rating_changed)

        row_rates = QHBoxLayout()
        row_rates.setSpacing(8)
        lbl_overall = QLabel("OVERALL", card)
        lbl_overall.setStyleSheet(f"color: {tm}; font-size: 8px; font-weight: bold; letter-spacing: 1px; border: none; background: transparent;")
        row_rates.addWidget(lbl_overall)
        row_rates.addWidget(card.overall_stars)
        row_rates.addStretch()
        info_col.addLayout(row_rates)

        # Row 4: Last Watched Episode info
        latest_ep_title = os.path.basename(latest_ep.get('full_title', ''))
        card.last_lbl = ElidedLabel(f"Last: S{last_s}E{last_e} • {latest_ep_title}", card)
        card.last_lbl.setStyleSheet(f"color: {tm}; font-size: 11px; border: none; background: transparent;")
        card.last_lbl.setToolTip(latest_ep.get('full_title', ''))
        info_col.addWidget(card.last_lbl)

        # Row 5: Overall Series Progress text
        card.overall_meta_lbl = ElidedLabel("", card)
        card.overall_meta_lbl.setStyleSheet(f"color: {ts}; font-size: 11px; border: none; background: transparent;")
        info_col.addWidget(card.overall_meta_lbl)
        info_col.addStretch()

        root.addLayout(info_col, 1)

        # ── Vertical Progress Bars Section (side-by-side, wider, vertical) ──
        bars_layout = QHBoxLayout()
        bars_layout.setSpacing(8)
        bars_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        ep_val = summary.get('progress_pct', 0)
        ov_val = summary.get('overall_progress_pct', 0)

        # Episode Progress Bar (vertical)
        ep_col = QVBoxLayout()
        ep_col.setSpacing(2)
        ep_col.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ep_lbl = QLabel("EP", card)
        ep_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ep_lbl.setStyleSheet(f"color: {tm}; font-size: 8px; font-weight: bold; letter-spacing: 1px; border: none; background: transparent;")
        ep_col.addWidget(ep_lbl)

        card.pbar = QProgressBar(card)
        card.pbar.setOrientation(Qt.Orientation.Vertical)
        card.pbar.setFixedSize(26, 76)
        card.pbar.setTextVisible(False)
        card.pbar.setValue(ep_val)
        card.pbar.setStyleSheet(f"""
            QProgressBar, QProgressBar:vertical {{
                min-height: 76px;
                max-height: 76px;
                min-width: 26px;
                max-width: 26px;
                background: rgba(255, 255, 255, 0.08);
                border-radius: 5px;
                border: none;
            }}
            QProgressBar::chunk:vertical {{
                background: qlineargradient(x1:0, y1:1, x2:0, y2:0, stop:0 {acc}, stop:1 {pe});
                border-radius: 5px;
            }}
        """)
        ep_col.addWidget(card.pbar)
        card.ep_pct_lbl = QLabel(f"{ep_val}%", card)
        card.ep_pct_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card.ep_pct_lbl.setStyleSheet(f"color: {ts}; font-size: 9px; font-weight: bold; border: none; background: transparent;")
        ep_col.addWidget(card.ep_pct_lbl)
        bars_layout.addLayout(ep_col)

        # Overall Series Progress Bar (vertical)
        ov_col = QVBoxLayout()
        ov_col.setSpacing(2)
        ov_col.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ov_lbl = QLabel("ALL", card)
        ov_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ov_lbl.setStyleSheet(f"color: {tm}; font-size: 8px; font-weight: bold; letter-spacing: 1px; border: none; background: transparent;")
        ov_col.addWidget(ov_lbl)

        card.overall_pbar = QProgressBar(card)
        card.overall_pbar.setOrientation(Qt.Orientation.Vertical)
        card.overall_pbar.setFixedSize(26, 76)
        card.overall_pbar.setTextVisible(False)
        card.overall_pbar.setValue(ov_val)
        card.overall_pbar.setStyleSheet(f"""
            QProgressBar, QProgressBar:vertical {{
                min-height: 76px;
                max-height: 76px;
                min-width: 26px;
                max-width: 26px;
                background: rgba(255, 255, 255, 0.08);
                border-radius: 5px;
                border: none;
            }}
            QProgressBar::chunk:vertical {{
                background: qlineargradient(x1:0, y1:1, x2:0, y2:0, stop:0 {acc}, stop:1 {pe});
                border-radius: 5px;
            }}
        """)
        ov_col.addWidget(card.overall_pbar)
        card.ov_pct_lbl = QLabel(f"{ov_val}%", card)
        card.ov_pct_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card.ov_pct_lbl.setStyleSheet(f"color: {ts}; font-size: 9px; font-weight: bold; border: none; background: transparent;")
        ov_col.addWidget(card.ov_pct_lbl)
        bars_layout.addLayout(ov_col)

        root.addLayout(bars_layout, 0)

        # ── Action Buttons Grid: arranged cleanly to the right of the bars ──
        btn_grid = QGridLayout()
        btn_grid.setSpacing(6)
        btn_grid.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        card.btn_play_next = QPushButton("⏭ Next", card)
        card.btn_play_next.setFixedSize(74, 26)
        card.btn_play_next.setCursor(Qt.CursorShape.PointingHandCursor)
        card.btn_play_next.setStyleSheet(f"background-color: {acc}; color: #0b0b14; font-weight: bold; font-size: 10px; border-radius: 5px; padding: 2px 6px; border: none;")
        btn_grid.addWidget(card.btn_play_next, 0, 0)

        card.btn_play_latest = QPushButton("▶ Replay", card)
        card.btn_play_latest.setFixedSize(74, 26)
        card.btn_play_latest.setCursor(Qt.CursorShape.PointingHandCursor)
        card.btn_play_latest.setProperty("class", "secondary")
        card.btn_play_latest.setStyleSheet("font-size: 10px; border-radius: 5px; padding: 2px 6px;")
        btn_grid.addWidget(card.btn_play_latest, 0, 1)

        card.btn_open_folder = QPushButton("📁 Folder", card)
        card.btn_open_folder.setFixedSize(74, 26)
        card.btn_open_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        card.btn_open_folder.setProperty("class", "secondary")
        card.btn_open_folder.setStyleSheet("font-size: 10px; border-radius: 5px; padding: 2px 6px;")
        card.btn_open_folder.setToolTip("Open containing folder in File Explorer")
        btn_grid.addWidget(card.btn_open_folder, 1, 0)

        card.btn_paste_cover = QPushButton("📋 Cover", card)
        card.btn_paste_cover.setFixedSize(74, 26)
        card.btn_paste_cover.setCursor(Qt.CursorShape.PointingHandCursor)
        card.btn_paste_cover.setProperty("class", "secondary")
        card.btn_paste_cover.setStyleSheet("font-size: 10px; border-radius: 5px; padding: 2px 6px;")
        card.btn_paste_cover.setToolTip("Paste custom thumbnail from clipboard (Ctrl+V) or right-click to manage")
        card.btn_paste_cover.clicked.connect(lambda: self.paste_custom_poster_from_clipboard(series_name))
        btn_grid.addWidget(card.btn_paste_cover, 1, 1)

        card.btn_toggle_cover = QPushButton("🖼 Shot", card)
        card.btn_toggle_cover.setFixedSize(154, 26)
        card.btn_toggle_cover.setCursor(Qt.CursorShape.PointingHandCursor)
        card.btn_toggle_cover.setProperty("class", "secondary")
        card.btn_toggle_cover.setStyleSheet("font-size: 10px; border-radius: 5px; padding: 2px 6px;")
        card.btn_toggle_cover.setToolTip("Switch between the episode thumbnail and your pasted cover")
        card.btn_toggle_cover.setEnabled(False)
        card.btn_toggle_cover.clicked.connect(lambda: self.toggle_tv_poster(series_name))
        btn_grid.addWidget(card.btn_toggle_cover, 2, 0, 1, 2)

        root.addLayout(btn_grid, 0)

        # Wire play actions
        card.btn_play_next.clicked.connect(lambda checked, ep_data=latest_ep: self.play_next_episode(ep_data))
        card.btn_play_latest.clicked.connect(
            lambda checked, tt=latest_ep['full_title']: self.play_video(self.find_local_video_path(tt), tt)
        )
        card.btn_open_folder.clicked.connect(
            lambda checked, tt=latest_ep['full_title']: self.open_containing_folder(self.find_local_video_path(tt))
        )

        return card

    def _update_tv_list_row(self, row_frame, summary, is_fav):
        """Refresh a TV-series list row/card with current data + favorite state."""
        t = self.theme
        acc = t['accent']
        cbg = t['card_bg']
        tp = t['text_primary']
        ts = t['text_secondary']
        tm = t['text_muted']
        pe = t['progress_end']

        series_name = summary['series']
        row_frame._is_fav = is_fav
        row_frame._bg = QColor(cbg)
        row_frame._accent = QColor(acc)

        # Star button & favorite styling
        if hasattr(row_frame, 'star_btn'):
            row_frame.star_btn.setText("⭐" if is_fav else "☆")
            row_frame.star_btn.setStyleSheet(f"border: none; background: transparent; font-size: 15px; color: {'#ffd166' if is_fav else tm};")

        # Glow on bookmarked TV series rows
        self._apply_glow_effect(row_frame, is_fav, acc)

        rating = self.favorites.get_rating(series_name)
        if hasattr(row_frame, 'overall_stars') and row_frame.overall_stars is not None:
            row_frame.overall_stars.blockSignals(True)
            row_frame.overall_stars.set_rating(rating)
            row_frame.overall_stars.blockSignals(False)
        elif hasattr(row_frame, 'star_rating') and row_frame.star_rating is not None:
            row_frame.star_rating.blockSignals(True)
            row_frame.star_rating.set_rating(rating)
            row_frame.star_rating.blockSignals(False)
        elif hasattr(row_frame, 'rating_slider') and row_frame.rating_slider is not None:
            row_frame.rating_slider.blockSignals(True)
            row_frame.rating_slider.setValue(rating)
            row_frame.rating_slider.blockSignals(False)

        # Resolve BOTH poster sources so the card can toggle between them.
        custom_posters = load_custom_tv_posters()
        custom_path = custom_posters.get(series_name)
        thumb_path = resolve_screenshot_path(summary.get('shot_raw', ''))

        custom_px = None
        if custom_path and os.path.exists(custom_path):
            custom_px = QPixmap(custom_path)
            if custom_px.isNull():
                custom_px = get_cached_pixmap(custom_path, QSize(640, 360))

        thumb_px = None
        if thumb_path and os.path.exists(thumb_path):
            thumb_px = get_cached_pixmap(thumb_path, QSize(640, 360))
            if thumb_px is None:
                thumb_px = QPixmap(thumb_path)

        # Cache key covers BOTH paths, so a change to either one refreshes the
        # card, and a settled refresh never clobbers the user's toggle choice.
        cache_key = f"{thumb_path or ''}|{custom_path or ''}"
        if (getattr(row_frame, '_poster_cache_key', None) != cache_key
                or getattr(row_frame, '_backdrop', None) is None):
            row_frame.set_poster_sources(thumb=thumb_px, custom=custom_px)
            row_frame._poster_cache_key = cache_key
            row_frame.loaded_thumbnail_path = custom_path if custom_px is not None else thumb_path
            try:
                row_frame.loaded_thumbnail_mtime = (
                    os.path.getmtime(row_frame.loaded_thumbnail_path)
                    if row_frame.loaded_thumbnail_path else 0
                )
            except OSError:
                row_frame.loaded_thumbnail_mtime = 0

        if hasattr(row_frame, 'pbar') and row_frame.pbar is not None:
            ep_pct = summary.get('progress_pct', 0)
            row_frame.pbar.setValue(ep_pct)
            if hasattr(row_frame, 'ep_pct_lbl') and row_frame.ep_pct_lbl is not None:
                row_frame.ep_pct_lbl.setText(f"{ep_pct}%")

        # Update overall series meta text + progress bar (position-based)
        overall_pct = summary.get('overall_progress_pct', 0)
        watched_count = summary.get('watched_count', 0)
        total_count = summary.get('total_count', 0)
        latest_ep = summary.get('latest_ep', {}) or {}
        try:
            latest_s = str(int(latest_ep.get('season', 0))).zfill(2)
            latest_e = str(int(latest_ep.get('episode', 0))).zfill(2)
        except Exception:
            latest_s, latest_e = '00', '00'

        if hasattr(row_frame, 'overall_pbar') and row_frame.overall_pbar is not None:
            row_frame.overall_pbar.setValue(overall_pct)
            if hasattr(row_frame, 'ov_pct_lbl') and row_frame.ov_pct_lbl is not None:
                row_frame.ov_pct_lbl.setText(f"{overall_pct}%")
        if hasattr(row_frame, 'overall_meta_lbl') and row_frame.overall_meta_lbl is not None:
            if total_count > 0 and watched_count > 0:
                row_frame.overall_meta_lbl.setText(
                    f"Up to S{latest_s}E{latest_e} • {watched_count}/{total_count} episodes ({overall_pct}%)"
                )
            elif total_count > 0:
                row_frame.overall_meta_lbl.setText(f"0/{total_count} episodes watched")
            else:
                row_frame.overall_meta_lbl.setText("No episodes in folder")

        row_frame.update()

    def play_next_episode(self, current_ep_data):
        """Attempts to locate the next episode of this show in local files and plays it"""
        curr_season = current_ep_data['season']
        curr_episode = current_ep_data['episode']
        
        # Build guess strings for next episode: S01E02 and S01.E02 formats
        next_episode = curr_episode + 1
        next_season = curr_season
        
        # Simple loop for sequential scanning:
        # e.g., if we finished Ep 24, check if Ep 25 exists. If not, try Season 2 Ep 1
        guesses = [
            (next_season, next_episode),
            (curr_season + 1, 1)
        ]
        
        found_file = ""
        found_details = ""
        
        for s, e in guesses:
            s_str = str(s).zfill(2)
            e_str = str(e).zfill(2)
            
            patterns = [
                f"s{s_str}e{e_str}",
                f"s{s_str}.e{e_str}"
            ]
            
            # Filter matches from indexed local files
            # all_video_files is list of lists: [path, size_mb, ext, filename, dir, index]
            for item in self.all_video_files:
                if not isinstance(item, (list, tuple)) or len(item) < 5:
                    continue
                    
                for pat in patterns:
                    clean_filename = item[FM_FILENAME].lower()  # Index 3 = original filename
                    if pat in clean_filename:
                        # Simple name check: extract show prefix
                        span = clean_filename.find(pat)
                        file_show_prefix = clean_filename[:span].replace('.', ' ').replace('_', ' ').strip()
                        
                        # Match current show name
                        match_show_title = current_ep_data['full_title'].lower()
                        match_span = tv_series_index(match_show_title)[0]
                        if match_span:
                            orig_show_prefix = match_show_title[:match_span[0]].replace('.', ' ').replace('_', ' ').strip()
                        else:
                            orig_show_prefix = match_show_title
                        
                        # Compare prefixes
                        if file_show_prefix in orig_show_prefix or orig_show_prefix in file_show_prefix:
                            found_file = item[FM_PATH]  # Index 0 = full path
                            found_details = f"Season {s} Episode {e}"
                            break
                if found_file:
                    break
            if found_file:
                break
                
        if found_file:
            self.append_log(f"🎯 Found next: {found_details}")
            # Kill current potplayer processes to allow cleanly starting new one
            try:
                if os.name == 'nt':
                    subprocess.run(['taskkill', '/f', '/im', 'PotPlayerMini64.exe'], capture_output=True, creationflags=0x08000000)
            except:
                pass
            self.play_video(found_file, os.path.basename(found_file))
            # Refresh TV Hub UI
            QTimer.singleShot(2000, self.load_tv_hub)
        else:
            self._safe_notify(
                'info',
                'Next Episode Not Found',
                f"Could not locate S{str(next_season).zfill(2)}E{str(next_episode).zfill(2)} "
                f"or S{str(next_season+1).zfill(2)}E01 in your indexed files."
            )

    def play_next_tv_show_episode(self):
        """Active gesture event trigger: autoplay next episode of the currently playing show"""
        window_title = pyautogui.getActiveWindowTitle() if pyautogui else ""
        if not window_title or not window_title.endswith('PotPlayer'):
            self.append_log("⚠ Gesture received, but PotPlayer is not active.")
            return
        
        # Strip " - PotPlayer" suffix
        clean_title = window_title[:-12] if window_title.endswith("- PotPlayer") else window_title
        clean_title = video_name_formatter(clean_title)
        
        match_data = tv_series_index(clean_title)
        if match_data[1] is not None:
            span, pattern, season, episode = match_data
            ep_data = {
                'full_title': clean_title,
                'season': int(season),
                'episode': int(episode),
                'pattern': pattern
            }
            self.append_log("⚡ Gesture Autoplay triggered!")
            self.play_next_episode(ep_data)

    # --- SETTINGS & LOG CLEANUP OPERATIONS ---


    def toggle_potplayer_monitoring(self, state):
        val = state == Qt.CheckState.Checked.value
        if hasattr(self, 'monitor_thread'):
            self.monitor_thread.set_capture_paused(not val)

    def toggle_gesture_control(self, state):
        val = state == Qt.CheckState.Checked.value
        if hasattr(self, 'gesture_thread'):
            self.gesture_thread.running = val
            self.append_log(f"⌨ Gesture detection: {'ON' if val else 'OFF'}")

    def change_backup_interval(self, value):
        if hasattr(self, 'backup_thread'):
            self.backup_thread.set_interval(value)
        self.append_log(f"🛡 Advanced backup interval set to {value} minutes.")
        settings_path = os.path.join(LOCAL, 'Vault', 'settings.json')
        try:
            data = safe_readfile(settings_path)
            if not isinstance(data, dict):
                data = {}
            data['backup_interval_minutes'] = value
            safe_write_json(settings_path, data)
        except Exception:
            pass

    def change_backup_max_count(self, value):
        """User changed how many backup folders to keep — apply immediately and persist."""
        if hasattr(self, 'backup_thread'):
            self.backup_thread.set_max_backups(value)
        self.append_log(f"🛡 Advanced backup retention set to {value} copies.")
        settings_path = os.path.join(LOCAL, 'Vault', 'settings.json')
        try:
            data = safe_readfile(settings_path)
            if not isinstance(data, dict):
                data = {}
            data['backup_max_count'] = int(value)
            safe_write_json(settings_path, data)
        except Exception:
            pass

    def toggle_acrylic_effect(self, state):
        val = state == Qt.CheckState.Checked.value
        self.save_acrylic_enabled(val)
        self.apply_acrylic_effect(val)
        self.append_log(f"🪟 Acrylic blur effect: {'ON' if val else 'OFF'}")
        self.apply_full_theme()

    def run_log_cleanup(self, mode):
        """Run cleanup operations safely with QThread-based worker."""
        self.append_log(f"🔄 Starting cleanup: {mode}...")
        
        class CleanupWorker(QThread):
            log_signal = pyqtSignal(str)
            done_signal = pyqtSignal()
            
            def __init__(self, mode, parent=None):
                super().__init__(parent)
                self.mode = mode
            
            def run(self):
                try:
                    def is_on_disk(title):
                        if not self.parent() or not hasattr(self.parent(), 'all_video_files'):
                            return True # Assume exists if we can't check
                        clean_lower = title.lower().strip()
                        clean_base, _ = os.path.splitext(clean_lower)
                        if getattr(self.parent(), '_video_index_exact', {}).get(clean_lower): return True
                        if getattr(self.parent(), '_video_index_base', {}).get(clean_base): return True
                        norm_query = ''.join(c for c in clean_base if c.isalnum())
                        if norm_query and getattr(self.parent(), '_video_index_clean', {}).get(norm_query): return True
                        # Fallback
                        for item in self.parent().all_video_files:
                            if isinstance(item, (list, tuple)) and len(item) > 3:
                                if clean_lower in item[3].lower() or clean_lower in str(item[0]).lower():
                                    return True
                        return False

                    if self.mode == "timecode":
                        try:
                            timecodes_path = all_file_paths['Backup'][2]  # timecode.json
                        except (KeyError, IndexError):
                            timecodes_path = all_file_paths.get('Video timecode logs', '')
                        
                        if not os.path.exists(timecodes_path):
                            self.log_signal.emit("⚠ Required files not found for timecode cleanup.")
                            return
                        
                        time_data_original = safe_readfile(timecodes_path)
                        if not isinstance(time_data_original, dict):
                            self.log_signal.emit("⚠ Timecode file is empty or invalid.")
                            return
                        
                        cleaned_db = {}
                        removed = 0
                        for key, val in time_data_original.items():
                            if is_on_disk(key):
                                if isinstance(val, list):
                                    val.sort(key=lambda x: x[1] if len(x) > 1 else 0, reverse=True)
                                    cleaned_db[key] = val[:2]
                                else:
                                    cleaned_db[key] = val
                            else:
                                removed += 1
                                
                        safe_write_json(timecodes_path, cleaned_db)
                        self.log_signal.emit(f"✅ Timecode cleanup done. Removed {removed} orphaned records.")
                        
                    elif self.mode == "screenshots":
                        screenshot_folder = all_file_paths['Last seen screenshot']
                        
                        if not os.path.exists(screenshot_folder):
                            self.log_signal.emit("⚠ Screenshot folder not found.")
                            return
                        
                        files = os.listdir(screenshot_folder)
                        deleted_count = 0
                        for f in files:
                            name_without_ext = os.path.splitext(f)[0]
                            if not is_on_disk(name_without_ext):
                                try:
                                    os.remove(os.path.join(screenshot_folder, f))
                                    deleted_count += 1
                                except:
                                    pass
                        self.log_signal.emit(f"✅ Screenshot cleanup done. Deleted {deleted_count} orphaned images.")
                        
                    elif self.mode == "slicer":
                        self.log_signal.emit("🔪 Slicing TV episodes (keeping last 5)...")
                        video_file_path = all_file_paths['Video Window Capture']
                        
                        if not os.path.exists(video_file_path):
                            self.log_signal.emit("⚠ Videos file not found.")
                            return
                        
                        video_history = safe_readfile(video_file_path)
                        
                        history_list = []
                        if isinstance(video_history, dict):
                            sorted_keys = sorted(video_history.keys(), key=lambda x: int(x) if x.isdigit() else 9999)
                            history_list = [video_history[k] for k in sorted_keys]
                        elif isinstance(video_history, list):
                            history_list = video_history
                            
                        # Group by series name
                        series_episodes = defaultdict(list)
                        for item in history_list:
                            clean = video_name_formatter(item)
                            match = tv_series_index(clean)
                            if match[1] is not None:
                                series_name = clean[:match[0][0]].strip()
                                series_episodes[series_name].append(item)
                                
                        to_delete = []
                        for series, eps in series_episodes.items():
                            if len(eps) > 5:
                                to_delete.extend(eps[:-5])
                                
                        cleaned_history = [x for x in history_list if x not in to_delete]
                        safe_writefile(video_file_path, cleaned_history)
                        self.log_signal.emit(f"✅ Slicer done. Removed {len(to_delete)} old episodes.")
                        
                    self.done_signal.emit()
                except Exception as e:
                    self.log_signal.emit(f"❌ Cleanup error: {e!s}")
        
        worker = CleanupWorker(mode, self)
        worker.log_signal.connect(self.append_log)
        worker.done_signal.connect(lambda: self.load_dashboard_cards())
        worker.start()
        self.threads.append(worker)

    def closeEvent(self, event):

        # Save geometry and state
        settings = _qsettings()
        settings.setValue("geometry", self.saveGeometry())
        settings.setValue("windowState", self.saveState())
        # Stop background threads cleanly
        self.append_log("🛑 Shutting down...")
        if hasattr(self, 'monitor_thread'):
            self.monitor_thread.running = False
            self.monitor_thread.wait(2000)
        
        if hasattr(self, 'gesture_thread'):
            self.gesture_thread.running = False
            self.gesture_thread.wait(2000)

        if hasattr(self, 'backup_thread'):
            self.backup_thread.stop()
            self.backup_thread.wait(2000)

        if hasattr(self, 'thumb_thread'):
            set_thumb_request_hook(None)
            self.thumb_thread.stop()
            self.thumb_thread.wait(2000)

        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Set Fusion style & dark palette BEFORE creating the main window
    # so there's no white flash during startup
    app.setStyle('Fusion')
    dark_palette = QPalette()
    dark_palette.setColor(QPalette.ColorRole.Window, QColor(15, 15, 30))
    dark_palette.setColor(QPalette.ColorRole.WindowText, QColor(226, 226, 240))
    dark_palette.setColor(QPalette.ColorRole.Base, QColor(22, 22, 46))
    dark_palette.setColor(QPalette.ColorRole.AlternateBase, QColor(18, 18, 42))
    dark_palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(30, 30, 58))
    dark_palette.setColor(QPalette.ColorRole.ToolTipText, QColor(226, 226, 240))
    dark_palette.setColor(QPalette.ColorRole.Text, QColor(226, 226, 240))
    dark_palette.setColor(QPalette.ColorRole.Button, QColor(22, 22, 46))
    dark_palette.setColor(QPalette.ColorRole.ButtonText, QColor(226, 226, 240))
    dark_palette.setColor(QPalette.ColorRole.BrightText, QColor(167, 139, 250))
    dark_palette.setColor(QPalette.ColorRole.Link, QColor(167, 139, 250))
    dark_palette.setColor(QPalette.ColorRole.Highlight, QColor(167, 139, 250))
    dark_palette.setColor(QPalette.ColorRole.HighlightedText, QColor(15, 15, 30))
    app.setPalette(dark_palette)

    # Create GUI but keep it hidden initially to prevent flash of unstyled content
    gui = PlayheadMainGUI()
    gui.setWindowOpacity(0.0)
    gui.show()

    # Smooth fade-in animation (0 → custom opacity over 450ms, OutExpo)
    _fade_anim = QPropertyAnimation(gui, b"windowOpacity")
    _fade_anim.setDuration(450)
    _fade_anim.setStartValue(0.0)
    _fade_anim.setEndValue(gui.window_opacity)
    _fade_anim.setEasingCurve(QEasingCurve.Type.OutExpo)
    _fade_anim.start()

    sys.exit(app.exec())
