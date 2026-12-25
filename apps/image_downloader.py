#!/usr/bin/env python3
"""
gbps Image Downloader (gbpsid)

A single-file desktop app: paste a web page address, click Download, and every
image on that page is saved to a folder.

Uses only the Python standard library (no pip installs needed).
Run:  python gbpsid.py
"""

import mimetypes
import os
import queue
import re
import subprocess
import sys
import threading
import tkinter as tk
import webbrowser
from html.parser import HTMLParser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from urllib.parse import unquote, urljoin, urlparse
from urllib.request import Request, urlopen

APP_TITLE = "gbps Image Downloader"
APP_NAME = "gbps Image Downloader"
APP_VERSION = "2.0"
WEBSITE_URL = "https://gbps.me"
WEBSITE_TEXT = "gbps.me"
DEFAULT_MIN_KB = "100"
LOGO_B64 = (
    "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"
)
ICON_B64 = (
    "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"
    "rkJggg=="
)

# progress bar colours
BAR_TROUGH = "#e6ecf5"
BAR_BORDER = "#c3cfe0"
BAR_BLUE = "#7aa7ff"
BAR_GREEN = "#4cd48c"
BAR_AMBER = "#ffc266"
BAR_RED = "#ff8a80"
TEXT_DARK = "#14212b"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,image/*,*/*;q=0.8",
}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg", ".avif", ".ico", ".tiff"}


# --------------------------------------------------------------------------
# Download logic
# --------------------------------------------------------------------------

def pick_from_srcset(srcset):
    """Return the largest candidate URL from a srcset attribute."""
    best_url, best_size = None, -1.0
    for part in srcset.split(","):
        bits = part.strip().split()
        if not bits:
            continue
        size = 0.0
        if len(bits) > 1:
            m = re.match(r"(\d+(?:\.\d+)?)[wx]", bits[1])
            if m:
                size = float(m.group(1))
        if size >= best_size:
            best_url, best_size = bits[0], size
    return best_url


# Attributes that sites use to hold the full-size version of a gallery photo
GALLERY_ATTRS = (
    "data-lightbox-src", "data-large", "data-large-src", "data-zoom-image",
    "data-full", "data-fullsrc", "data-full-src", "data-original-src",
    "data-highres", "data-image-url",
)
# Attributes that hold ordinary / lazy-loaded images
IMG_ATTRS = ("src", "data-src", "data-original", "data-lazy-src", "lazy-src", "data-lazy")


class ImageParser(HTMLParser):
    """Collects image URLs from a page's HTML.

    gallery = full-size photos (lightbox / zoom attributes, on any tag)
    other   = every other image reference (img tags, thumbnails, meta, links)
    """

    def __init__(self):
        super().__init__()
        self.gallery = []
        self.other = []

    def handle_starttag(self, tag, attrs):
        a = {k: v for k, v in attrs if v}

        for key in GALLERY_ATTRS:
            if a.get(key):
                self.gallery.append(a[key])

        if tag == "img":
            for key in IMG_ATTRS:
                if a.get(key):
                    self.other.append(a[key])
            for key in ("srcset", "data-srcset"):
                if a.get(key):
                    best = pick_from_srcset(a[key])
                    if best:
                        self.other.append(best)
        elif tag == "source" and a.get("srcset"):
            best = pick_from_srcset(a["srcset"])
            if best:
                self.other.append(best)
        elif tag == "meta":
            if (a.get("property") in ("og:image", "twitter:image")
                    or a.get("name") == "twitter:image") and a.get("content"):
                self.other.append(a["content"])
        elif tag == "a" and a.get("href"):
            ext = os.path.splitext(urlparse(a["href"]).path)[1].lower()
            if ext in IMAGE_EXTS:
                self.other.append(a["href"])


def normalize_url(url):
    """Some image CDNs serve a resized copy at /<id>/<size> and the original at /<id>.
    Rewrite resized links to the original so thumbnails don't duplicate full photos."""
    p = urlparse(url)
    if p.netloc.endswith("prop24.com"):
        m = re.match(r"^/(\d{6,})/[A-Za-z]+\d+x\d+$", p.path)
        if m:
            return f"{p.scheme}://{p.netloc}/{m.group(1)}"
    return url


def _resolve(raw_urls, base_url, seen):
    out = []
    for u in raw_urls:
        u = u.strip()
        if not u or u.startswith("data:"):
            continue
        full = normalize_url(urljoin(base_url, u))
        if full not in seen:
            seen.add(full)
            out.append(full)
    return out


def extract_image_urls(html, base_url, gallery_only=True):
    parser = ImageParser()
    parser.feed(html)
    seen = set()
    gallery = _resolve(parser.gallery, base_url, seen)
    other = _resolve(parser.other, base_url, seen)
    # If the page has a photo gallery, "gallery only" skips logos, icons, avatars
    if gallery_only and gallery:
        return gallery
    return gallery + other


def fetch(url, referer=None, timeout=20):
    headers = dict(HEADERS)
    if referer:
        headers["Referer"] = referer
    with urlopen(Request(url, headers=headers), timeout=timeout) as resp:
        data = resp.read()
        ctype = resp.headers.get("Content-Type", "")
        charset = resp.headers.get_content_charset() or "utf-8"
        return resp.geturl(), ctype, data, charset


def make_filename(url, ctype, folder):
    name = os.path.basename(unquote(urlparse(url).path)) or "image"
    name = re.sub(r"[^\w.\-]+", "_", name)
    stem, ext = os.path.splitext(name)
    if ext.lower() not in IMAGE_EXTS:
        guessed = mimetypes.guess_extension(ctype.split(";")[0].strip()) or ".jpg"
        ext = ".jpg" if guessed == ".jpe" else guessed
    candidate = f"{stem}{ext}"
    i = 1
    while os.path.exists(os.path.join(folder, candidate)):
        candidate = f"{stem}_{i}{ext}"
        i += 1
    return candidate


def run_download(page_url, base_dir, min_kb, gallery_only, q, stop_event):
    """Runs in a background thread; reports back through the queue."""
    try:
        q.put(("status", "Fetching page..."))
        q.put(("log", f"Fetching {page_url}"))
        final_url, ctype, data, charset = fetch(page_url)

        if ctype.startswith("image/"):
            urls = [final_url]
        else:
            urls = extract_image_urls(
                data.decode(charset, errors="replace"), final_url, gallery_only)

        if not urls:
            q.put(("log", "No images found on that page."))
            q.put(("done", 0, 0, 0, None, False, 0))
            return

        parts = urlparse(final_url)
        name = parts.netloc.replace(":", "_") or "images"
        last = os.path.basename(parts.path.rstrip("/"))
        if last and not os.path.splitext(last)[1]:
            name += "_" + re.sub(r"[^\w\-]+", "_", last)
        folder = os.path.join(base_dir, name)
        os.makedirs(folder, exist_ok=True)
        q.put(("log", f"Found {len(urls)} image(s). Saving to {folder}\n"))
        q.put(("progress", 0, len(urls)))

        saved = skipped = failed = 0
        stopped = False
        for i, url in enumerate(urls, 1):
            if stop_event.is_set():
                stopped = True
                q.put(("log", "Stopped."))
                break
            try:
                _, ictype, idata, _ = fetch(url, referer=page_url)
                if not ictype.startswith("image/") or len(idata) < min_kb * 1024:
                    skipped += 1
                else:
                    filename = make_filename(url, ictype, folder)
                    with open(os.path.join(folder, filename), "wb") as f:
                        f.write(idata)
                    saved += 1
                    q.put(("log", f"Saved {filename}"))
            except Exception as e:
                failed += 1
                q.put(("log", f"Failed: {url} ({e})"))
            q.put(("progress", i, len(urls)))

        q.put(("done", saved, skipped, failed, folder, stopped, len(urls)))
    except Exception as e:
        q.put(("error", f"Could not fetch the page: {e}"))


# --------------------------------------------------------------------------
# GUI
# --------------------------------------------------------------------------

class StatusBar(tk.Canvas):
    """A progress bar that writes its status on the bar and changes colour when finished."""

    def __init__(self, parent, height=34):
        super().__init__(parent, height=height, highlightthickness=0, bg="white")
        self.frac, self.text, self.color = 0.0, "Ready", BAR_BLUE
        self.bind("<Configure>", lambda e: self.redraw())

    def show(self, frac, text, color=None):
        self.frac = max(0.0, min(1.0, frac))
        self.text = text
        if color:
            self.color = color
        self.redraw()

    def redraw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        self.create_rectangle(0, 0, w - 1, h - 1, fill=BAR_TROUGH, outline=BAR_BORDER)
        if self.frac > 0:
            self.create_rectangle(1, 1, max(2, int((w - 2) * self.frac)), h - 2,
                                  fill=self.color, outline="")
        self.create_text(w // 2, h // 2, text=self.text,
                         font=("Segoe UI", 10, "bold"), fill=TEXT_DARK)


class App:
    def __init__(self, root):
        self.root = root
        root.title(APP_TITLE)
        self.icon_img = None
        try:
            self.icon_img = tk.PhotoImage(data=ICON_B64)
            root.iconphoto(True, self.icon_img)
        except tk.TclError:
            pass
        root.geometry("700x600")
        root.minsize(600, 520)

        self.q = queue.Queue()
        self.stop_event = threading.Event()
        self.last_folder = None
        self.about_win = None
        self.logo_img = None

        self.url_var = tk.StringVar()
        self.folder_var = tk.StringVar(value=str(Path.home() / "Downloads" / "gbps Images"))
        self.min_kb_var = tk.StringVar(value=DEFAULT_MIN_KB)
        self.gallery_only_var = tk.BooleanVar(value=True)

        style = ttk.Style()
        style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"), padding=(18, 6))

        main = ttk.Frame(root, padding=16)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(9, weight=1)

        # --- header ---
        ttk.Label(main, text=APP_TITLE, font=("Segoe UI", 16, "bold")).grid(
            row=0, column=0, sticky="w")
        ttk.Button(main, text="About", command=self.show_about).grid(
            row=0, column=1, sticky="e")
        ttk.Label(main, text="Paste a web page address to download every image on it.").grid(
            row=1, column=0, columnspan=2, sticky="w")

        # --- URL, then the three main buttons together ---
        ttk.Label(main, text="Page URL").grid(row=2, column=0, sticky="w", pady=(14, 2))
        self.url_entry = ttk.Entry(main, textvariable=self.url_var)
        self.url_entry.grid(row=3, column=0, columnspan=2, sticky="ew")

        btns = ttk.Frame(main)
        btns.grid(row=4, column=0, columnspan=2, sticky="w", pady=(10, 0))
        ttk.Button(btns, text="Paste", command=self.paste).pack(side="left")
        self.start_btn = ttk.Button(btns, text="Download", style="Primary.TButton",
                                    command=self.start)
        self.start_btn.pack(side="left", padx=(8, 0))
        self.stop_btn = ttk.Button(btns, text="Stop", command=self.stop, state="disabled")
        self.stop_btn.pack(side="left", padx=(8, 0))
        self.open_btn = ttk.Button(btns, text="Open folder", command=self.open_folder,
                                   state="disabled")
        self.open_btn.pack(side="left", padx=(8, 0))

        # --- progress / status ---
        self.bar = StatusBar(main)
        self.bar.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(14, 0))

        # --- settings ---
        ttk.Label(main, text="Save to").grid(row=6, column=0, sticky="w", pady=(14, 2))
        ttk.Entry(main, textvariable=self.folder_var).grid(row=7, column=0, sticky="ew")
        ttk.Button(main, text="Browse...", command=self.browse).grid(
            row=7, column=1, padx=(8, 0))

        opts = ttk.Frame(main)
        opts.grid(row=8, column=0, columnspan=2, sticky="w", pady=(10, 8))
        ttk.Label(opts, text="Skip images smaller than").pack(side="left")
        ttk.Spinbox(opts, from_=0, to=100000, width=6, textvariable=self.min_kb_var).pack(
            side="left", padx=6)
        ttk.Label(opts, text="KB").pack(side="left")
        ttk.Checkbutton(
            opts, text="Gallery photos only (skip logos, icons, thumbnails)",
            variable=self.gallery_only_var,
        ).pack(side="left", padx=(20, 0))

        # --- log ---
        log_frame = ttk.Frame(main)
        log_frame.grid(row=9, column=0, columnspan=2, sticky="nsew")
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        self.log_box = tk.Text(log_frame, height=8, wrap="word", state="disabled")
        self.log_box.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(log_frame, command=self.log_box.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.log_box.configure(yscrollcommand=sb.set)

        self.url_entry.focus_set()
        root.bind("<Return>", lambda e: self.start())
        self.poll()

    # ---- helpers ----
    def log(self, text):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", text + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def clear_log(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")

    def set_running(self, running):
        self.start_btn.configure(state="disabled" if running else "normal")
        self.stop_btn.configure(state="normal" if running else "disabled")

    # ---- button actions ----
    def paste(self):
        try:
            text = self.root.clipboard_get().strip()
        except tk.TclError:
            return
        self.url_var.set(text)
        self.url_entry.focus_set()

    def browse(self):
        folder = filedialog.askdirectory(initialdir=self.folder_var.get() or str(Path.home()))
        if folder:
            self.folder_var.set(folder)

    def open_folder(self):
        if not self.last_folder or not os.path.isdir(self.last_folder):
            return
        if sys.platform.startswith("win"):
            os.startfile(self.last_folder)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", self.last_folder])
        else:
            subprocess.Popen(["xdg-open", self.last_folder])

    def stop(self):
        self.stop_event.set()
        self.bar.show(self.bar.frac, "Stopping...", BAR_AMBER)

    def start(self):
        if str(self.start_btn["state"]) == "disabled":
            return
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning(APP_TITLE, "Please paste a URL first.")
            return
        if not re.match(r"^https?://", url, re.I):
            url = "https://" + url
            self.url_var.set(url)
        try:
            min_kb = float(self.min_kb_var.get() or 0)
        except ValueError:
            messagebox.showwarning(APP_TITLE, "Minimum size must be a number.")
            return
        base = self.folder_var.get().strip()
        if not base:
            messagebox.showwarning(APP_TITLE, "Please choose a folder to save to.")
            return

        self.stop_event.clear()
        self.clear_log()
        self.bar.show(0, "Starting...", BAR_BLUE)
        self.open_btn.configure(state="disabled")
        self.set_running(True)
        threading.Thread(
            target=run_download,
            args=(url, base, min_kb, self.gallery_only_var.get(), self.q, self.stop_event),
            daemon=True,
        ).start()

    # ---- About window ----
    def _link(self, parent, text, url):
        lbl = tk.Label(parent, text=text, font=("Segoe UI", 10, "underline"),
                       fg="#2b6cff", bg="white", cursor="hand2")
        lbl.pack(pady=2)
        lbl.bind("<Button-1>", lambda e: webbrowser.open(url))

    def show_about(self):
        if self.about_win is not None and self.about_win.winfo_exists():
            self.about_win.lift()
            self.about_win.focus_set()
            return
        win = tk.Toplevel(self.root)
        self.about_win = win
        win.title("About " + APP_TITLE)
        win.configure(bg="white", padx=40, pady=28)
        win.resizable(False, False)
        win.transient(self.root)

        try:
            self.logo_img = tk.PhotoImage(data=LOGO_B64)
            tk.Label(win, image=self.logo_img, bg="white").pack(pady=(0, 16))
        except tk.TclError:
            pass  # logo is optional; the text below still shows

        tk.Label(win, text=APP_NAME, font=("Segoe UI", 14, "bold"),
                 bg="white", fg=TEXT_DARK).pack()
        tk.Label(win, text="Version " + APP_VERSION, font=("Segoe UI", 9),
                 bg="white", fg="#4a5a66").pack(pady=(2, 14))
        self._link(win, WEBSITE_TEXT, WEBSITE_URL)
        ttk.Button(win, text="Close", command=win.destroy).pack(pady=(22, 0))
        win.bind("<Escape>", lambda e: win.destroy())

        # centre it over the main window
        win.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - win.winfo_width()) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - win.winfo_height()) // 3
        win.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        win.focus_set()

    # ---- queue polling (keeps the UI responsive) ----
    def poll(self):
        try:
            while True:
                msg = self.q.get_nowait()
                kind = msg[0]
                if kind == "log":
                    self.log(msg[1])
                elif kind == "status":
                    self.bar.show(0, msg[1], BAR_BLUE)
                elif kind == "progress":
                    _, i, total = msg
                    pct = int(i * 100 / total) if total else 0
                    self.bar.show(i / total if total else 0,
                                  f"Downloading {i} of {total}  ({pct}%)", BAR_BLUE)
                elif kind == "error":
                    self.log(msg[1])
                    self.bar.show(1, "Failed - see the log below", BAR_RED)
                    self.set_running(False)
                    messagebox.showerror(APP_TITLE, msg[1])
                elif kind == "done":
                    _, saved, skipped, failed, folder, stopped, total = msg
                    self.last_folder = folder
                    if stopped:
                        self.bar.show(self.bar.frac,
                                      f"Stopped - {saved} saved, {skipped} skipped, {failed} failed",
                                      BAR_AMBER)
                    elif total == 0:
                        self.bar.show(0, "No images found on that page", BAR_AMBER)
                    elif saved == 0:
                        self.bar.show(1, f"Finished - nothing saved ({skipped} skipped, {failed} failed)",
                                      BAR_AMBER)
                    else:
                        self.bar.show(1, f"\u2713 Completed - {saved} saved, "
                                         f"{skipped} skipped, {failed} failed", BAR_GREEN)
                    if folder and saved:
                        self.open_btn.configure(state="normal")
                    self.set_running(False)
        except queue.Empty:
            pass
        self.root.after(100, self.poll)


def main():
    try:  # sharper text on Windows high-DPI screens
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    try:  # lets Windows show our icon in the taskbar instead of Python's
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("gbps.ImageDownloader")
    except Exception:
        pass
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
