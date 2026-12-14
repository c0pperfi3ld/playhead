"""Dependency inventory and installer for Playhead — standard library only.

Two consumers share this module:

* ``tools/install_deps.py`` — the command-line / first-run bootstrapper
* the app's **Settings → Python Dependencies** card, which lists what is
  installed and installs what is missing without leaving the window

Nothing here imports the packages it inspects: status comes from
``importlib.metadata``, so checking 14 distributions costs a few milliseconds
and can never pull in PyQt6, numpy or anything else.
"""

from __future__ import annotations

import importlib.metadata as _md
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
REQUIREMENTS_FILE = os.path.join(ROOT, "requirements.txt")
OPTIONAL_REQUIREMENTS_FILE = os.path.join(ROOT, "requirements-optional.txt")


def _clean_line(raw: str) -> str:
    line = raw.split("#", 1)[0].strip()
    if ";" in line:  # environment marker: evaluate-not needed, list it as a note
        line = line.split(";", 1)[0].strip()
    return line


_REQ_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._\-]*)\s*(\[[^\]]*\])?\s*(.*)$")


def parse_requirements(path: str = REQUIREMENTS_FILE) -> list[dict]:
    """requirements.txt → [{'name', 'extras', 'spec', 'requirement'}]."""
    if not os.path.isfile(path):
        return []
    out: list[dict] = []
    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = _clean_line(raw)
            if not line or line.startswith("-"):
                continue
            m = _REQ_RE.match(line)
            if not m:
                continue
            out.append({
                "name": m.group(1),
                "extras": (m.group(2) or ""),
                "spec": m.group(3).strip(),
                "requirement": line,
            })
    return out


def installed_version(name: str):
    """Version string of an installed distribution, or None."""
    try:
        return _md.version(name)
    except _md.PackageNotFoundError:
        return None
    except Exception:  # a broken dist-info must not break the status table
        return None


def status(requirements_path: str = REQUIREMENTS_FILE) -> list[dict]:
    rows = []
    for req in parse_requirements(requirements_path):
        version = installed_version(req["name"])
        rows.append({**req, "version": version, "ok": version is not None})
    return rows


def missing(requirements_path: str = REQUIREMENTS_FILE) -> list[dict]:
    return [row for row in status(requirements_path) if not row["ok"]]


def summary(requirements_path: str = REQUIREMENTS_FILE) -> str:
    rows = status(requirements_path)
    ok = sum(1 for r in rows if r["ok"])
    return f"{ok} of {len(rows)} packages installed"


def is_venv(python_exe: str = sys.executable) -> bool:
    """True when ``python_exe`` lives inside a virtual environment."""
    here = os.path.dirname(os.path.abspath(python_exe))
    # <venv>/Scripts/python.exe (Windows) or <venv>/bin/python (POSIX)
    for candidate in (os.path.dirname(here), os.path.dirname(os.path.dirname(here))):
        if os.path.isfile(os.path.join(candidate, "pyvenv.cfg")):
            return True
    return False


def _no_window_kwargs() -> dict:
    if os.name != "nt":
        return {}
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0
    return {"startupinfo": si, "creationflags": 0x08000000}  # CREATE_NO_WINDOW


def run_stream(cmd: list[str], log=print, cwd: str | None = None) -> tuple[int, str]:
    """Run a command, forward every output line to ``log``, return (rc, tail)."""
    log("$ " + " ".join(cmd))
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=cwd or ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            **_no_window_kwargs(),
        )
    except OSError as exc:
        log(f"! could not start: {exc}")
        return 127, str(exc)

    tail: list[str] = []
    assert proc.stdout is not None
    for line in proc.stdout:
        line = line.rstrip()
        if not line:
            continue
        tail.append(line)
        if len(tail) > 200:
            tail.pop(0)
        log(line)
    rc = proc.wait()
    log(f"exit code {rc}")
    return rc, "\n".join(tail)


def create_venv(path: str, log=print) -> str | None:
    """Create (or reuse) a virtual environment and return its python path."""
    python_exe = venv_python(path)
    if python_exe:
        log(f"Reusing virtual environment at {path}")
        return python_exe
    log(f"Creating virtual environment at {path}")
    rc, _ = run_stream([sys.executable, "-m", "venv", path], log=log)
    if rc != 0:
        return None
    python_exe = venv_python(path)
    if not python_exe:
        log("! venv created but no python executable was found")
        return None
    run_stream([python_exe, "-m", "ensurepip", "--upgrade"], log=log)
    return python_exe


def venv_python(path: str) -> str | None:
    for rel in (os.path.join("Scripts", "python.exe"), os.path.join("bin", "python")):
        candidate = os.path.join(path, rel)
        if os.path.isfile(candidate):
            return candidate
    return None


def install(
    python_exe: str = sys.executable,
    requirements_path: str = REQUIREMENTS_FILE,
    packages: list[str] | None = None,
    use_user: bool = False,
    upgrade: bool = False,
    log=print,
) -> int:
    """pip-install either ``packages`` or a requirements file. Returns exit code."""
    cmd = [python_exe, "-m", "pip", "install", "--disable-pip-version-check", "--no-input"]
    if use_user:
        cmd.append("--user")
    if upgrade:
        cmd.append("--upgrade")
    if packages:
        cmd.extend(packages)
    else:
        cmd.extend(["-r", requirements_path])

    rc, tail = run_stream(cmd, log=log)
    if rc != 0 and not use_user and not is_venv(python_exe):
        log("Retrying with --user (the interpreter's site-packages may not be writable)...")
        cmd.insert(cmd.index("install") + 1, "--user")
        rc, tail = run_stream(cmd, log=log)
    if rc != 0:
        log("pip failed. Last output:")
        log(tail[-1500:] if len(tail) > 1500 else tail)
    return rc


def system_tools() -> list[dict]:
    """Binary dependencies pip cannot supply."""
    out = []
    tesseract = shutil.which("tesseract")
    if not tesseract:
        candidates = []
        for env in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432"):
            base = os.environ.get(env)
            if base:
                candidates.append(os.path.join(base, "Tesseract-OCR", "tesseract.exe"))
        tesseract = next((p for p in candidates if os.path.isfile(p)), None)
    out.append({
        "name": "Tesseract-OCR",
        "ok": bool(tesseract),
        "detail": tesseract or "not found on PATH",
        "hint": "Optional — only the PotPlayer timecode OCR needs it. "
                "https://github.com/UB-Mannheim/tesseract/wiki",
    })
    return out


if __name__ == "__main__":  # tiny self-check: python deps_manager.py
    for row in status():
        mark = "OK  " if row["ok"] else "MISS"
        print(f"{mark} {row['name']:<24} {row['version'] or row['spec'] or ''}")
    for tool in system_tools():
        print(f"{'OK  ' if tool['ok'] else 'MISS'} {tool['name']:<24} {tool['detail']}")
