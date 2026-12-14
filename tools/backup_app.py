"""Snapshot the app's source tree into ``Backup/backup_<timestamp>/``.

Why this exists
---------------
``playhead.py`` is edited in place. ``git status`` in this repo carries a lot
of unrelated staged/deleted entries, so a bad edit is not one ``git checkout``
away. This script makes a restorable, self-describing snapshot before a change
and can put it back.

What is copied
--------------
* every ``*.py`` / ``*.md`` / ``*.toml`` / ``*.txt`` / ``*.spec`` / ``*.bat`` /
  ``*.json`` in the repo root
* ``tests/`` and ``tools/`` in full
* ``images/`` only with ``--with-assets`` (96 MB of PNG assets)

Deliberately skipped: ``Vault/`` (live personal data, has its own rotating
backup worker), ``Backup/``, ``build/``, ``dist/``, ``mockups/``, ``.git/``,
``__pycache__/``, ``.venv/``. A snapshot is source, not user data.

Usage
-----
    python tools/backup_app.py                  # snapshot + rotate old ones
    python tools/backup_app.py --with-assets    # include images/
    python tools/backup_app.py --list           # list snapshots
    python tools/backup_app.py --restore DIR    # restore a snapshot over the app
    python tools/backup_app.py --keep 5         # retention for app snapshots

Only snapshots carrying a ``manifest.json`` with ``"kind": "app"`` are ever
rotated or overwritten, so the older hand-made backups stay untouched.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKUP_ROOT = os.path.join(ROOT, "Backup")

ROOT_FILE_GLOBS = ("*.py", "*.md", "*.toml", "*.txt", "*.spec", "*.bat", "*.json")
SOURCE_DIRS = ("tests", "tools")
ASSET_DIRS = ("images",)
SKIP_DIRS = {
    "Backup", "Vault", "build", "dist", "mockups", "Antigravity", ".git",
    ".idea", ".vscode", ".benchmarks", "__pycache__", ".venv", ".pytest_cache",
    ".ruff_cache", "node_modules",
}
SKIP_SUFFIXES = (".pyc", ".pyo", ".log", ".tmp", ".bak")


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def collect(with_assets: bool) -> list[str]:
    """Return repo-relative paths of every file a snapshot should contain."""
    found: list[str] = []
    for pattern in ROOT_FILE_GLOBS:
        import glob

        for full in glob.glob(os.path.join(ROOT, pattern)):
            if os.path.isfile(full):
                found.append(os.path.relpath(full, ROOT))

    dirs = list(SOURCE_DIRS) + (list(ASSET_DIRS) if with_assets else [])
    for dname in dirs:
        base = os.path.join(ROOT, dname)
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
            for name in filenames:
                if name.endswith(SKIP_SUFFIXES):
                    continue
                full = os.path.join(dirpath, name)
                found.append(os.path.relpath(full, ROOT))

    # A snapshot of a snapshot is never useful.
    return sorted(p for p in found if not p.replace(os.sep, "/").startswith("Backup/"))


def app_snapshots() -> list[str]:
    """Timestamped backup dirs that were produced by this tool, oldest first."""
    if not os.path.isdir(BACKUP_ROOT):
        return []
    out = []
    for name in os.listdir(BACKUP_ROOT):
        path = os.path.join(BACKUP_ROOT, name)
        manifest = os.path.join(path, "manifest.json")
        if not (name.startswith("backup_") and os.path.isdir(path) and os.path.isfile(manifest)):
            continue
        try:
            with open(manifest, "r", encoding="utf-8") as f:
                if json.load(f).get("kind") == "app":
                    out.append(path)
        except (OSError, ValueError):
            continue
    return sorted(out, key=os.path.basename)


def create(with_assets: bool, keep: int, dry_run: bool = False) -> str:
    files = collect(with_assets)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    dest = os.path.join(BACKUP_ROOT, f"backup_{stamp}")
    if dry_run:
        print(f"[dry-run] would write {len(files)} files to {dest}")
        return dest

    os.makedirs(dest, exist_ok=True)
    manifest_files: dict[str, dict] = {}
    total = 0
    for rel in files:
        src = os.path.join(ROOT, rel)
        dst = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        size = os.path.getsize(src)
        total += size
        manifest_files[rel.replace(os.sep, "/")] = {"size": size, "sha256": sha256(src)}

    manifest = {
        "kind": "app",
        "created": time.strftime("%Y-%m-%d %H:%M:%S"),
        "root": ROOT,
        "with_assets": with_assets,
        "file_count": len(manifest_files),
        "total_bytes": total,
        "files": manifest_files,
    }
    with open(os.path.join(dest, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1, sort_keys=True)

    rotate(keep)
    print(f"Backed up {len(manifest_files)} files ({total / 1024 / 1024:.1f} MB) to {dest}")
    return dest


def rotate(keep: int) -> None:
    snaps = app_snapshots()
    if keep <= 0 or len(snaps) <= keep:
        return
    for old in snaps[:-keep]:
        try:
            shutil.rmtree(old)
            print(f"Rotated out {os.path.basename(old)}")
        except OSError as exc:
            print(f"Could not remove {old}: {exc}")


def restore(snapshot: str) -> int:
    snapshot = os.path.abspath(snapshot)
    manifest_path = os.path.join(snapshot, "manifest.json")
    if not os.path.isfile(manifest_path):
        print(f"No manifest.json in {snapshot} - refusing to restore blindly.")
        return 2
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    if manifest.get("kind") != "app":
        print("That snapshot was not made by this tool; restore it by hand.")
        return 2

    restored = 0
    for rel in manifest.get("files", {}):
        src = os.path.join(snapshot, rel.replace("/", os.sep))
        dst = os.path.join(ROOT, rel.replace("/", os.sep))
        if not os.path.isfile(src):
            print(f"missing in snapshot: {rel}")
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        restored += 1
    print(f"Restored {restored} files from {os.path.basename(snapshot)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Snapshot / restore the app source.")
    ap.add_argument("--with-assets", action="store_true", help="also copy images/ (96 MB)")
    ap.add_argument("--keep", type=int, default=10, help="app snapshots to retain (default 10)")
    ap.add_argument("--dry-run", action="store_true", help="report without writing")
    ap.add_argument("--list", action="store_true", help="list existing app snapshots")
    ap.add_argument("--restore", metavar="DIR", help="restore a snapshot over the app")
    args = ap.parse_args(argv)

    if args.list:
        snaps = app_snapshots()
        if not snaps:
            print("No app snapshots yet.")
        for s in snaps:
            with open(os.path.join(s, "manifest.json"), "r", encoding="utf-8") as f:
                m = json.load(f)
            print(f"{os.path.basename(s)}  {m['file_count']:>4} files  {m['total_bytes'] / 1024 / 1024:6.1f} MB  {m['created']}")
        return 0
    if args.restore:
        return restore(args.restore)
    create(args.with_assets, args.keep, args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
