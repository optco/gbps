#!/usr/bin/env python3
"""
Fastpad - Lightweight top-right desktop Notes & Tasks pill for Windows
Part of gbps Apps (https://gbps.me/apps)

Stays docked on the top-right edge of the desktop as a half-hidden rounded pill.
Click to open into Notes (cards with optional title, priority bar, copy & pin)
and Tasks (checkboxes, optional due date/time with reminders, completed section,
copy & pin). Hover any entry to reveal Copy, Pin, and Delete (−) icons. Clicking
anywhere outside collapses it back to the pill unless pinned.

Uses only the Python 3 standard library + Tkinter + ctypes (no pip installs).
Data is stored entirely locally on your PC at %APPDATA%\\gbps\\Fastpad\\data.json.
"""

from __future__ import annotations

import ctypes
from datetime import datetime, timedelta
import json
import math
import os
from pathlib import Path
import re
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
APP_VERSION = "1.2"
WEBSITE_URL = "https://gbps.me/apps"
INSTANCE_PORT = 47931

# Palette matching gbps Apps (calm neutral surfaces + deep teal & amber accents)
KEY_COLOR = "#010203"  # chroma-key background for crisp rounded edges on Windows
BG = "#f6f8fa"
SURFACE = "#ffffff"
SURFACE_SUBTLE = "#eef2f6"
EDGE = "#d5dde5"
EDGE_STRONG = "#b8c4d0"
TEXT = "#14212b"
MUTED = "#5a6b79"
MUTED_SOFT = "#83929e"
DEEP = "#0c3b4a"
DEEP_HOVER = "#124e61"
AMBER = "#f5a02e"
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

PILL_W = 84
PILL_H = 44
PILL_TUCK = 10  # right edge tucked slightly past screen edge
PANEL_W = 376
PANEL_H = 556
PANEL_MARGIN_RIGHT = 12
DEFAULT_TOP_Y = 28
CORNER_R = 14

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


def parse_due_input(raw: str) -> str | None:
    """Parse flexible local due date/time strings into ISO format."""
    s = raw.strip().lower()
    if not s or s in ("none", "clear", "-"):
        return None
    now = datetime.now()

    # Relative shortcut: +30m, +2h, +1d
    m_rel = re.fullmatch(r"\+(\d+)\s*([mhd])", s)
    if m_rel:
        n = int(m_rel.group(1))
        unit = m_rel.group(2)
        if unit == "m":
            dt = now + timedelta(minutes=n)
        elif unit == "h":
            dt = now + timedelta(hours=n)
        else:
            dt = now + timedelta(days=n)
        return dt.replace(second=0, microsecond=0).isoformat(timespec="seconds")

    # today [HH:MM]
    m_tod = re.fullmatch(r"today(?:\s+(\d{1,2}):(\d{2}))?", s)
    if m_tod:
        hh = int(m_tod.group(1)) if m_tod.group(1) else 18
        mm = int(m_tod.group(2)) if m_tod.group(2) else 0
        if 0 <= hh <= 23 and 0 <= mm <= 59:
            return now.replace(hour=hh, minute=mm, second=0, microsecond=0).isoformat(timespec="seconds")
        return None

    # tomorrow / tmr [HH:MM]
    m_tmr = re.fullmatch(r"(?:tomorrow|tmr)(?:\s+(\d{1,2}):(\d{2}))?", s)
    if m_tmr:
        hh = int(m_tmr.group(1)) if m_tmr.group(1) else 9
        mm = int(m_tmr.group(2)) if m_tmr.group(2) else 0
        if 0 <= hh <= 23 and 0 <= mm <= 59:
            dt = now + timedelta(days=1)
            return dt.replace(hour=hh, minute=mm, second=0, microsecond=0).isoformat(timespec="seconds")
        return None

    # HH:MM (today)
    m_hm = re.fullmatch(r"(\d{1,2}):(\d{2})", s)
    if m_hm:
        hh, mm = int(m_hm.group(1)), int(m_hm.group(2))
        if 0 <= hh <= 23 and 0 <= mm <= 59:
            return now.replace(hour=hh, minute=mm, second=0, microsecond=0).isoformat(timespec="seconds")
        return None

    # YYYY-MM-DD [HH:MM]
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(s, fmt)
            if fmt == "%Y-%m-%d":
                dt = dt.replace(hour=9, minute=0)
            return dt.replace(second=0, microsecond=0).isoformat(timespec="seconds")
        except ValueError:
            pass
    return None


def format_due(iso_str: str | None) -> tuple[str, bool]:
    """Return (friendly_label, is_overdue) for an ISO due timestamp."""
    if not iso_str:
        return ("", False)
    try:
        dt = datetime.fromisoformat(iso_str)
    except ValueError:
        return ("", False)
    now = datetime.now()
    overdue = dt < now
    today = now.date()
    d = dt.date()
    if d == today:
        when = f"Today {dt.strftime('%H:%M')}"
    elif d == today + timedelta(days=1):
        when = f"Tomorrow {dt.strftime('%H:%M')}"
    else:
        when = dt.strftime("%d %b %H:%M")
    return (f"Overdue · {when}" if overdue else f"Due {when}", overdue)


def format_due_input_value(iso_str: str | None) -> str:
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str)
    except ValueError:
        return ""
    today = datetime.now().date()
    if dt.date() == today:
        return f"Today {dt.strftime('%H:%M')}"
    if dt.date() == today + timedelta(days=1):
        return f"Tomorrow {dt.strftime('%H:%M')}"
    return dt.strftime("%Y-%m-%d %H:%M")


def default_data() -> dict:
    ts = now_iso()
    due_soon = (datetime.now() + timedelta(hours=2)).replace(minute=0, second=0, microsecond=0).isoformat(timespec="seconds")
    return {
        "settings": {
            "top_y": DEFAULT_TOP_Y,
            "pinned": False,
            "active_tab": "tasks",
            "completed_collapsed": {"tasks": False},
        },
        "notes": [
            {
                "id": uuid.uuid4().hex[:10],
                "title": "Welcome to Fastpad",
                "text": "Notes have no checkbox — hover any card to Copy, Pin to top, or delete (−).",
                "priority": "medium",
                "pinned": True,
                "created_at": ts,
            },
            {
                "id": uuid.uuid4().hex[:10],
                "title": "Local storage",
                "text": "Everything lives locally on your PC inside %APPDATA%\\gbps\\Fastpad\\data.json.",
                "priority": "low",
                "pinned": False,
                "created_at": ts,
            },
        ],
        "tasks": [
            {
                "id": uuid.uuid4().hex[:10],
                "text": "Click + to add a task with optional due date/time and priority.",
                "priority": "high",
                "pinned": False,
                "due_at": due_soon,
                "reminded": False,
                "created_at": ts,
                "completed": False,
                "completed_at": None,
            },
            {
                "id": uuid.uuid4().hex[:10],
                "text": "Hover any task to reveal Copy, Pin, and Delete (−) icons.",
                "priority": "medium",
                "pinned": False,
                "due_at": None,
                "reminded": False,
                "created_at": ts,
                "completed": False,
                "completed_at": None,
            },
            {
                "id": uuid.uuid4().hex[:10],
                "text": "Check off a task to move it under Completed with a timestamp.",
                "priority": "low",
                "pinned": False,
                "due_at": None,
                "reminded": False,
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


def _hex_to_colorref(hex_color: str) -> int:
    h = hex_color.lstrip("#")
    r = int(h[0:2], 16)
    g = int(h[2:4], 16)
    b = int(h[4:6], 16)
    return (b << 16) | (g << 8) | r


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _clamp01(v: float) -> float:
    return 0.0 if v <= 0.0 else (1.0 if v >= 1.0 else v)


def _sd_segment(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    denom = vx * vx + vy * vy
    t = _clamp01((wx * vx + wy * vy) / denom) if denom > 0 else 0.0
    return math.hypot(wx - vx * t, wy - vy * t)


def _blend_over(
    dst_r: float,
    dst_g: float,
    dst_b: float,
    dst_a: float,
    src_r: float,
    src_g: float,
    src_b: float,
    src_a: float,
) -> tuple[float, float, float, float]:
    """Straight-alpha Porter-Duff source-over blend."""
    out_a = src_a + dst_a * (1.0 - src_a)
    if out_a <= 1e-6:
        return 0.0, 0.0, 0.0, 0.0
    out_r = (src_r * src_a + dst_r * dst_a * (1.0 - src_a)) / out_a
    out_g = (src_g * src_a + dst_g * dst_a * (1.0 - src_a)) / out_a
    out_b = (src_b * src_a + dst_b * dst_a * (1.0 - src_a)) / out_a
    return out_r, out_g, out_b, out_a


def _render_text_alpha_win32(text: str, box_w: int, box_h: int, font_px: int) -> list[float] | None:
    """Render anti-aliased text alpha (0..1) via 4x supersampled Win32 GDI DrawTextW."""
    if sys.platform != "win32" or not text:
        return None
    ss = 4
    sw, sh = box_w * ss, box_h * ss

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [
            ("biSize", ctypes.c_uint32),
            ("biWidth", ctypes.c_int32),
            ("biHeight", ctypes.c_int32),
            ("biPlanes", ctypes.c_uint16),
            ("biBitCount", ctypes.c_uint16),
            ("biCompression", ctypes.c_uint32),
            ("biSizeImage", ctypes.c_uint32),
            ("biXPelsPerMeter", ctypes.c_int32),
            ("biYPelsPerMeter", ctypes.c_int32),
            ("biClrUsed", ctypes.c_uint32),
            ("biClrImportant", ctypes.c_uint32),
        ]

    class BITMAPINFO(ctypes.Structure):
        _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", ctypes.c_uint32 * 1)]

    class RECT(ctypes.Structure):
        _fields_ = [
            ("left", ctypes.c_int32),
            ("top", ctypes.c_int32),
            ("right", ctypes.c_int32),
            ("bottom", ctypes.c_int32),
        ]

    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32

    user32.GetDC.argtypes = [ctypes.c_void_p]
    user32.GetDC.restype = ctypes.c_void_p
    user32.ReleaseDC.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    user32.ReleaseDC.restype = ctypes.c_int
    user32.DrawTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int, ctypes.POINTER(RECT), ctypes.c_uint]
    user32.DrawTextW.restype = ctypes.c_int

    gdi32.CreateCompatibleDC.argtypes = [ctypes.c_void_p]
    gdi32.CreateCompatibleDC.restype = ctypes.c_void_p
    gdi32.DeleteDC.argtypes = [ctypes.c_void_p]
    gdi32.DeleteDC.restype = ctypes.c_int
    gdi32.CreateDIBSection.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(BITMAPINFO),
        ctypes.c_uint,
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.c_void_p,
        ctypes.c_uint32,
    ]
    gdi32.CreateDIBSection.restype = ctypes.c_void_p
    gdi32.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    gdi32.SelectObject.restype = ctypes.c_void_p
    gdi32.DeleteObject.argtypes = [ctypes.c_void_p]
    gdi32.DeleteObject.restype = ctypes.c_int
    gdi32.SetBkMode.argtypes = [ctypes.c_void_p, ctypes.c_int]
    gdi32.SetTextColor.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    gdi32.GdiFlush.argtypes = []
    gdi32.CreateFontW.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32,
        ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32,
        ctypes.c_wchar_p,
    ]
    gdi32.CreateFontW.restype = ctypes.c_void_p

    screen_dc = None
    mem_dc = None
    hbmp = None
    old_bmp = None
    hfont = None
    old_font = None
    try:
        screen_dc = user32.GetDC(None)
        if not screen_dc:
            return None
        mem_dc = gdi32.CreateCompatibleDC(screen_dc)
        if not mem_dc:
            return None

        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = sw
        bmi.bmiHeader.biHeight = -sh  # top-down DIB
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = 0  # BI_RGB

        bits = ctypes.c_void_p()
        hbmp = gdi32.CreateDIBSection(mem_dc, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
        if not hbmp or not bits.value:
            return None
        old_bmp = gdi32.SelectObject(mem_dc, hbmp)

        # ANTIALIASED_QUALITY = 4, FW_BOLD = 700, TRANSPARENT = 1
        hfont = gdi32.CreateFontW(-font_px * ss, 0, 0, 0, 700, 0, 0, 0, 1, 0, 0, 4, 0, FONT_FAMILY)
        if not hfont:
            return None
        old_font = gdi32.SelectObject(mem_dc, hfont)
        gdi32.SetBkMode(mem_dc, 1)
        gdi32.SetTextColor(mem_dc, 0x00FFFFFF)

        rc = RECT(0, 0, sw, sh)
        # DT_LEFT (0) | DT_VCENTER (4) | DT_SINGLELINE (32) | DT_NOCLIP (256)
        user32.DrawTextW(mem_dc, text, -1, ctypes.byref(rc), 0x0124)
        gdi32.GdiFlush()

        raw = ctypes.string_at(bits.value, sw * sh * 4)
        out = [0.0] * (box_w * box_h)
        inv = 1.0 / (ss * ss * 3.0 * 255.0)
        stride = sw * 4
        for y in range(box_h):
            base_y = y * ss
            row_off = y * box_w
            for x in range(box_w):
                base_x = x * ss
                acc = 0
                for sy in range(ss):
                    srow = (base_y + sy) * stride
                    for sx in range(ss):
                        p = srow + (base_x + sx) * 4
                        acc += raw[p] + raw[p + 1] + raw[p + 2]
                out[row_off + x] = _clamp01(acc * inv)
        return out
    except Exception:
        return None
    finally:
        if old_font and mem_dc:
            gdi32.SelectObject(mem_dc, old_font)
        if hfont:
            gdi32.DeleteObject(hfont)
        if old_bmp and mem_dc:
            gdi32.SelectObject(mem_dc, old_bmp)
        if hbmp:
            gdi32.DeleteObject(hbmp)
        if mem_dc:
            gdi32.DeleteDC(mem_dc)
        if screen_dc:
            user32.ReleaseDC(None, screen_dc)


def render_pill_bgra(
    width: int,
    height: int,
    fill_hex: str,
    border_hex: str,
    dot_hex: str,
    count_text: str,
) -> bytes:
    """Render the tucked rounded pill as premultiplied BGRA with SDF anti-aliasing."""
    fr, fg, fb = _hex_to_rgb(fill_hex)
    br, bg, bb = _hex_to_rgb(border_hex)
    ar, ag, ab = _hex_to_rgb(AMBER)
    dr, dg, db = _hex_to_rgb(dot_hex)
    lr, lg, lb = (42, 24, 0)  # dark amber badge glyph lines

    cy = (height - 1) / 2.0
    r_outer = (height - 3) / 2.0  # 1px AA margin top/bottom/left
    cx0 = r_outer + 1.0
    cx1 = width + 24.0  # extends past right edge so right side stays tucked off-screen
    border_w = 1.0

    badge_cx, badge_cy, badge_r = 22.0, cy, 12.0
    dot_cx, dot_cy, dot_r = 44.0, cy, 4.0

    txt_x0 = 53
    txt_w = max(1, width - txt_x0)
    txt_h = height
    txt_alpha = _render_text_alpha_win32(count_text, txt_w, txt_h, font_px=12)

    buf = bytearray(width * height * 4)
    idx = 0
    for y in range(height):
        py = y + 0.5
        t_row = y * txt_w
        for x in range(width):
            px = x + 0.5

            # Outer rounded capsule + continuous 1px grey border
            cpx = cx0 if px < cx0 else (cx1 if px > cx1 else px)
            sd_cap = math.hypot(px - cpx, py - cy) - r_outer
            cov_outer = _clamp01(0.5 - sd_cap)

            if cov_outer <= 0.0:
                idx += 4
                continue

            cov_inner = _clamp01(0.5 - (sd_cap + border_w))
            cr, cg, cb, ca = float(br), float(bg), float(bb), cov_outer
            if cov_inner > 0.0:
                cr, cg, cb, ca = _blend_over(cr, cg, cb, ca, fr, fg, fb, cov_inner * cov_outer)

            # Left amber circular badge
            sd_badge = math.hypot(px - badge_cx, py - badge_cy) - badge_r
            cov_badge = _clamp01(0.5 - sd_badge)
            if cov_badge > 0.0:
                cr, cg, cb, ca = _blend_over(cr, cg, cb, ca, ar, ag, ab, cov_badge)
                # 3 rounded-cap lines inside badge
                sd_l1 = _sd_segment(px, py, badge_cx - 5.0, badge_cy - 4.0, badge_cx + 5.0, badge_cy - 4.0) - 0.95
                sd_l2 = _sd_segment(px, py, badge_cx - 5.0, badge_cy, badge_cx + 5.0, badge_cy) - 0.95
                sd_l3 = _sd_segment(px, py, badge_cx - 5.0, badge_cy + 4.0, badge_cx + 1.0, badge_cy + 4.0) - 0.95
                cov_line = _clamp01(0.5 - min(sd_l1, sd_l2, sd_l3))
                if cov_line > 0.0:
                    cr, cg, cb, ca = _blend_over(cr, cg, cb, ca, lr, lg, lb, cov_line)

            # Status dot
            sd_dot = math.hypot(px - dot_cx, py - dot_cy) - dot_r
            cov_dot = _clamp01(0.5 - sd_dot)
            if cov_dot > 0.0:
                cr, cg, cb, ca = _blend_over(cr, cg, cb, ca, dr, dg, db, cov_dot)

            # Supersampled count text
            if txt_alpha is not None and x >= txt_x0:
                ta = txt_alpha[t_row + (x - txt_x0)]
                if ta > 0.0:
                    cr, cg, cb, ca = _blend_over(cr, cg, cb, ca, 255.0, 255.0, 255.0, ta * cov_inner)

            a_i = max(0, min(255, int(round(ca * 255.0))))
            if a_i == 0:
                idx += 4
                continue
            scale = a_i / 255.0
            pb = min(a_i, max(0, int(round(cb * scale))))
            pg = min(a_i, max(0, int(round(cg * scale))))
            pr = min(a_i, max(0, int(round(cr * scale))))
            buf[idx] = pb
            buf[idx + 1] = pg
            buf[idx + 2] = pr
            buf[idx + 3] = a_i
            idx += 4
    return bytes(buf)


def update_layered_pill(
    win: tk.Misc,
    width: int,
    height: int,
    pos_x: int,
    pos_y: int,
    bgra: bytes,
) -> bool:
    """Push a premultiplied BGRA bitmap to a Win32 layered window via UpdateLayeredWindow."""
    if sys.platform != "win32":
        return False

    class POINT(ctypes.Structure):
        _fields_ = [("x", ctypes.c_int32), ("y", ctypes.c_int32)]

    class SIZE(ctypes.Structure):
        _fields_ = [("cx", ctypes.c_int32), ("cy", ctypes.c_int32)]

    class BLENDFUNCTION(ctypes.Structure):
        _fields_ = [
            ("BlendOp", ctypes.c_ubyte),
            ("BlendFlags", ctypes.c_ubyte),
            ("SourceConstantAlpha", ctypes.c_ubyte),
            ("AlphaFormat", ctypes.c_ubyte),
        ]

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [
            ("biSize", ctypes.c_uint32),
            ("biWidth", ctypes.c_int32),
            ("biHeight", ctypes.c_int32),
            ("biPlanes", ctypes.c_uint16),
            ("biBitCount", ctypes.c_uint16),
            ("biCompression", ctypes.c_uint32),
            ("biSizeImage", ctypes.c_uint32),
            ("biXPelsPerMeter", ctypes.c_int32),
            ("biYPelsPerMeter", ctypes.c_int32),
            ("biClrUsed", ctypes.c_uint32),
            ("biClrImportant", ctypes.c_uint32),
        ]

    class BITMAPINFO(ctypes.Structure):
        _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", ctypes.c_uint32 * 1)]

    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
    is_64 = ctypes.sizeof(ctypes.c_void_p) == 8
    get_long = user32.GetWindowLongPtrW if is_64 else user32.GetWindowLongW
    set_long = user32.SetWindowLongPtrW if is_64 else user32.SetWindowLongW

    user32.GetDC.argtypes = [ctypes.c_void_p]
    user32.GetDC.restype = ctypes.c_void_p
    user32.ReleaseDC.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    user32.ReleaseDC.restype = ctypes.c_int
    user32.UpdateLayeredWindow.argtypes = [
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.POINTER(POINT),
        ctypes.POINTER(SIZE),
        ctypes.c_void_p,
        ctypes.POINTER(POINT),
        ctypes.c_uint32,
        ctypes.POINTER(BLENDFUNCTION),
        ctypes.c_uint32,
    ]
    user32.UpdateLayeredWindow.restype = ctypes.c_int

    gdi32.CreateCompatibleDC.argtypes = [ctypes.c_void_p]
    gdi32.CreateCompatibleDC.restype = ctypes.c_void_p
    gdi32.DeleteDC.argtypes = [ctypes.c_void_p]
    gdi32.DeleteDC.restype = ctypes.c_int
    gdi32.CreateDIBSection.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(BITMAPINFO),
        ctypes.c_uint,
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.c_void_p,
        ctypes.c_uint32,
    ]
    gdi32.CreateDIBSection.restype = ctypes.c_void_p
    gdi32.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    gdi32.SelectObject.restype = ctypes.c_void_p
    gdi32.DeleteObject.argtypes = [ctypes.c_void_p]
    gdi32.DeleteObject.restype = ctypes.c_int

    screen_dc = None
    mem_dc = None
    hbmp = None
    old_bmp = None
    try:
        win.update_idletasks()
        hwnd = _get_hwnd(win)
        GWL_EXSTYLE = -20
        WS_EX_LAYERED = 0x00080000
        WS_EX_TOOLWINDOW = 0x00000080
        WS_EX_APPWINDOW = 0x00040000
        style = get_long(hwnd, GWL_EXSTYLE)
        new_style = (style | WS_EX_LAYERED | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW
        if new_style != style:
            set_long(hwnd, GWL_EXSTYLE, new_style)

        screen_dc = user32.GetDC(None)
        if not screen_dc:
            return False
        mem_dc = gdi32.CreateCompatibleDC(screen_dc)
        if not mem_dc:
            return False

        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = width
        bmi.bmiHeader.biHeight = -height  # top-down DIB
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = 0  # BI_RGB

        bits = ctypes.c_void_p()
        hbmp = gdi32.CreateDIBSection(mem_dc, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
        if not hbmp or not bits.value:
            return False
        ctypes.memmove(bits.value, bgra, len(bgra))
        old_bmp = gdi32.SelectObject(mem_dc, hbmp)

        pt_dst = POINT(pos_x, pos_y)
        pt_src = POINT(0, 0)
        sz = SIZE(width, height)
        blend = BLENDFUNCTION(0, 0, 255, 1)  # AC_SRC_OVER, AC_SRC_ALPHA
        ok = user32.UpdateLayeredWindow(
            hwnd,
            screen_dc,
            ctypes.byref(pt_dst),
            ctypes.byref(sz),
            mem_dc,
            ctypes.byref(pt_src),
            0,
            ctypes.byref(blend),
            2,  # ULW_ALPHA
        )
        return bool(ok)
    except Exception:
        return False
    finally:
        if old_bmp and mem_dc:
            gdi32.SelectObject(mem_dc, old_bmp)
        if hbmp:
            gdi32.DeleteObject(hbmp)
        if mem_dc:
            gdi32.DeleteDC(mem_dc)
        if screen_dc:
            user32.ReleaseDC(None, screen_dc)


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


def _get_hwnd(win: tk.Misc) -> int:
    return ctypes.windll.user32.GetParent(win.winfo_id()) or win.winfo_id()


def hide_from_taskbar(win: tk.Misc) -> None:
    """Apply WS_EX_TOOLWINDOW and clear WS_EX_APPWINDOW so no taskbar button appears."""
    if sys.platform != "win32":
        return
    try:
        win.update_idletasks()
        user32 = ctypes.windll.user32
        hwnd = _get_hwnd(win)
        GWL_EXSTYLE = -20
        WS_EX_TOOLWINDOW = 0x00000080
        WS_EX_APPWINDOW = 0x00040000
        SWP_NOMOVE = 0x0002
        SWP_NOSIZE = 0x0001
        SWP_NOZORDER = 0x0004
        SWP_FRAMECHANGED = 0x0020
        SWP_NOACTIVATE = 0x0010

        is_64 = ctypes.sizeof(ctypes.c_void_p) == 8
        get_long = user32.GetWindowLongPtrW if is_64 else user32.GetWindowLongW
        set_long = user32.SetWindowLongPtrW if is_64 else user32.SetWindowLongW

        style = get_long(hwnd, GWL_EXSTYLE)
        new_style = (style | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW
        if new_style != style:
            set_long(hwnd, GWL_EXSTYLE, new_style)
            user32.SetWindowPos(
                hwnd, 0, 0, 0, 0, 0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_FRAMECHANGED | SWP_NOACTIVATE,
            )
    except Exception:
        pass


def try_apply_dwm_rounded_border(win: tk.Misc, border_hex: str) -> bool:
    """Use native Windows 11 DWM rounded corners + crisp 1px border when supported."""
    if sys.platform != "win32":
        return False
    try:
        win.update_idletasks()
        hwnd = _get_hwnd(win)
        dwmapi = ctypes.windll.dwmapi
        # DWMWA_WINDOW_CORNER_PREFERENCE = 33, DWMWCP_ROUND = 2
        pref = ctypes.c_int(2)
        hr_corner = dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(pref), ctypes.sizeof(pref))
        # DWMWA_BORDER_COLOR = 34 (COLORREF 0x00BBGGRR)
        color = ctypes.c_int(_hex_to_colorref(border_hex))
        hr_border = dwmapi.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(color), ctypes.sizeof(color))
        return hr_corner == 0 and hr_border == 0
    except Exception:
        return False


def clear_window_region(win: tk.Misc) -> None:
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.user32.SetWindowRgn(_get_hwnd(win), 0, True)
    except Exception:
        pass


def apply_rounded_window_region(win: tk.Misc, width: int, height: int, radius: int) -> None:
    if sys.platform != "win32":
        return
    try:
        win.update_idletasks()
        hwnd = _get_hwnd(win)
        rgn = ctypes.windll.gdi32.CreateRoundRectRgn(0, 0, width + 1, height + 1, radius * 2, radius * 2)
        if rgn:
            ctypes.windll.user32.SetWindowRgn(hwnd, rgn, True)
    except Exception:
        pass


def draw_rounded_outline(
    canvas: tk.Canvas,
    x1: int,
    y1: int,
    x2: int,
    y2: int,
    r: int,
    outline: str,
    fill: str,
    width: int = 1,
    tags: str = "",
) -> None:
    """Draw an exact geometric rounded rectangle with unbroken border around all 4 corners."""
    d = r * 2
    if fill:
        canvas.create_rectangle(x1 + r, y1, x2 - r, y2, fill=fill, outline="", tags=tags)
        canvas.create_rectangle(x1, y1 + r, x2, y2 - r, fill=fill, outline="", tags=tags)
        canvas.create_oval(x1, y1, x1 + d, y1 + d, fill=fill, outline="", tags=tags)
        canvas.create_oval(x2 - d, y1, x2, y1 + d, fill=fill, outline="", tags=tags)
        canvas.create_oval(x1, y2 - d, x1 + d, y2, fill=fill, outline="", tags=tags)
        canvas.create_oval(x2 - d, y2 - d, x2, y2, fill=fill, outline="", tags=tags)
    if outline:
        canvas.create_arc(x1, y1, x1 + d, y1 + d, start=90, extent=90, style="arc", outline=outline, width=width, tags=tags)
        canvas.create_arc(x2 - d, y1, x2, y1 + d, start=0, extent=90, style="arc", outline=outline, width=width, tags=tags)
        canvas.create_arc(x2 - d, y2 - d, x2, y2, start=270, extent=90, style="arc", outline=outline, width=width, tags=tags)
        canvas.create_arc(x1, y2 - d, x1 + d, y2, start=180, extent=90, style="arc", outline=outline, width=width, tags=tags)
        canvas.create_line(x1 + r, y1, x2 - r, y1, fill=outline, width=width, tags=tags)
        canvas.create_line(x1 + r, y2, x2 - r, y2, fill=outline, width=width, tags=tags)
        canvas.create_line(x1, y1 + r, x1, y2 - r, fill=outline, width=width, tags=tags)
        canvas.create_line(x2, y1 + r, x2, y2 - r, fill=outline, width=width, tags=tags)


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
        self.composer_open = False
        self.composer_priority = "medium"
        self.editing_id: str | None = None
        self.undo_payload: tuple[str, dict, int] | None = None
        self._undo_job: str | None = None
        self._outside_poll_job: str | None = None
        self._reminder_job: str | None = None
        self._reminder_win: tk.Toplevel | None = None
        self._menu_open = False
        self._prev_mouse_down = False
        self._pill_hover = False
        self._use_dwm_border = False
        self._use_layered_pill = False
        self.pill_canvas: tk.Canvas | None = None
        self._pill_x = self.screen_w - PILL_W + PILL_TUCK
        self._drag_start_y = 0
        self._drag_start_top = 0
        self._drag_moved = False

        self._load_fonts()
        self._load_icon()

        # Pill window (only on top of all windows when pinned!)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", self.pinned)
        self.root.configure(bg=DEEP)
        self.root.geometry(f"{PILL_W}x{PILL_H}+{self._pill_x}+{self.top_y}")

        self._build_pill()
        self._build_panel()
        self._build_context_menus()
        self._start_single_instance_listener()

        self.root.after(40, self._style_pill_window)
        self._reminder_job = self.root.after(15000, self._check_due_reminders)
        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)

    def _load_fonts(self) -> None:
        self.f_title = tkfont.Font(family=FONT_FAMILY, size=11, weight="bold")
        self.f_pill = tkfont.Font(family=FONT_FAMILY, size=9, weight="bold")
        self.f_tab = tkfont.Font(family=FONT_FAMILY, size=9, weight="bold")
        self.f_body = tkfont.Font(family=FONT_FAMILY, size=9)
        self.f_body_bold = tkfont.Font(family=FONT_FAMILY, size=9, weight="bold")
        self.f_done = tkfont.Font(family=FONT_FAMILY, size=9, overstrike=True)
        self.f_small = tkfont.Font(family=FONT_FAMILY, size=8)
        self.f_stamp = tkfont.Font(family=MONO_FAMILY, size=7)

    def _load_icon(self) -> None:
        ico = get_script_dir() / "gbpsfastpad.ico"
        if ico.exists() and sys.platform == "win32":
            try:
                self.root.iconbitmap(str(ico))
            except Exception:
                pass

    def _style_pill_window(self) -> None:
        hide_from_taskbar(self.root)
        if self._use_layered_pill:
            self._draw_pill()
        elif sys.platform != "win32":
            apply_rounded_window_region(self.root, PILL_W, PILL_H, PILL_H // 2)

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

    # ---------------- Top-right half-hidden rounded pill (click to open) ----------------
    def _bind_pill_events(self, widget: tk.Misc) -> None:
        widget.bind("<Enter>", lambda _e: self._set_pill_hover(True))
        widget.bind("<Leave>", lambda _e: self._set_pill_hover(False))
        widget.bind("<ButtonPress-1>", self._on_pill_press)
        widget.bind("<B1-Motion>", self._on_pill_drag)
        widget.bind("<ButtonRelease-1>", self._on_pill_release)
        widget.bind("<Button-3>", self._show_pill_menu)

    def _build_pill(self) -> None:
        # Try Win32 per-pixel alpha layered rendering first (true smooth anti-aliased edge)
        if sys.platform == "win32":
            try:
                counts = self._counts()
                dot_color = "#ef4444" if counts["high"] > 0 else "#34d399"
                bgra = render_pill_bgra(PILL_W, PILL_H, DEEP, EDGE_STRONG, dot_color, str(counts["total"]))
                if update_layered_pill(self.root, PILL_W, PILL_H, self._pill_x, self.top_y, bgra):
                    self._use_layered_pill = True
                    self.root.configure(cursor="hand2")
                    self._bind_pill_events(self.root)
                    return
            except Exception:
                self._use_layered_pill = False

        # Fallback: standard tk.Canvas pill (chroma-key on Windows, rounded region elsewhere)
        if sys.platform == "win32":
            self.root.configure(bg=KEY_COLOR)
            try:
                self.root.attributes("-transparentcolor", KEY_COLOR)
            except tk.TclError:
                pass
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
        self._bind_pill_events(self.pill_canvas)

    def _set_pill_hover(self, hovering: bool) -> None:
        if self._pill_hover != hovering:
            self._pill_hover = hovering
            self._draw_pill()

    def _counts(self) -> dict:
        note_count = len(self.data["notes"])
        open_tasks = sum(1 for t in self.data["tasks"] if not t.get("completed"))
        high_count = sum(
            1
            for item in self.data["tasks"]
            if not item.get("completed") and item.get("priority") == "high"
        ) + sum(1 for item in self.data["notes"] if item.get("priority") == "high")
        overdue_count = 0
        now = datetime.now()
        for t in self.data["tasks"]:
            if not t.get("completed") and t.get("due_at"):
                try:
                    if datetime.fromisoformat(t["due_at"]) < now:
                        overdue_count += 1
                except ValueError:
                    pass
        return {
            "notes": note_count,
            "tasks": open_tasks,
            "total": note_count + open_tasks,
            "high": high_count,
            "overdue": overdue_count,
        }

    def _draw_pill(self) -> None:
        counts = self._counts()
        fill = DEEP_HOVER if self._pill_hover else DEEP
        dot_color = "#ef4444" if counts["high"] > 0 else "#34d399"

        if self._use_layered_pill:
            bgra = render_pill_bgra(PILL_W, PILL_H, fill, EDGE_STRONG, dot_color, str(counts["total"]))
            if update_layered_pill(self.root, PILL_W, PILL_H, self._pill_x, self.top_y, bgra):
                return

        if self.pill_canvas is None:
            return
        c = self.pill_canvas
        c.delete("all")

        # Rounded pill extending slightly past right edge, with crisp grey border
        draw_rounded_outline(c, 1, 1, PILL_W + 22, PILL_H - 2, (PILL_H - 3) // 2, EDGE_STRONG, fill, width=1)

        # Left circular amber Fastpad badge
        cx, cy = 22, PILL_H // 2
        c.create_oval(cx - 12, cy - 12, cx + 12, cy + 12, fill=AMBER, outline="")
        c.create_line(cx - 5, cy - 4, cx + 5, cy - 4, fill="#2a1800", width=2, capstyle="round")
        c.create_line(cx - 5, cy, cx + 5, cy, fill="#2a1800", width=2, capstyle="round")
        c.create_line(cx - 5, cy + 4, cx + 1, cy + 4, fill="#2a1800", width=2, capstyle="round")

        # Priority dot + open count peeking inside visible rounded pill
        c.create_oval(40, cy - 4, 48, cy + 4, fill=dot_color, outline=fill, width=1)
        c.create_text(
            53,
            cy,
            text=str(counts["total"]),
            fill="#ffffff",
            font=self.f_pill,
            anchor="w",
        )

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

    # ---------------- Context menus (separate pill menu vs in-app menu) ----------------
    def _build_context_menus(self) -> None:
        menu_opts = dict(
            tearoff=0,
            bg=SURFACE,
            fg=TEXT,
            activebackground=SURFACE_SUBTLE,
            activeforeground=DEEP,
        )
        self._autostart_var = tk.BooleanVar(value=is_autostart_enabled())

        # Collapsed pill right-click menu (includes Open Fastpad)
        self.pill_menu = tk.Menu(self.root, **menu_opts)
        self.pill_menu.add_command(label="Open Fastpad", command=self.open_panel)
        self.pill_menu.add_command(label="New Note", command=lambda: self._quick_new("notes"))
        self.pill_menu.add_command(label="New Task", command=lambda: self._quick_new("tasks"))
        self.pill_menu.add_separator()
        if sys.platform == "win32":
            self.pill_menu.add_checkbutton(
                label="Start with Windows",
                variable=self._autostart_var,
                command=self._toggle_autostart,
            )
        self.pill_menu.add_command(label="Open Data Folder", command=lambda: open_folder(get_data_dir()))
        self.pill_menu.add_command(label="gbps Apps", command=lambda: webbrowser.open(WEBSITE_URL))
        self.pill_menu.add_separator()
        self.pill_menu.add_command(label="Quit Fastpad", command=self.quit_app)

        # In-app ⋯ menu (NO redundant "Open Fastpad" option)
        self.app_menu = tk.Menu(self.panel, **menu_opts)
        self.app_menu.add_command(label="New Note", command=lambda: self._quick_new("notes"))
        self.app_menu.add_command(label="New Task", command=lambda: self._quick_new("tasks"))
        self.app_menu.add_separator()
        if sys.platform == "win32":
            self.app_menu.add_checkbutton(
                label="Start with Windows",
                variable=self._autostart_var,
                command=self._toggle_autostart,
            )
        self.app_menu.add_command(label="Open Data Folder", command=lambda: open_folder(get_data_dir()))
        self.app_menu.add_command(label="gbps Apps", command=lambda: webbrowser.open(WEBSITE_URL))
        self.app_menu.add_separator()
        self.app_menu.add_command(label="Quit Fastpad", command=self.quit_app)

    def _popup_menu(self, menu: tk.Menu, x: int, y: int) -> None:
        if sys.platform == "win32":
            self._autostart_var.set(is_autostart_enabled())
        self._menu_open = True
        try:
            menu.tk_popup(x, y)
        finally:
            menu.grab_release()
            self.root.after(180, self._clear_menu_flag)

    def _clear_menu_flag(self) -> None:
        self._menu_open = False

    def _show_pill_menu(self, event) -> None:
        self._popup_menu(self.pill_menu, event.x_root, event.y_root)

    def _show_app_menu(self, event) -> None:
        self._popup_menu(self.app_menu, event.x_root, event.y_root)

    def _toggle_autostart(self) -> None:
        desired = self._autostart_var.get()
        if not set_autostart(desired):
            self._autostart_var.set(not desired)
            messagebox.showwarning(APP_FULL_NAME, "Could not update Windows startup setting.")

    def _quick_new(self, tab: str) -> None:
        self.active_tab = tab
        if not self.is_open:
            self.open_panel()
        self._render_all()
        self.show_composer()

    # ---------------- Expandable top-right drawer panel ----------------
    def _build_panel(self) -> None:
        self.panel = tk.Toplevel(self.root)
        self.panel.withdraw()
        self.panel.overrideredirect(True)
        self.panel.attributes("-topmost", self.pinned)
        self.panel.configure(bg=KEY_COLOR if sys.platform == "win32" else BG)
        if sys.platform == "win32":
            try:
                self.panel.attributes("-transparentcolor", KEY_COLOR)
            except tk.TclError:
                pass

        self.panel.bind("<Escape>", lambda _e: self._on_escape())
        self.panel.bind("<Control-n>", lambda _e: self.show_composer())
        self.panel.bind("<Control-N>", lambda _e: self.show_composer())
        self.panel.bind("<FocusOut>", self._on_panel_focus_out)

        # Outer canvas paints an unbroken grey rounded border on Windows 10 / fallback
        self.shell_canvas = tk.Canvas(
            self.panel,
            width=PANEL_W,
            height=PANEL_H,
            bg=KEY_COLOR if sys.platform == "win32" else BG,
            highlightthickness=0,
            bd=0,
        )
        self.shell_canvas.pack(fill="both", expand=True)

        # Inner content card sits neatly inside the rounded frame
        self.card = tk.Frame(self.shell_canvas, bg=BG, bd=0, highlightthickness=0)
        self._card_win_id = self.shell_canvas.create_window(1, 1, window=self.card, anchor="nw")

        # ---- Header (auto height — no clipping at any DPI!) ----
        hdr = tk.Frame(self.card, bg=DEEP)
        hdr.pack(fill="x")

        brand_wrap = tk.Frame(hdr, bg=DEEP)
        brand_wrap.pack(side="left", padx=(14, 8), pady=10)

        badge = tk.Canvas(brand_wrap, width=26, height=26, bg=DEEP, highlightthickness=0, bd=0)
        badge.pack(side="left", padx=(0, 9), anchor="center")
        badge.create_oval(1, 1, 25, 25, fill=AMBER, outline="")
        badge.create_line(8, 9, 18, 9, fill="#2a1800", width=2, capstyle="round")
        badge.create_line(8, 13, 18, 13, fill="#2a1800", width=2, capstyle="round")
        badge.create_line(8, 17, 14, 17, fill="#2a1800", width=2, capstyle="round")

        title_stack = tk.Frame(brand_wrap, bg=DEEP)
        title_stack.pack(side="left", anchor="center")
        tk.Label(title_stack, text="Fastpad", bg=DEEP, fg="#ffffff", font=self.f_title, bd=0, pady=0).pack(anchor="w")
        tk.Label(title_stack, text="gbps apps · local only", bg=DEEP, fg="#a9c7d1", font=self.f_stamp, bd=0, pady=0).pack(
            anchor="w", pady=(1, 0)
        )

        # Header controls
        hdr_btns = tk.Frame(hdr, bg=DEEP)
        hdr_btns.pack(side="right", padx=(4, 10), pady=8)

        self.pin_btn = tk.Label(
            hdr_btns,
            text="Pinned" if self.pinned else "Pin",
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
        menu_btn.bind("<Button-1>", self._show_app_menu)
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
        self.list_wrap = tk.Frame(self.card, bg=BG)
        self.list_wrap.pack(fill="both", expand=True)

        self.list_canvas = tk.Canvas(self.list_wrap, bg=BG, highlightthickness=0, bd=0)
        self.scrollbar = tk.Scrollbar(self.list_wrap, orient="vertical", command=self.list_canvas.yview, width=8)
        self.list_canvas.configure(yscrollcommand=self.scrollbar.set)

        self.items_frame = tk.Frame(self.list_canvas, bg=BG)
        self.items_window = self.list_canvas.create_window((0, 0), window=self.items_frame, anchor="nw")

        self.items_frame.bind("<Configure>", self._on_items_configure)
        self.list_canvas.bind("<Configure>", self._on_canvas_configure)
        self.list_canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        self.panel.bind("<MouseWheel>", self._on_mousewheel)
        self.panel.bind("<Button-4>", lambda _e: self.list_canvas.yview_scroll(-2, "units"))
        self.panel.bind("<Button-5>", lambda _e: self.list_canvas.yview_scroll(2, "units"))

        # ---- Toast bar (Undo delete / Copy confirmation) ----
        self.undo_bar = tk.Frame(self.card, bg=DEEP, padx=12, pady=7)
        self.undo_msg = tk.Label(self.undo_bar, text="Deleted item", bg=DEEP, fg="#e8f3f6", font=self.f_small)
        self.undo_msg.pack(side="left")
        self.undo_btn = tk.Label(self.undo_bar, text="Undo", bg=DEEP, fg="#ffd089", font=self.f_tab, cursor="hand2", padx=6)
        self.undo_btn.pack(side="right")
        self.undo_btn.bind("<Button-1>", lambda _e: self.undo_delete())

        # ---- Subtle footer ----
        self.foot_sep = tk.Frame(self.card, bg=EDGE, height=1)
        self.foot_sep.pack(fill="x")
        foot = tk.Frame(self.card, bg=SURFACE)
        foot.pack(fill="x")
        tk.Label(foot, text="Saved locally · %APPDATA%\\gbps\\Fastpad", bg=SURFACE, fg=MUTED_SOFT, font=self.f_stamp).pack(
            side="left", padx=12, pady=6
        )
        folder_link = tk.Label(foot, text="Folder", bg=SURFACE, fg=DEEP, font=self.f_stamp, cursor="hand2")
        folder_link.pack(side="right", padx=12, pady=6)
        folder_link.bind("<Button-1>", lambda _e: open_folder(get_data_dir()))

        self._render_all()

    def _layout_panel_chrome(self, ph: int) -> None:
        """Apply rounded corners with a continuous 1px grey border on Win11 and Win10."""
        self.shell_canvas.delete("frame")
        self.shell_canvas.configure(width=PANEL_W, height=ph)

        if self._use_dwm_border:
            # Windows 11 DWM handles hardware-antialiased rounded corners + 1px grey border
            clear_window_region(self.panel)
            self.shell_canvas.configure(bg=BG)
            self.shell_canvas.coords(self._card_win_id, 0, 0)
            self.shell_canvas.itemconfigure(self._card_win_id, width=PANEL_W, height=ph)
        else:
            # Draw exact unbroken rounded grey border + inner rounded background
            r = CORNER_R
            d = r * 2
            self.shell_canvas.configure(bg=KEY_COLOR if sys.platform == "win32" else BG)
            self.shell_canvas.create_rectangle(
                0, 0, PANEL_W, ph,
                fill=KEY_COLOR if sys.platform == "win32" else BG,
                outline="",
                tags="frame",
            )
            # Fill whole rounded body with BG first
            draw_rounded_outline(self.shell_canvas, 0, 0, PANEL_W - 1, ph - 1, r, "", BG, width=1, tags="frame")

            # Match top rounded cap to DEEP header (strictly inside the rounded contour)
            self.shell_canvas.create_rectangle(r, 1, PANEL_W - 1 - r, r, fill=DEEP, outline="", tags="frame")
            self.shell_canvas.create_rectangle(1, r, PANEL_W - 2, r + 8, fill=DEEP, outline="", tags="frame")
            self.shell_canvas.create_oval(1, 1, d, d, fill=DEEP, outline="", tags="frame")
            self.shell_canvas.create_oval(PANEL_W - 1 - d, 1, PANEL_W - 2, d, fill=DEEP, outline="", tags="frame")

            # Match bottom rounded cap to SURFACE footer (strictly inside the rounded contour)
            self.shell_canvas.create_rectangle(1, ph - r - 8, PANEL_W - 2, ph - 1 - r, fill=SURFACE, outline="", tags="frame")
            self.shell_canvas.create_rectangle(r, ph - 1 - r, PANEL_W - 1 - r, ph - 2, fill=SURFACE, outline="", tags="frame")
            self.shell_canvas.create_oval(1, ph - 1 - d, d, ph - 2, fill=SURFACE, outline="", tags="frame")
            self.shell_canvas.create_oval(PANEL_W - 1 - d, ph - 1 - d, PANEL_W - 2, ph - 2, fill=SURFACE, outline="", tags="frame")

            # Keep inner Tk frame strictly inside the rounded arcs on all 4 corners
            pad_y = max(1, r - int((2 * r - 1) ** 0.5) + 1)
            self.shell_canvas.coords(self._card_win_id, 1, pad_y)
            self.shell_canvas.itemconfigure(self._card_win_id, width=PANEL_W - 2, height=ph - pad_y * 2)

            # Stroke continuous outer 1px grey border on all 4 corners and all 4 sides
            draw_rounded_outline(self.shell_canvas, 0, 0, PANEL_W - 1, ph - 1, r, EDGE_STRONG, "", width=1, tags="frame")
            self.shell_canvas.itemconfigure("frame", state="normal")
            clear_window_region(self.panel)

    def _build_composer(self) -> None:
        self.composer_title = tk.Label(
            self.composer_frame,
            text="New task",
            bg=AMBER_SOFT,
            fg=DEEP,
            font=self.f_tab,
        )
        self.composer_title.pack(anchor="w", pady=(0, 5))

        # Optional Note title row (shown only on Notes tab)
        self.note_title_wrap = tk.Frame(self.composer_frame, bg=AMBER_SOFT)
        tk.Label(self.note_title_wrap, text="Title (optional)", bg=AMBER_SOFT, fg=MUTED, font=self.f_stamp).pack(
            anchor="w", pady=(0, 2)
        )
        title_border = tk.Frame(self.note_title_wrap, bg=EDGE_STRONG, padx=1, pady=1)
        title_border.pack(fill="x", pady=(0, 6))
        self.composer_note_title = tk.Entry(
            title_border,
            font=self.f_body_bold,
            bg=SURFACE,
            fg=TEXT,
            relief="flat",
            bd=0,
            insertbackground=DEEP,
        )
        self.composer_note_title.pack(fill="x", padx=7, pady=4)
        self.composer_note_title.bind("<Escape>", lambda _e: self.hide_composer())
        self.composer_note_title.bind("<Return>", lambda _e: self.composer_text.focus_set())

        self.input_border = tk.Frame(self.composer_frame, bg=EDGE_STRONG, padx=1, pady=1)
        self.input_border.pack(fill="x")

        self.composer_text = tk.Text(
            self.input_border,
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

        # Optional Task due date/time row (shown only on Tasks tab)
        self.task_due_wrap = tk.Frame(self.composer_frame, bg=AMBER_SOFT)
        due_top = tk.Frame(self.task_due_wrap, bg=AMBER_SOFT)
        due_top.pack(fill="x", pady=(6, 2))
        tk.Label(due_top, text="Due (optional)", bg=AMBER_SOFT, fg=MUTED, font=self.f_stamp).pack(side="left")

        for label, val in (("Today", "Today 18:00"), ("Tmr", "Tomorrow 09:00"), ("+1h", "+1h"), ("Clear", "")):
            chip = tk.Label(
                due_top,
                text=label,
                bg=SURFACE,
                fg=DEEP if label != "Clear" else MUTED,
                font=self.f_stamp,
                padx=5,
                pady=1,
                cursor="hand2",
            )
            chip.pack(side="right", padx=(3, 0))
            chip.bind("<Button-1>", lambda _e, v=val: self._set_due_preset(v))

        due_border = tk.Frame(self.task_due_wrap, bg=EDGE_STRONG, padx=1, pady=1)
        due_border.pack(fill="x")
        self.composer_due = tk.Entry(
            due_border,
            font=self.f_small,
            bg=SURFACE,
            fg=TEXT,
            relief="flat",
            bd=0,
            insertbackground=DEEP,
        )
        self.composer_due.pack(fill="x", padx=7, pady=3)
        self.composer_due.bind("<Escape>", lambda _e: self.hide_composer())
        self.composer_due.bind("<Return>", lambda _e: self.commit_composer())

        self.due_hint_lbl = tk.Label(
            self.task_due_wrap,
            text="e.g. Today 17:00, Tomorrow 09:00, +30m, or 2026-12-31 15:00",
            bg=AMBER_SOFT,
            fg=MUTED_SOFT,
            font=self.f_stamp,
        )
        self.due_hint_lbl.pack(anchor="w", pady=(2, 0))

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

        self.composer_save_btn = tk.Label(
            bottom,
            text="Add",
            bg=DEEP,
            fg="#ffffff",
            font=self.f_tab,
            padx=12,
            pady=3,
            cursor="hand2",
        )
        self.composer_save_btn.pack(side="right")
        self.composer_save_btn.bind("<Button-1>", lambda _e: self.commit_composer())
        self.composer_save_btn.bind("<Enter>", lambda _e: self.composer_save_btn.configure(bg=DEEP_HOVER))
        self.composer_save_btn.bind("<Leave>", lambda _e: self.composer_save_btn.configure(bg=DEEP))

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

    def _set_due_preset(self, val: str) -> None:
        self.composer_due.delete(0, "end")
        if val:
            self.composer_due.insert(0, val)
        self.due_hint_lbl.configure(
            text="e.g. Today 17:00, Tomorrow 09:00, +30m, or 2026-12-31 15:00",
            fg=MUTED_SOFT,
        )

    def _on_items_configure(self, _e=None) -> None:
        self.list_canvas.configure(scrollregion=self.list_canvas.bbox("all"))

    def _on_canvas_configure(self, event) -> None:
        self.list_canvas.itemconfigure(self.items_window, width=event.width)

    def _on_mousewheel(self, event) -> None:
        if event.delta:
            self.list_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    # ---------------- Auto-collapse when clicking anywhere outside ----------------
    def _on_panel_focus_out(self, _e=None) -> None:
        if not self.is_open or self.pinned or self._menu_open:
            return
        self.root.after(140, self._check_focus_left)

    def _check_focus_left(self) -> None:
        if not self.is_open or self.pinned or self._menu_open:
            return
        try:
            focused = self.panel.focus_displayof()
            if focused is not None and str(focused).startswith(str(self.panel)):
                return
        except Exception:
            pass
        if sys.platform == "win32":
            try:
                fg = ctypes.windll.user32.GetForegroundWindow()
                if fg == _get_hwnd(self.panel):
                    return
            except Exception:
                pass
        self.close_panel()

    def _start_outside_click_watcher(self) -> None:
        self._stop_outside_click_watcher()
        self._prev_mouse_down = False
        if sys.platform != "win32":
            return

        def poll() -> None:
            if not self.is_open:
                self._outside_poll_job = None
                return
            if not self.pinned and not self._menu_open:
                try:
                    user32 = ctypes.windll.user32
                    l_down = bool(user32.GetAsyncKeyState(0x01) & 0x8000)
                    r_down = bool(user32.GetAsyncKeyState(0x02) & 0x8000)
                    is_down = l_down or r_down
                    if is_down and not self._prev_mouse_down:
                        px, py = self.panel.winfo_pointerxy()
                        x1 = self.panel.winfo_rootx()
                        y1 = self.panel.winfo_rooty()
                        x2 = x1 + self.panel.winfo_width()
                        y2 = y1 + self.panel.winfo_height()
                        if not (x1 <= px <= x2 and y1 <= py <= y2):
                            if self._reminder_win and self._reminder_win.winfo_exists():
                                rx1 = self._reminder_win.winfo_rootx()
                                ry1 = self._reminder_win.winfo_rooty()
                                rx2 = rx1 + self._reminder_win.winfo_width()
                                ry2 = ry1 + self._reminder_win.winfo_height()
                                if rx1 <= px <= rx2 and ry1 <= py <= ry2:
                                    self._prev_mouse_down = is_down
                                    self._outside_poll_job = self.root.after(65, poll)
                                    return
                            self._prev_mouse_down = is_down
                            self.close_panel()
                            return
                    self._prev_mouse_down = is_down
                except Exception:
                    pass
            self._outside_poll_job = self.root.after(65, poll)

        self._outside_poll_job = self.root.after(120, poll)

    def _stop_outside_click_watcher(self) -> None:
        if self._outside_poll_job:
            try:
                self.root.after_cancel(self._outside_poll_job)
            except Exception:
                pass
            self._outside_poll_job = None

    # ---------------- Panel open / close ----------------
    def open_panel(self) -> None:
        self.is_open = True
        self._pill_hover = False
        self.root.withdraw()

        ph = min(PANEL_H, self.screen_h - 64)
        px = self.screen_w - PANEL_W - PANEL_MARGIN_RIGHT
        py = max(12, min(self.top_y, self.screen_h - ph - 48))

        self.panel.geometry(f"{PANEL_W}x{ph}+{px}+{py}")
        self.panel.attributes("-topmost", self.pinned)
        self.panel.deiconify()
        self.panel.lift()
        self.panel.focus_force()

        hide_from_taskbar(self.panel)
        self._use_dwm_border = try_apply_dwm_rounded_border(self.panel, EDGE_STRONG)
        self._layout_panel_chrome(ph)
        self._render_all()
        self._start_outside_click_watcher()

    def close_panel(self) -> None:
        self._stop_outside_click_watcher()
        self.editing_id = None
        self.hide_composer()
        self.is_open = False
        self.panel.withdraw()
        self._pill_x = self.screen_w - PILL_W + PILL_TUCK
        self.root.geometry(f"{PILL_W}x{PILL_H}+{self._pill_x}+{self.top_y}")
        self.root.attributes("-topmost", self.pinned)
        self.root.deiconify()
        self._draw_pill()
        self.root.after(20, self._style_pill_window)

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
        self.panel.attributes("-topmost", self.pinned)
        self.root.attributes("-topmost", self.pinned)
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
        if self.composer_open:
            self.hide_composer()
        self.editing_id = None
        self.data["settings"]["active_tab"] = tab
        save_store(self.data)
        self._render_all()
        self.list_canvas.yview_moveto(0)

    def set_filter(self, key: str) -> None:
        self.priority_filter = key
        self._render_all()

    def _sync_composer_mode(self) -> None:
        is_note = self.active_tab == "notes"
        is_edit = self.editing_id is not None
        if is_note:
            self.composer_title.configure(text="Edit note" if is_edit else "New note")
            self.composer_text.configure(height=3)
            self.task_due_wrap.pack_forget()
            self.note_title_wrap.pack(fill="x", before=self.input_border)
        else:
            self.composer_title.configure(text="Edit task" if is_edit else "New task")
            self.composer_text.configure(height=2)
            self.note_title_wrap.pack_forget()
            self.task_due_wrap.pack(fill="x", after=self.input_border)
        self.composer_save_btn.configure(text="Save" if is_edit else "Add")
        self.due_hint_lbl.configure(
            text="e.g. Today 17:00, Tomorrow 09:00, +30m, or 2026-12-31 15:00",
            fg=MUTED_SOFT,
        )
        self._refresh_composer_priority()

    def toggle_composer(self) -> None:
        if self.composer_open and self.editing_id is None:
            self.hide_composer()
        else:
            self.show_composer()

    def show_composer(self, edit_item: dict | None = None) -> None:
        self.composer_note_title.delete(0, "end")
        self.composer_text.delete("1.0", "end")
        self.composer_due.delete(0, "end")

        if edit_item is not None:
            self.editing_id = edit_item["id"]
            self.composer_priority = edit_item.get("priority", "medium")
            if self.active_tab == "notes":
                self.composer_note_title.insert(0, edit_item.get("title", ""))
            else:
                self.composer_due.insert(0, format_due_input_value(edit_item.get("due_at")))
            self.composer_text.insert("1.0", edit_item.get("text", ""))
        else:
            self.editing_id = None
            self.composer_priority = "medium"

        self._sync_composer_mode()
        if not self.composer_open:
            self.composer_open = True
            self.composer_frame.pack(fill="x", before=self.list_wrap)

        if self.active_tab == "notes" and edit_item is None:
            self.composer_note_title.focus_set()
        else:
            self.composer_text.focus_set()

    def hide_composer(self) -> None:
        self.editing_id = None
        if self.composer_open:
            self.composer_open = False
            self.composer_frame.pack_forget()
        self.composer_note_title.delete(0, "end")
        self.composer_text.delete("1.0", "end")
        self.composer_due.delete(0, "end")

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
        if self.active_tab == "notes" or (event.state & 0x0001):
            return None
        self.commit_composer()
        return "break"

    def commit_composer(self) -> None:
        text = self.composer_text.get("1.0", "end").strip()
        title = self.composer_note_title.get().strip() if self.active_tab == "notes" else ""

        if self.active_tab == "notes":
            if not text and not title:
                self.composer_text.focus_set()
                return
            if self.editing_id:
                for item in self.data["notes"]:
                    if item["id"] == self.editing_id:
                        item["title"] = title
                        item["text"] = text
                        item["priority"] = self.composer_priority
                        break
            else:
                self.data["notes"].insert(
                    0,
                    {
                        "id": uuid.uuid4().hex[:10],
                        "title": title,
                        "text": text,
                        "priority": self.composer_priority,
                        "pinned": False,
                        "created_at": now_iso(),
                    },
                )
        else:
            if not text:
                self.composer_text.focus_set()
                return
            raw_due = self.composer_due.get().strip()
            due_at = parse_due_input(raw_due)
            if raw_due and due_at is None:
                self.due_hint_lbl.configure(
                    text="Try: Today 17:00, Tomorrow 09:00, +30m, or YYYY-MM-DD HH:MM",
                    fg=DANGER,
                )
                self.composer_due.focus_set()
                return
            if self.editing_id:
                for item in self.data["tasks"]:
                    if item["id"] == self.editing_id:
                        if item.get("due_at") != due_at:
                            item["reminded"] = False
                        item["text"] = text
                        item["priority"] = self.composer_priority
                        item["due_at"] = due_at
                        break
            else:
                self.data["tasks"].insert(
                    0,
                    {
                        "id": uuid.uuid4().hex[:10],
                        "text": text,
                        "priority": self.composer_priority,
                        "pinned": False,
                        "due_at": due_at,
                        "reminded": False,
                        "created_at": now_iso(),
                        "completed": False,
                        "completed_at": None,
                    },
                )

        save_store(self.data)
        self.hide_composer()
        self._render_all()
        self.list_canvas.yview_moveto(0)

    # ---------------- Item mutations ----------------
    def toggle_complete(self, item_id: str) -> None:
        for item in self.data["tasks"]:
            if item["id"] == item_id:
                new_state = not bool(item.get("completed"))
                item["completed"] = new_state
                item["completed_at"] = now_iso() if new_state else None
                save_store(self.data)
                self._render_all()
                return

    def toggle_item_pin(self, item_id: str) -> None:
        for item in self.data[self.active_tab]:
            if item["id"] == item_id:
                item["pinned"] = not bool(item.get("pinned"))
                save_store(self.data)
                self._render_all()
                return

    def copy_item(self, item_id: str) -> None:
        for item in self.data[self.active_tab]:
            if item["id"] == item_id:
                if self.active_tab == "notes":
                    title = (item.get("title") or "").strip()
                    body = (item.get("text") or "").strip()
                    content = f"{title}\n{body}" if title and body else (title or body)
                    label = "Note copied"
                else:
                    content = (item.get("text") or "").strip()
                    label = "Task copied"
                try:
                    self.panel.clipboard_clear()
                    self.panel.clipboard_append(content)
                    self.panel.update_idletasks()
                except Exception:
                    pass
                self._show_status_toast(label)
                return

    def cycle_priority(self, item_id: str) -> None:
        for item in self.data[self.active_tab]:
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

    def _show_status_toast(self, message: str) -> None:
        if self._undo_job:
            self.root.after_cancel(self._undo_job)
        self.undo_payload = None
        self.undo_msg.configure(text=message)
        self.undo_btn.pack_forget()
        self.undo_bar.pack(fill="x", before=self.foot_sep)
        self._undo_job = self.root.after(1800, self._hide_undo_toast)

    def _show_undo_toast(self) -> None:
        if self._undo_job:
            self.root.after_cancel(self._undo_job)
        label = "Note deleted" if self.active_tab == "notes" else "Task deleted"
        self.undo_msg.configure(text=label)
        self.undo_btn.pack(side="right")
        self.undo_bar.pack(fill="x", before=self.foot_sep)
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
        bucket = self.data["tasks"]
        remaining = [i for i in bucket if not i.get("completed")]
        if len(remaining) == len(bucket):
            return
        self.data["tasks"] = remaining
        save_store(self.data)
        self._render_all()

    def toggle_completed_section(self) -> None:
        collapsed = self.data["settings"].setdefault("completed_collapsed", {"tasks": False})
        collapsed["tasks"] = not bool(collapsed.get("tasks", False))
        save_store(self.data)
        self._render_items()

    # ---------------- Due reminder toast ----------------
    def _check_due_reminders(self) -> None:
        now = datetime.now()
        due_task = None
        for t in self.data["tasks"]:
            if t.get("completed") or t.get("reminded") or not t.get("due_at"):
                continue
            try:
                if datetime.fromisoformat(t["due_at"]) <= now:
                    t["reminded"] = True
                    due_task = t
                    break
            except ValueError:
                continue
        if due_task is not None:
            save_store(self.data)
            self._render_all()
            self._show_reminder_toast(due_task)
        self._reminder_job = self.root.after(30000, self._check_due_reminders)

    def _dismiss_reminder_toast(self) -> None:
        if self._reminder_win:
            try:
                self._reminder_win.destroy()
            except Exception:
                pass
            self._reminder_win = None

    def _show_reminder_toast(self, task: dict) -> None:
        self._dismiss_reminder_toast()
        try:
            self.root.bell()
        except Exception:
            pass
        tw = tk.Toplevel(self.root)
        tw.overrideredirect(True)
        tw.attributes("-topmost", True)
        tw.configure(bg=EDGE_STRONG)
        tw_w = 296
        tw_h = 104
        tx = self.screen_w - tw_w - PANEL_MARGIN_RIGHT
        ty = min(self.top_y + PILL_H + 10, self.screen_h - tw_h - 56)
        tw.geometry(f"{tw_w}x{tw_h}+{tx}+{ty}")
        self._reminder_win = tw

        inner = tk.Frame(tw, bg=DEEP, padx=12, pady=10)
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        tk.Label(inner, text="Task due now", bg=DEEP, fg="#ffd089", font=self.f_stamp).pack(anchor="w")
        tk.Label(
            inner,
            text=task.get("text", "")[:90],
            bg=DEEP,
            fg="#ffffff",
            font=self.f_small,
            wraplength=266,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(3, 8))

        btns = tk.Frame(inner, bg=DEEP)
        btns.pack(fill="x")

        def mark_done() -> None:
            self._dismiss_reminder_toast()
            self.toggle_complete(task["id"])

        def snooze_15m() -> None:
            task["due_at"] = (datetime.now() + timedelta(minutes=15)).replace(second=0, microsecond=0).isoformat(
                timespec="seconds"
            )
            task["reminded"] = False
            save_store(self.data)
            self._dismiss_reminder_toast()
            self._render_all()

        done_b = tk.Label(btns, text="Done", bg=AMBER, fg="#2a1800", font=self.f_stamp, padx=9, pady=2, cursor="hand2")
        done_b.pack(side="left", padx=(0, 6))
        done_b.bind("<Button-1>", lambda _e: mark_done())

        snooze_b = tk.Label(btns, text="+15 min", bg="#155367", fg="#eaf4f7", font=self.f_stamp, padx=8, pady=2, cursor="hand2")
        snooze_b.pack(side="left")
        snooze_b.bind("<Button-1>", lambda _e: snooze_15m())

        close_b = tk.Label(btns, text="Dismiss", bg=DEEP, fg="#a9c7d1", font=self.f_stamp, padx=4, pady=2, cursor="hand2")
        close_b.pack(side="right")
        close_b.bind("<Button-1>", lambda _e: self._dismiss_reminder_toast())

        hide_from_taskbar(tw)
        try_apply_dwm_rounded_border(tw, EDGE_STRONG)

    # ---------------- Rendering ----------------
    def _render_all(self) -> None:
        counts = self._counts()
        self._draw_pill()

        self.tab_notes_btn.configure(
            text=f"Notes ({counts['notes']})",
            bg=SURFACE if self.active_tab == "notes" else SURFACE_SUBTLE,
            fg=DEEP if self.active_tab == "notes" else MUTED,
        )
        self.tab_tasks_btn.configure(
            text=f"Tasks ({counts['tasks']})",
            bg=SURFACE if self.active_tab == "tasks" else SURFACE_SUBTLE,
            fg=DEEP if self.active_tab == "tasks" else MUTED,
        )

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

        pad = tk.Frame(self.items_frame, bg=BG)
        pad.pack(fill="x", padx=12, pady=(10, 12))

        if self.active_tab == "notes":
            self._render_notes_list(pad)
        else:
            self._render_tasks_list(pad)

    def _render_notes_list(self, pad: tk.Frame) -> None:
        bucket = self.data["notes"]
        filtered = (
            [i for i in bucket if i.get("priority", "medium") == self.priority_filter]
            if self.priority_filter != "all"
            else list(bucket)
        )
        filtered.sort(
            key=lambda x: (
                0 if x.get("pinned") else 1,
                PRIORITY_ORDER.get(x.get("priority", "medium"), 1),
                -(datetime.fromisoformat(x["created_at"]).timestamp() if x.get("created_at") else 0),
            )
        )
        pinned_n = sum(1 for i in filtered if i.get("pinned"))
        summary = f"{len(filtered)} note" + ("" if len(filtered) == 1 else "s")
        if pinned_n:
            summary += f" · {pinned_n} pinned"
        self.summary_lbl.configure(text=summary)

        if not filtered:
            self._build_empty_state(pad, "notes", "Click + above to jot down a note with a title, priority, and timestamp.")
            return

        for item in filtered:
            self._build_note_card(pad, item)

    def _render_tasks_list(self, pad: tk.Frame) -> None:
        bucket = self.data["tasks"]
        filtered = (
            [i for i in bucket if i.get("priority", "medium") == self.priority_filter]
            if self.priority_filter != "all"
            else list(bucket)
        )
        active = [i for i in filtered if not i.get("completed")]
        completed = [i for i in filtered if i.get("completed")]

        now = datetime.now()

        def task_sort_key(x: dict):
            due_str = x.get("due_at")
            overdue = 1
            due_ts = float("inf")
            if due_str:
                try:
                    dt = datetime.fromisoformat(due_str)
                    overdue = 0 if dt < now else 1
                    due_ts = dt.timestamp()
                except ValueError:
                    pass
            created_ts = datetime.fromisoformat(x["created_at"]).timestamp() if x.get("created_at") else 0
            return (
                0 if x.get("pinned") else 1,
                overdue,
                PRIORITY_ORDER.get(x.get("priority", "medium"), 1),
                due_ts,
                -created_ts,
            )

        active.sort(key=task_sort_key)
        completed.sort(
            key=lambda x: -(datetime.fromisoformat(x["completed_at"]).timestamp() if x.get("completed_at") else 0)
        )

        overdue_n = sum(
            1
            for i in active
            if i.get("due_at") and format_due(i.get("due_at"))[1]
        )
        summary = f"{len(active)} open · {len(completed)} done"
        if overdue_n:
            summary += f" · {overdue_n} late"
        self.summary_lbl.configure(text=summary)

        if not active and not completed:
            self._build_empty_state(pad, "tasks", "Click + above to add a task with optional due time and priority.")
            return

        for item in active:
            self._build_task_row(pad, item, is_done=False)

        if completed:
            collapsed = bool(self.data["settings"].get("completed_collapsed", {}).get("tasks", False))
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
                    self._build_task_row(pad, item, is_done=True)

    def _build_empty_state(self, pad: tk.Frame, noun: str, hint: str) -> None:
        empty = tk.Frame(pad, bg=SURFACE, highlightbackground=EDGE, highlightthickness=1, padx=16, pady=24)
        empty.pack(fill="x", pady=(6, 0))
        msg = f"No {noun} yet." if self.priority_filter == "all" else f"No {self.priority_filter}-priority {noun}."
        tk.Label(empty, text=msg, bg=SURFACE, fg=TEXT, font=self.f_body_bold).pack()
        tk.Label(empty, text=hint, bg=SURFACE, fg=MUTED, font=self.f_small, wraplength=280).pack(pady=(4, 0))

    def _build_action_strip(
        self,
        parent: tk.Frame,
        item_id: str,
        is_pinned: bool,
        base_bg: str,
        hover_bg: str,
    ) -> tuple[tk.Frame, list[tk.Widget], object]:
        """Create hover Copy, Pin (visible when pinned), and Delete (−) vector controls."""
        strip = tk.Frame(parent, bg=base_bg)
        strip.pack(side="right", anchor="n", padx=(4, 0))

        copy_btn = tk.Canvas(strip, width=20, height=20, bg=base_bg, highlightthickness=0, bd=0, cursor="hand2")
        copy_btn.pack(side="left", padx=(0, 2))
        copy_btn.bind("<Button-1>", lambda _e, i=item_id: self.copy_item(i))

        pin_btn = tk.Canvas(strip, width=20, height=20, bg=base_bg, highlightthickness=0, bd=0, cursor="hand2")
        pin_btn.pack(side="left", padx=(0, 2))
        pin_btn.bind("<Button-1>", lambda _e, i=item_id: self.toggle_item_pin(i))

        del_btn = tk.Canvas(strip, width=20, height=20, bg=base_bg, highlightthickness=0, bd=0, cursor="hand2")
        del_btn.pack(side="left")
        del_btn.bind("<Button-1>", lambda _e, i=item_id: self.delete_item(i))

        def paint(active_hover: bool, over: str = "") -> None:
            copy_btn.delete("all")
            if active_hover:
                c_bg = SURFACE_SUBTLE if over == "copy" else hover_bg
                c_fg = DEEP if over == "copy" else MUTED
                copy_btn.create_oval(1, 1, 19, 19, fill=c_bg, outline="")
                copy_btn.create_rectangle(6, 5, 12, 12, outline=c_fg, width=1.2)
                copy_btn.create_rectangle(8, 8, 14, 15, fill=c_bg, outline=c_fg, width=1.2)

            pin_btn.delete("all")
            if active_hover or is_pinned:
                p_bg = AMBER_SOFT if (over == "pin" or is_pinned) else hover_bg
                p_fg = "#b45309" if is_pinned else (DEEP if over == "pin" else MUTED)
                if active_hover or is_pinned:
                    pin_btn.create_oval(1, 1, 19, 19, fill=p_bg, outline="#f3d9a4" if is_pinned else "")
                # Crisp vector thumbtack
                pin_btn.create_line(7, 6, 13, 6, fill=p_fg, width=1.8, capstyle="round")
                pin_btn.create_polygon(8, 6, 12, 6, 11, 11, 9, 11, fill=p_fg if is_pinned else "", outline=p_fg, width=1.2)
                pin_btn.create_line(10, 11, 10, 15, fill=p_fg, width=1.5, capstyle="round")

            del_btn.delete("all")
            if active_hover:
                d_fill = DANGER if over == "del" else DANGER_SOFT
                d_fg = "#ffffff" if over == "del" else DANGER
                d_out = DANGER if over == "del" else "#fecaca"
                del_btn.create_oval(1, 1, 19, 19, fill=d_fill, outline=d_out, width=1)
                del_btn.create_line(6, 10, 14, 10, fill=d_fg, width=2, capstyle="round")

        paint(False)
        return strip, [strip, copy_btn, pin_btn, del_btn], paint

    def _build_note_card(self, parent: tk.Frame, item: dict) -> None:
        item_id = item["id"]
        is_pinned = bool(item.get("pinned"))
        prio_key = item.get("priority", "medium")
        if prio_key not in PRIORITY_META:
            prio_key = "medium"
        meta = PRIORITY_META[prio_key]

        card_bg = "#fffdf7" if is_pinned else SURFACE
        hover_bg = "#fff8ea" if is_pinned else "#fbfdfe"
        border_col = "#ecd29f" if is_pinned else EDGE
        hover_border = "#e0bd79" if is_pinned else EDGE_STRONG

        outer = tk.Frame(parent, bg=card_bg, highlightbackground=border_col, highlightthickness=1)
        outer.pack(fill="x", pady=(0, 8))

        # 3px priority-colored left accent bar — immediately distinguishes Notes from Tasks
        accent = tk.Frame(outer, bg=meta["color"], width=4)
        accent.pack(side="left", fill="y")

        row = tk.Frame(outer, bg=card_bg, padx=10, pady=9)
        row.pack(side="left", fill="both", expand=True)

        mid = tk.Frame(row, bg=card_bg)
        mid.pack(side="left", fill="x", expand=True)

        title = (item.get("title") or "").strip()
        body = (item.get("text") or "").strip()
        title_lbl = None
        body_lbl = None

        if title:
            title_lbl = tk.Label(
                mid,
                text=title,
                bg=card_bg,
                fg=TEXT,
                font=self.f_body_bold,
                wraplength=228,
                justify="left",
                anchor="w",
            )
            title_lbl.pack(fill="x", anchor="w", pady=(0, 2 if body else 0))
            title_lbl.bind("<Double-Button-1>", lambda _e, i=item: self.show_composer(i))

        if body:
            body_lbl = tk.Label(
                mid,
                text=body,
                bg=card_bg,
                fg="#334155" if title else TEXT,
                font=self.f_body,
                wraplength=228,
                justify="left",
                anchor="w",
            )
            body_lbl.pack(fill="x", anchor="w")
            body_lbl.bind("<Double-Button-1>", lambda _e, i=item: self.show_composer(i))

        meta_row = tk.Frame(mid, bg=card_bg)
        meta_row.pack(fill="x", anchor="w", pady=(6, 0))

        prio_lbl = tk.Label(
            meta_row,
            text=f"● {meta['label']}",
            bg=card_bg,
            fg=meta["color"],
            font=self.f_stamp,
            cursor="hand2",
        )
        prio_lbl.pack(side="left", padx=(0, 6))
        prio_lbl.bind("<Button-1>", lambda _e, i=item_id: self.cycle_priority(i))

        stamp_lbl = tk.Label(
            meta_row,
            text=f"· {format_stamp(item.get('created_at'))}",
            bg=card_bg,
            fg=MUTED_SOFT,
            font=self.f_stamp,
            anchor="w",
        )
        stamp_lbl.pack(side="left", fill="x")

        strip, action_widgets, paint_actions = self._build_action_strip(row, item_id, is_pinned, card_bg, hover_bg)
        bg_widgets = [row, mid, meta_row, prio_lbl, stamp_lbl, *action_widgets]
        if title_lbl:
            bg_widgets.append(title_lbl)
        if body_lbl:
            bg_widgets.append(body_lbl)

        def set_hover(on: bool, over: str = "") -> None:
            tbg = hover_bg if on else card_bg
            outer.configure(bg=tbg, highlightbackground=hover_border if on else border_col)
            for w in bg_widgets:
                w.configure(bg=tbg)
            paint_actions(on, over)

        def on_leave(_e=None) -> None:
            px, py = outer.winfo_pointerxy()
            rx, ry = outer.winfo_rootx(), outer.winfo_rooty()
            if rx <= px <= rx + outer.winfo_width() and ry <= py <= ry + outer.winfo_height():
                return
            set_hover(False)

        for w in [outer, accent, *bg_widgets]:
            w.bind("<Enter>", lambda _e: set_hover(True))
            w.bind("<Leave>", on_leave)

        action_widgets[1].bind("<Enter>", lambda _e: set_hover(True, "copy"))
        action_widgets[2].bind("<Enter>", lambda _e: set_hover(True, "pin"))
        action_widgets[3].bind("<Enter>", lambda _e: set_hover(True, "del"))

    def _build_task_row(self, parent: tk.Frame, item: dict, is_done: bool) -> None:
        item_id = item["id"]
        is_pinned = bool(item.get("pinned"))
        prio_key = item.get("priority", "medium")
        if prio_key not in PRIORITY_META:
            prio_key = "medium"
        meta = PRIORITY_META[prio_key]

        due_txt, is_overdue = format_due(item.get("due_at")) if not is_done else ("", False)

        if is_done:
            row_bg, hover_bg = "#f8fafc", "#f1f5f9"
            border_col, hover_border = EDGE, EDGE_STRONG
        elif is_pinned:
            row_bg, hover_bg = "#fffdf7", "#fff8ea"
            border_col, hover_border = "#ecd29f", "#e0bd79"
        else:
            row_bg, hover_bg = SURFACE, "#fbfdfe"
            border_col, hover_border = EDGE, EDGE_STRONG

        row = tk.Frame(
            parent,
            bg=row_bg,
            highlightbackground=border_col,
            highlightthickness=1,
            padx=9,
            pady=7,
        )
        row.pack(fill="x", pady=(0, 5))

        cb = tk.Canvas(row, width=18, height=18, bg=row_bg, highlightthickness=0, bd=0, cursor="hand2")
        cb.pack(side="left", anchor="n", padx=(0, 8), pady=(1, 0))
        if is_done:
            cb.create_rectangle(2, 2, 16, 16, fill=DEEP, outline=DEEP, width=1)
            cb.create_line(5, 9, 8, 12, 13, 6, fill="#ffffff", width=2, capstyle="round", joinstyle="round")
        else:
            cb.create_rectangle(2, 2, 16, 16, fill=SURFACE, outline=EDGE_STRONG, width=1.5)
        cb.bind("<Button-1>", lambda _e, i=item_id: self.toggle_complete(i))

        mid = tk.Frame(row, bg=row_bg)
        mid.pack(side="left", fill="x", expand=True)

        txt_lbl = tk.Label(
            mid,
            text=item["text"],
            bg=row_bg,
            fg=MUTED if is_done else TEXT,
            font=self.f_done if is_done else self.f_body,
            wraplength=214,
            justify="left",
            anchor="w",
        )
        txt_lbl.pack(fill="x", anchor="w")
        txt_lbl.bind("<Double-Button-1>", lambda _e, i=item: self.show_composer(i))

        meta_row = tk.Frame(mid, bg=row_bg)
        meta_row.pack(fill="x", anchor="w", pady=(3, 0))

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
        stamp_lbl = tk.Label(
            meta_row,
            text=f"· {created_txt}",
            bg=row_bg,
            fg=MUTED_SOFT,
            font=self.f_stamp,
            anchor="w",
        )
        stamp_lbl.pack(side="left", fill="x")

        done_lbl = None
        if is_done and item.get("completed_at"):
            done_lbl = tk.Label(
                mid,
                text=f"Done {format_stamp(item.get('completed_at'))}",
                bg=row_bg,
                fg=DEEP,
                font=self.f_stamp,
                anchor="w",
            )
            done_lbl.pack(anchor="w", pady=(2, 0))

        due_lbl = None
        if due_txt:
            due_bg = DANGER_SOFT if is_overdue else "#eef7f9"
            due_fg = DANGER if is_overdue else DEEP
            due_lbl = tk.Label(
                mid,
                text=due_txt,
                bg=due_bg,
                fg=due_fg,
                font=self.f_stamp,
                padx=5,
                pady=1,
                cursor="hand2",
            )
            due_lbl.pack(anchor="w", pady=(4, 0))
            due_lbl.bind("<Button-1>", lambda _e, i=item: self.show_composer(i))

        strip, action_widgets, paint_actions = self._build_action_strip(row, item_id, is_pinned, row_bg, hover_bg)
        bg_widgets = [row, cb, mid, txt_lbl, meta_row, prio_lbl, stamp_lbl, *action_widgets]
        if done_lbl:
            bg_widgets.append(done_lbl)

        def set_hover(on: bool, over: str = "") -> None:
            tbg = hover_bg if on else row_bg
            row.configure(bg=tbg, highlightbackground=hover_border if on else border_col)
            for w in bg_widgets:
                w.configure(bg=tbg)
            paint_actions(on, over)

        def on_leave(_e=None) -> None:
            px, py = row.winfo_pointerxy()
            rx, ry = row.winfo_rootx(), row.winfo_rooty()
            if rx <= px <= rx + row.winfo_width() and ry <= py <= ry + row.winfo_height():
                return
            set_hover(False)

        for w in [*bg_widgets, *([due_lbl] if due_lbl else [])]:
            w.bind("<Enter>", lambda _e: set_hover(True))
            w.bind("<Leave>", on_leave)

        action_widgets[1].bind("<Enter>", lambda _e: set_hover(True, "copy"))
        action_widgets[2].bind("<Enter>", lambda _e: set_hover(True, "pin"))
        action_widgets[3].bind("<Enter>", lambda _e: set_hover(True, "del"))

    def quit_app(self) -> None:
        self._stop_outside_click_watcher()
        if self._reminder_job:
            try:
                self.root.after_cancel(self._reminder_job)
            except Exception:
                pass
        self._dismiss_reminder_toast()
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
