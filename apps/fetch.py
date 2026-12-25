#!/usr/bin/env python3
"""
gbps Fetch - Desktop file & media link finder and bulk downloader.
https://gbps.me/fetch

Uses only the Python 3 standard library (no third-party packages required).
"""

from __future__ import annotations

import base64
import concurrent.futures
import ctypes
import html
from html.parser import HTMLParser
import json
import mimetypes
import os
from pathlib import Path
import queue
import re
import ssl
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

APP_NAME = "gbps Fetch"
APP_VERSION = "1.0"
APP_URL = "https://gbps.me/fetch"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 gbpsFetch/1.0"
REQUEST_TIMEOUT = 18
MAX_HTML_BYTES = 6 * 1024 * 1024
MAX_ITEMS = 600
MAX_PROBE_WORKERS = 6
DOWNLOAD_CHUNK = 64 * 1024

# Palette matching gbps.me download page
BG = "#f5f7f8"
SURFACE = "#ffffff"
EDGE = "#d5dfe3"
TEXT = "#14212b"
MUTED = "#4a5a66"
DEEP = "#0c3b4a"
AMBER = "#f5a02e"
AMBER_DARK = "#c97a12"
AMBER_SOFT = "#fff1dc"
OK_GREEN = "#1f7a4c"
ERR_RED = "#b42318"

WINDOWS_RESERVED = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}

FILE_EXTENSIONS = {
    # Windows
    ".exe": "Windows", ".msi": "Windows", ".msix": "Windows", ".msixbundle": "Windows",
    ".appx": "Windows", ".appxbundle": "Windows", ".cab": "Windows", ".bat": "Windows",
    ".cmd": "Windows", ".ps1": "Windows",
    # macOS
    ".dmg": "macOS", ".pkg": "macOS", ".mpkg": "macOS",
    # Linux
    ".appimage": "Linux", ".deb": "Linux", ".rpm": "Linux", ".flatpak": "Linux",
    ".flatpakref": "Linux", ".snap": "Linux", ".run": "Linux", ".sh": "Linux",
    # Android / iOS
    ".apk": "Android", ".apks": "Android", ".aab": "Android", ".xapk": "Android",
    ".ipa": "iOS",
    # Archives & disk images
    ".zip": "Archive", ".7z": "Archive", ".rar": "Archive", ".tar": "Archive",
    ".gz": "Archive", ".tgz": "Archive", ".bz2": "Archive", ".tbz2": "Archive",
    ".xz": "Archive", ".txz": "Archive", ".zst": "Archive", ".tar.gz": "Archive",
    ".tar.xz": "Archive", ".tar.bz2": "Archive", ".tar.zst": "Archive",
    ".iso": "Disk Image", ".img": "Disk Image", ".vhd": "Disk Image", ".vhdx": "Disk Image",
    # Packages / binaries / firmware
    ".whl": "Package", ".jar": "Package", ".vsix": "Package", ".crx": "Package",
    ".xpi": "Package", ".bin": "Binary", ".nupkg": "Package", ".gem": "Package",
    ".wasm": "Binary", ".torrent": "Package",
    # Checksums / signatures
    ".sha256": "Checksum", ".sha256sum": "Checksum", ".sha512": "Checksum",
    ".sha1": "Checksum", ".md5": "Checksum", ".sig": "Checksum", ".asc": "Checksum",
    ".minisig": "Checksum", ".sum": "Checksum",
}

MEDIA_EXTENSIONS = {
    # Images
    ".jpg": "Image", ".jpeg": "Image", ".png": "Image", ".webp": "Image",
    ".gif": "Image", ".avif": "Image", ".bmp": "Image", ".tif": "Image",
    ".tiff": "Image", ".ico": "Image", ".heic": "Image", ".heif": "Image",
    ".jfif": "Image",
    # Vector
    ".svg": "Vector",
    # Video
    ".mp4": "Video", ".webm": "Video", ".mkv": "Video", ".mov": "Video",
    ".avi": "Video", ".m4v": "Video", ".wmv": "Video", ".flv": "Video",
    ".ogv": "Video", ".3gp": "Video", ".ts": "Video", ".m3u8": "Video",
    # Audio
    ".mp3": "Audio", ".wav": "Audio", ".flac": "Audio", ".m4a": "Audio",
    ".aac": "Audio", ".ogg": "Audio", ".oga": "Audio", ".opus": "Audio",
    ".wma": "Audio", ".aiff": "Audio", ".mid": "Audio", ".midi": "Audio",
}

CONTENT_TYPE_EXT = {
    "image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp",
    "image/gif": ".gif", "image/avif": ".avif", "image/svg+xml": ".svg",
    "image/bmp": ".bmp", "image/tiff": ".tif", "image/x-icon": ".ico",
    "video/mp4": ".mp4", "video/webm": ".webm", "video/ogg": ".ogv",
    "video/quicktime": ".mov", "video/x-matroska": ".mkv",
    "audio/mpeg": ".mp3", "audio/wav": ".wav", "audio/x-wav": ".wav",
    "audio/flac": ".flac", "audio/mp4": ".m4a", "audio/ogg": ".ogg",
    "audio/opus": ".opus", "audio/aac": ".aac",
    "application/zip": ".zip", "application/x-7z-compressed": ".7z",
    "application/x-rar-compressed": ".rar", "application/gzip": ".gz",
    "application/x-tar": ".tar", "application/x-msdownload": ".exe",
    "application/octet-stream": "", "application/pdf": ".pdf",
}

MULTI_SUFFIXES = (".tar.gz", ".tar.xz", ".tar.bz2", ".tar.zst", ".app.tar.gz")

SIZE_HINT_RE = re.compile(
    r"(?<!\w)(\d+(?:\.\d+)?)\s*(B|KB|KiB|MB|MiB|GB|GiB|TB|TiB|[KMGTP])\b",
    re.IGNORECASE,
)
RAW_URL_RE = re.compile(r"https?://[^\s<>'\"()\[\]{}]+", re.IGNORECASE)
CSS_URL_RE = re.compile(r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)", re.IGNORECASE)
GH_REPO_RE = re.compile(
    r"^https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)(?:/(.*))?$",
    re.IGNORECASE,
)
GH_SHORT_RE = re.compile(r"^([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/([A-Za-z0-9_.-]+)$")
GL_REPO_RE = re.compile(
    r"^https?://(?:www\.)?gitlab\.com/([A-Za-z0-9_.\-/]+?)(?:/-/releases(?:/([^/?#]+))?)?/?$",
    re.IGNORECASE,
)


def is_http_url(url: str) -> bool:
    try:
        parsed = urllib.parse.urlparse(url)
    except ValueError:
        return False
    return parsed.scheme.lower() in ("http", "https") and bool(parsed.netloc)


def normalize_input_url(raw: str) -> str:
    text = (raw or "").strip()
    if not text:
        raise ValueError("Please paste a website or repository link.")
    if GH_SHORT_RE.match(text):
        return f"https://github.com/{text}"
    scheme_match = re.match(r"^([a-zA-Z][a-zA-Z0-9+.-]*):", text)
    if scheme_match and not re.match(r"^[a-zA-Z0-9.-]+:\d+(?:/|$)", text):
        if scheme_match.group(1).lower() not in ("http", "https"):
            raise ValueError("Only http:// and https:// links are supported.")
    if not re.match(r"^https?://", text, re.IGNORECASE):
        text = "https://" + text
    if not is_http_url(text):
        raise ValueError("Only http:// and https:// links are supported.")
    return text


def get_extension(filename_or_url: str) -> str:
    path = urllib.parse.urlparse(filename_or_url).path
    name = os.path.basename(path).lower()
    for suf in MULTI_SUFFIXES:
        if name.endswith(suf):
            return suf
    return os.path.splitext(name)[1].lower()


def filename_from_url(url: str, fallback: str = "download") -> str:
    parsed = urllib.parse.urlparse(url)
    name = os.path.basename(urllib.parse.unquote(parsed.path)).strip()
    if not name or name in ("/", ".", ".."):
        return fallback
    return name


def sanitize_filename(name: str, fallback: str = "download") -> str:
    name = urllib.parse.unquote(name or "").strip()
    name = name.replace("\\", "/").split("/")[-1]
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    name = re.sub(r"\s+", " ", name).strip(" .")
    if not name:
        name = fallback
    stem, ext = os.path.splitext(name)
    if stem.upper() in WINDOWS_RESERVED:
        stem = f"_{stem}"
    if len(stem) > 150:
        stem = stem[:150].rstrip(" .")
    if len(ext) > 20:
        ext = ext[:20]
    cleaned = f"{stem}{ext}".strip(" .")
    return cleaned or fallback


def unique_path(folder: Path, filename: str) -> Path:
    candidate = folder / filename
    if not candidate.exists():
        return candidate
    stem = candidate.stem
    ext = candidate.suffix
    # Handle double extensions like .tar.gz
    lower = filename.lower()
    for suf in MULTI_SUFFIXES:
        if lower.endswith(suf):
            stem = filename[: -len(suf)]
            ext = filename[-len(suf) :]
            break
    counter = 1
    while True:
        alt = folder / f"{stem} ({counter}){ext}"
        if not alt.exists():
            return alt
        counter += 1


def format_bytes(num: int | None) -> str:
    if num is None or num < 0:
        return "—"
    if num < 1024:
        return f"{num} B"
    units = ["KB", "MB", "GB", "TB"]
    value = float(num)
    for unit in units:
        value /= 1024.0
        if value < 1024.0 or unit == units[-1]:
            if value >= 100:
                return f"{value:.0f} {unit}"
            if value >= 10:
                return f"{value:.1f} {unit}"
            return f"{value:.2f} {unit}"
    return f"{num} B"


def parse_size_hint(text: str) -> int | None:
    if not text:
        return None
    m = SIZE_HINT_RE.search(text)
    if not m:
        return None
    try:
        val = float(m.group(1))
    except ValueError:
        return None
    unit = m.group(2).upper()
    mult = {
        "B": 1,
        "K": 1024, "KB": 1000, "KIB": 1024,
        "M": 1024**2, "MB": 1000**2, "MIB": 1024**2,
        "G": 1024**3, "GB": 1000**3, "GIB": 1024**3,
        "T": 1024**4, "TB": 1000**4, "TIB": 1024**4,
        "P": 1024**5,
    }.get(unit)
    if not mult or val <= 0:
        return None
    return int(val * mult)


def detect_file_category(name: str, url: str) -> tuple[str | None, bool]:
    ext = get_extension(name) or get_extension(url)
    cat = FILE_EXTENSIONS.get(ext)
    if cat:
        return cat, (cat == "Checksum")
    lower = name.lower()
    if any(tok in lower for tok in ("checksums", "sha256sum", "sha512sum", "md5sum")):
        return "Checksum", True
    if cat is None and any(
        tok in url.lower() for tok in ("/releases/download/", "/download/")
    ):
        # Heuristic platform detection for extension-less release binaries
        if "win" in lower or "x64" in lower:
            return "Binary", False
    return None, False


def detect_media_category(name: str, url: str) -> str | None:
    ext = get_extension(name) or get_extension(url)
    if ext in MEDIA_EXTENSIONS:
        return MEDIA_EXTENSIONS[ext]
    lower = url.lower()
    if any(h in lower for h in ("images.unsplash.com", "pbs.twimg.com", "i.imgur.com")):
        return "Image"
    return None


def refine_platform(name: str, base_cat: str) -> str:
    if base_cat not in ("Archive", "Binary", "Disk Image"):
        return base_cat
    low = name.lower()
    if any(k in low for k in ("win64", "win32", "windows", "x86_64-pc-windows", "msvc")):
        return "Windows"
    if any(k in low for k in ("darwin", "macos", "osx", "apple-darwin", "universal-apple")):
        return "macOS"
    if any(k in low for k in ("linux", "x86_64-unknown-linux", "aarch64-linux")):
        return "Linux"
    if "android" in low:
        return "Android"
    return base_cat


def ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    return ctx


def make_request(url: str, method: str = "GET", headers: dict | None = None) -> urllib.request.Request:
    hdrs = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    if headers:
        hdrs.update(headers)
    return urllib.request.Request(url, headers=hdrs, method=method)


def fetch_bytes(url: str, headers: dict | None = None, limit: int = MAX_HTML_BYTES) -> tuple[bytes, dict, str]:
    req = make_request(url, "GET", headers)
    with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT, context=ssl_context()) as resp:
        final_url = resp.geturl()
        if not is_http_url(final_url):
            raise ValueError("Redirected to an unsupported URL scheme.")
        data = resp.read(limit)
        resp_headers = {k.lower(): v for k, v in resp.headers.items()}
        return data, resp_headers, final_url


def fetch_json(url: str, headers: dict | None = None):
    hdrs = {"Accept": "application/vnd.github+json, application/json"}
    if headers:
        hdrs.update(headers)
    data, _, _ = fetch_bytes(url, headers=hdrs, limit=8 * 1024 * 1024)
    return json.loads(data.decode("utf-8", errors="replace"))


def probe_remote_size(url: str) -> int | None:
    if not is_http_url(url):
        return None
    # Try HEAD first
    try:
        req = make_request(url, "HEAD")
        with urllib.request.urlopen(req, timeout=10, context=ssl_context()) as resp:
            if not is_http_url(resp.geturl()):
                return None
            cl = resp.headers.get("Content-Length")
            if cl and cl.isdigit():
                size = int(cl)
                if size > 0:
                    return size
    except Exception:
        pass
    # Fallback: GET Range bytes=0-0
    try:
        req = make_request(url, "GET", {"Range": "bytes=0-0"})
        with urllib.request.urlopen(req, timeout=10, context=ssl_context()) as resp:
            if not is_http_url(resp.geturl()):
                return None
            cr = resp.headers.get("Content-Range", "")
            m = re.search(r"/(\d+)\s*$", cr)
            if m:
                size = int(m.group(1))
                if size > 0:
                    return size
            cl = resp.headers.get("Content-Length")
            if cl and cl.isdigit():
                size = int(cl)
                if size > 1:
                    return size
    except Exception:
        pass
    return None


class PageLinkParser(HTMLParser):
    def __init__(self, base_url: str):
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.title = ""
        self._in_title = False
        self._in_a = False
        self._cur_a_href = ""
        self._cur_a_text: list[str] = []
        self.anchors: list[tuple[str, str]] = []
        self.media_refs: list[tuple[str, str, str]] = []  # (url, category_hint, label)
        self.raw_text_chunks: list[str] = []
        self._last_a_idx: int | None = None
        self.row_context_hints: dict[int, str] = {}

    def handle_starttag(self, tag: str, attrs_list: list[tuple[str, str | None]]):
        tag = tag.lower()
        attrs = {k.lower(): (v or "") for k, v in attrs_list}

        if tag == "base" and attrs.get("href"):
            candidate = urllib.parse.urljoin(self.base_url, attrs["href"].strip())
            if is_http_url(candidate):
                self.base_url = candidate
            return

        if tag == "title":
            self._in_title = True
            return

        if tag == "a":
            href = attrs.get("href", "").strip()
            if href and not href.startswith(("#", "javascript:", "mailto:", "tel:", "data:")):
                self._in_a = True
                self._cur_a_href = href
                self._cur_a_text = []
                title_attr = attrs.get("title", "").strip()
                if title_attr:
                    self._cur_a_text.append(title_attr)
            return

        if tag == "img":
            alt = attrs.get("alt", "").strip()
            for key in ("data-original", "data-full", "data-highres", "data-src", "data-lazy-src", "src"):
                val = attrs.get(key, "").strip()
                if val and not val.startswith("data:"):
                    self.media_refs.append((val, "Image", alt))
            srcset = attrs.get("srcset", "") or attrs.get("data-srcset", "")
            self._parse_srcset(srcset, "Image", alt)
            return

        if tag == "video":
            for key in ("src", "data-src"):
                val = attrs.get(key, "").strip()
                if val and not val.startswith("data:"):
                    self.media_refs.append((val, "Video", ""))
            poster = attrs.get("poster", "").strip()
            if poster and not poster.startswith("data:"):
                self.media_refs.append((poster, "Image", "Video poster"))
            return

        if tag == "audio":
            for key in ("src", "data-src"):
                val = attrs.get(key, "").strip()
                if val and not val.startswith("data:"):
                    self.media_refs.append((val, "Audio", ""))
            return

        if tag == "source":
            mtype = attrs.get("type", "").lower()
            hint = "Image"
            if mtype.startswith("video/"):
                hint = "Video"
            elif mtype.startswith("audio/"):
                hint = "Audio"
            src = attrs.get("src", "").strip() or attrs.get("data-src", "").strip()
            if src and not src.startswith("data:"):
                self.media_refs.append((src, hint, ""))
            srcset = attrs.get("srcset", "") or attrs.get("data-srcset", "")
            self._parse_srcset(srcset, hint, "")
            return

        if tag == "meta":
            prop = (attrs.get("property") or attrs.get("name") or "").lower()
            content = attrs.get("content", "").strip()
            if content and is_http_url(content):
                if prop in ("og:image", "og:image:url", "og:image:secure_url", "twitter:image", "twitter:image:src"):
                    self.media_refs.append((content, "Image", "Page preview"))
                elif prop in ("og:video", "og:video:url", "og:video:secure_url"):
                    self.media_refs.append((content, "Video", "Page video"))
                elif prop in ("og:audio", "og:audio:url", "og:audio:secure_url"):
                    self.media_refs.append((content, "Audio", "Page audio"))
            return

        style = attrs.get("style", "")
        if "url(" in style.lower():
            for m in CSS_URL_RE.finditer(style):
                u = m.group(1).strip()
                if u and not u.startswith("data:"):
                    self.media_refs.append((u, "Image", "Background"))

    def handle_endtag(self, tag: str):
        tag = tag.lower()
        if tag == "title":
            self._in_title = False
        elif tag == "a" and self._in_a:
            text = " ".join(self._cur_a_text).strip()
            self.anchors.append((self._cur_a_href, text))
            self._last_a_idx = len(self.anchors) - 1
            self._in_a = False
            self._cur_a_href = ""
            self._cur_a_text = []
        elif tag in ("tr", "li", "p", "br"):
            self._last_a_idx = None

    def handle_data(self, data: str):
        if self._in_title:
            self.title += data
        if self._in_a:
            self._cur_a_text.append(data.strip())
        elif self._last_a_idx is not None and data.strip():
            prev = self.row_context_hints.get(self._last_a_idx, "")
            if len(prev) < 120:
                self.row_context_hints[self._last_a_idx] = (prev + " " + data.strip()).strip()
        if "http://" in data or "https://" in data:
            self.raw_text_chunks.append(data)

    def _parse_srcset(self, srcset: str, hint: str, label: str):
        if not srcset:
            return
        best_url = ""
        best_score = -1.0
        for part in srcset.split(","):
            tokens = part.strip().split()
            if not tokens:
                continue
            u = tokens[0].strip()
            if not u or u.startswith("data:"):
                continue
            score = 0.0
            if len(tokens) > 1:
                desc = tokens[1].lower()
                try:
                    if desc.endswith("w"):
                        score = float(desc[:-1])
                    elif desc.endswith("x"):
                        score = float(desc[:-1]) * 1000.0
                except ValueError:
                    pass
            if score >= best_score:
                best_score = score
                best_url = u
        if best_url:
            self.media_refs.append((best_url, hint, label))


def scan_github(owner: str, repo: str, subpath: str, mode: str) -> tuple[dict, list[dict]]:
    repo_url = f"https://github.com/{owner}/{repo}"
    meta = {
        "title": f"{owner}/{repo}",
        "subtitle": repo_url,
        "source": "GitHub",
    }
    try:
        info = fetch_json(f"https://api.github.com/repos/{owner}/{repo}")
        meta["title"] = info.get("full_name") or f"{owner}/{repo}"
        desc = (info.get("description") or "").strip()
        if desc:
            meta["subtitle"] = desc
        default_branch = info.get("default_branch") or "main"
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise ValueError(f"GitHub repository {owner}/{repo} was not found or is private.")
        if exc.code == 403:
            raise ValueError("GitHub API rate limit reached. Wait a few minutes and try again.")
        default_branch = "main"
    except Exception:
        default_branch = "main"

    items: list[dict] = []
    seen: set[str] = set()

    if mode == "files":
        tag_match = re.match(r"^releases/tag/([^/?#]+)", subpath or "", re.IGNORECASE)
        if tag_match:
            tag = urllib.parse.quote(urllib.parse.unquote(tag_match.group(1)), safe="")
            releases = [fetch_json(f"https://api.github.com/repos/{owner}/{repo}/releases/tags/{tag}")]
        elif subpath and subpath.lower().startswith("releases/latest"):
            releases = [fetch_json(f"https://api.github.com/repos/{owner}/{repo}/releases/latest")]
        else:
            releases = fetch_json(f"https://api.github.com/repos/{owner}/{repo}/releases?per_page=10")

        for rel in releases if isinstance(releases, list) else []:
            rel_tag = rel.get("tag_name") or rel.get("name") or "Release"
            for asset in rel.get("assets") or []:
                dl_url = asset.get("browser_download_url", "")
                if not is_http_url(dl_url) or dl_url in seen:
                    continue
                seen.add(dl_url)
                name = asset.get("name") or filename_from_url(dl_url)
                cat, is_minor = detect_file_category(name, dl_url)
                if not cat:
                    cat = "Binary"
                cat = refine_platform(name, cat)
                items.append({
                    "name": name,
                    "url": dl_url,
                    "category": cat,
                    "size": asset.get("size") if isinstance(asset.get("size"), int) else None,
                    "source": rel_tag,
                    "minor": is_minor,
                    "checked": not is_minor,
                    "probed": isinstance(asset.get("size"), int) and asset.get("size", 0) > 0,
                })
            # Optional source archives
            for label, key in (("Source (.zip)", "zipball_url"), ("Source (.tar.gz)", "tarball_url")):
                surl = rel.get(key) or ""
                if is_http_url(surl) and surl not in seen:
                    seen.add(surl)
                    ext = ".zip" if "zip" in key else ".tar.gz"
                    items.append({
                        "name": f"{repo}-{rel_tag}-source{ext}",
                        "url": surl,
                        "category": "Source",
                        "size": None,
                        "source": rel_tag,
                        "minor": True,
                        "checked": False,
                        "probed": False,
                    })
            if len(items) >= MAX_ITEMS:
                break
        if not items:
            # Fallback to default branch source archive
            zip_url = f"https://github.com/{owner}/{repo}/archive/refs/heads/{default_branch}.zip"
            items.append({
                "name": f"{repo}-{default_branch}.zip",
                "url": zip_url,
                "category": "Source",
                "size": None,
                "source": f"Branch: {default_branch}",
                "minor": False,
                "checked": True,
                "probed": False,
            })
        return meta, items

    # Media mode: inspect README and release body media
    raw_base = f"https://raw.githubusercontent.com/{owner}/{repo}/{default_branch}/"
    try:
        readme_data = fetch_json(f"https://api.github.com/repos/{owner}/{repo}/readme")
        if isinstance(readme_data, dict) and readme_data.get("content"):
            md = base64.b64decode(readme_data["content"]).decode("utf-8", errors="replace")
            # Markdown images ![alt](url)
            for m in re.finditer(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", md):
                alt, ref = m.group(1).strip(), m.group(2).strip()
                resolved = urllib.parse.urljoin(raw_base, ref)
                if "github.com/" in resolved and "/blob/" in resolved:
                    resolved = resolved.replace("https://github.com/", "https://raw.githubusercontent.com/").replace("/blob/", "/")
                if is_http_url(resolved) and resolved not in seen:
                    seen.add(resolved)
                    name = filename_from_url(resolved, alt or "image")
                    cat = detect_media_category(name, resolved) or "Image"
                    items.append({
                        "name": name,
                        "url": resolved,
                        "category": cat,
                        "size": None,
                        "source": "README",
                        "minor": False,
                        "checked": True,
                        "probed": False,
                    })
            # HTML img/video/audio inside README
            parser = PageLinkParser(raw_base)
            parser.feed(md)
            for ref, hint, label in parser.media_refs:
                resolved = urllib.parse.urljoin(raw_base, ref)
                if "github.com/" in resolved and "/blob/" in resolved:
                    resolved = resolved.replace("https://github.com/", "https://raw.githubusercontent.com/").replace("/blob/", "/")
                if is_http_url(resolved) and resolved not in seen:
                    seen.add(resolved)
                    name = filename_from_url(resolved, label or "media")
                    cat = detect_media_category(name, resolved) or hint
                    items.append({
                        "name": name,
                        "url": resolved,
                        "category": cat,
                        "size": None,
                        "source": "README",
                        "minor": False,
                        "checked": True,
                        "probed": False,
                    })
    except Exception:
        pass

    return meta, items


def scan_gitlab(project_path: str, tag: str | None, mode: str) -> tuple[dict, list[dict]]:
    encoded = urllib.parse.quote(project_path.strip("/"), safe="")
    meta = {"title": project_path.strip("/"), "subtitle": f"https://gitlab.com/{project_path.strip('/')}", "source": "GitLab"}
    if mode != "files":
        return scan_webpage(f"https://gitlab.com/{project_path.strip('/')}", mode)

    api = f"https://gitlab.com/api/v4/projects/{encoded}/releases"
    if tag:
        api += f"/{urllib.parse.quote(urllib.parse.unquote(tag), safe='')}"
    data = fetch_json(api)
    releases = [data] if isinstance(data, dict) else (data if isinstance(data, list) else [])
    items: list[dict] = []
    seen: set[str] = set()
    for rel in releases[:12]:
        rel_tag = rel.get("tag_name") or rel.get("name") or "Release"
        assets = rel.get("assets") or {}
        for link in assets.get("links") or []:
            u = link.get("direct_asset_url") or link.get("url") or ""
            if not is_http_url(u) or u in seen:
                continue
            seen.add(u)
            name = link.get("name") or filename_from_url(u)
            cat, is_minor = detect_file_category(name, u)
            cat = refine_platform(name, cat or "Binary")
            items.append({
                "name": name,
                "url": u,
                "category": cat,
                "size": None,
                "source": rel_tag,
                "minor": is_minor,
                "checked": not is_minor,
                "probed": False,
            })
        for src in assets.get("sources") or []:
            u = src.get("url") or ""
            if not is_http_url(u) or u in seen:
                continue
            seen.add(u)
            fmt = src.get("format") or "zip"
            items.append({
                "name": f"{project_path.split('/')[-1]}-{rel_tag}-source.{fmt}",
                "url": u,
                "category": "Source",
                "size": None,
                "source": rel_tag,
                "minor": True,
                "checked": False,
                "probed": False,
            })
    return meta, items


def scan_webpage(url: str, mode: str) -> tuple[dict, list[dict]]:
    # Check headers first via GET so we also handle direct files/media cleanly
    req = make_request(url, "GET", {"Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"})
    with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT, context=ssl_context()) as resp:
        final_url = resp.geturl()
        if not is_http_url(final_url):
            raise ValueError("Redirected to an unsupported URL scheme.")
        raw_ctype = resp.headers.get("Content-Type") or ""
        ctype = raw_ctype.split(";")[0].strip().lower()
        cl = resp.headers.get("Content-Length")
        known_size = int(cl) if (cl and cl.isdigit()) else None

        # Direct non-HTML file or media link
        is_html = ctype in ("text/html", "application/xhtml+xml", "")
        if not is_html and ctype != "text/plain":
            name = filename_from_url(final_url, "download")
            ext = CONTENT_TYPE_EXT.get(ctype, "")
            if ext and not os.path.splitext(name)[1]:
                name += ext
            if mode == "media":
                cat = detect_media_category(name, final_url) or (
                    "Image" if ctype.startswith("image/") else
                    "Video" if ctype.startswith("video/") else
                    "Audio" if ctype.startswith("audio/") else "File"
                )
            else:
                cat, _ = detect_file_category(name, final_url)
                cat = refine_platform(name, cat or "File")
            return (
                {"title": name, "subtitle": final_url, "source": "Direct link"},
                [{
                    "name": name,
                    "url": final_url,
                    "category": cat,
                    "size": known_size,
                    "source": ctype or "Direct",
                    "minor": False,
                    "checked": True,
                    "probed": known_size is not None,
                }],
            )

        raw = resp.read(MAX_HTML_BYTES)

    # Detect charset
    charset = "utf-8"
    if "charset=" in raw_ctype.lower():
        charset = raw_ctype.split("charset=")[-1].split(";")[0].strip() or "utf-8"
    try:
        doc = raw.decode(charset, errors="replace")
    except LookupError:
        doc = raw.decode("utf-8", errors="replace")

    parser = PageLinkParser(final_url)
    parser.feed(doc)
    page_title = html.unescape(re.sub(r"\s+", " ", parser.title)).strip() or urllib.parse.urlparse(final_url).netloc
    meta = {
        "title": page_title[:120],
        "subtitle": final_url,
        "source": urllib.parse.urlparse(final_url).netloc,
    }

    items: list[dict] = []
    seen: set[str] = set()

    def add_item(u: str, name: str, cat: str, size: int | None, source: str, minor: bool = False):
        if len(items) >= MAX_ITEMS:
            return
        full = urllib.parse.urljoin(parser.base_url, u.strip())
        # Strip fragment
        full = urllib.parse.urldefrag(full)[0]
        if not is_http_url(full) or full in seen:
            return
        seen.add(full)
        items.append({
            "name": name or filename_from_url(full),
            "url": full,
            "category": cat,
            "size": size,
            "source": source,
            "minor": minor,
            "checked": not minor,
            "probed": False,
        })

    if mode == "files":
        for idx, (href, label) in enumerate(parser.anchors):
            full = urllib.parse.urljoin(parser.base_url, href)
            name = filename_from_url(full, label or "file")
            cat, is_minor = detect_file_category(name, full)
            if not cat:
                cat, is_minor = detect_file_category(label, full)
            if not cat:
                continue
            cat = refine_platform(name, cat)
            ctx = (label + " " + parser.row_context_hints.get(idx, "")).strip()
            size_hint = parse_size_hint(ctx)
            add_item(full, name, cat, size_hint, "Page link", minor=is_minor)

        for chunk in parser.raw_text_chunks:
            for m in RAW_URL_RE.finditer(chunk):
                u = m.group(0).rstrip(".,;:")
                name = filename_from_url(u)
                cat, is_minor = detect_file_category(name, u)
                if cat:
                    add_item(u, name, refine_platform(name, cat), None, "Text link", minor=is_minor)
    else:
        for ref, hint, label in parser.media_refs:
            full = urllib.parse.urljoin(parser.base_url, ref)
            name = filename_from_url(full, label or "media")
            cat = detect_media_category(name, full) or hint
            add_item(full, name, cat, None, label or "Media tag", minor=False)

        for href, label in parser.anchors:
            full = urllib.parse.urljoin(parser.base_url, href)
            name = filename_from_url(full, label or "media")
            cat = detect_media_category(name, full)
            if cat:
                add_item(full, name, cat, None, "Direct link", minor=False)

        for chunk in parser.raw_text_chunks:
            for m in RAW_URL_RE.finditer(chunk):
                u = m.group(0).rstrip(".,;:")
                name = filename_from_url(u)
                cat = detect_media_category(name, u)
                if cat:
                    add_item(u, name, cat, None, "Text link", minor=False)

    return meta, items


def scan_url(raw_url: str, mode: str) -> tuple[dict, list[dict]]:
    url = normalize_input_url(raw_url)
    gh = GH_REPO_RE.match(url)
    if gh:
        owner, repo, sub = gh.group(1), gh.group(2), gh.group(3) or ""
        if repo.endswith(".git"):
            repo = repo[:-4]
        return scan_github(owner, repo, sub, mode)

    gl = GL_REPO_RE.match(url)
    if gl and "/-/releases" in url.lower():
        return scan_gitlab(gl.group(1), gl.group(2), mode)

    return scan_webpage(url, mode)


class FetchApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("980x700")
        self.root.minsize(760, 560)
        self.root.configure(bg=BG)

        self._load_icon()
        self._img_unchecked, self._img_checked = self._make_checkbox_images(20)
        self._configure_styles()

        self.mode = tk.StringVar(value="files")
        self.url_var = tk.StringVar()
        self.search_var = tk.StringVar()
        self.category_var = tk.StringVar(value="All")
        self.sort_var = tk.StringVar(value="Recommended")
        self.show_minor_var = tk.BooleanVar(value=False)
        self.dest_var = tk.StringVar(value=str(self._default_download_dir()))
        self.status_var = tk.StringVar(value="Paste a link above and press Fetch.")
        self.summary_var = tk.StringVar(value="")

        self.all_items: list[dict] = []
        self.visible_ids: list[int] = []
        self.item_by_id: dict[int, dict] = {}
        self.next_id = 1
        self.scan_token = 0

        self.ui_queue: queue.Queue = queue.Queue()
        self.stop_event = threading.Event()
        self.is_downloading = False
        self.sort_size_asc = False
        self.sort_name_asc = True

        self._build_ui()
        self._bind_events()
        self._update_mode_ui()
        self.root.after(70, self._drain_queue)

    def _default_download_dir(self) -> Path:
        return Path.home() / "Downloads" / "gbps Fetch"

    def _make_checkbox_images(self, size: int = 20) -> tuple[tk.PhotoImage, tk.PhotoImage]:
        """Draw crisp high-contrast checkbox icons using pure Tkinter PhotoImage."""
        def make_box(checked: bool) -> tk.PhotoImage:
            img = tk.PhotoImage(width=size, height=size)
            border = DEEP if checked else "#64748b"
            fill = DEEP if checked else "#ffffff"
            corner_mask = {(0, 0), (0, size - 1), (size - 1, 0), (size - 1, size - 1)}
            rows = []
            for y in range(size):
                row = []
                for x in range(size):
                    if (x, y) in corner_mask:
                        row.append(SURFACE)
                    elif x < 2 or x >= size - 2 or y < 2 or y >= size - 2:
                        row.append(border)
                    else:
                        row.append(fill)
                rows.append("{" + " ".join(row) + "}")
            img.put(" ".join(rows))
            if checked:
                # Draw a crisp 2px-thick white checkmark
                pts = [
                    (5, 10), (6, 11), (7, 12), (8, 13), (9, 14),
                    (10, 13), (11, 12), (12, 10), (13, 8), (14, 6), (15, 5),
                ]
                for px, py in pts:
                    for dy in (0, 1):
                        for dx in (0, 1):
                            xx, yy = px + dx - 1, py + dy
                            if 3 <= xx <= size - 4 and 3 <= yy <= size - 4:
                                img.put("#ffffff", (xx, yy))
            return img

        return make_box(False), make_box(True)

    def _load_icon(self):
        script_dir = Path(__file__).resolve().parent
        for name in ("gbpsfetch.ico", "gbpsid.ico"):
            p = script_dir / name
            if p.exists():
                try:
                    self.root.iconbitmap(str(p))
                    return
                except Exception:
                    pass

    def _configure_styles(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(".", font=("Segoe UI", 10), background=BG, foreground=TEXT)
        style.configure("TFrame", background=BG)
        style.configure("Surface.TFrame", background=SURFACE)
        style.configure("TLabel", background=BG, foreground=TEXT)
        style.configure("Muted.TLabel", background=BG, foreground=MUTED, font=("Segoe UI", 9))
        style.configure("Surface.TLabel", background=SURFACE, foreground=TEXT)
        style.configure("SurfaceMuted.TLabel", background=SURFACE, foreground=MUTED, font=("Segoe UI", 9))

        style.configure(
            "Primary.TButton",
            background=AMBER,
            foreground="#2a1800",
            font=("Segoe UI", 10, "bold"),
            padding=(14, 7),
            borderwidth=0,
        )
        style.map(
            "Primary.TButton",
            background=[("active", "#ffb64c"), ("disabled", "#e0d2bc")],
            foreground=[("disabled", "#7b7060")],
        )

        style.configure(
            "ModeOn.TButton",
            background=DEEP,
            foreground="#ffffff",
            font=("Segoe UI", 9, "bold"),
            padding=(14, 5),
            borderwidth=0,
        )
        style.map("ModeOn.TButton", background=[("active", "#14524f")])

        style.configure(
            "ModeOff.TButton",
            background=SURFACE,
            foreground=MUTED,
            font=("Segoe UI", 9),
            padding=(14, 5),
            borderwidth=1,
        )
        style.map("ModeOff.TButton", background=[("active", "#e9eff2")])

        style.configure(
            "Ghost.TButton",
            background=SURFACE,
            foreground=TEXT,
            font=("Segoe UI", 9),
            padding=(10, 5),
            borderwidth=1,
        )
        style.map("Ghost.TButton", background=[("active", "#e9eff2")])

        style.configure(
            "Treeview",
            background=SURFACE,
            fieldbackground=SURFACE,
            foreground=TEXT,
            rowheight=36,
            borderwidth=0,
            font=("Segoe UI", 10),
        )
        style.configure(
            "Treeview.Heading",
            background="#edf2f4",
            foreground=TEXT,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padding=(6, 7),
        )
        style.map("Treeview", background=[("selected", AMBER_SOFT)], foreground=[("selected", TEXT)])
        # Remove the default tree expand/collapse arrow so #0 displays only the centered checkbox
        try:
            style.layout(
                "Fetch.Treeview.Item",
                [
                    (
                        "Treeitem.padding",
                        {
                            "sticky": "nswe",
                            "children": [
                                ("Treeitem.image", {"side": "left", "sticky": ""}),
                                ("Treeitem.text", {"side": "left", "sticky": ""}),
                            ],
                        },
                    )
                ],
            )
            style.configure(
                "Fetch.Treeview",
                background=SURFACE,
                fieldbackground=SURFACE,
                foreground=TEXT,
                rowheight=36,
                borderwidth=0,
                font=("Segoe UI", 10),
                indent=0,
            )
            style.map("Fetch.Treeview", background=[("selected", AMBER_SOFT)], foreground=[("selected", TEXT)])
        except tk.TclError:
            pass
        style.configure("Horizontal.TProgressbar", troughcolor="#e2e9ec", background=AMBER, thickness=8)

    def _build_ui(self):
        # Top bar (pack first)
        top = tk.Frame(self.root, bg=SURFACE, highlightthickness=1, highlightbackground=EDGE)
        top.pack(side="top", fill="x")

        top_inner = tk.Frame(top, bg=SURFACE, padx=18, pady=12)
        top_inner.pack(fill="x")

        tk.Label(
            top_inner, text="gbps Fetch", font=("Segoe UI", 16, "bold"), bg=SURFACE, fg=DEEP
        ).pack(side="left")

        mode_box = tk.Frame(top_inner, bg=SURFACE)
        mode_box.pack(side="left", padx=20)
        self.files_btn = ttk.Button(mode_box, text="Files", command=lambda: self.set_mode("files"))
        self.files_btn.pack(side="left", padx=(0, 4))
        self.media_btn = ttk.Button(mode_box, text="Media", command=lambda: self.set_mode("media"))
        self.media_btn.pack(side="left")

        ttk.Button(top_inner, text="About", style="Ghost.TButton", command=self.show_about).pack(side="right")

        # Bottom download panel MUST be packed BEFORE the expanding body frame
        # so Tkinter always keeps the Save/Download bar visible at any window size.
        dl_card = tk.Frame(self.root, bg=SURFACE, highlightthickness=1, highlightbackground=EDGE)
        dl_card.pack(side="bottom", fill="x")
        dl_inner = tk.Frame(dl_card, bg=SURFACE, padx=18, pady=12)
        dl_inner.pack(fill="x")

        dest_row = tk.Frame(dl_inner, bg=SURFACE)
        dest_row.pack(fill="x", pady=(0, 8))
        # Pack action buttons FIRST so they never get clipped on narrow windows or high DPI
        self.stop_btn = ttk.Button(dest_row, text="Stop", style="Ghost.TButton", command=self.stop_download, state="disabled")
        self.stop_btn.pack(side="right", padx=(6, 0))
        self.dl_btn = ttk.Button(dest_row, text="Download selected (0)", style="Primary.TButton", command=self.start_download)
        self.dl_btn.pack(side="right", padx=(12, 0))

        ttk.Label(dest_row, text="Save to:", style="SurfaceMuted.TLabel").pack(side="left", padx=(0, 6))
        self.open_folder_btn = ttk.Button(dest_row, text="Open folder", style="Ghost.TButton", command=self.open_download_folder)
        self.open_folder_btn.pack(side="right", padx=(6, 0))
        ttk.Button(dest_row, text="Browse...", style="Ghost.TButton", command=self.choose_folder).pack(side="right", padx=(6, 0))
        self.dest_entry = ttk.Entry(dest_row, textvariable=self.dest_var)
        self.dest_entry.pack(side="left", fill="x", expand=True, ipady=3)

        prog_row = tk.Frame(dl_inner, bg=SURFACE)
        prog_row.pack(fill="x")
        self.progress = ttk.Progressbar(prog_row, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(0, 4))
        self.status_lbl = ttk.Label(prog_row, textvariable=self.status_var, style="SurfaceMuted.TLabel")
        self.status_lbl.pack(anchor="w")

        # Main container (fills remaining space between top bar and bottom download panel)
        body = ttk.Frame(self.root, padding=(18, 12, 18, 8))
        body.pack(side="top", fill="both", expand=True)

        self.lead_lbl = ttk.Label(
            body,
            text="Paste any website, directory listing, GitHub repo, or GitLab release link to find downloadable files.",
            style="Muted.TLabel",
        )
        self.lead_lbl.pack(anchor="w", pady=(0, 8))

        # URL row
        url_row = ttk.Frame(body)
        url_row.pack(fill="x", pady=(0, 6))

        self.url_entry = ttk.Entry(url_row, textvariable=self.url_var, font=("Segoe UI", 11))
        self.url_entry.pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 8))
        self.url_entry.focus_set()

        ttk.Button(url_row, text="Paste", style="Ghost.TButton", command=self.paste_url).pack(side="left", padx=(0, 6))
        self.scan_btn = ttk.Button(url_row, text="Fetch files", style="Primary.TButton", command=self.start_scan)
        self.scan_btn.pack(side="left")

        # Examples strip
        self.examples_frame = ttk.Frame(body)
        self.examples_frame.pack(fill="x", pady=(0, 10))

        # Filter / sort toolbar
        toolbar = ttk.Frame(body)
        toolbar.pack(fill="x", pady=(0, 8))

        ttk.Label(toolbar, text="Search:", style="Muted.TLabel").pack(side="left", padx=(0, 4))
        self.search_entry = ttk.Entry(toolbar, textvariable=self.search_var, width=22)
        self.search_entry.pack(side="left", padx=(0, 12), ipady=2)

        ttk.Label(toolbar, text="Type:", style="Muted.TLabel").pack(side="left", padx=(0, 4))
        self.cat_combo = ttk.Combobox(toolbar, textvariable=self.category_var, state="readonly", width=13)
        self.cat_combo.pack(side="left", padx=(0, 12))

        ttk.Label(toolbar, text="Sort:", style="Muted.TLabel").pack(side="left", padx=(0, 4))
        self.sort_combo = ttk.Combobox(
            toolbar,
            textvariable=self.sort_var,
            state="readonly",
            width=16,
            values=("Recommended", "Largest first", "Smallest first", "Name A-Z", "Name Z-A"),
        )
        self.sort_combo.pack(side="left", padx=(0, 12))

        self.minor_chk = ttk.Checkbutton(
            toolbar,
            text="Checksums & source",
            variable=self.show_minor_var,
            command=self.refresh_table,
        )
        self.minor_chk.pack(side="left", padx=(0, 10))

        self.summary_lbl = ttk.Label(toolbar, textvariable=self.summary_var, style="Muted.TLabel")
        self.summary_lbl.pack(side="right")

        # Selection utility bar (pack bottom inside body before expanding table)
        sel_bar = ttk.Frame(body)
        sel_bar.pack(side="bottom", fill="x", pady=(8, 0))
        ttk.Button(sel_bar, text="Select all", style="Ghost.TButton", command=lambda: self.set_visible_checked(True)).pack(side="left", padx=(0, 6))
        ttk.Button(sel_bar, text="Clear", style="Ghost.TButton", command=lambda: self.set_visible_checked(False)).pack(side="left", padx=(0, 6))
        ttk.Button(sel_bar, text="Copy links", style="Ghost.TButton", command=self.copy_links).pack(side="left", padx=(0, 6))
        ttk.Button(sel_bar, text="Export .txt", style="Ghost.TButton", command=self.export_txt).pack(side="left")
        ttk.Label(sel_bar, text="Click checkbox or press Space to select  ·  Double-click to open link", style="Muted.TLabel").pack(side="right")

        # Results card (fills remaining space inside body)
        table_card = tk.Frame(body, bg=SURFACE, highlightthickness=1, highlightbackground=EDGE)
        table_card.pack(side="top", fill="both", expand=True)

        cols = ("name", "cat", "size", "source")
        self.tree = ttk.Treeview(
            table_card,
            columns=cols,
            show="tree headings",
            selectmode="extended",
            style="Fetch.Treeview",
        )
        self.tree.heading("#0", text="", image=self._img_unchecked, command=self.toggle_all_visible)
        self.tree.heading("name", text="File name", command=self.toggle_name_sort)
        self.tree.heading("cat", text="Type")
        self.tree.heading("size", text="Size", command=self.toggle_size_sort)
        self.tree.heading("source", text="Release / Source")

        self.tree.column("#0", width=52, minwidth=48, anchor="center", stretch=False)
        self.tree.column("name", width=440, minwidth=220, anchor="w", stretch=True)
        self.tree.column("cat", width=110, minwidth=80, anchor="w", stretch=False)
        self.tree.column("size", width=105, minwidth=80, anchor="e", stretch=False)
        self.tree.column("source", width=180, minwidth=110, anchor="w", stretch=False)

        vsb = ttk.Scrollbar(table_card, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        # Right-click menu
        self.ctx_menu = tk.Menu(self.root, tearoff=0)
        self.ctx_menu.add_command(label="Toggle check", command=self._ctx_toggle)
        self.ctx_menu.add_command(label="Open link in browser", command=self._ctx_open)
        self.ctx_menu.add_command(label="Copy link", command=self._ctx_copy)

    def _bind_events(self):
        self.url_entry.bind("<Return>", lambda _e: self.start_scan())
        self.search_var.trace_add("write", lambda *_: self.refresh_table())
        self.cat_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh_table())
        self.sort_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh_table())
        self.tree.bind("<Button-1>", self._on_tree_click)
        self.tree.bind("<Double-1>", self._on_tree_double_click)
        self.tree.bind("<space>", self._on_tree_space)
        self.tree.bind("<Button-3>", self._on_tree_right_click)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _rebuild_examples(self):
        for w in self.examples_frame.winfo_children():
            w.destroy()
        ttk.Label(self.examples_frame, text="Try:", style="Muted.TLabel").pack(side="left", padx=(0, 6))
        if self.mode.get() == "files":
            examples = [
                ("Godot", "https://github.com/godotengine/godot"),
                ("OBS Studio", "https://github.com/obsproject/obs-studio"),
                ("GitHub CLI", "https://github.com/cli/cli"),
                ("Node.js", "https://github.com/nodejs/node"),
            ]
        else:
            examples = [
                ("Tailwind CSS", "https://github.com/tailwindlabs/tailwindcss"),
                ("Wikimedia", "https://commons.wikimedia.org/wiki/Main_Page"),
                ("Godot README", "https://github.com/godotengine/godot"),
            ]
        for label, url in examples:
            btn = ttk.Button(
                self.examples_frame,
                text=label,
                style="Ghost.TButton",
                command=lambda u=url: self._use_example(u),
            )
            btn.pack(side="left", padx=(0, 6))

    def _use_example(self, url: str):
        self.url_var.set(url)
        self.start_scan()

    def set_mode(self, mode: str):
        if self.mode.get() == mode:
            return
        self.mode.set(mode)
        self._update_mode_ui()
        if self.url_var.get().strip():
            self.start_scan()

    def _update_mode_ui(self):
        is_files = self.mode.get() == "files"
        self.files_btn.configure(style="ModeOn.TButton" if is_files else "ModeOff.TButton")
        self.media_btn.configure(style="ModeOff.TButton" if is_files else "ModeOn.TButton")
        self.scan_btn.configure(text="Fetch files" if is_files else "Fetch media")
        if is_files:
            self.lead_lbl.configure(
                text="Paste any website, directory listing, GitHub repo, or GitLab release link to find downloadable files."
            )
            self.minor_chk.pack(side="left", padx=(0, 10))
            cats = ("All", "Windows", "macOS", "Linux", "Android", "iOS", "Archive", "Disk Image", "Package", "Binary", "Checksum", "Source")
        else:
            self.lead_lbl.configure(
                text="Paste any webpage or GitHub repo link to find images, videos, and audio files ready to save."
            )
            self.minor_chk.pack_forget()
            cats = ("All", "Image", "Video", "Audio", "Vector")
        self.cat_combo.configure(values=cats)
        if self.category_var.get() not in cats:
            self.category_var.set("All")
        self._rebuild_examples()

    def paste_url(self):
        try:
            clip = self.root.clipboard_get().strip()
        except tk.TclError:
            clip = ""
        if clip:
            self.url_var.set(clip)
            self.url_entry.icursor("end")

    def choose_folder(self):
        chosen = filedialog.askdirectory(initialdir=self.dest_var.get() or str(Path.home() / "Downloads"))
        if chosen:
            self.dest_var.set(chosen)

    def open_download_folder(self):
        folder = Path(self.dest_var.get().strip() or self._default_download_dir())
        folder.mkdir(parents=True, exist_ok=True)
        try:
            if sys.platform.startswith("win"):
                os.startfile(str(folder))  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(folder)])
            else:
                subprocess.Popen(["xdg-open", str(folder)])
        except Exception as exc:
            messagebox.showerror(APP_NAME, f"Could not open folder:\n{exc}")

    def start_scan(self):
        raw = self.url_var.get().strip()
        try:
            norm = normalize_input_url(raw)
        except ValueError as exc:
            messagebox.showwarning(APP_NAME, str(exc))
            return

        self.scan_token += 1
        token = self.scan_token
        mode = self.mode.get()
        self.all_items = []
        self.item_by_id = {}
        self.visible_ids = []
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        self.summary_var.set("")
        self.status_var.set(f"Scanning {norm} ...")
        self.scan_btn.configure(state="disabled")
        self.progress.configure(mode="indeterminate")
        self.progress.start(12)
        self._update_dl_button()

        threading.Thread(target=self._scan_worker, args=(token, norm, mode), daemon=True).start()

    def _scan_worker(self, token: int, url: str, mode: str):
        try:
            meta, items = scan_url(url, mode)
            self.ui_queue.put(("scan_ok", token, meta, items, mode))
            # Probe missing sizes in parallel
            to_probe = [idx for idx, it in enumerate(items) if not it.get("size") and not it.get("probed")]
            if to_probe and token == self.scan_token:
                done = 0
                total = len(to_probe)
                with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_PROBE_WORKERS) as pool:
                    future_map = {pool.submit(probe_remote_size, items[i]["url"]): i for i in to_probe}
                    for fut in concurrent.futures.as_completed(future_map):
                        if token != self.scan_token:
                            return
                        idx = future_map[fut]
                        size = None
                        try:
                            size = fut.result()
                        except Exception:
                            size = None
                        done += 1
                        self.ui_queue.put(("probe", token, items[idx]["url"], size, done, total))
            self.ui_queue.put(("probe_done", token))
        except urllib.error.HTTPError as exc:
            self.ui_queue.put(("scan_err", token, f"The site returned HTTP {exc.code} ({exc.reason})."))
        except urllib.error.URLError as exc:
            self.ui_queue.put(("scan_err", token, f"Could not reach that site: {exc.reason}"))
        except Exception as exc:
            self.ui_queue.put(("scan_err", token, str(exc)))

    def _drain_queue(self):
        try:
            while True:
                msg = self.ui_queue.get_nowait()
                kind = msg[0]
                if kind == "scan_ok":
                    _, token, meta, items, mode = msg
                    if token != self.scan_token:
                        continue
                    self.progress.stop()
                    self.progress.configure(mode="determinate", value=0)
                    self.scan_btn.configure(state="normal")
                    self.all_items = []
                    self.item_by_id = {}
                    for raw_item in items:
                        iid = self.next_id
                        self.next_id += 1
                        raw_item["id"] = iid
                        self.all_items.append(raw_item)
                        self.item_by_id[iid] = raw_item
                    self.refresh_table()
                    if not items:
                        what = "installable files" if mode == "files" else "media items"
                        self.status_var.set(f"No {what} found on {meta.get('title', 'that page')}.")
                    else:
                        self.status_var.set(f"Loaded {len(items)} items from {meta.get('title', 'page')}. Checking sizes...")
                elif kind == "probe":
                    _, token, url, size, done, total = msg
                    if token != self.scan_token:
                        continue
                    if size:
                        for it in self.all_items:
                            if it["url"] == url:
                                it["size"] = size
                                it["probed"] = True
                                iid_str = str(it["id"])
                                if self.tree.exists(iid_str):
                                    self.tree.set(iid_str, "size", format_bytes(size))
                                break
                    self._update_summary()
                    self.status_var.set(f"Checking sizes ({done}/{total})...")
                elif kind == "probe_done":
                    _, token = msg
                    if token != self.scan_token:
                        continue
                    if self.sort_var.get() in ("Largest first", "Smallest first"):
                        self.refresh_table()
                    self._update_summary()
                    if self.all_items and not self.is_downloading:
                        self.status_var.set(f"Ready — {len(self.all_items)} items found.")
                elif kind == "scan_err":
                    _, token, err = msg
                    if token != self.scan_token:
                        continue
                    self.progress.stop()
                    self.progress.configure(mode="determinate", value=0)
                    self.scan_btn.configure(state="normal")
                    self.status_var.set(f"Error: {err}")
                    messagebox.showerror(APP_NAME, err)
                elif kind == "dl_progress":
                    _, text, pct = msg
                    self.status_var.set(text)
                    self.progress.configure(mode="determinate", value=pct)
                elif kind == "dl_done":
                    _, ok_count, failed, folder, cancelled = msg
                    self.is_downloading = False
                    self.dl_btn.configure(state="normal")
                    self.stop_btn.configure(state="disabled")
                    self.progress.configure(mode="determinate", value=100 if ok_count and not cancelled else 0)
                    if cancelled:
                        self.status_var.set(f"Stopped. Saved {ok_count} file(s) to {folder}.")
                    elif failed:
                        self.status_var.set(f"Saved {ok_count} file(s). {len(failed)} failed.")
                        sample = "\n".join(f"- {name}: {reason}" for name, reason in failed[:8])
                        more = f"\n...and {len(failed) - 8} more." if len(failed) > 8 else ""
                        messagebox.showwarning(APP_NAME, f"Saved {ok_count} file(s) to:\n{folder}\n\nFailed ({len(failed)}):\n{sample}{more}")
                    else:
                        self.status_var.set(f"Done! Saved {ok_count} file(s) to {folder}.")
                        if messagebox.askyesno(APP_NAME, f"Downloaded {ok_count} file(s) to:\n{folder}\n\nOpen folder?"):
                            self.open_download_folder()
                    self._update_dl_button()
        except queue.Empty:
            pass
        self.root.after(70, self._drain_queue)

    def _filtered_items(self) -> list[dict]:
        q = self.search_var.get().strip().lower()
        cat = self.category_var.get()
        show_minor = self.show_minor_var.get()
        is_files = self.mode.get() == "files"

        out = []
        for it in self.all_items:
            if is_files and it.get("minor") and not show_minor:
                continue
            if cat and cat != "All" and it.get("category") != cat:
                continue
            if q:
                hay = f"{it.get('name','')} {it.get('category','')} {it.get('source','')} {it.get('url','')}".lower()
                if q not in hay:
                    continue
            out.append(it)

        sort_key = self.sort_var.get()
        if sort_key == "Largest first":
            out.sort(key=lambda x: (x.get("size") is None, -(x.get("size") or 0), x.get("name", "").lower()))
        elif sort_key == "Smallest first":
            out.sort(key=lambda x: (x.get("size") is None, (x.get("size") or 0), x.get("name", "").lower()))
        elif sort_key == "Name A-Z":
            out.sort(key=lambda x: x.get("name", "").lower())
        elif sort_key == "Name Z-A":
            out.sort(key=lambda x: x.get("name", "").lower(), reverse=True)
        return out

    def refresh_table(self):
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        items = self._filtered_items()
        self.visible_ids = [it["id"] for it in items]
        for it in items:
            img = self._img_checked if it.get("checked") else self._img_unchecked
            self.tree.insert(
                "",
                "end",
                iid=str(it["id"]),
                text="",
                image=img,
                values=(it["name"], it["category"], format_bytes(it.get("size")), it.get("source", "")),
            )
        self._update_summary()
        self._update_dl_button()

    def _update_summary(self):
        total = len(self.visible_ids)
        total_bytes = sum(self.item_by_id[i].get("size") or 0 for i in self.visible_ids)
        if total == 0:
            self.summary_var.set("")
            return
        if total_bytes > 0:
            self.summary_var.set(f"{total} shown · {format_bytes(total_bytes)}")
        else:
            self.summary_var.set(f"{total} shown")

    def _checked_items(self) -> list[dict]:
        return [self.item_by_id[i] for i in self.visible_ids if self.item_by_id[i].get("checked")]

    def _update_dl_button(self):
        count = len(self._checked_items())
        self.dl_btn.configure(text=f"Download selected ({count})")
        all_checked = bool(self.visible_ids) and count == len(self.visible_ids)
        self.tree.heading("#0", image=self._img_checked if all_checked else self._img_unchecked)

    def toggle_size_sort(self):
        self.sort_size_asc = not self.sort_size_asc
        self.sort_var.set("Smallest first" if self.sort_size_asc else "Largest first")
        self.refresh_table()

    def toggle_name_sort(self):
        self.sort_name_asc = not self.sort_name_asc
        self.sort_var.set("Name A-Z" if self.sort_name_asc else "Name Z-A")
        self.refresh_table()

    def toggle_all_visible(self):
        if not self.visible_ids:
            return
        all_checked = all(self.item_by_id[i].get("checked") for i in self.visible_ids)
        self.set_visible_checked(not all_checked)

    def set_visible_checked(self, state: bool):
        img = self._img_checked if state else self._img_unchecked
        for i in self.visible_ids:
            self.item_by_id[i]["checked"] = state
            iid_str = str(i)
            if self.tree.exists(iid_str):
                self.tree.item(iid_str, image=img)
        self._update_dl_button()

    def _toggle_item(self, iid_str: str):
        try:
            iid = int(iid_str)
        except ValueError:
            return
        item = self.item_by_id.get(iid)
        if not item:
            return
        item["checked"] = not item.get("checked")
        if self.tree.exists(iid_str):
            self.tree.item(iid_str, image=self._img_checked if item["checked"] else self._img_unchecked)
        self._update_dl_button()

    def _on_tree_click(self, event):
        region = self.tree.identify_region(event.x, event.y)
        col = self.tree.identify_column(event.x)
        row = self.tree.identify_row(event.y)
        if region in ("tree", "cell") and row and col == "#0":
            self._toggle_item(row)
            return "break"

    def _on_tree_space(self, _event):
        for row in self.tree.selection():
            self._toggle_item(row)
        return "break"

    def _on_tree_double_click(self, event):
        row = self.tree.identify_row(event.y)
        if row and int(row) in self.item_by_id:
            url = self.item_by_id[int(row)]["url"]
            if is_http_url(url):
                webbrowser.open(url)

    def _on_tree_right_click(self, event):
        row = self.tree.identify_row(event.y)
        if row:
            self.tree.selection_set(row)
            self._ctx_row = row
            self.ctx_menu.tk_popup(event.x_root, event.y_root)

    def _ctx_toggle(self):
        if getattr(self, "_ctx_row", None):
            self._toggle_item(self._ctx_row)

    def _ctx_open(self):
        row = getattr(self, "_ctx_row", None)
        if row and int(row) in self.item_by_id:
            u = self.item_by_id[int(row)]["url"]
            if is_http_url(u):
                webbrowser.open(u)

    def _ctx_copy(self):
        row = getattr(self, "_ctx_row", None)
        if row and int(row) in self.item_by_id:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.item_by_id[int(row)]["url"])
            self.status_var.set("Link copied to clipboard.")

    def copy_links(self):
        items = self._checked_items() or [self.item_by_id[i] for i in self.visible_ids]
        if not items:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append("\n".join(it["url"] for it in items))
        self.status_var.set(f"Copied {len(items)} link(s) to clipboard.")

    def export_txt(self):
        items = self._checked_items() or [self.item_by_id[i] for i in self.visible_ids]
        if not items:
            messagebox.showinfo(APP_NAME, "Nothing to export yet.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialfile="gbps-fetch-links.txt",
        )
        if not path:
            return
        try:
            Path(path).write_text("\n".join(it["url"] for it in items) + "\n", encoding="utf-8")
            self.status_var.set(f"Exported {len(items)} link(s) to {path}.")
        except Exception as exc:
            messagebox.showerror(APP_NAME, f"Could not save file:\n{exc}")

    def start_download(self):
        if self.is_downloading:
            return
        items = self._checked_items()
        if not items:
            messagebox.showinfo(APP_NAME, "Check at least one item to download.")
            return
        folder = Path(self.dest_var.get().strip() or self._default_download_dir())
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except Exception as exc:
            messagebox.showerror(APP_NAME, f"Cannot create download folder:\n{exc}")
            return

        self.is_downloading = True
        self.stop_event.clear()
        self.dl_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.progress.configure(mode="determinate", value=0)
        self.status_var.set(f"Starting download of {len(items)} file(s)...")

        threading.Thread(target=self._download_worker, args=(list(items), folder), daemon=True).start()

    def stop_download(self):
        if self.is_downloading:
            self.stop_event.set()
            self.status_var.set("Stopping after current chunk...")

    def _download_worker(self, items: list[dict], folder: Path):
        ok_count = 0
        failed: list[tuple[str, str]] = []
        total_items = len(items)

        for idx, item in enumerate(items, start=1):
            if self.stop_event.is_set():
                self.ui_queue.put(("dl_done", ok_count, failed, str(folder), True))
                return

            url = item["url"]
            if not is_http_url(url):
                failed.append((item["name"], "Unsupported URL scheme"))
                continue

            tmp_path: Path | None = None
            try:
                req = make_request(url, "GET")
                with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT, context=ssl_context()) as resp:
                    if not is_http_url(resp.geturl()):
                        raise ValueError("Unsafe redirect blocked.")

                    # Resolve filename from Content-Disposition or URL
                    cd = resp.headers.get("Content-Disposition") or ""
                    cd_name = ""
                    m = re.search(r"filename\*\s*=\s*UTF-8''([^;]+)", cd, re.IGNORECASE)
                    if m:
                        cd_name = urllib.parse.unquote(m.group(1).strip().strip('"'))
                    else:
                        m = re.search(r'filename\s*=\s*"?([^";]+)"?', cd, re.IGNORECASE)
                        if m:
                            cd_name = m.group(1).strip()

                    raw_name = cd_name or item["name"] or filename_from_url(resp.geturl())
                    safe = sanitize_filename(raw_name)
                    ctype = (resp.headers.get("Content-Type") or "").split(";")[0].strip().lower()
                    if not os.path.splitext(safe)[1]:
                        ext = CONTENT_TYPE_EXT.get(ctype) or (mimetypes.guess_extension(ctype) or "")
                        if ext:
                            safe += ext

                    target = unique_path(folder, safe)
                    tmp_path = target.with_name(target.name + ".part")

                    cl = resp.headers.get("Content-Length")
                    file_total = int(cl) if (cl and cl.isdigit()) else (item.get("size") or 0)
                    got = 0
                    last_push = 0.0

                    with open(tmp_path, "wb") as out:
                        while True:
                            if self.stop_event.is_set():
                                raise InterruptedError("Cancelled")
                            chunk = resp.read(DOWNLOAD_CHUNK)
                            if not chunk:
                                break
                            out.write(chunk)
                            got += len(chunk)
                            now = time.monotonic()
                            if now - last_push >= 0.1:
                                last_push = now
                                file_frac = (got / file_total) if file_total > 0 else 0.0
                                pct = ((idx - 1) + min(1.0, file_frac)) / total_items * 100.0
                                detail = f"{format_bytes(got)} / {format_bytes(file_total)}" if file_total > 0 else format_bytes(got)
                                self.ui_queue.put(("dl_progress", f"[{idx}/{total_items}] {target.name} ({detail})", pct))

                if tmp_path is not None:
                    tmp_path.replace(target)
                ok_count += 1
                pct = idx / total_items * 100.0
                self.ui_queue.put(("dl_progress", f"[{idx}/{total_items}] Saved {target.name}", pct))
            except InterruptedError:
                if tmp_path and tmp_path.exists():
                    try:
                        tmp_path.unlink()
                    except OSError:
                        pass
                self.ui_queue.put(("dl_done", ok_count, failed, str(folder), True))
                return
            except Exception as exc:
                if tmp_path and tmp_path.exists():
                    try:
                        tmp_path.unlink()
                    except OSError:
                        pass
                failed.append((item["name"], str(exc)))

        self.ui_queue.put(("dl_done", ok_count, failed, str(folder), False))

    def show_about(self):
        win = tk.Toplevel(self.root)
        win.title(f"About {APP_NAME}")
        win.resizable(False, False)
        win.configure(bg=SURFACE)
        win.transient(self.root)
        win.grab_set()

        box = tk.Frame(win, bg=SURFACE, padx=28, pady=22)
        box.pack()
        tk.Label(box, text=APP_NAME, font=("Segoe UI", 15, "bold"), bg=SURFACE, fg=DEEP).pack()
        tk.Label(box, text=f"Version {APP_VERSION}", font=("Segoe UI", 9), bg=SURFACE, fg=MUTED).pack(pady=(2, 10))
        tk.Label(
            box,
            text="Find and bulk-download installable files and media\nfrom websites, directory listings, GitHub, and GitLab.\nNo file size limits. Only uses Python's standard library.",
            font=("Segoe UI", 9),
            bg=SURFACE,
            fg=TEXT,
            justify="center",
        ).pack(pady=(0, 12))

        link = tk.Label(box, text=APP_URL, font=("Segoe UI", 9, "underline"), bg=SURFACE, fg="#0a66c2", cursor="hand2")
        link.pack(pady=(0, 14))
        link.bind("<Button-1>", lambda _e: webbrowser.open(APP_URL))

        ttk.Button(box, text="Close", style="Primary.TButton", command=win.destroy).pack()

    def _on_close(self):
        if self.is_downloading:
            if not messagebox.askyesno(APP_NAME, "Downloads are still running. Stop and exit?"):
                return
            self.stop_event.set()
        self.root.destroy()


def _enable_windows_dpi():
    if not sys.platform.startswith("win"):
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("gbps.Fetch")
    except Exception:
        pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def main():
    _enable_windows_dpi()
    root = tk.Tk()
    FetchApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
