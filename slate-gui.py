#!/usr/bin/env python3
"""Slate GUI — a small desktop panel that starts the server and opens the app.

    python3 slate-gui.py            # zenity panel (falls back to tkinter/terminal)
    python3 slate-gui.py --app      # open Slate in a chrome-less window
    python3 slate-gui.py --selftest # check the backend and menu, no display

Uses GTK dialogs through zenity when it is installed, then tkinter (stdlib),
then a plain terminal menu. The web app in a browser stays exactly the same.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import slate  # noqa: E402  (local launcher module)

APP = "Slate"
ABOUT = (
    "Slate — notes and sketches, offline.\n\n"
    "The panel serves this folder on a local port and opens the app.\n"
    "Notes live in the browser profile, keyed to the app's address —\n"
    "keep using the same launcher (and port) to keep them together.\n"
    "A file:// copy of index.html uses a different storage, so notes\n"
    "do not cross between the two. Export all / Import moves them.\n\n"
    "Ctrl+N new · Ctrl+K search · Ctrl+S save\n"
    "Ctrl+1-3 heading · Ctrl+` code · Ctrl+Shift+8 bullets\n\n"
    "by Lukas <3"
)

_state: dict = {"httpd": None, "url": None}


def server_running() -> bool:
    return _state["httpd"] is not None


def ensure_server(port: int | None = None) -> str:
    if server_running():
        return _state["url"]
    chosen = port if port else slate.resolve_port()
    httpd, _thread, url = slate.serve_in_background(port=chosen)
    _state["httpd"] = httpd
    _state["url"] = url
    return url


def stop_server() -> None:
    httpd = _state.get("httpd")
    if httpd is None:
        return
    httpd.shutdown()
    httpd.server_close()
    _state["httpd"] = None
    _state["url"] = None


def status_line() -> str:
    if server_running():
        return f"running on {_state['url']}"
    return "not running yet"


# ---------------------------------------------------------------- zenity

def have_zenity() -> bool:
    return shutil.which("zenity") is not None


def zenity(*args: str) -> tuple[int, str]:
    proc = subprocess.run(["zenity", *args], capture_output=True, text=True)
    return proc.returncode, (proc.stdout or "").strip()


def zinfo(title: str, text: str) -> None:
    zenity("--info", "--title", title, "--text", text, "--width", "420", "--no-markup")


def zerror(title: str, text: str) -> None:
    zenity("--error", "--title", title, "--text", text, "--width", "420", "--no-markup")


def menu_items() -> list[str]:
    items = ["Open Slate", "Open as an app window"]
    if server_running():
        items += ["Stop the server", "Copy the address"]
    items += ["Use a fixed port…", "Open the app folder", "Install app-menu shortcut", "About", "Quit"]
    return items


def zenity_loop(default_app: bool = False) -> int:
    first = True
    while True:
        if first and default_app:
            first = False
            ensure_server()
            slate.open_url(_state["url"], "app")
            continue
        first = False
        code, choice = zenity(
            "--list", "--title", APP,
            "--text", f"<b>Slate</b>\n<span size='small'>{status_line()}</span>",
            "--column", "Action", "--hide-header",
            "--width", "400", "--height", "340",
            *menu_items(),
        )
        if code != 0 or not choice:
            break
        if choice == "Open Slate":
            url = ensure_server()
            if not slate.open_url(url, "browser"):
                zerror(APP, f"Couldn't open a browser. The address is:\n{url}")
        elif choice == "Open as an app window":
            url = ensure_server()
            if not slate.open_url(url, "app"):
                zerror(APP, f"No Chromium-family browser found for a window.\nOpening a normal tab instead.\n\n{url}")
                slate.open_url(url, "browser")
        elif choice == "Stop the server":
            stop_server()
        elif choice == "Copy the address":
            url = ensure_server()
            zinfo(APP, url)
        elif choice == "Use a fixed port…":
            code, raw = zenity("--entry", "--title", APP, "--text", "Port to serve on (1024–65535):", "--entry-text", "8787")
            if code != 0 or not raw:
                continue
            try:
                port = int(raw)
            except ValueError:
                zerror(APP, "That isn't a number.")
                continue
            if not (1024 <= port <= 65535):
                zerror(APP, "Pick a port between 1024 and 65535.")
                continue
            stop_server()
            try:
                ensure_server(port)
            except OSError:
                zerror(APP, f"Port {port} is already in use.")
                continue
        elif choice == "Open the app folder":
            opener = shutil.which("xdg-open") or shutil.which("open")
            if opener:
                subprocess.Popen([opener, str(slate.ROOT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif choice == "Install app-menu shortcut":
            try:
                path = slate.install_desktop_entry()
                zinfo(APP, f"Installed:\n{path}\n\nSlate now appears in your application menu.")
            except OSError as e:
                zerror(APP, f"Couldn't install the shortcut:\n{e}")
        elif choice == "About":
            zinfo(APP, ABOUT)
        elif choice == "Quit":
            break
    stop_server()
    return 0


# --------------------------------------------------------------- tkinter

def tk_loop(default_app: bool = False) -> int:
    import tkinter as tk
    from tkinter import messagebox, simpledialog

    root = tk.Tk()
    root.title("Slate")
    root.geometry("380x330")
    root.minsize(340, 280)

    wrap = tk.Frame(root, padx=18, pady=16)
    wrap.pack(fill="both", expand=True)

    tk.Label(wrap, text="Slate", font=("TkDefaultFont", 20, "bold"), anchor="w").pack(fill="x")
    status = tk.Label(wrap, text=status_line(), font=("TkDefaultFont", 9), fg="#8c867c", anchor="w", justify="left", wraplength=320)
    status.pack(fill="x", pady=(2, 12))

    def refresh():
        status.config(text=status_line())

    def open_browser():
        url = ensure_server()
        if not slate.open_url(url, "browser"):
            messagebox.showerror(APP, f"Couldn't open a browser.\n\n{url}")
        refresh()

    def open_window():
        url = ensure_server()
        if not slate.open_url(url, "app"):
            messagebox.showinfo(APP, f"No Chromium-family browser for a window.\nOpening a normal tab.\n\n{url}")
            slate.open_url(url, "browser")
        refresh()

    def pick_port():
        raw = simpledialog.askstring(APP, "Port to serve on (1024–65535):", initialvalue="8787", parent=root)
        if not raw:
            return
        try:
            port = int(raw)
            if not (1024 <= port <= 65535):
                raise ValueError
        except ValueError:
            messagebox.showerror(APP, "Pick a number between 1024 and 65535.")
            return
        stop_server()
        try:
            ensure_server(port)
        except OSError:
            messagebox.showerror(APP, f"Port {port} is already in use.")
        refresh()

    def install():
        try:
            path = slate.install_desktop_entry()
            messagebox.showinfo(APP, f"Installed:\n{path}")
        except OSError as e:
            messagebox.showerror(APP, f"Couldn't install the shortcut:\n{e}")

    for label, fn in [
        ("Open Slate", open_browser),
        ("Open as an app window", open_window),
        ("Use a fixed port…", pick_port),
        ("Install app-menu shortcut", install),
        ("About", lambda: messagebox.showinfo(APP, ABOUT)),
    ]:
        tk.Button(wrap, text=label, command=fn, anchor="w", padx=10, pady=6).pack(fill="x", pady=2)

    def quit_app():
        stop_server()
        root.destroy()

    tk.Button(wrap, text="Quit", command=quit_app, anchor="w", padx=10, pady=6).pack(fill="x", pady=(8, 2))
    root.protocol("WM_DELETE_WINDOW", quit_app)

    if default_app:
        root.after(200, open_window)
    root.mainloop()
    return 0


# -------------------------------------------------------------- terminal

def terminal_loop(default_app: bool = False) -> int:
    if default_app:
        print(ensure_server())
    while True:
        print(f"\nSlate ({status_line()})")
        print("  1) Open Slate\n  2) Open as an app window\n  3) Use a fixed port\n  4) Install app-menu shortcut\n  5) About\n  q) Quit")
        choice = input("> ").strip().lower()
        if choice in ("q", "quit", "exit", ""):
            break
        if choice == "1":
            slate.open_url(ensure_server(), "browser")
        elif choice == "2":
            slate.open_url(ensure_server(), "app")
        elif choice == "3":
            try:
                port = int(input("port: ").strip())
                stop_server()
                ensure_server(port)
            except (ValueError, OSError) as e:
                print(f"  {e}")
        elif choice == "4":
            print("installed", slate.install_desktop_entry())
        elif choice == "5":
            print(ABOUT)
    stop_server()
    return 0


# ------------------------------------------------------------------ main

def backend() -> str:
    if have_zenity():
        return "zenity"
    try:
        import tkinter  # noqa: F401
        return "tkinter"
    except Exception:
        return "terminal"


def selftest() -> int:
    report = {
        "ok": False,
        "backend": backend(),
        "app_browser": slate.find_app_browser(),
        "actions": menu_items(),
        "about_has_credit": "by Lukas <3" in ABOUT,
    }
    report["ok"] = (
        report["backend"] in ("zenity", "tkinter", "terminal")
        and "Open Slate" in report["actions"]
        and "Open as an app window" in report["actions"]
        and report["about_has_credit"]
    )
    print(json.dumps(report))
    return 0 if report["ok"] else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Slate desktop panel.")
    ap.add_argument("--app", action="store_true", help="open the app window straight away")
    ap.add_argument("--backend", choices=["zenity", "tkinter", "terminal"], help="force a UI backend")
    ap.add_argument("--selftest", action="store_true", help="print the backend and menu as JSON")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    chosen = args.backend or backend()
    if chosen == "zenity" and not have_zenity():
        chosen = "tkinter"
    if chosen == "zenity":
        return zenity_loop(args.app)
    if chosen == "tkinter":
        try:
            return tk_loop(args.app)
        except Exception:
            if os.environ.get("DISPLAY") or sys.platform in ("win32", "darwin"):
                raise
            return terminal_loop(args.app)
    return terminal_loop(args.app)


if __name__ == "__main__":
    raise SystemExit(main())
