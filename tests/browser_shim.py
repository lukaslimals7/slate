"""Browser helpers for running the Slate suites without Hermes.

The suites were written for Hermes' browser tool, which provides ``cdp``,
``js``, ``new_tab``, ``goto_url`` and ``wait_for_load`` as globals. This shim
implements the same surface on top of a headless Chromium/Brave driven through
tests/cdp_driver.mjs, so the suites run unchanged from a plain shell.

Usage:
    python3 tests/run_suite.py tests/undo_suite.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
DRIVER = HERE / "cdp_driver.mjs"


class _Driver:
    def __init__(self) -> None:
        self._proc = None
        self._lock = threading.Lock()
        self._next = 1

    def _start(self) -> None:
        if self._proc and self._proc.poll() is None:
            return
        self._proc = subprocess.Popen(
            ["node", str(DRIVER)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            cwd=str(HERE.parent),
        )

    def call(self, cmd: str, args: dict | None = None):
        self._start()
        with self._lock:
            req_id = self._next
            self._next += 1
            assert self._proc and self._proc.stdin and self._proc.stdout
            self._proc.stdin.write(json.dumps({"id": req_id, "cmd": cmd, "args": args or {}}) + "\n")
            self._proc.stdin.flush()
            while True:
                line = self._proc.stdout.readline()
                if not line:
                    err = self._proc.stderr.read() if self._proc.stderr else ""
                    raise RuntimeError("cdp driver exited: " + err[-2000:])
                try:
                    msg = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if msg.get("id") != req_id:
                    continue
                if not msg.get("ok"):
                    raise RuntimeError(msg.get("error") or "cdp error")
                return msg.get("result")

    def close(self) -> None:
        if not self._proc:
            return
        try:
            self.call("close")
        except Exception:
            pass
        try:
            self._proc.terminate()
        except Exception:
            pass
        self._proc = None


_driver = _Driver()


def cdp(method: str, **params):
    return _driver.call("cdp", {"method": method, "params": params})


def js(expr: str):
    return _driver.call("js", {"expr": expr})


def new_tab(url: str):
    return _driver.call("new_tab", {"url": url})


def goto_url(url: str):
    return _driver.call("goto", {"url": url})


def wait_for_load():
    return _driver.call("wait_load")


def shutdown() -> None:
    _driver.close()


def install_globals() -> None:
    import builtins

    for name in ("cdp", "js", "new_tab", "goto_url", "wait_for_load"):
        setattr(builtins, name, globals()[name])
    import atexit

    atexit.register(shutdown)
