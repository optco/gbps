# gbps.me — Free Browser Utilities

A fast, mobile-responsive collection of standalone web utilities built with HTML, CSS, and vanilla JavaScript. No accounts or sign-ups are required, and pages share a Material 3 Expressive light/dark theme (`themePref` stored locally in the browser).

**Live Site:** [https://gbps.me/](https://gbps.me/)

## Core Apps

### Weather & Prayer Times (`/`)
- 14-day forecasts with daily highs/lows, hourly trends, precipitation probability, wind, UV, and air quality layers (`uvlayer.js`).
- Dynamic solar sky arc and localized Islamic prayer times (Fajr, Sunrise, Dhuhr, Asr, Maghrib, Isha) with Hijri date and Standard/Hanafi options.
- Hero snapshot export (`html2canvas`) with light/dark and weather-seeded dynamic palettes.
- IP-based fallback or optional browser GPS geolocation, saved locations, and °C/°F unit preferences.

### Internet Speed Test (`/speed`)
- Measures download speed, upload speed, ping, jitter, packet loss, and loaded latency against Cloudflare Speed endpoints (`test.js`).
- Displays live client and server edge route details, real-time animated gauge, and console phase log.
- Saves recent test history in `localStorage`, supports one-click copy of results, and auto-scrolls the history panel into view on open.

### Antipode & Timezone Explorer (`/map`)
- Split 2D Leaflet map (`Street` and `Topo` layers, no API keys required) paired with a HiDPI 3D canvas globe supporting full 2-axis orbit drag.
- Live solar day/night terminator on the 3D globe and click-to-center synchronization between cards, map, and globe.
- **Antipode** and **Compare A–B** modes with city search (Nominatim), GPS location, swap, shareable URL hashes, true great-circle arcs (split at the antimeridian), UTC offsets, time differences, compass bearing, and flight-time estimates.
- Mobile-only right-edge draggable scroll rail and **Map / Globe / Details** jump bar so touch scrolling never gets trapped in map or globe gestures.

### gbps Fastpad (`/fastpad` · Windows Desktop App)
- Lightweight Python 3 + Tkinter desktop Notes & Tasks utility (standard library only, no `pip` installs) that lives locally at `%APPDATA%\gbps\Fastpad\data.json`.
- Docks as a half-hidden rounded pill on the top-right desktop edge with a continuous grey rounded border (Win11 DWM + Win10 fallback); opens on click, collapses automatically when clicking anywhere else, stays off the taskbar, and stays on top only when pinned.
- **Notes** appear as cards with a priority-colored left accent bar (High / Medium / Low), optional bold title, creation timestamp, and no checkbox or Completed section.
- **Tasks** include checkboxes, both creation and completion timestamps under a collapsible **Completed** section, and an optional due date/time (`Today`, `Tmr`, `+1h`, or `YYYY-MM-DD HH:MM`) with overdue highlighting and a quiet reminder popup (`Done` / `+15 min` snooze).
- Hovering any note or task reveals **Copy**, **Pin** (stays subtly visible when pinned and keeps items at the top), and **`−` Delete** (with Undo). Double-clicking opens any entry in the composer for editing.
- Self-contained Windows installer (`apps/fastpad_setup.bat`) checks for Python 3.7+ and Tkinter, installs Python 3.12 if missing, verifies the embedded payloads, prompts whether to start automatically with Windows, and launches silently via `pythonw.exe`.
- `/fastpad` hosts an interactive browser preview and source inspector for `fastpad.pyw` and `fastpad_setup.bat`.

## Additional Tools & Pages

| Route | File | Description |
| --- | --- | --- |
| `/chromia` | `chromia.html` | Golden ratio UI color palette generator |
| `/invoice` | `invoice.html` | Document & invoice maker |
| `/poster` | `poster.html` | Quick poster maker |
| `/ad` | `ad.html` | attn:AdStudio property ad maker |
| `/profit` | `profit.html` | SA e-commerce profit & markup calculator |
| `/search` | `search.html` | attn:Search page |
| `/resources` | `resources.html` | Free resources directory (Rust apps for Windows & OSINT tools) |
| `/apps` | `apps.html` | gbps Apps desktop toolkit, Fastpad & portable Sort Files script |
| `/fastpad` | `fastpad.html` | Interactive Fastpad preview, Windows `.bat` installer & source inspector |
| `/more` | `more.html` | Tools & resources hub with contact form (Web3Forms) |
| `/about` | `about.html` | About & contact overview |
| `/privacy` | `privacy.html` | Privacy Policy (local storage, third-party APIs, AdSense disclosure) |
| `/terms` | `terms.html` | Terms of Service |

## Project Structure

```text
.
├── index.html          # Weather & Prayer Times (homepage)
├── speed.html          # Internet Speed Test
├── map.html            # Antipode & Timezone Explorer
├── fastpad.html        # Fastpad interactive preview & download page
├── apps.html           # gbps Apps catalog & Windows installer downloads
├── apps/
│   ├── fastpad.pyw     # Standalone Python/Tkinter desktop Notes & Tasks app
│   ├── fastpad_setup.bat # Self-contained Windows installer (auto-checks Python + startup prompt)
│   ├── gbps_apps_setup.bat # All-in-one Fetch & Sort Windows installer
│   ├── image_fetcher_setup.bat # Standalone Image Fetcher Windows installer
│   ├── sortfiles.bat   # Portable folder sorter script
│   ├── gbpsapps.ico    # Multi-resolution gbps Apps icon
│   ├── gbpsfastpad.ico # Multi-resolution Fastpad app icon
│   └── index.html      # Static-host mirror of apps.html
├── header.js           # Shared top navigation & theme toggle
├── footer.js           # Shared bottom navigation & site links
├── test.js             # Speed test measurement logic
├── uvlayer.js          # UV / weather map layer support
├── load.js             # Shared loader script
├── install.js / sw.js  # PWA install prompt & service worker
├── server.js           # Express static server (extensionless HTML routing)
├── ads.txt             # Google AdSense authorized seller record
├── robots.txt          # Crawler directives (incl. Mediapartners-Google)
├── sitemap.xml         # XML sitemap for primary public routes
└── fav/                # Icons & web app manifest
```

## Tech Stack

- **Frontend:** HTML5, CSS3 (custom properties, light/dark themes), Vanilla JavaScript (ES6+), inline SVGs
- **Typography:** Bricolage Grotesque, Plus Jakarta Sans, JetBrains Mono (Google Fonts)
- **Mapping & Globe:** [Leaflet.js](https://leafletjs.com/), [OpenStreetMap](https://www.openstreetmap.org/), [OpenTopoMap](https://opentopomap.org/), and `world-atlas` TopoJSON
- **External APIs:** [Open-Meteo](https://open-meteo.com/), [Aladhan](https://aladhan.com/prayer-times-api), Cloudflare Speed endpoints, [Nominatim](https://nominatim.org/), [TimeAPI](https://timeapi.io/), and Web3Forms (contact form on `/more`)
- **Server:** Node.js + [Express](https://expressjs.com/) (`server.js`)

## Local Development

1. Clone the repository and install dependencies:
   ```bash
   git clone <your-repo-url>
   cd <repo-folder>
   npm install
   ```

2. Start the local server (serves clean extensionless URLs such as `/speed`, `/map`, and `/privacy`):
   ```bash
   npm start
   ```

3. Open `http://localhost:3000` in your browser.

For static-only hosting (e.g. GitHub Pages with the included `CNAME`), the HTML/CSS/JS files run directly without a build step. Always serve over HTTP/HTTPS—opening files via `file://` blocks geolocation and `fetch()` calls.

## SEO, Privacy & Monetization

- Configured with Google AdSense account verification (`<meta name="google-adsense-account">`), async loader script, `/ads.txt`, `/robots.txt`, and `/sitemap.xml`.
- Includes dedicated `/privacy`, `/terms`, and `/about` pages linked from the shared footer menu (`footer.js`).
- No API keys or backend secrets are stored in this repository.
- User preferences (theme, units, saved locations, speed test history) stay in browser `localStorage`; GPS access is strictly optional and triggered only by user action.

## Operational Notes

- External services (Open-Meteo, Aladhan, Nominatim, TimeAPI, OpenStreetMap, OpenTopoMap, Cloudflare Speed) have their own availability and fair-use rate limits.
- IP-based geolocation is approximate; browser GPS provides higher accuracy when permitted.
- Speed test results vary with Wi-Fi quality, device limits, routing, and ISP congestion.

## License

Unlicensed — all rights reserved by the author unless a license file is added later.

## Author

**Muhammad Tanvir Akhtar**  
Registered Optometrist & Developer  
South Africa