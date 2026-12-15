"""Run a Slate browser suite without Hermes.

    python3 tests/run_suite.py tests/undo_suite.py

Installs the Hermes browser helpers as globals, then executes the suite file
exactly as the browser tool would.
"""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import browser_shim  # noqa: E402

browser_shim.install_globals()

target = Path(sys.argv[1]) if len(sys.argv) > 1 else (HERE / "undo_suite.py")
runpy.run_path(str(target), run_name="__main__")
