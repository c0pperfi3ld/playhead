"""Lazy video metadata (resolution / duration / fps) with a disk cache.

`get_video_properties` is listed in requirements but is not actually installed
here, so this uses OpenCV, which is present. Opening a video file costs 50-200 ms
(a network drive costs far more), so nothing is probed on the GUI thread:

  * `meta_for(path)` returns cached metadata instantly, or None and queues a probe
  * `MetaWarmer` does the probing on a worker thread and signals when a result
    lands, at which point the UI can enrich the card it was already showing
  * results are persisted to ``Vault/video_meta.json`` keyed by path+size+mtime,
    so each file is probed exactly once
"""

from __future__ import annotations

import json
import os
import threading

_CACHE_FILE = None
_cache: dict[str, dict] = {}
_lock = threading.Lock()
_dirty = False


def configure(vault_dir: str) -> str:
    """Point the cache at a vault directory and load it. Returns the cache path."""
    global _CACHE_FILE, _cache
    _CACHE_FILE = os.path.join(vault_dir, "video_meta.json")
    try:
        if os.path.exists(_CACHE_FILE):
            with open(_CACHE_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                _cache = loaded
    except Exception:  # noqa: BLE001 - a corrupt cache must not break startup
        _cache = {}
    return _CACHE_FILE


def _key(path: str) -> str | None:
    try:
        st = os.stat(path)
    except OSError:
        return None
    return f"{os.path.abspath(path)}|{st.st_size}|{int(st.st_mtime)}"


def meta_for(path: str) -> dict | None:
    """Cached metadata for `path`, or None if it has never been probed."""
    if not path:
        return None
    k = _key(path)
    if k is None:
        return None
    with _lock:
        return _cache.get(k)


def probe(path: str) -> dict | None:
    """Read resolution/duration with OpenCV. Blocking - call from a worker only."""
    if not path or not os.path.isfile(path):
        return None
    info = None
    try:
        import cv2  # imported late: ~180 ms of module load
        cap = cv2.VideoCapture(path)
        if cap.isOpened():
            fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
            frames = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0
            w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
            h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
            duration = (frames / fps) if fps > 0 else 0.0
            if w and h:
                info = {
                    "w": w,
                    "h": h,
                    "duration": round(duration, 1),
                    "fps": round(fps, 2),
                }
        cap.release()
    except Exception:  # noqa: BLE001 - unreadable file, missing codec, ...
        return None

    if info is None:
        return None
    k = _key(path)
    if k:
        with _lock:
            global _dirty
            _cache[k] = info
            _dirty = True
    return info


def save() -> None:
    global _dirty
    with _lock:
        if not _dirty or not _CACHE_FILE:
            return
        snapshot = dict(_cache)
        _dirty = False
    try:
        os.makedirs(os.path.dirname(_CACHE_FILE), exist_ok=True)
        tmp = f"{_CACHE_FILE}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(snapshot, f)
        os.replace(tmp, _CACHE_FILE)
    except Exception:  # noqa: BLE001
        pass


def format_duration(seconds: float) -> str:
    if not seconds or seconds <= 0:
        return ""
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, _s = divmod(rem, 60)
    return f"{h}h {m:02d}m" if h else f"{m}m"


def quality_label(w: int, h: int) -> str:
    """2160p / 1440p / 1080p / 720p / 480p from the short edge."""
    if not h:
        return ""
    for limit, label in ((2000, "2160p"), (1300, "1440p"), (1000, "1080p"),
                         (700, "720p"), (500, "480p"), (300, "360p")):
        if h >= limit:
            return label
    return f"{h}p"


class MetaWarmer(threading.Thread):
    """Worker that probes queued files one at a time and signals each result."""

    def __init__(self, on_ready=None, should_stop=None):
        super().__init__(daemon=True)
        self._on_ready = on_ready
        self._should_stop = should_stop or (lambda: False)
        self._queue: list[str] = []
        self._seen: set[str] = set()
        self._cond = threading.Condition()

    def request(self, path: str):
        if not path:
            return
        k = _key(path)
        if k is None:
            return
        with self._cond:
            if k in self._seen:
                return
            self._seen.add(k)
            self._queue.append(path)
            self._cond.notify()

    def run(self):
        while not self._should_stop():
            with self._cond:
                if not self._queue:
                    self._cond.wait(timeout=0.4)
                    continue
                path = self._queue.pop(0)
            info = probe(path)
            if info and self._on_ready is not None:
                try:
                    self._on_ready(path, info)
                except Exception:  # noqa: BLE001
                    pass
            save()
        save()
