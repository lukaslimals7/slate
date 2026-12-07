#!/usr/bin/env python3
"""Slate launcher — serve this folder and open the app.

    python3 slate.py              # start the server, open the browser
    python3 slate.py --app        # open a chrome-less app window
    python3 slate.py --no-open    # just serve (prints the URL)
    python3 slate.py --selftest   # start, fetch, stop, report JSON

No dependencies beyond the Python standard library.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP_NAME = "Slate"
DESKTOP_FILE = Path.home() / ".local" / "share" / "applications" / "slate.desktop"
ICON = ROOT / "icons" / "icon-192.png"

# chromium-family browsers that can host a chrome-less --app window
APP_BROWSERS = [
    "brave-browser", "brave", "google-chrome", "google-chrome-stable",
    "chromium", "chromium-browser", "microsoft-edge", "microsoft-edge-stable",
    "vivaldi", "opera",
]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    """Static file handler that keeps the terminal clean."""

    def log_message(self, format, *args):  # noqa: A002 - stdlib signature
        pass

    def end_headers(self):
        # a launcher serves local files that change while you work
        self.send_header("Cache-Control", "no-store, max-age=0")
        super().end_headers()


def free_port(host: str = "127.0.0.1") -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((host, 0))
        return int(s.getsockname()[1])


def make_server(host: str = "127.0.0.1", port: int = 0):
    handler = functools.partial(QuietHandler, directory=str(ROOT))
    httpd = http.server.ThreadingHTTPServer((host, port), handler)
    httpd.daemon_threads = True
    return httpd


def state_dir() -> Path:
    """Where the launcher remembers its port (overridable for tests)."""
    override = os.environ.get("SLATE_STATE_DIR")
    if override:
        return Path(override)
    xdg = os.environ.get("XDG_CONFIG_HOME")
    return (Path(xdg) if xdg else Path.home() / ".config") / "slate"


def state_path() -> Path:
    return state_dir() / "state.json"


def load_state() -> dict:
    try:
        return json.loads(state_path().read_text())
    except (OSError, ValueError):
        return {}


def save_state(data: dict) -> None:
    try:
        state_dir().mkdir(parents=True, exist_ok=True)
        state_path().write_text(json.dumps(data, indent=2))
    except OSError:
        pass


def port_available(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind((host, port))
            return True
        except OSError:
            return False


def resolve_port(preferred: int | None = None, host: str = "127.0.0.1") -> int:
    """A stable port matters: the browser keys localStorage by origin, so a new
    port would look like a brand-new app with no notes."""
    if preferred:
        save_state({**load_state(), "port": preferred})
        return preferred
    state = load_state()
    saved = state.get("port")
    if isinstance(saved, int) and port_available(saved, host):
        return saved
    for candidate in range(8787, 8797):
        if port_available(candidate, host):
            save_state({**state, "port": candidate})
            return candidate
    port = free_port(host)
    save_state({**state, "port": port})
    return port


def serve_in_background(host: str = "127.0.0.1", port: int = 0):
    """Start the server on a thread. Returns (server, thread, url)."""
    httpd = make_server(host, port)
    thread = threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.2}, daemon=True)
    thread.start()
    bound = httpd.server_address[1]
    return httpd, thread, f"http://{host}:{bound}/index.html"


def wait_until_up(url: str, timeout: float = 6.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=0.5) as res:
                if res.status == 200:
                    return True
        except OSError:
            time.sleep(0.08)
    return False


def find_app_browser() -> str | None:
    """A chromium-family binary we can open with --app=."""
    override = os.environ.get("SLATE_BROWSER")
    if override and shutil.which(override):
        return shutil.which(override)
    for name in APP_BROWSERS:
        path = shutil.which(name)
        if path:
            return path
    if sys.platform == "darwin":
        for app in ("Google Chrome", "Brave Browser", "Microsoft Edge", "Chromium"):
            if Path(f"/Applications/{app}.app").exists():
                return f"/Applications/{app}.app"
    return None


def open_app_window_tracked(url: str, browser: str | None = None) -> tuple[bool, "subprocess.Popen | None"]:
    """Open url in a chrome-less window.

    Returns (opened, process). The process is None when the platform hands the
    window to another app (notably macOS), in which case the caller can still
    open it but cannot watch for its close.
    """
    if sys.platform == "darwin":
        app = browser or find_app_browser()
        if not app:
            return False, None
        try:
            subprocess.Popen(["open", "-na", app, "--args", f"--app={url}"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            return False, None
        return True, None
    exe = browser or find_app_browser()
    if not exe:
        return False, None
    try:
        return True, subprocess.Popen([exe, f"--app={url}", "--new-window"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return False, None


def open_app_window(url: str, browser: str | None = None) -> bool:
    """Open url in a chrome-less window when a chromium browser exists."""
    return open_app_window_tracked(url, browser)[0]


def _spawn_quiet(argv: list[str]) -> bool:
    try:
        subprocess.Popen(
            argv,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
        )
        return True
    except OSError:
        return False


def _quiet_open(url: str) -> bool:
    """Open a browser without letting its stderr reach our terminal.

    Chromium prints zygote 'Broken pipe' lines when it hands a URL to an
    already-running session. They are harmless, but they look like our error,
    so the launcher drops the child's output.
    """
    if sys.platform.startswith("linux"):
        for opener, args in (("xdg-open", [url]), ("gio", ["open", url]), ("kde-open5", [url])):
            exe = shutil.which(opener)
            if exe and _spawn_quiet([exe, *args]):
                return True
    if sys.platform == "darwin":
        if _spawn_quiet(["open", url]):
            return True
    try:
        return bool(webbrowser.open(url))
    except Exception:
        return False


def open_url(url: str, mode: str = "browser") -> bool:
    if mode == "app" and open_app_window(url):
        return True
    return _quiet_open(url)


def stable_python() -> str:
    """An interpreter that will still exist when the menu entry is clicked."""
    exe = sys.executable
    looks_ephemeral = any(m in exe for m in ("/.hermes/", "/venv/", "/.venv/", "/virtualenv", "/conda"))
    if looks_ephemeral:
        for candidate in ("/usr/bin/python3", "/usr/local/bin/python3"):
            if Path(candidate).exists():
                return candidate
        found = shutil.which("python3")
        if found and not any(m in found for m in ("/.hermes/", "/venv/", ".venv")):
            return found
    return exe


def desktop_entry_text(python: str | None = None, gui_script: Path | None = None) -> str:
    python = python or stable_python()
    gui_script = gui_script or (ROOT / "slate-gui.py")
    return "\n".join([
        "[Desktop Entry]",
        "Type=Application",
        "Version=1.0",
        f"Name={APP_NAME}",
        "Comment=Notes and sketches, offline",
        f'Exec="{python}" "{gui_script}"',
        f"Icon={ICON}",
        "Terminal=false",
        "Categories=Office;Utility;",
        "StartupNotify=true",
        "",
    ])


def install_desktop_entry() -> Path:
    DESKTOP_FILE.parent.mkdir(parents=True, exist_ok=True)
    DESKTOP_FILE.write_text(desktop_entry_text())
    DESKTOP_FILE.chmod(0o755)
    # make it show up without a re-login on desktops that refresh on demand
    updater = shutil.which("update-desktop-database")
    if updater:
        subprocess.run([updater, str(DESKTOP_FILE.parent)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    return DESKTOP_FILE


def selftest() -> int:
    """Start the server, fetch the shell, stop. No browser, no display."""
    report = {"ok": False, "root": str(ROOT), "app_browser": find_app_browser()}
    httpd = None
    try:
        httpd, _thread, url = serve_in_background()
        report["url"] = url
        if not wait_until_up(url):
            report["error"] = "server did not answer"
            print(json.dumps(report))
            return 1
        with urllib.request.urlopen(url) as res:
            body = res.read().decode("utf-8", "replace")
            report["index_status"] = res.status
            report["index_bytes"] = len(body)
            report["has_title"] = "Slate" in body and "<title>" in body
            report["content_type"] = res.headers.get("Content-Type", "")
        with urllib.request.urlopen(url.replace("index.html", "sw.js")) as res:
            report["sw_status"] = res.status
        try:
            urllib.request.urlopen(url.replace("index.html", "nope.txt"))
            report["missing_status"] = 200
        except urllib.error.HTTPError as e:
            report["missing_status"] = e.code
        report["ok"] = bool(
            report.get("index_status") == 200
            and report.get("has_title")
            and report.get("sw_status") == 200
            and report.get("missing_status") == 404
        )
    except Exception as e:  # pragma: no cover - reported, not raised
        report["error"] = f"{type(e).__name__}: {e}"
    finally:
        if httpd is not None:
            httpd.shutdown()
            httpd.server_close()
    print(json.dumps(report))
    return 0 if report["ok"] else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Serve Slate and open it.")
    ap.add_argument("--port", type=int, default=None,
                    help="port to listen on (default: the remembered port, else 8787+)")
    ap.add_argument("--host", default="127.0.0.1", help="interface to bind (default 127.0.0.1)")
    ap.add_argument("--app", action="store_true", help="open a chrome-less app window when possible")
    ap.add_argument("--no-open", action="store_true", help="serve without opening a browser")
    ap.add_argument("--selftest", action="store_true", help="start, fetch the shell, stop, print JSON")
    ap.add_argument("--install-desktop", action="store_true", help="add Slate to the application menu")
    args = ap.parse_args(argv)

    if args.install_desktop:
        path = install_desktop_entry()
        print(f"installed {path}")
        return 0
    if args.selftest:
        return selftest()

    if args.port is None:
        port = resolve_port(host=args.host)
    elif args.port == 0:
        port = free_port(args.host)
    else:
        port = resolve_port(args.port, args.host)

    httpd, _thread, url = serve_in_background(args.host, port)
    print(f"{APP_NAME} on {url}")
    print("notes are saved in this browser profile, for this address")
    print("press Ctrl+C to stop")
    if not args.no_open:
        if not open_url(url, "app" if args.app else "browser"):
            print("couldn't open a browser — the URL above works in any tab")
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nstopping")
    finally:
        httpd.shutdown()
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
