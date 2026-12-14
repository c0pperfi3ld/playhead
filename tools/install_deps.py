#!/usr/bin/env python3
"""Install every Python library Playhead needs — one command, no manual pip hunting.

Default behaviour installs into the interpreter running this script (the same
one that will run the app), retrying with ``--user`` if site-packages is not
writable. Pass ``--venv`` to build an isolated environment instead.

    py -3 tools/install_deps.py              # install missing libs, then verify
    py -3 tools/install_deps.py --check      # report only, install nothing
    py -3 tools/install_deps.py --venv       # create .venv here and fill it
    py -3 tools/install_deps.py --venv %LOCALAPPDATA%/Playhead/venv
    py -3 tools/install_deps.py --all        # reinstall the whole requirements file
    py -3 tools/install_deps.py --upgrade    # upgrade every listed package

Exit codes: 0 everything importable · 1 something is still missing · 2 fatal.

Tip: ``run.bat`` calls this automatically when a dependency is missing, so a
fresh machine only needs Python 3.10+ and a double-click.
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import deps_manager as dm  # noqa: E402  (path set up above)


def _print_status(rows, tools, log=print) -> int:
    if not rows:
        log("! requirements.txt was not found - nothing to check.")
        return 2
    missing = 0
    for row in rows:
        if row["ok"]:
            log(f"  OK    {row['name']:<24} {row['version']}")
        else:
            missing += 1
            log(f"  MISS  {row['name']:<24} needed {row['spec'] or '(any)'}")
    for tool in tools:
        log(f"  {'OK   ' if tool['ok'] else 'MISS '} {tool['name']:<24} {tool['detail']}")
    log("")
    log(f"{len(rows) - missing} of {len(rows)} Python packages installed.")
    return 0 if missing == 0 else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Install Playhead's Python dependencies.")
    ap.add_argument("--check", action="store_true", help="report status only")
    ap.add_argument("--verify", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--venv", nargs="?", const=os.path.join(ROOT, ".venv"), metavar="PATH",
                    help="create/reuse a virtual environment at PATH (default: .venv)")
    ap.add_argument("--requirements", default=dm.REQUIREMENTS_FILE, metavar="FILE")
    ap.add_argument("--all", action="store_true", help="install the whole file, not only missing rows")
    ap.add_argument("--upgrade", action="store_true", help="pass --upgrade to pip")
    ap.add_argument("--no-system-tools", action="store_true", help="skip the Tesseract report")
    args = ap.parse_args(argv)

    log = print
    target_python = sys.executable

    if args.venv:
        venv_path = os.path.abspath(os.path.expandvars(os.path.expanduser(args.venv)))
        venv_python = dm.create_venv(venv_path, log=log)
        if not venv_python:
            log("! could not create the virtual environment")
            return 2
        target_python = venv_python

    log(f"Python:      {sys.version.split()[0]}  ({target_python})")
    log(f"Requirements {args.requirements}")
    log("")

    tools = [] if args.no_system_tools else dm.system_tools()
    rows = dm.status(args.requirements)

    if args.check or args.verify:
        return _print_status(rows, tools, log=log)

    missing = [row for row in rows if not row["ok"]]
    _print_status(rows, tools, log=log)

    if not missing and not args.all and not args.upgrade:
        log("")
        log("Everything is already installed - nothing to do.")
        return 0

    log("")
    log(f"Installing {'the full requirements file' if args.all else f'{len(missing)} missing package(s)'}...")
    log("")

    if args.all:
        rc = dm.install(target_python, args.requirements, use_user=True, upgrade=args.upgrade, log=log)
    else:
        packages = [row["requirement"] for row in missing]
        rc = dm.install(target_python, args.requirements, packages=packages,
                        use_user=True, upgrade=args.upgrade, log=log)
    if rc != 0:
        log("")
        log("pip reported a failure. Fix the message above (usually a network or")
        log("compiler problem) and run this script again - it is safe to repeat.")
        return 1

    # Verify with the target interpreter, not the one running this script.
    log("")
    log("Verifying with the target interpreter...")
    if target_python != sys.executable:
        rc, _ = dm.run_stream(
            [target_python, os.path.abspath(__file__), "--verify", "--requirements", args.requirements],
            log=lambda line: None,
        )
        if rc != 0:
            log("! verification failed inside the virtual environment")
            return 1
        log("All packages importable in the virtual environment.")
    else:
        if dm.missing(args.requirements):
            log("! pip finished but some packages are still missing")
            return 1
        log("All packages importable.")
    if tools:
        for tool in tools:
            if not tool["ok"]:
                log(f"Note: {tool['name']} is not installed — {tool['hint']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
