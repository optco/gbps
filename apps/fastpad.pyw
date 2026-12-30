#!/usr/bin/env python3
"""
Fastpad - Lightweight top-right desktop Notes & Tasks pill for Windows
Part of gbps Apps (https://gbps.me/apps)

Stays docked on the top-right edge of the desktop as a half-hidden rounded pill.
Hover to peek, click to expand into Notes / Tasks with priorities (High, Medium, Low),
creation & completion timestamps, checkboxes that move completed items to the bottom,
and a hover minus button to delete any entry.

Uses only the Python 3 standard library + Tkinter + ctypes (no pip installs).
Data is stored entirely locally on your PC at %APPDATA%\\gbps\\Fastpad\\data.json.
"""

from __future__ import annotations

import ctypes
from datetime import datetime
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox
import uuid
import webbrowser

APP_NAME = "Fastpad"
APP_FULL_NAME = "gbps Fastpad"
APP_VERSION = "1.0"
WEBSITE_URL = "https://gbps.me/apps"
INSTANCE_PORT = 47931

# Palette matching gbps Apps (calm neutral surfaces + deep teal & amber accents)
KEY_COLOR = "#010203"  # chroma-key background for crisp rounded edges on Windows
BG = "#f6f8fa"
SURFACE = "#ffffff"
SURFACE_SUBTLE = "#eef2f6"
EDGE = "#d5dde5"
EDGE_STRONG = "#bac5d0"
TEXT = "#14212b"
MUTED = "#5a6b79"
MUTED_SOFT = "#83929e"
DEEP = "#0c3b4a"
DEEP_HOVER = "#114e61"
AMBER = "#f5a02e"
AMBER_DARK = "#c2740a"
AMBER_SOFT = "#fff4e2"
DANGER = "#dc2626"
DANGER_SOFT = "#fef2f2"

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}
PRIORITY_CYCLE = {"high": "medium", "medium": "low", "low": "high"}
PRIORITY_META = {
    "high": {"label": "High", "color": "#dc2626", "soft": "#fef2f2", "text": "#991b1b"},
    "medium": {"label": "Medium", "color": "#d97706", "soft": "#fffbeb", "text": "#92400e"},
    "low": {"label": "Low", "color": "#16a34a", "soft": "#f0fdf4", "text": "#166534"},
}

PILL_W = 148
PILL_H = 44
PILL_VISIBLE_RATIO = 0.50  # half-hidden at rest
PILL_PEEK_W = int(PILL_W * PILL_VISIBLE_RATIO)
PANEL_W = 376
PANEL_H = 548
PANEL_MARGIN_RIGHT = 12
DEFAULT_TOP_Y = 28
CORNER_R = 18

FONT_FAMILY = "Segoe UI" if sys.platform == "win32" else "DejaVu Sans"
MONO_FAMILY = "Consolas" if sys.platform == "win32" else "DejaVu Sans Mono"


def get_script_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def get_data_dir() -> Path:
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / "gbps" / "Fastpad"
    return Path.home() / ".config" / "gbps" / "Fastpad"


def get_data_file() -> Path:
    return get_data_dir() / "data.json"


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def format_stamp(iso_str: str | None) -> str:
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str)
        return dt.strftime("%d %b %Y · %H:%M")
    except ValueError:
        return iso_str


def default_data() -> dict:
    ts = now_iso()
    return {
        "settings": {
            "top_y": DEFAULT_TOP_Y,
            "pinned": False,
            "active_tab": "tasks",
            "completed_collapsed": {"notes": False, "tasks": False},
        },
        "notes": [
            {
                "id": uuid.uuid4().hex[:10],
                "text": "Welcome to Fastpad — hover any item to see the minus (−) delete button.",
                "priority": "medium",
                "created_at": ts,
                "completed": False,
                "completed_at": None,
            },
            {
                "id": uuid.uuid4().hex[:10],
                "text": "Everything lives locally on your PC inside %APPDATA%\\gbps\\Fastpad.",
                "priority": "low",
                "created_at": ts,
                "completed": False,
                "completed_at": None,
            },
        ],
        "tasks": [
            {
                "id": uuid.uuid4().hex[:10],
                "text": "Click + to add a new task and choose High, Medium, or Low priority.",
                "priority": "high",
                "created_at": ts,
                "completed": False,
                "completed_at": None,
            },
            {
                "id": uuid.uuid4().hex[:10],
                "text": "Double-click any note or task to edit it inline.",
                "priority": "medium",
                "created_at": ts,
                "completed": False,
                "completed_at": None,
            },
            {
                "id": uuid.uuid4().hex[:10],
                "text": "Check off a task to move it under Completed with a timestamp.",
                "priority": "low",
                "created_at": ts,
                "completed": True,
                "completed_at": ts,
            },
        ],
    }


def load_store() -> dict:
    path = get_data_file()
    if not path.exists():
        data = default_data()
        save_store(data)
        return data
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("Invalid root object")
        raw.setdefault("settings", {})
        raw["settings"].setdefault("top_y", DEFAULT_TOP_Y)
        raw["settings"].setdefault("pinned", False)
        raw["settings"].setdefault("active_tab", "tasks")
        raw["settings"].setdefault("completed_collapsed", {"notes": False, "tasks": False})
        for key in ("notes", "tasks"):
            if not isinstance(raw.get(key), list):
                raw[key] = []
        return raw
    except Exception:
        # Preserve corrupted file as backup before resetting
        try:
            backup = path.with_suffix(f".backup-{datetime.now().strftime('%Y%m%d%H%M%S')}.json")
            path.rename(backup)
        except Exception:
            pass
        data = default_data()
        save_store(data)
        return data


def save_store(data: dict) -> None:
    folder = get_data_dir()
    folder.mkdir(parents=True, exist_ok=True)
    target = get_data_file()
    fd, tmp_name = tempfile.mkstemp(prefix="fastpad_", suffix=".tmp", dir=str(folder))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
        os.replace(tmp_name, target)
    except Exception:
        try:
            os.unlink(tmp_name)
        except Exception:
            pass


def enable_windows_dpi_awareness() -> None:
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def apply_rounded_window_region(win: tk.Misc, width: int, height: int, radius: int) -> None:
    """Apply a native Win32 rounded-rectangle region for crisp corners with no border."""
    if sys.platform != "win32":
        return
    try:
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id()) or win.winfo_id()
        rgn = ctypes.windll.gdi32.CreateRoundRectRgn(0, 0, width + 1, height + 1, radius * 2, radius * 2)
        if rgn:
            ctypes.windll.user32.SetWindowRgn(hwnd, rgn, True)
    except Exception:
        pass


def open_folder(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    try:
        if sys.platform == "win32":
            os.startfile(str(folder))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(folder)])
        else:
            subprocess.Popen(["xdg-open", str(folder)])
    except Exception:
        pass


def is_autostart_enabled() -> bool:
    if sys.platform != "win32":
        return False
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_READ,
        ) as key:
            val, _ = winreg.QueryValueEx(key, APP_FULL_NAME)
            return bool(val)
    except Exception:
        return False


def set_autostart(enabled: bool) -> bool:
    if sys.platform != "win32":
        return False
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            if enabled:
                py_exe = Path(sys.executable)
                pyw = py_exe.with_name("pythonw.exe")
                launcher = str(pyw if pyw.exists() else py_exe)
                script = str(Path(__file__).resolve())
                winreg.SetValueEx(key, APP_FULL_NAME, 0, winreg.REG_SZ, f'"{launcher}" "{script}"')
            else:
                try:
                    winreg.DeleteValue(key, APP_FULL_NAME)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False


def rounded_rect_points(x1: float, y1: float, x2: float, y2: float, r: float) -> list[float]:
    r = min(r, (x2 - x1) / 2.0, (y2 - y1) / 2.0)
    return [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    ]


class FastpadApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(APP_FULL_NAME)
        self.data = load_store()

        self.screen_w = self.root.winfo_screenwidth()
        self.screen_h = self.root.winfo_screenheight()

        settings = self.data["settings"]
        self.top_y = max(8, min(int(settings.get("top_y", DEFAULT_TOP_Y)), self.screen_h - PILL_H - 48))
        self.pinned = bool(settings.get("pinned", False))
        self.active_tab = settings.get("active_tab", "tasks")
        if self.active_tab not in ("notes", "tasks"):
            self.active_tab = "tasks"
        self.priority_filter = "all"
        self.is_open = False
        self.is_peeking = False
        self.composer_open = False
        self.composer_priority = "medium"
        self.editing_id: str | None = None
        self.undo_payload: tuple[str, dict, int] | None = None
        self._undo_job: str | None = None
        self._hide_job: str | None = None
        self._slide_job: str | None = None
        self._pill_x = self.screen_w - PILL_PEEK_W
        self._drag_start_y = 0
        self._drag_start_top = 0
        self._drag_moved = False

        self._load_fonts()
        self._load_icon()

        # Root acts as the hidden controller + hosts the pill window directly
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=KEY_COLOR if sys.platform == "win32" else DEEP)
        if sys.platform == "win32":
            try:
                self.root.attributes("-transparentcolor", KEY_COLOR)
            except tk.TclError:
                pass

        self.root.geometry(f"{PILL_W}x{PILL_H}+{self._pill_x}+{self.top_y}")
        self._build_pill()
        self._build_panel()
        self._build_context_menu()
        self._start_single_instance_listener()

        self.root.after(40, self._apply_pill_region)
        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)

    def _load_fonts(self) -> None:
        self.f_title = tkfont.Font(family=FONT_FAMILY, size=12, weight="bold")
        self.f_pill = tkfont.Font(family=FONT_FAMILY, size=9, weight="bold")
        self.f_tab = tkfont.Font(family=FONT_FAMILY, size=9, weight="bold")
        self.f_body = tkfont.Font(family=FONT_FAMILY, size=9)
        self.f_body_bold = tkfont.Font(family=FONT_FAMILY, size=9, weight="bold")
        self.f_done = tkfont.Font(family=FONT_FAMILY, size=9, overstrike=True)
        self.f_small = tkfont.Font(family=FONT_FAMILY, size=8)
        self.f_stamp = tkfont.Font(family=MONO_FAMILY, size=7)
        self.f_btn = tkfont.Font(family=FONT_FAMILY, size=9, weight="bold")

    def _load_icon(self) -> None:
        ico = get_script_dir() / "gbpsfastpad.ico"
        if ico.exists() and sys.platform == "win32":
            try:
                self.root.iconbitmap(str(ico))
            except Exception:
                pass

    # ---------------- Single-instance socket listener ----------------
    def _start_single_instance_listener(self) -> None:
        def server() -> None:
            try:
                srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                srv.bind(("127.0.0.1", INSTANCE_PORT))
                srv.listen(4)
                while True:
                    conn, _ = srv.accept()
                    try:
                        msg = conn.recv(64).decode("utf-8", "ignore").strip()
                        if msg == "OPEN":
                            self.root.after(0, self.open_panel)
                    finally:
                        conn.close()
            except Exception:
                pass

        threading.Thread(target=server, daemon=True).start()

    # ---------------- Half-hidden rounded pill ----------------
    def _build_pill(self) -> None:
        bg_outer = KEY_COLOR if sys.platform == "win32" else DEEP
        self.pill_canvas = tk.Canvas(
            self.root,
            width=PILL_W,
            height=PILL_H,
            bg=bg_outer,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.pill_canvas.pack(fill="both", expand=True)
        self._draw_pill()

        self.pill_canvas.bind("<Enter>", self._on_pill_enter)
        self.pill_canvas.bind("<Leave>", self._on_pill_leave)
        self.pill_canvas.bind("<ButtonPress-1>", self._on_pill_press)
        self.pill_canvas.bind("<B1-Motion>", self._on_pill_drag)
        self.pill_canvas.bind("<ButtonRelease-1>", self._on_pill_release)
        self.pill_canvas.bind("<Button-3>", self._show_context_menu)

    def _apply_pill_region(self) -> None:
        apply_rounded_window_region(self.root, PILL_W, PILL_H, PILL_H // 2)

    def _counts(self) -> dict:
        open_notes = sum(1 for n in self.data["notes"] if not n.get("completed"))
        open_tasks = sum(1 for t in self.data["tasks"] if not t.get("completed"))
        high_count = sum(
            1
            for bucket in ("notes", "tasks")
            for item in self.data[bucket]
            if not item.get("completed") and item.get("priority") == "high"
        )
        return {
            "notes": open_notes,
            "tasks": open_tasks,
            "total": open_notes + open_tasks,
            "high": high_count,
        }

    def _draw_pill(self) -> None:
        c = self.pill_canvas
        c.delete("all")
        counts = self._counts()

        # Full rounded pill extending slightly past the right edge
        c.create_polygon(
            rounded_rect_points(1, 1, PILL_W + 24, PILL_H - 1, (PILL_H - 2) / 2),
            smooth=True,
            fill=DEEP,
            outline="#1c5c70",
            width=1,
        )

        # Left circular Fastpad badge
        cx, cy = 22, PILL_H // 2
        c.create_oval(cx - 12, cy - 12, cx + 12, cy + 12, fill=AMBER, outline="")
        # Minimal note/check lines inside amber badge
        c.create_line(cx - 5, cy - 4, cx + 5, cy - 4, fill="#2a1800", width=2, capstyle="round")
        c.create_line(cx - 5, cy, cx + 5, cy, fill="#2a1800", width=2, capstyle="round")
        c.create_line(cx - 5, cy + 4, cx + 1, cy + 4, fill="#2a1800", width=2, capstyle="round")

        # Count / high-priority indicator tucked in the visible half
        dot_color = "#ef4444" if counts["high"] > 0 else "#34d399"
        c.create_oval(40, cy - 4, 48, cy + 4, fill=dot_color, outline=DEEP, width=1)
        c.create_text(
            54,
            cy,
            text=str(counts["total"]),
            fill="#ffffff",
            font=self.f_pill,
            anchor="w",
        )

        # Brand label visible when hovering / peeking out
        c.create_text(
            82,
            cy,
            text="Fastpad",
            fill="#e8f3f6",
            font=self.f_pill,
            anchor="w",
        )

    def _animate_pill_to(self, target_x: int) -> None:
        if self._slide_job:
            self.root.after_cancel(self._slide_job)
            self._slide_job = None

        def step() -> None:
            diff = target_x - self._pill_x
            if abs(diff) <= 2:
                self._pill_x = target_x
                self.root.geometry(f"{PILL_W}x{PILL_H}+{self._pill_x}+{self.top_y}")
                self._slide_job = None
                return
            self._pill_x += int(diff * 0.36) or (1 if diff > 0 else -1)
            self.root.geometry(f"{PILL_W}x{PILL_H}+{self._pill_x}+{self.top_y}")
            self._slide_job = self.root.after(14, step)

        step()

    def _on_pill_enter(self, _e=None) -> None:
        if self._hide_job:
            self.root.after_cancel(self._hide_job)
            self._hide_job = None
        if not self.is_open:
            self.is_peeking = True
            self._animate_pill_to(self.screen_w - PILL_W + 6)

    def _on_pill_leave(self, _e=None) -> None:
        if not self.is_open:
            if self._hide_job:
                self.root.after_cancel(self._hide_job)
            self._hide_job = self.root.after(160, self._tuck_pill)

    def _tuck_pill(self) -> None:
        self._hide_job = None
        if not self.is_open:
            self.is_peeking = False
            self._animate_pill_to(self.screen_w - PILL_PEEK_W)

    def _on_pill_press(self, event) -> None:
        self._drag_start_y = event.y_root
        self._drag_start_top = self.top_y
        self._drag_moved = False

    def _on_pill_drag(self, event) -> None:
        dy = event.y_root - self._drag_start_y
        if abs(dy) > 4:
            self._drag_moved = True
            self.top_y = max(8, min(self._drag_start_top + dy, self.screen_h - PILL_H - 48))
            self.root.geometry(f"{PILL_W}x{PILL_H}+{self._pill_x}+{self.top_y}")

    def _on_pill_release(self, _event) -> None:
        if self._drag_moved:
            self.data["settings"]["top_y"] = self.top_y
            save_store(self.data)
            return
        self.open_panel()

    def _build_context_menu(self) -> None:
        self.ctx_menu = tk.Menu(self.root, tearoff=0, bg=SURFACE, fg=TEXT, activebackground=SURFACE_SUBTLE, activeforeground=DEEP)
        self.ctx_menu.add_command(label="Open Fastpad", command=self.open_panel)
        self.ctx_menu.add_command(label="New Note", command=lambda: self._quick_new("notes"))
        self.ctx_menu.add_command(label="New Task", command=lambda: self._quick_new("tasks"))
        self.ctx_menu.add_separator()
        if sys.platform == "win32":
            self._autostart_var = tk.BooleanVar(value=is_autostart_enabled())
            self.ctx_menu.add_checkbutton(
                label="Start with Windows",
                variable=self._autostart_var,
                command=self._toggle_autostart,
            )
        self.ctx_menu.add_command(label="Open Data Folder", command=lambda: open_folder(get_data_dir()))
        self.ctx_menu.add_command(label="gbps Apps", command=lambda: webbrowser.open(WEBSITE_URL))
        self.ctx_menu.add_separator()
        self.ctx_menu.add_command(label="Quit Fastpad", command=self.quit_app)

    def _show_context_menu(self, event) -> None:
        if sys.platform == "win32":
            self._autostart_var.set(is_autostart_enabled())
        try:
            self.ctx_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.ctx_menu.grab_release()

    def _toggle_autostart(self) -> None:
        desired = self._autostart_var.get()
        if not set_autostart(desired):
            self._autostart_var.set(not desired)
            messagebox.showwarning(APP_FULL_NAME, "Could not update Windows startup setting.")

    def _quick_new(self, tab: str) -> None:
        self.active_tab = tab
        self.open_panel()
        self.show_composer()

    # ---------------- Expandable top-right drawer panel ----------------
    def _build_panel(self) -> None:
        self.panel = tk.Toplevel(self.root)
        self.panel.withdraw()
        self.panel.overrideredirect(True)
        self.panel.attributes("-topmost", True)
        self.panel.configure(bg=EDGE_STRONG)
        self.panel.bind("<Escape>", lambda _e: self._on_escape())
        self.panel.bind("<Control-n>", lambda _e: self.show_composer())
        self.panel.bind("<Control-N>", lambda _e: self.show_composer())

        # Crisp 1px outer frame container
        self.card = tk.Frame(self.panel, bg=BG, bd=0, highlightthickness=0)
        self.card.pack(fill="both", expand=True, padx=1, pady=1)

        # ---- Header ----
        hdr = tk.Frame(self.card, bg=DEEP, height=52)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        brand_wrap = tk.Frame(hdr, bg=DEEP)
        brand_wrap.pack(side="left", padx=(14, 6), pady=8)

        badge = tk.Canvas(brand_wrap, width=26, height=26, bg=DEEP, highlightthickness=0, bd=0)
        badge.pack(side="left", padx=(0, 8))
        badge.create_oval(1, 1, 25, 25, fill=AMBER, outline="")
        badge.create_line(8, 9, 18, 9, fill="#2a1800", width=2, capstyle="round")
        badge.create_line(8, 13, 18, 13, fill="#2a1800", width=2, capstyle="round")
        badge.create_line(8, 17, 14, 17, fill="#2a1800", width=2, capstyle="round")

        title_stack = tk.Frame(brand_wrap, bg=DEEP)
        title_stack.pack(side="left")
        tk.Label(title_stack, text="Fastpad", bg=DEEP, fg="#ffffff", font=self.f_title).pack(anchor="w")
        tk.Label(title_stack, text="gbps apps · local only", bg=DEEP, fg="#a9c7d1", font=self.f_stamp).pack(anchor="w")

        # Header controls
        hdr_btns = tk.Frame(hdr, bg=DEEP)
        hdr_btns.pack(side="right", padx=(4, 10))

        self.pin_btn = tk.Label(
            hdr_btns,
            text="Pin" if not self.pinned else "Pinned",
            bg="#155367" if self.pinned else DEEP,
            fg="#ffd089" if self.pinned else "#cbe0e6",
            font=self.f_small,
            padx=8,
            pady=3,
            cursor="hand2",
        )
        self.pin_btn.pack(side="left", padx=(0, 4))
        self.pin_btn.bind("<Button-1>", lambda _e: self.toggle_pin())

        menu_btn = tk.Label(
            hdr_btns,
            text="⋯",
            bg=DEEP,
            fg="#cbe0e6",
            font=self.f_title,
            padx=6,
            pady=1,
            cursor="hand2",
        )
        menu_btn.pack(side="left", padx=(0, 2))
        menu_btn.bind("<Button-1>", self._show_context_menu)
        menu_btn.bind("<Enter>", lambda _e: menu_btn.configure(fg="#ffffff", bg=DEEP_HOVER))
        menu_btn.bind("<Leave>", lambda _e: menu_btn.configure(fg="#cbe0e6", bg=DEEP))

        hide_btn = tk.Label(
            hdr_btns,
            text="›",
            bg=DEEP,
            fg="#cbe0e6",
            font=tkfont.Font(family=FONT_FAMILY, size=16, weight="bold"),
            padx=8,
            pady=0,
            cursor="hand2",
        )
        hide_btn.pack(side="left")
        hide_btn.bind("<Button-1>", lambda _e: self.close_panel())
        hide_btn.bind("<Enter>", lambda _e: hide_btn.configure(fg="#ffffff", bg=DEEP_HOVER))
        hide_btn.bind("<Leave>", lambda _e: hide_btn.configure(fg="#cbe0e6", bg=DEEP))

        # ---- Tabs row + Plus button ----
        tabs_bar = tk.Frame(self.card, bg=SURFACE, highlightthickness=0)
        tabs_bar.pack(fill="x")

        tabs_inner = tk.Frame(tabs_bar, bg=SURFACE)
        tabs_inner.pack(fill="x", padx=12, pady=(10, 8))

        seg = tk.Frame(tabs_inner, bg=SURFACE_SUBTLE, padx=3, pady=3)
        seg.pack(side="left", fill="x", expand=True)

        self.tab_notes_btn = tk.Label(seg, text="Notes", font=self.f_tab, pady=6, cursor="hand2", anchor="center")
        self.tab_notes_btn.pack(side="left", fill="x", expand=True)
        self.tab_notes_btn.bind("<Button-1>", lambda _e: self.switch_tab("notes"))

        self.tab_tasks_btn = tk.Label(seg, text="Tasks", font=self.f_tab, pady=6, cursor="hand2", anchor="center")
        self.tab_tasks_btn.pack(side="left", fill="x", expand=True, padx=(2, 0))
        self.tab_tasks_btn.bind("<Button-1>", lambda _e: self.switch_tab("tasks"))

        self.add_btn = tk.Label(
            tabs_inner,
            text="+",
            bg=AMBER,
            fg="#2a1800",
            font=tkfont.Font(family=FONT_FAMILY, size=14, weight="bold"),
            width=3,
            pady=2,
            cursor="hand2",
        )
        self.add_btn.pack(side="right", padx=(10, 0))
        self.add_btn.bind("<Button-1>", lambda _e: self.toggle_composer())
        self.add_btn.bind("<Enter>", lambda _e: self.add_btn.configure(bg="#ffb54d"))
        self.add_btn.bind("<Leave>", lambda _e: self.add_btn.configure(bg=AMBER))

        # ---- Priority filter row ----
        filter_row = tk.Frame(tabs_bar, bg=SURFACE)
        filter_row.pack(fill="x", padx=12, pady=(0, 8))

        self.filter_btns: dict[str, tk.Label] = {}
        for key, label in (("all", "All"), ("high", "High"), ("medium", "Medium"), ("low", "Low")):
            btn = tk.Label(
                filter_row,
                text=label,
                font=self.f_small,
                padx=8,
                pady=2,
                cursor="hand2",
            )
            btn.pack(side="left", padx=(0, 4))
            btn.bind("<Button-1>", lambda _e, k=key: self.set_filter(k))
            self.filter_btns[key] = btn

        self.summary_lbl = tk.Label(filter_row, text="", bg=SURFACE, fg=MUTED_SOFT, font=self.f_stamp)
        self.summary_lbl.pack(side="right")

        tk.Frame(self.card, bg=EDGE, height=1).pack(fill="x")

        # ---- Inline composer (toggled via + button) ----
        self.composer_frame = tk.Frame(self.card, bg=AMBER_SOFT, padx=12, pady=10)
        self._build_composer()

        # ---- Scrollable list viewport ----
        list_wrap = tk.Frame(self.card, bg=BG)
        list_wrap.pack(fill="both", expand=True)

        self.list_canvas = tk.Canvas(list_wrap, bg=BG, highlightthickness=0, bd=0)
        self.scrollbar = tk.Scrollbar(list_wrap, orient="vertical", command=self.list_canvas.yview, width=8)
        self.list_canvas.configure(yscrollcommand=self.scrollbar.set)

        self.items_frame = tk.Frame(self.list_canvas, bg=BG)
        self.items_window = self.list_canvas.create_window((0, 0), window=self.items_frame, anchor="nw")

        self.items_frame.bind("<Configure>", self._on_items_configure)
        self.list_canvas.bind("<Configure>", self._on_canvas_configure)
        self.list_canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # Mouse wheel scrolling anywhere inside the list
        self.panel.bind("<MouseWheel>", self._on_mousewheel)
        self.panel.bind("<Button-4>", lambda _e: self.list_canvas.yview_scroll(-2, "units"))
        self.panel.bind("<Button-5>", lambda _e: self.list_canvas.yview_scroll(2, "units"))

        # ---- Undo toast (hidden unless item deleted) ----
        self.undo_bar = tk.Frame(self.card, bg=DEEP, padx=12, pady=7)
        self.undo_msg = tk.Label(self.undo_bar, text="Deleted item", bg=DEEP, fg="#e8f3f6", font=self.f_small)
        self.undo_msg.pack(side="left")
        undo_btn = tk.Label(self.undo_bar, text="Undo", bg=DEEP, fg="#ffd089", font=self.f_tab, cursor="hand2", padx=6)
        undo_btn.pack(side="right")
        undo_btn.bind("<Button-1>", lambda _e: self.undo_delete())

        # ---- Subtle footer ----
        tk.Frame(self.card, bg=EDGE, height=1).pack(fill="x")
        foot = tk.Frame(self.card, bg=SURFACE, height=28)
        foot.pack(fill="x")
        foot.pack_propagate(False)
        tk.Label(foot, text="Saved locally · %APPDATA%\\gbps\\Fastpad", bg=SURFACE, fg=MUTED_SOFT, font=self.f_stamp).pack(
            side="left", padx=12
        )
        folder_link = tk.Label(foot, text="Folder", bg=SURFACE, fg=DEEP, font=self.f_stamp, cursor="hand2")
        folder_link.pack(side="right", padx=12)
        folder_link.bind("<Button-1>", lambda _e: open_folder(get_data_dir()))

        self._render_all()

    def _build_composer(self) -> None:
        self.composer_title = tk.Label(
            self.composer_frame,
            text="New task",
            bg=AMBER_SOFT,
            fg=DEEP,
            font=self.f_tab,
        )
        self.composer_title.pack(anchor="w", pady=(0, 5))

        input_border = tk.Frame(self.composer_frame, bg=EDGE_STRONG, padx=1, pady=1)
        input_border.pack(fill="x")

        self.composer_text = tk.Text(
            input_border,
            height=2,
            wrap="word",
            font=self.f_body,
            bg=SURFACE,
            fg=TEXT,
            relief="flat",
            bd=0,
            padx=8,
            pady=6,
            insertbackground=DEEP,
        )
        self.composer_text.pack(fill="x")
        self.composer_text.bind("<Return>", self._on_composer_return)
        self.composer_text.bind("<Escape>", lambda _e: self.hide_composer())

        bottom = tk.Frame(self.composer_frame, bg=AMBER_SOFT)
        bottom.pack(fill="x", pady=(8, 0))

        self.prio_picker_btns: dict[str, tk.Label] = {}
        for key in ("high", "medium", "low"):
            meta = PRIORITY_META[key]
            lbl = tk.Label(
                bottom,
                text=f"● {meta['label']}",
                font=self.f_small,
                padx=7,
                pady=3,
                cursor="hand2",
            )
            lbl.pack(side="left", padx=(0, 4))
            lbl.bind("<Button-1>", lambda _e, k=key: self._set_composer_priority(k))
            self.prio_picker_btns[key] = lbl

        save_btn = tk.Label(
            bottom,
            text="Add",
            bg=DEEP,
            fg="#ffffff",
            font=self.f_tab,
            padx=12,
            pady=3,
            cursor="hand2",
        )
        save_btn.pack(side="right")
        save_btn.bind("<Button-1>", lambda _e: self.commit_composer())
        save_btn.bind("<Enter>", lambda _e: save_btn.configure(bg=DEEP_HOVER))
        save_btn.bind("<Leave>", lambda _e: save_btn.configure(bg=DEEP))

        cancel_btn = tk.Label(
            bottom,
            text="Cancel",
            bg=AMBER_SOFT,
            fg=MUTED,
            font=self.f_small,
            padx=8,
            pady=3,
            cursor="hand2",
        )
        cancel_btn.pack(side="right", padx=(0, 4))
        cancel_btn.bind("<Button-1>", lambda _e: self.hide_composer())

        self._refresh_composer_priority()

    def _on_items_configure(self, _e=None) -> None:
        self.list_canvas.configure(scrollregion=self.list_canvas.bbox("all"))

    def _on_canvas_configure(self, event) -> None:
        self.list_canvas.itemconfigure(self.items_window, width=event.width)

    def _on_mousewheel(self, event) -> None:
        if event.delta:
            self.list_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    # ---------------- Panel open / close ----------------
    def open_panel(self) -> None:
        if self._hide_job:
            self.root.after_cancel(self._hide_job)
            self._hide_job = None
        if self._slide_job:
            self.root.after_cancel(self._slide_job)
            self._slide_job = None

        self.is_open = True
        self.root.withdraw()

        ph = min(PANEL_H, self.screen_h - 64)
        px = self.screen_w - PANEL_W - PANEL_MARGIN_RIGHT
        py = max(12, min(self.top_y, self.screen_h - ph - 48))

        self.panel.geometry(f"{PANEL_W}x{ph}+{px}+{py}")
        self.panel.deiconify()
        self.panel.lift()
        self.panel.focus_force()
        apply_rounded_window_region(self.panel, PANEL_W, ph, CORNER_R)
        self._render_all()

    def close_panel(self) -> None:
        self.editing_id = None
        self.hide_composer()
        self.is_open = False
        self.panel.withdraw()
        self._pill_x = self.screen_w - PILL_PEEK_W
        self.root.geometry(f"{PILL_W}x{PILL_H}+{self._pill_x}+{self.top_y}")
        self.root.deiconify()
        self.root.lift()
        self._draw_pill()
        self.root.after(20, self._apply_pill_region)

    def _on_escape(self) -> None:
        if self.editing_id is not None:
            self.editing_id = None
            self._render_items()
        elif self.composer_open:
            self.hide_composer()
        elif not self.pinned:
            self.close_panel()

    def toggle_pin(self) -> None:
        self.pinned = not self.pinned
        self.data["settings"]["pinned"] = self.pinned
        save_store(self.data)
        self.pin_btn.configure(
            text="Pinned" if self.pinned else "Pin",
            bg="#155367" if self.pinned else DEEP,
            fg="#ffd089" if self.pinned else "#cbe0e6",
        )

    # ---------------- Tabs, filter & composer ----------------
    def switch_tab(self, tab: str) -> None:
        if tab not in ("notes", "tasks"):
            return
        self.active_tab = tab
        self.editing_id = None
        self.data["settings"]["active_tab"] = tab
        save_store(self.data)
        self.composer_title.configure(text="New note" if tab == "notes" else "New task")
        self._render_all()
        self.list_canvas.yview_moveto(0)

    def set_filter(self, key: str) -> None:
        self.priority_filter = key
        self._render_all()

    def toggle_composer(self) -> None:
        if self.composer_open:
            self.hide_composer()
        else:
            self.show_composer()

    def show_composer(self) -> None:
        self.composer_title.configure(text="New note" if self.active_tab == "notes" else "New task")
        if not self.composer_open:
            self.composer_open = True
            self.composer_frame.pack(fill="x", before=self.list_canvas.master)
        self.composer_text.focus_set()

    def hide_composer(self) -> None:
        if self.composer_open:
            self.composer_open = False
            self.composer_frame.pack_forget()
        self.composer_text.delete("1.0", "end")

    def _set_composer_priority(self, key: str) -> None:
        self.composer_priority = key
        self._refresh_composer_priority()

    def _refresh_composer_priority(self) -> None:
        for key, lbl in self.prio_picker_btns.items():
            meta = PRIORITY_META[key]
            if key == self.composer_priority:
                lbl.configure(bg=meta["color"], fg="#ffffff")
            else:
                lbl.configure(bg=SURFACE, fg=meta["text"])

    def _on_composer_return(self, event) -> str | None:
        # Allow Shift+Enter for newlines inside notes
        if event.state & 0x0001:
            return None
        self.commit_composer()
        return "break"

    def commit_composer(self) -> None:
        text = self.composer_text.get("1.0", "end").strip()
        if not text:
            self.composer_text.focus_set()
            return
        item = {
            "id": uuid.uuid4().hex[:10],
            "text": text,
            "priority": self.composer_priority,
            "created_at": now_iso(),
            "completed": False,
            "completed_at": None,
        }
        self.data[self.active_tab].insert(0, item)
        save_store(self.data)
        self.hide_composer()
        self._render_all()
        self.list_canvas.yview_moveto(0)

    # ---------------- Item mutations ----------------
    def toggle_complete(self, item_id: str) -> None:
        bucket = self.data[self.active_tab]
        for item in bucket:
            if item["id"] == item_id:
                new_state = not bool(item.get("completed"))
                item["completed"] = new_state
                item["completed_at"] = now_iso() if new_state else None
                save_store(self.data)
                self._render_all()
                return

    def cycle_priority(self, item_id: str) -> None:
        bucket = self.data[self.active_tab]
        for item in bucket:
            if item["id"] == item_id:
                cur = item.get("priority", "medium")
                item["priority"] = PRIORITY_CYCLE.get(cur, "medium")
                save_store(self.data)
                self._render_all()
                return

    def delete_item(self, item_id: str) -> None:
        bucket = self.data[self.active_tab]
        for idx, item in enumerate(bucket):
            if item["id"] == item_id:
                removed = bucket.pop(idx)
                save_store(self.data)
                self.undo_payload = (self.active_tab, removed, idx)
                self._show_undo_toast()
                self._render_all()
                return

    def _show_undo_toast(self) -> None:
        if self._undo_job:
            self.root.after_cancel(self._undo_job)
        label = "Note deleted" if self.active_tab == "notes" else "Task deleted"
        self.undo_msg.configure(text=label)
        self.undo_bar.pack(fill="x", side="bottom", before=self.card.winfo_children()[-1])
        self._undo_job = self.root.after(4500, self._hide_undo_toast)

    def _hide_undo_toast(self) -> None:
        self._undo_job = None
        self.undo_payload = None
        self.undo_bar.pack_forget()

    def undo_delete(self) -> None:
        if not self.undo_payload:
            return
        tab, item, idx = self.undo_payload
        bucket = self.data[tab]
        bucket.insert(min(idx, len(bucket)), item)
        save_store(self.data)
        self._hide_undo_toast()
        self.active_tab = tab
        self._render_all()

    def clear_completed(self) -> None:
        bucket = self.data[self.active_tab]
        remaining = [i for i in bucket if not i.get("completed")]
        if len(remaining) == len(bucket):
            return
        self.data[self.active_tab] = remaining
        save_store(self.data)
        self._render_all()

    def toggle_completed_section(self) -> None:
        collapsed = self.data["settings"].setdefault("completed_collapsed", {"notes": False, "tasks": False})
        collapsed[self.active_tab] = not bool(collapsed.get(self.active_tab, False))
        save_store(self.data)
        self._render_items()

    def save_edit(self, item_id: str, new_text: str) -> None:
        text = new_text.strip()
        self.editing_id = None
        if text:
            for item in self.data[self.active_tab]:
                if item["id"] == item_id:
                    item["text"] = text
                    save_store(self.data)
                    break
        self._render_items()

    # ---------------- Rendering ----------------
    def _render_all(self) -> None:
        counts = self._counts()
        self._draw_pill()

        # Tab active states
        notes_text = f"Notes ({counts['notes']})"
        tasks_text = f"Tasks ({counts['tasks']})"
        self.tab_notes_btn.configure(
            text=notes_text,
            bg=SURFACE if self.active_tab == "notes" else SURFACE_SUBTLE,
            fg=DEEP if self.active_tab == "notes" else MUTED,
        )
        self.tab_tasks_btn.configure(
            text=tasks_text,
            bg=SURFACE if self.active_tab == "tasks" else SURFACE_SUBTLE,
            fg=DEEP if self.active_tab == "tasks" else MUTED,
        )

        # Priority filters
        for key, btn in self.filter_btns.items():
            if key == self.priority_filter:
                bg = DEEP if key == "all" else PRIORITY_META[key]["color"]
                btn.configure(bg=bg, fg="#ffffff")
            else:
                fg = MUTED if key == "all" else PRIORITY_META[key]["text"]
                btn.configure(bg=SURFACE_SUBTLE, fg=fg)

        self._render_items()

    def _render_items(self) -> None:
        for child in self.items_frame.winfo_children():
            child.destroy()

        bucket = self.data[self.active_tab]
        if self.priority_filter != "all":
            filtered = [i for i in bucket if i.get("priority", "medium") == self.priority_filter]
        else:
            filtered = list(bucket)

        active = [i for i in filtered if not i.get("completed")]
        completed = [i for i in filtered if i.get("completed")]

        # Sort active by priority (High -> Medium -> Low), then newest first
        active.sort(
            key=lambda x: (
                PRIORITY_ORDER.get(x.get("priority", "medium"), 1),
                -(datetime.fromisoformat(x["created_at"]).timestamp() if x.get("created_at") else 0),
            )
        )
        completed.sort(
            key=lambda x: -(datetime.fromisoformat(x["completed_at"]).timestamp() if x.get("completed_at") else 0)
        )

        self.summary_lbl.configure(text=f"{len(active)} open · {len(completed)} done")

        pad = tk.Frame(self.items_frame, bg=BG)
        pad.pack(fill="x", padx=12, pady=(10, 12))

        if not active and not completed:
            empty = tk.Frame(pad, bg=SURFACE, highlightbackground=EDGE, highlightthickness=1, padx=16, pady=24)
            empty.pack(fill="x", pady=(6, 0))
            noun = "notes" if self.active_tab == "notes" else "tasks"
            msg = f"No {noun} yet." if self.priority_filter == "all" else f"No {self.priority_filter}-priority {noun}."
            tk.Label(empty, text=msg, bg=SURFACE, fg=TEXT, font=self.f_body_bold).pack()
            tk.Label(
                empty,
                text="Click + above to add one with a timestamp and priority.",
                bg=SURFACE,
                fg=MUTED,
                font=self.f_small,
            ).pack(pady=(4, 0))
            return

        for item in active:
            self._build_item_row(pad, item, is_done=False)

        if completed:
            collapsed = bool(self.data["settings"].get("completed_collapsed", {}).get(self.active_tab, False))
            comp_hdr = tk.Frame(pad, bg=BG)
            comp_hdr.pack(fill="x", pady=(12, 6))

            arrow = "▸" if collapsed else "▾"
            toggle_lbl = tk.Label(
                comp_hdr,
                text=f"{arrow}  Completed ({len(completed)})",
                bg=BG,
                fg=MUTED,
                font=self.f_tab,
                cursor="hand2",
            )
            toggle_lbl.pack(side="left")
            toggle_lbl.bind("<Button-1>", lambda _e: self.toggle_completed_section())

            clear_lbl = tk.Label(
                comp_hdr,
                text="Clear",
                bg=BG,
                fg=MUTED_SOFT,
                font=self.f_small,
                cursor="hand2",
            )
            clear_lbl.pack(side="right")
            clear_lbl.bind("<Button-1>", lambda _e: self.clear_completed())
            clear_lbl.bind("<Enter>", lambda _e: clear_lbl.configure(fg=DANGER))
            clear_lbl.bind("<Leave>", lambda _e: clear_lbl.configure(fg=MUTED_SOFT))

            if not collapsed:
                for item in completed:
                    self._build_item_row(pad, item, is_done=True)

    def _build_item_row(self, parent: tk.Frame, item: dict, is_done: bool) -> None:
        item_id = item["id"]
        prio_key = item.get("priority", "medium")
        if prio_key not in PRIORITY_META:
            prio_key = "medium"
        meta = PRIORITY_META[prio_key]

        row_bg = "#f9fafb" if is_done else SURFACE
        hover_bg = "#f1f5f9" if is_done else "#fbfdfe"

        row = tk.Frame(
            parent,
            bg=row_bg,
            highlightbackground=EDGE,
            highlightthickness=1,
            padx=10,
            pady=8,
        )
        row.pack(fill="x", pady=(0, 6))

        # Checkbox on the left
        cb = tk.Canvas(row, width=18, height=18, bg=row_bg, highlightthickness=0, bd=0, cursor="hand2")
        cb.pack(side="left", anchor="n", padx=(0, 9), pady=(1, 0))
        if is_done:
            cb.create_rectangle(2, 2, 16, 16, fill=DEEP, outline=DEEP, width=1)
            cb.create_line(5, 9, 8, 12, 13, 6, fill="#ffffff", width=2, capstyle="round", joinstyle="round")
        else:
            cb.create_rectangle(2, 2, 16, 16, fill=SURFACE, outline=EDGE_STRONG, width=1.5)
        cb.bind("<Button-1>", lambda _e, i=item_id: self.toggle_complete(i))

        # Content middle column
        mid = tk.Frame(row, bg=row_bg)
        mid.pack(side="left", fill="x", expand=True)

        if self.editing_id == item_id:
            edit_var = tk.StringVar(value=item["text"])
            entry = tk.Entry(
                mid,
                textvariable=edit_var,
                font=self.f_body,
                bg=SURFACE,
                fg=TEXT,
                relief="solid",
                bd=1,
                insertbackground=DEEP,
            )
            entry.pack(fill="x")
            entry.focus_set()
            entry.icursor("end")
            entry.bind("<Return>", lambda _e, i=item_id, v=edit_var: self.save_edit(i, v.get()))
            entry.bind("<Escape>", lambda _e: self.save_edit(item_id, item["text"]))
            entry.bind("<FocusOut>", lambda _e, i=item_id, v=edit_var: self.save_edit(i, v.get()))
        else:
            txt_lbl = tk.Label(
                mid,
                text=item["text"],
                bg=row_bg,
                fg=MUTED if is_done else TEXT,
                font=self.f_done if is_done else self.f_body,
                wraplength=242,
                justify="left",
                anchor="w",
            )
            txt_lbl.pack(fill="x", anchor="w")
            txt_lbl.bind("<Double-Button-1>", lambda _e, i=item_id: self._start_edit(i))

        # Metadata row: priority dot + label + creation & completion timestamps
        meta_row = tk.Frame(mid, bg=row_bg)
        meta_row.pack(fill="x", anchor="w", pady=(4, 0))

        prio_lbl = tk.Label(
            meta_row,
            text=f"● {meta['label']}",
            bg=row_bg,
            fg=MUTED_SOFT if is_done else meta["color"],
            font=self.f_stamp,
            cursor="hand2",
        )
        prio_lbl.pack(side="left", padx=(0, 6))
        prio_lbl.bind("<Button-1>", lambda _e, i=item_id: self.cycle_priority(i))

        created_txt = format_stamp(item.get("created_at"))
        stamp_str = f"· {created_txt}"
        if is_done and item.get("completed_at"):
            stamp_str = f"· {created_txt}  ·  Done {format_stamp(item.get('completed_at'))}"

        stamp_lbl = tk.Label(
            meta_row,
            text=stamp_str,
            bg=row_bg,
            fg=MUTED_SOFT,
            font=self.f_stamp,
            anchor="w",
        )
        stamp_lbl.pack(side="left", fill="x")

        # Minus (−) delete button — hidden until hover over this row!
        del_btn = tk.Canvas(row, width=22, height=22, bg=row_bg, highlightthickness=0, bd=0, cursor="hand2")
        del_btn.pack(side="right", anchor="n", padx=(6, 0), pady=(0, 0))
        del_btn.bind("<Button-1>", lambda _e, i=item_id: self.delete_item(i))

        hover_widgets = [row, cb, mid, meta_row, prio_lbl, stamp_lbl, del_btn]
        if self.editing_id != item_id:
            hover_widgets.append(txt_lbl)

        def paint_minus(active_hover: bool, btn_hover: bool = False) -> None:
            del_btn.delete("all")
            if active_hover:
                fill = DANGER if btn_hover else DANGER_SOFT
                fg = "#ffffff" if btn_hover else DANGER
                outline = DANGER if btn_hover else "#fecaca"
                del_btn.create_oval(2, 2, 20, 20, fill=fill, outline=outline, width=1)
                del_btn.create_line(7, 11, 15, 11, fill=fg, width=2, capstyle="round")

        def set_row_hover(on: bool) -> None:
            target_bg = hover_bg if on else row_bg
            row.configure(bg=target_bg, highlightbackground=EDGE_STRONG if on else EDGE)
            for w in (cb, mid, meta_row, prio_lbl, stamp_lbl, del_btn):
                w.configure(bg=target_bg)
            if self.editing_id != item_id:
                txt_lbl.configure(bg=target_bg)
            paint_minus(on)

        def on_enter(_e=None) -> None:
            set_row_hover(True)

        def on_leave(_e=None) -> None:
            # Verify pointer truly left the row bounding box (prevents flicker across child widgets)
            px, py = row.winfo_pointerxy()
            rx = row.winfo_rootx()
            ry = row.winfo_rooty()
            if rx <= px <= rx + row.winfo_width() and ry <= py <= ry + row.winfo_height():
                return
            set_row_hover(False)

        for w in hover_widgets:
            w.bind("<Enter>", on_enter)
            w.bind("<Leave>", on_leave)

        del_btn.bind("<Enter>", lambda _e: (set_row_hover(True), paint_minus(True, True)))
        del_btn.bind("<Leave>", on_leave)

    def _start_edit(self, item_id: str) -> None:
        self.editing_id = item_id
        self._render_items()

    def quit_app(self) -> None:
        try:
            self.panel.destroy()
        except Exception:
            pass
        try:
            self.root.destroy()
        except Exception:
            pass


def notify_existing_instance() -> bool:
    try:
        with socket.create_connection(("127.0.0.1", INSTANCE_PORT), timeout=0.35) as sock:
            sock.sendall(b"OPEN")
        return True
    except Exception:
        return False


def main() -> None:
    if notify_existing_instance():
        return
    enable_windows_dpi_awareness()
    root = tk.Tk()
    FastpadApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
