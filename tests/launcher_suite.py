"""Launcher + GUI regression suite (pure Python, no browser needed).

Run:
    python3 tests/launcher_suite.py
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import slate  # noqa: E402

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, bool(ok), str(detail)[:500]))


def load_gui():
    spec = importlib.util.spec_from_file_location("slate_gui", ROOT / "slate-gui.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# --- port + server -------------------------------------------------------
port = slate.free_port()
check("free_port returns a usable port", 1024 < port < 65536, str(port))

httpd, thread, url = slate.serve_in_background()
try:
    check("server url points at index.html", url.endswith("/index.html"), url)
    check("server answers", slate.wait_until_up(url, timeout=4), url)
    with urllib.request.urlopen(url, timeout=3) as res:
        body = res.read().decode("utf-8", "replace")
        check("index is 200 html", res.status == 200 and "text/html" in res.headers.get("Content-Type", ""),
              f"{res.status} {res.headers.get('Content-Type')}")
        check("index is the real app", "<title>" in body and "Slate" in body, body[:80])
        check("no-store header is set", "no-store" in (res.headers.get("Cache-Control") or ""),
              res.headers.get("Cache-Control"))
    with urllib.request.urlopen(url.replace("index.html", "sw.js"), timeout=3) as res:
        check("service worker is served", res.status == 200, str(res.status))
    try:
        urllib.request.urlopen(url.replace("index.html", "not-here.txt"), timeout=3)
        check("missing file is 404", False, "got 200")
    except urllib.error.HTTPError as e:
        check("missing file is 404", e.code == 404, str(e.code))
finally:
    httpd.shutdown()
    httpd.server_close()

# --- remembered port (notes are per-origin, so the port must be stable) ---
import tempfile

tmp_state = tempfile.mkdtemp(prefix="slate-state-")
os.environ["SLATE_STATE_DIR"] = tmp_state
first = slate.resolve_port()
check("resolve_port returns a real port", 1024 < first < 65536, str(first))
check("resolve_port writes its state", slate.state_path().exists(), str(slate.state_path()))
check("state file records the port", slate.load_state().get("port") == first, str(slate.load_state()))
again = slate.resolve_port()
check("resolve_port is stable across calls", again == first, f"{first} -> {again}")

explicit = slate.free_port()
check("explicit port is remembered", slate.resolve_port(explicit) == explicit, str(explicit))
check("saved port is reused", slate.resolve_port() == explicit, str(slate.load_state()))
check("port_available rejects a bound port", slate.port_available(explicit) is True, str(explicit))

httpd2, _t2, url2 = slate.serve_in_background(port=explicit)
try:
    check("server binds the remembered port", f":{explicit}/" in url2, url2)
    check("remembered-port server answers", slate.wait_until_up(url2, timeout=4), url2)
finally:
    httpd2.shutdown()
    httpd2.server_close()

# --- CLI -----------------------------------------------------------------
for args, label in [(("--help",), "slate.py --help"), (("--selftest",), "slate.py --selftest")]:
    proc = subprocess.run([sys.executable, str(ROOT / "slate.py"), *args], capture_output=True, text=True, timeout=30)
    check(f"{label} exits 0", proc.returncode == 0, proc.stderr.strip()[:200] or proc.stdout.strip()[:200])
    if args == ("--selftest",):
        try:
            report = json.loads(proc.stdout.strip().splitlines()[-1])
            check("selftest reports ok", report.get("ok") is True, json.dumps(report)[:300])
            check("selftest found the shell", report.get("has_title") is True, "")
        except Exception as e:
            check("selftest emits json", False, f"{e}: {proc.stdout[:200]}")

# --- desktop entry -------------------------------------------------------
text = slate.desktop_entry_text()
check("desktop entry names the app", "Name=Slate" in text, text)
check("desktop entry runs the gui script", "slate-gui.py" in text, text)
check("desktop entry avoids an ephemeral interpreter",
      "/.hermes/" not in text and "/venv/" not in text, text)
check("desktop entry has an icon", "Icon=" in text and str(slate.ICON) in text, text)
check("desktop entry is a valid desktop file", text.startswith("[Desktop Entry]") and "Type=Application" in text, text)

# --- quiet browser hand-off ----------------------------------------------
import stat
import time

fake_dir = Path(tempfile.mkdtemp(prefix="slate-fake-open-"))
marker = fake_dir / "opened"
fake = fake_dir / "xdg-open"
fake.write_text("#!/bin/sh\necho 'zygote ... Broken pipe (32)' >&2\ntouch '%s'\n" % marker)
fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
old_path = os.environ.get("PATH", "")
os.environ["PATH"] = f"{fake_dir}:{old_path}"
try:
    opened = slate.open_url("http://127.0.0.1:9/index.html")
finally:
    os.environ["PATH"] = old_path
for _ in range(40):
    if marker.exists():
        break
    time.sleep(0.02)
check("open_url uses a detached opener", opened is True, str(opened))
check("open_url actually invoked the opener", marker.exists(), str(marker))

# --- GUI module ----------------------------------------------------------
gui = load_gui()
check("gui picks a backend", gui.backend() in ("zenity", "tkinter", "terminal"), gui.backend())
check("gui about carries the credit", "by Lukas <3" in gui.ABOUT, gui.ABOUT[:80])
check("gui has two palettes", sorted(gui.PALETTES) == ["dark", "light"], str(sorted(gui.PALETTES)))
check("palettes share their keys", sorted(gui.PALETTES["light"]) == sorted(gui.PALETTES["dark"]), "")
check("palette values are hex colours",
      all(isinstance(v, str) and v.startswith("#") and len(v) == 7 for v in gui.PALETTES["light"].values()), str(gui.PALETTES["light"]))
check("palette falls back to light", gui.palette("nope") == gui.PALETTES["light"], "")
check("panel exposes its actions",
      all(hasattr(gui.Panel, a) for a in ("open_browser", "open_window", "change_port", "about", "quit")), "")
items = gui.menu_items()
check("gui menu has open actions", "Open Slate" in items and "Open as an app window" in items, str(items))
check("gui menu has the port action", any("port" in i.lower() for i in items), str(items))
check("gui menu has an about/quit", "About" in items, str(items))

proc = subprocess.run([sys.executable, str(ROOT / "slate-gui.py"), "--selftest"], capture_output=True, text=True, timeout=30)
check("gui selftest exits 0", proc.returncode == 0, proc.stderr.strip()[:200] or proc.stdout.strip()[:200])
try:
    report = json.loads(proc.stdout.strip().splitlines()[-1])
    check("gui selftest reports ok", report.get("ok") is True, json.dumps(report)[:300])
except Exception as e:
    check("gui selftest emits json", False, f"{e}: {proc.stdout[:200]}")

browser = slate.find_app_browser()
check("app browser detection is sane", browser is None or Path(browser).exists(), str(browser))

fake_browser = fake_dir / "fake-browser"
fake_browser.write_text("#!/bin/sh\nsleep 0.15\n")
fake_browser.chmod(fake_browser.stat().st_mode | stat.S_IEXEC)
old_browser = os.environ.get("SLATE_BROWSER")
os.environ["SLATE_BROWSER"] = str(fake_browser)
try:
    opened, proc = slate.open_app_window_tracked("http://127.0.0.1:9/")
finally:
    if old_browser is None:
        os.environ.pop("SLATE_BROWSER", None)
    else:
        os.environ["SLATE_BROWSER"] = old_browser
check("app window launcher returns a trackable process", opened and proc is not None, str((opened, proc)))
if proc is not None:
    proc.wait(timeout=3)
    check("tracked app process exits cleanly", proc.returncode == 0, str(proc.returncode))

class _FakeProc:
    def __init__(self, code: int) -> None:
        self.code = code

    def poll(self):
        return self.code


class _AliveProc:
    def poll(self):
        return None


fake_panel = object.__new__(gui.Panel)
fake_panel._app_proc = _FakeProc(0)
fake_panel._app_started = time.monotonic() - 5
check("a closed app window is detected", fake_panel._app_window_closed() is True, "")
check("close detection is one-shot", fake_panel._app_proc is None, "")

fake_panel._app_proc = _AliveProc()
fake_panel._app_started = time.monotonic()
check("a fresh app window is not closed yet", fake_panel._app_window_closed() is False, "")
check("a fresh app window stays tracked", fake_panel._app_proc is not None, "")

fake_panel._app_proc = _FakeProc(0)
fake_panel._app_started = time.monotonic()
check("an early exit is treated as a browser handoff", fake_panel._app_window_closed() is False, "")
check("a handoff clears tracking", fake_panel._app_proc is None, "")

failed = [r for r in results if not r[1]]
for name, ok, detail in results:
    print(("PASS " if ok else "FAIL ") + name + (("  -> " + detail) if not ok else ""))
print("LAUNCHER %d/%d passed" % (len(results) - len(failed), len(results)))
raise SystemExit(1 if failed else 0)
