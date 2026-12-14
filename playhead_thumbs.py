"""Disk-backed thumbnail cache for the Playhead video screenshots.

Why this exists
---------------
The screenshots written by the PotPlayer monitor are full-size PNGs: 113 files,
60.8 MB total, ~1.03 megapixels each (up to 2560x1408). Building the dashboard
used to mean decoding and LANCZOS-scaling one of those per card *on the GUI
thread* -- measured at ~16 ms per card, i.e. 527 ms before the first 30 cards
appeared.

This module keeps a 640 px-wide progressive JPEG sidecar per screenshot. A card
then decodes a ~35 KB image instead, which measures under 1 ms. Freshness is
checked with a single stat(): a thumb is valid when its mtime is >= the source's.

Everything degrades gracefully: if Pillow is unavailable, `available()` is
False and the caller falls back to the original full-size path.
"""

from __future__ import annotations

import hashlib
import os
import threading

THUMB_WIDTH = 640
JPEG_QUALITY = 82
# Below this, decoding the source is already cheap enough to not bother.
MIN_SOURCE_BYTES = 250 * 1024

try:  # Pillow is a hard requirement of the app already, but never assume.
    from PIL import Image

    _PIL_OK = True
except Exception:  # noqa: BLE001  pragma: no cover - defensive
    Image = None  # type: ignore[assignment]
    _PIL_OK = False

_lock = threading.Lock()


def available() -> bool:
    return _PIL_OK


_dir_cache: dict[str, str] = {}


def thumbs_dir(vault_dir: str) -> str:
    """Thumb directory, resolved once. os.makedirs() per call cost ~90 ms per
    dashboard build (143 calls, each a syscall) before this was memoised."""
    cached = _dir_cache.get(vault_dir)
    if cached is None:
        cached = os.path.join(vault_dir, "thumbs")
        os.makedirs(cached, exist_ok=True)
        _dir_cache[vault_dir] = cached
    return cached


def thumb_path(src: str, vault_dir: str) -> str:
    """Deterministic thumb filename for a source image."""
    key = hashlib.sha1(os.path.abspath(src).encode("utf-8", "replace")).hexdigest()[:20]
    return os.path.join(thumbs_dir(vault_dir), key + ".jpg")


def thumb_if_fresh(src: str, vault_dir: str) -> str | None:
    """Return the thumb path iff it exists and is at least as new as the source."""
    if not _PIL_OK or not src:
        return None
    dst = thumb_path(src, vault_dir)
    try:
        if os.path.getmtime(dst) >= os.path.getmtime(src):
            return dst
    except OSError:
        return None
    return None


def ensure_thumb(src: str, vault_dir: str, force: bool = False) -> str | None:
    """Create/refresh the thumb for `src`. Returns the path, or None on failure."""
    if not _PIL_OK or not src or not os.path.isfile(src):
        return None
    if not force:
        fresh = thumb_if_fresh(src, vault_dir)
        if fresh:
            return fresh

    dst = thumb_path(src, vault_dir)
    tmp = f"{dst}.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        with Image.open(src) as im:  # type: ignore[union-attr]
            im = im.convert("RGB")
            w, h = im.size
            if w > THUMB_WIDTH:
                new_h = max(1, round(h * THUMB_WIDTH / w))
                im = im.resize((THUMB_WIDTH, new_h), Image.Resampling.LANCZOS)  # type: ignore[union-attr]
            im.save(tmp, "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
        os.replace(tmp, dst)
        return dst
    except Exception:  # noqa: BLE001 - a broken screenshot must never crash the UI
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        return None


def warm_directory(src_dir: str, vault_dir: str, on_ready=None, should_stop=None) -> int:
    """Generate missing thumbs for every image in `src_dir`, oldest first.

    Returns the number of thumbs produced. Designed to be run from a worker
    thread; `on_ready(path)` is called per generated thumb.
    """
    if not _PIL_OK or not os.path.isdir(src_dir):
        return 0
    try:
        entries = [e for e in os.listdir(src_dir)
                   if e.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".bmp"))]
    except OSError:
        return 0

    # Do the cheapest/most-recently-useful first: newest screenshots are the
    # ones a "recently watched" dashboard is about to ask for.
    def _mtime(name):
        try:
            return -os.path.getmtime(os.path.join(src_dir, name))
        except OSError:
            return 0

    entries.sort(key=_mtime)
    made = 0
    for name in entries:
        if should_stop is not None and should_stop():
            break
        src = os.path.join(src_dir, name)
        with _lock:
            if thumb_if_fresh(src, vault_dir):
                continue
        if ensure_thumb(src, vault_dir):
            made += 1
            if on_ready is not None:
                try:
                    on_ready(src)
                except Exception:  # noqa: BLE001
                    pass
    return made
