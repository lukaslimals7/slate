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
import shutil
import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from typing import Literal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import slate  # noqa: E402  (local launcher module)

APP = "Slate"
ABOUT = (
    "Slate — notes and sketches, offline.\n\n"
    "The panel serves this folder on a local port and opens the app.\n"
    "The panel has a Close button. When you open an app window, closing that window\n"
    "closes the panel too.\n"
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

PALETTES = {
    "light": dict(
        bg="#f7f5f1", panel="#fffefb", ink="#1b1a17", muted="#8c867c",
        faint="#b3ada2", line="#e7e2d8", hover="#f1ede4",
        accent="#b3572f", accent_hover="#9d4a27", accent_ink="#fffefb",
        ok="#4f7a4a",
    ),
    "dark": dict(
        bg="#141310", panel="#1b1915", ink="#ece7dc", muted="#9a9386",
        faint="#6f6a60", line="#2b2720", hover="#221f19",
        accent="#e0855a", accent_hover="#c9714a", accent_ink="#141310",
        ok="#7fae78",
    ),
}


def palette(name: str) -> dict:
    return PALETTES.get(name, PALETTES["light"])


class Panel:
    """The Slate control panel: quiet paper palette, roomy spacing, no chrome."""

    WIDTH, HEIGHT = 470, 636

    def __init__(self, root, default_app: bool = False):
        import tkinter as tk

        self.tk = tk
        self.root = root
        state = slate.load_state()
        self.theme = state.get("theme", "light")
        self.c = palette(self.theme)
        self._tick_id = None
        self._msg_id = None
        self._app_proc = None
        self._app_started = 0.0

        root.title("Slate")
        root.configure(bg=self.c["bg"])
        root.resizable(False, False)
        root.geometry(f"{self.WIDTH}x{self.HEIGHT}")
        root.protocol("WM_DELETE_WINDOW", self.quit)
        self._set_icon()
        self._fonts()

        self._build()
        self._fit()
        self._center()
        root.bind("<Return>", lambda e: self.open_browser())
        root.bind("<Escape>", lambda e: self.quit())
        self._refresh()
        self._tick_id = root.after(700, self._tick)

        if default_app:
            root.after(220, self.open_window)

    # ---- chrome ---------------------------------------------------------
    def _fonts(self):
        import tkinter.font as tkfont

        base = tkfont.nametofont("TkDefaultFont")

        def make(size: int, weight: Literal["normal", "bold"] = "normal"):
            f = base.copy()
            f.configure(size=size, weight=weight)
            return f

        self.f_title = make(19, "bold")
        self.f_sub = make(9)
        self.f_body = make(10)
        self.f_bold = make(10, "bold")
        self.f_small = make(8)
        self.f_lead = make(11)
        self.f_lead_bold = make(11, "bold")
        self.f_dialog_title = make(15, "bold")
        mono = tkfont.nametofont("TkFixedFont").copy()
        mono.configure(size=9)
        self.f_mono = mono

    def _fit(self):
        """Size to the content so large fonts or HiDPI don't clip the panel."""
        self.root.update_idletasks()
        w = max(self.WIDTH, self.root.winfo_reqwidth())
        h = max(520, self.root.winfo_reqheight())
        self.root.geometry(f"{w}x{h}")

    def _set_icon(self):
        try:
            img = self.tk.PhotoImage(file=str(slate.ICON))
            factor = max(1, img.width() // 48)
            self._icon_img = img.subsample(factor)
            self.root.iconphoto(True, self._icon_img)
        except Exception:
            pass

    def _center(self, win=None):
        win = win or self.root
        win.update_idletasks()
        w = win.winfo_width() if win.winfo_width() > 1 else win.winfo_reqwidth()
        h = win.winfo_height() if win.winfo_height() > 1 else win.winfo_reqheight()
        x = max(0, (win.winfo_screenwidth() - w) // 2)
        y = max(0, (win.winfo_screenheight() - h) // 3)
        win.geometry(f"+{x}+{y}")

    def _center_on(self, win, base):
        """Center a dialog over its parent window, not the whole screen."""
        win.update_idletasks()
        w = win.winfo_reqwidth()
        h = win.winfo_reqheight()
        bx, by = base.winfo_rootx(), base.winfo_rooty()
        bw, bh = base.winfo_width(), base.winfo_height()
        x = bx + max(0, (bw - w) // 2)
        y = by + max(0, (bh - h) // 3)
        win.geometry(f"+{x}+{y}")

    def _dialog_body(self, dlg):
        c = self.c
        shell = self.tk.Frame(dlg, bg=c["line"], padx=1, pady=1)
        shell.pack(fill="both", expand=True)
        body = self.tk.Frame(shell, bg=c["bg"], padx=26, pady=22)
        body.pack(fill="both", expand=True)
        return body

    def _build(self):
        tk, c = self.tk, self.c
        for w in self.root.winfo_children():
            w.destroy()

        page = tk.Frame(self.root, bg=c["bg"], padx=28, pady=24)
        page.pack(fill="both")

        # header
        head = tk.Frame(page, bg=c["bg"])
        head.pack(fill="x")
        mark = tk.Canvas(head, width=38, height=38, bg=c["bg"], highlightthickness=0)
        mark.create_rectangle(0, 0, 38, 38, fill=c["ink"], outline="")
        mark.create_line(8, 28, 14, 14, 19, 23, 24, 11, 30, 28, fill=c["accent"],
                         width=2.4, smooth=True, capstyle="round", joinstyle="round")
        mark.pack(side="left")
        titles = tk.Frame(head, bg=c["bg"])
        titles.pack(side="left", padx=(12, 0))
        tk.Label(titles, text="Slate", font=self.f_title,
                 bg=c["bg"], fg=c["ink"]).pack(anchor="w")
        tk.Label(titles, text="notes · sketches · offline", font=self.f_sub,
                 bg=c["bg"], fg=c["muted"]).pack(anchor="w", pady=(1, 0))
        self._ghost(head, "☾" if self.theme == "light" else "☀",
                    self.toggle_theme).pack(side="right")
        self._ghost(head, "Close", self.quit).pack(side="right", padx=(10, 0))

        tk.Frame(page, bg=c["line"], height=1).pack(fill="x", pady=(20, 18))

        # status card
        card = tk.Frame(page, bg=c["panel"], highlightbackground=c["line"], highlightthickness=1)
        card.pack(fill="x")
        inner = tk.Frame(card, bg=c["panel"], padx=16, pady=13)
        inner.pack(fill="x")
        row = tk.Frame(inner, bg=c["panel"])
        row.pack(fill="x")
        self.dot = tk.Canvas(row, width=9, height=9, bg=c["panel"], highlightthickness=0)
        self.dot_item = self.dot.create_oval(0, 0, 9, 9, fill=c["faint"], outline="")
        self.dot.pack(side="left", padx=(0, 9))
        self.status = tk.Label(row, text="Not running", font=self.f_bold,
                               bg=c["panel"], fg=c["ink"])
        self.status.pack(side="left")
        self._ghost(row, "Copy", self.copy_address, on="panel").pack(side="right")
        self.addr = tk.Label(inner, text="", font=self.f_mono, bg=c["panel"],
                             fg=c["muted"], anchor="w", justify="left", wraplength=self.WIDTH - 110)
        self.addr.pack(fill="x", pady=(7, 0))

        # primary actions
        self._primary(page, "Open Slate", self.open_browser).pack(fill="x", pady=(20, 8))
        self._secondary(page, "Open as an app window", self.open_window).pack(fill="x")

        # quieter actions
        tk.Label(page, text="LAUNCHER", font=self.f_small, bg=c["bg"],
                 fg=c["faint"]).pack(anchor="w", pady=(22, 8))
        self._row(page, "Port", "remembered between launches", "Change…", self.change_port)
        self._row(page, "App folder", "", "Open", self.open_folder)
        self._row(page, "Menu shortcut", "", "Install", self.install_shortcut)

        self.msg = tk.Label(page, text="", font=self.f_sub, bg=c["bg"],
                            fg=c["muted"], anchor="w", justify="left", wraplength=self.WIDTH - 80)

        self.foot = foot = tk.Frame(page, bg=c["bg"])
        foot.pack(fill="x", pady=(6, 0))
        tk.Frame(foot, bg=c["line"], height=1).pack(fill="x", pady=(0, 14))
        tk.Label(foot, text="by Lukas <3", font=self.f_sub,
                 bg=c["bg"], fg=c["faint"]).pack(side="left")
        about = tk.Label(foot, text="About", font=self.f_sub,
                         bg=c["bg"], fg=c["muted"], cursor="hand2")
        about.pack(side="right")
        about.bind("<Button-1>", lambda e: self.about())

    # ---- widgets --------------------------------------------------------
    def _primary(self, parent, text, cmd):
        tk, c = self.tk, self.c
        b = tk.Button(parent, text=text, command=cmd, bg=c["accent"], fg=c["accent_ink"],
                      activebackground=c["accent_hover"], activeforeground=c["accent_ink"],
                      relief="flat", bd=0, highlightthickness=0, cursor="hand2",
                      font=self.f_bold, pady=11)
        b.bind("<Enter>", lambda e: b.configure(bg=c["accent_hover"]))
        b.bind("<Leave>", lambda e: b.configure(bg=c["accent"]))
        return b

    def _secondary(self, parent, text, cmd):
        tk, c = self.tk, self.c
        b = tk.Button(parent, text=text, command=cmd, bg=c["panel"], fg=c["ink"],
                      activebackground=c["hover"], activeforeground=c["ink"],
                      relief="flat", bd=0, highlightthickness=1,
                      highlightbackground=c["line"], highlightcolor=c["line"],
                      cursor="hand2", font=self.f_body, pady=10)
        b.bind("<Enter>", lambda e: b.configure(bg=c["hover"]))
        b.bind("<Leave>", lambda e: b.configure(bg=c["panel"]))
        return b

    def _ghost(self, parent, text, cmd, on: str = "bg"):
        tk, c = self.tk, self.c
        base = c[on]
        b = tk.Button(parent, text=text, command=cmd, bg=base, fg=c["muted"],
                      activebackground=c["hover"], activeforeground=c["ink"],
                      relief="flat", bd=0, highlightthickness=0, cursor="hand2",
                      font=self.f_sub, padx=8, pady=3)
        b.bind("<Enter>", lambda e: b.configure(bg=c["hover"], fg=c["ink"]))
        b.bind("<Leave>", lambda e: b.configure(bg=base, fg=c["muted"]))
        return b

    def _row(self, page, label, hint, action, cmd):
        tk, c = self.tk, self.c
        line = tk.Frame(page, bg=c["bg"])
        line.pack(fill="x", pady=3)
        left = tk.Frame(line, bg=c["bg"])
        left.pack(side="left", fill="x", expand=True)
        tk.Label(left, text=label, font=self.f_body,
                 bg=c["bg"], fg=c["ink"]).pack(anchor="w")
        if hint:
            tk.Label(left, text=hint, font=self.f_small,
                     bg=c["bg"], fg=c["faint"]).pack(anchor="w")
        self._ghost(line, action, cmd).pack(side="right")
        return line

    # ---- state ----------------------------------------------------------
    def _refresh(self):
        try:
            if not self.status.winfo_exists():
                return
            if server_running():
                self.status.configure(text="Running")
                self.addr.configure(text=_state["url"] or "")
                self.dot.itemconfigure(self.dot_item, fill=self.c["ok"])
            else:
                self.status.configure(text="Not running")
                self.addr.configure(text="Press Open Slate to start the local server.")
                self.dot.itemconfigure(self.dot_item, fill=self.c["faint"])
        except Exception:
            pass

    def _app_window_closed(self) -> bool:
        """True when a tracked app window has exited (after a short grace)."""
        proc = getattr(self, "_app_proc", None)
        if proc is None:
            return False
        if proc.poll() is None:
            return False
        started = getattr(self, "_app_started", 0.0)
        if started and time.monotonic() - started < 2.5:
            # A browser handed the window to an existing app often exits this
            # quickly while the real window keeps running. Don't auto-close.
            self._app_proc = None
            return False
        self._app_proc = None
        return True

    def _tick(self):
        self._tick_id = None
        if self._app_window_closed():
            self._message("App window closed. Closing the launcher.")
            self.root.after(450, self.quit)
            return
        self._refresh()
        self._tick_id = self.root.after(700, self._tick)

    def _message(self, text, warn: bool = False):
        try:
            self.msg.configure(text=text, fg=self.c["accent"] if warn else self.c["muted"])
            if not self.msg.winfo_manager():
                self.msg.pack(fill="x", pady=(10, 0), before=self.foot)
                self._fit()
            if self._msg_id:
                self.root.after_cancel(self._msg_id)
            self._msg_id = self.root.after(6000, self._clear_message)
        except Exception:
            pass

    def _clear_message(self):
        self._msg_id = None
        try:
            self.msg.pack_forget()
            self._fit()
        except Exception:
            pass

    # ---- actions --------------------------------------------------------
    def open_browser(self):
        self._app_proc = None
        url = ensure_server()
        if slate.open_url(url, "browser"):
            self._message("Opened in your browser.")
        else:
            self._message(f"Couldn't open a browser — the address is {url}", warn=True)
        self._refresh()

    def open_window(self):
        url = ensure_server()
        opened, proc = slate.open_app_window_tracked(url)
        if opened:
            self._app_proc = proc
            self._app_started = time.monotonic()
            if proc is None:
                self._message("Opened in an app window. This panel will stay open until you close it.")
            else:
                self._message("Opened in an app window. Close it and this panel will close.")
        else:
            self._app_proc = None
            slate.open_url(url, "browser")
            self._message("No app-window browser found; opened a tab instead.", warn=True)
        self._refresh()

    def copy_address(self):
        url = ensure_server()
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(url)
            self._message("Address copied.")
        except Exception:
            self._message(url)
        self._refresh()

    def open_folder(self):
        opener = shutil.which("xdg-open") or shutil.which("open")
        if not opener:
            self._message("No folder opener on this system.", warn=True)
            return
        subprocess.Popen([opener, str(slate.ROOT)], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
        self._message("Opened the app folder.")

    def install_shortcut(self):
        try:
            slate.install_desktop_entry()
            self._message("Added to your application menu.")
        except OSError as e:
            self._message(f"Couldn't install the shortcut: {e}", warn=True)

    def toggle_theme(self):
        self.theme = "dark" if self.theme == "light" else "light"
        state = slate.load_state()
        state["theme"] = self.theme
        slate.save_state(state)
        self.c = palette(self.theme)
        self.root.configure(bg=self.c["bg"])
        if self._tick_id:
            self.root.after_cancel(self._tick_id)
            self._tick_id = None
        self._build()
        self._refresh()
        self._tick_id = self.root.after(700, self._tick)

    def change_port(self):
        tk, c = self.tk, self.c
        dlg = tk.Toplevel(self.root)
        dlg.title("Port")
        dlg.configure(bg=c["bg"])
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()
        body = self._dialog_body(dlg)

        tk.Label(body, text="Port to serve on", font=self.f_lead_bold,
                 bg=c["bg"], fg=c["ink"]).pack(anchor="w")
        tk.Label(body, text="A stable port keeps your notes in the same place.",
                 font=self.f_sub, bg=c["bg"], fg=c["muted"]).pack(anchor="w", pady=(2, 12))

        var = tk.StringVar(value=str(slate.load_state().get("port", 8787)))
        entry = tk.Entry(body, textvariable=var, font=self.f_lead,
                         bg=c["panel"], fg=c["ink"], insertbackground=c["ink"],
                         relief="flat", highlightthickness=1,
                         highlightbackground=c["line"], highlightcolor=c["accent"], width=12)
        entry.pack(fill="x", ipady=6)
        err = tk.Label(body, text="", font=self.f_sub, bg=c["bg"], fg=c["accent"])
        err.pack(anchor="w", pady=(6, 0))

        def apply():
            try:
                port = int(var.get().strip())
                if not (1024 <= port <= 65535):
                    raise ValueError
            except ValueError:
                err.configure(text="Pick a number between 1024 and 65535.")
                return
            stop_server()
            try:
                ensure_server(port)
            except OSError:
                err.configure(text=f"Port {port} is already in use.")
                return
            dlg.destroy()
            self._message(f"Now serving on port {port}.")
            self._refresh()

        btns = tk.Frame(body, bg=c["bg"])
        btns.pack(fill="x", pady=(16, 0))
        self._ghost(btns, "Cancel", dlg.destroy).pack(side="right")
        self._primary(btns, "Save", apply).pack(side="right", padx=(0, 8), ipadx=12)
        entry.focus_set()
        entry.select_range(0, "end")
        dlg.bind("<Return>", lambda e: apply())
        dlg.bind("<Escape>", lambda e: dlg.destroy())
        self._center_on(dlg, self.root)

    def about(self):
        tk, c = self.tk, self.c
        dlg = tk.Toplevel(self.root)
        dlg.title("About Slate")
        dlg.configure(bg=c["bg"])
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()
        body = self._dialog_body(dlg)

        tk.Label(body, text="Slate", font=self.f_dialog_title,
                 bg=c["bg"], fg=c["ink"]).pack(anchor="w")
        tk.Label(body, text="notes and sketches, offline", font=self.f_sub,
                 bg=c["bg"], fg=c["muted"]).pack(anchor="w", pady=(2, 14))

        for text in (
            "The panel serves this folder on a local port and opens the app.",
            "Notes live in the browser profile, keyed to the app's address. Keep using the "
            "same launcher and port to keep them together.",
            "A file:// copy of index.html uses different storage, so notes do not cross. "
            "Export all / Import moves them.",
        ):
            tk.Label(body, text=text, font=self.f_body, bg=c["bg"], fg=c["muted"],
                     justify="left", wraplength=340).pack(anchor="w", pady=(0, 10))

        tk.Frame(body, bg=c["line"], height=1).pack(fill="x", pady=(4, 12))
        tk.Label(body, text="Ctrl+N new · Ctrl+K search · Ctrl+S save\n"
                            "Ctrl+1-3 heading · Ctrl+` code · Ctrl+Shift+8 bullets",
                 font=self.f_sub, bg=c["bg"], fg=c["faint"],
                 justify="left").pack(anchor="w")
        tk.Label(body, text="by Lukas <3", font=self.f_sub, bg=c["bg"],
                 fg=c["accent"]).pack(anchor="w", pady=(10, 16))
        self._primary(body, "Close", dlg.destroy).pack(fill="x")
        dlg.bind("<Escape>", lambda e: dlg.destroy())
        dlg.bind("<Return>", lambda e: dlg.destroy())
        self._center_on(dlg, self.root)

    def quit(self):
        stop_server()
        self.root.destroy()


def tk_loop(default_app: bool = False) -> int:
    import tkinter as tk

    root = tk.Tk()
    Panel(root, default_app)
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
    try:
        import tkinter  # noqa: F401
        return "tkinter"
    except Exception:
        pass
    if have_zenity():
        return "zenity"
    return "terminal"


def selftest() -> int:
    light, dark = PALETTES["light"], PALETTES["dark"]
    report = {
        "ok": False,
        "backend": backend(),
        "app_browser": slate.find_app_browser(),
        "actions": menu_items(),
        "about_has_credit": "by Lukas <3" in ABOUT,
        "themes": list(PALETTES),
        "palette_keys_match": sorted(light) == sorted(dark),
        "panel_class": hasattr(Panel, "open_browser"),
    }
    report["ok"] = (
        report["backend"] in ("zenity", "tkinter", "terminal")
        and "Open Slate" in report["actions"]
        and "Open as an app window" in report["actions"]
        and report["about_has_credit"]
        and report["palette_keys_match"]
        and report["panel_class"]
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
        except Exception as e:
            print(f"panel unavailable ({type(e).__name__}: {e}); falling back", file=sys.stderr)
            if have_zenity():
                return zenity_loop(args.app)
            return terminal_loop(args.app)
    return terminal_loop(args.app)


if __name__ == "__main__":
    raise SystemExit(main())
