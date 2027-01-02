# Fastpad (Rust + Tauri v2)

Lightweight top-right edge Notes & Tasks pill built with **Tauri v2**, **Rust**, **TypeScript**, and **Vite**.

Reuses the exact same local data file and schema as the Python/Tkinter version:

```text
%APPDATA%\gbps\Fastpad\data.json
```

## Features

- Half-hidden docked top-right rounded pill with vertical drag (`top_y` persisted)
- Expand on click, auto-collapse on blur unless pinned
- Notes & Tasks tabs with priority, pin-to-top, hover Copy / Pin / Delete, and undo toast
- Due-date shortcuts (`+30m`, `+2h`, `+1d`, `Today 18:00`, `Tomorrow 09:00`, `YYYY-MM-DD HH:MM`)
- Background reminder loop with dedicated popup window (**Dismiss**, **Snooze 15m**, **Mark done**)
- Collapsible Completed tasks list with completion timestamps
- System / Light / Dark appearance matching Windows 11 Mica tones
- Optional backup folder mirroring (`fastpad-backup.json`)
- Single-instance lock and Windows startup toggle

## Local Development (Windows)

Prerequisites: Node.js 20+, Rust (`rustup`), and WebView2 (built into Windows 11).

```bash
cd fastpad-tauri
npm install
npm run tauri:dev
```

## Build Installer

```bash
npm run tauri:build
```

Outputs NSIS (`.exe`) and MSI (`.msi`) installers under `src-tauri/target/release/bundle/`.

Or push this folder to a GitHub repository and tag a release (`v1.0.0`) to trigger `.github/workflows/release.yml` on `windows-latest`.

> **Note on Windows Smart App Control:** Unsigned `.exe`/`.msi` installers may be blocked until code-signed (for example via Azure Trusted Signing or a standard EV/OV certificate).
