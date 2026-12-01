# 14-Day Weather Forecast & Prayer Times

A high-performance, mobile-responsive web application that delivers 14-day weather forecasts, interactive map views, historical weather data, and localized Islamic prayer times. Built with vanilla JavaScript, modern CSS, and free, keyless APIs.

Live Demo: [https://gbps.me/](https://gbps.me/)

## Features

* **14-Day Forecast**: Daily high/low temperatures, weather conditions, wind speed, and precipitation probability.
* **Hourly Graphs**: Visual temperature trends with precipitation overlays for the current day.
* **Islamic Prayer Times**: Accurate daily prayer schedules (Fajr, Sunrise, Dhuhr, Asr, Maghrib, Isha) with Hijri date support and Asr calculation method toggle (Standard/Hanafi), powered by the Aladhan API.
* **Dynamic Sky Arc**: Visual representation of the sun's path and prayer time markers that update in real time.
* **Interactive Map**: Leaflet.js integration allowing users to click anywhere on the globe to retrieve localized weather data.
* **Historical Data**: View the last 10 days of weather or query historical archives (up to 30 years) with aggregated charts and data tables.
* **Smart Geolocation**: Auto-detects user location via IP address on load, with an option to use precise browser GPS.
* **Theming**: Dynamic background gradients that react to current weather conditions (sunny, cloudy, rain, storm, night) with full dark mode support.
* **Unit Toggle**: Seamless switching between Celsius and Fahrenheit, persisted in local storage.

## Tech Stack

* **Frontend**: HTML5, CSS3 (Custom Properties, Glassmorphism, CSS Grid/Flexbox), Vanilla JavaScript (ES6+).
* **Mapping**: Leaflet.js + OpenStreetMap tiles.
* **Data Sources**:
  * [Open-Meteo API](https://open-meteo.com/) (Weather forecast and historical data).
  * [Aladhan API](https://aladhan.com/prayer-times-api) (Prayer times and Hijri calendar).
  * [BigDataCloud / IpWho](https://www.bigdatacloud.com/) (Reverse geocoding and IP-based location detection).
* **Icons**: FontAwesome (via Kit) and native Unicode emoji.

## Local Development

This is a static application. No build step or backend server is required.

1. Clone the repository:
```bash
   git clone https://github.com/your-username/your-repo-name.git
   cd your-repo-name
```
2. Open `index.html` directly in your browser, or serve it locally to avoid CORS restrictions with certain browser APIs:
```bash
   # Using Python 3
   python -m http.server 8000
   
   # Using Node.js (npx)
   npx serve
```
3. Navigate to `http://localhost:8000` (or the port specified).

## Architecture & Blind Spots to Consider

If you plan to maintain or scale this project, be aware of the following technical realities:

1. **IP Geolocation Accuracy**: The auto-load feature relies on IP-based geolocation, which can be inaccurate (often resolving to the ISP's hub rather than the user's actual city). The UI correctly labels this as "approximate," but users may still be confused if the weather does not match their immediate surroundings.
2. **API Rate Limits**: While Open-Meteo and Aladhan are currently free and keyless, they are subject to fair-use policies. A sudden spike in traffic could result in temporary throttling. Consider implementing a lightweight caching layer (e.g., Cloudflare Worker or localStorage caching with a 15-minute TTL) if traffic grows.
3. **Historical Data Lag**: The Open-Meteo archive API typically lags by about 2 days. The code accounts for this by capping the maximum selectable date, but this is a hard dependency you cannot control.
4. **Third-Party Scripts**: The file includes an external script (`https://itesteye.com/load.js`) at the bottom of the body. Ensure you own or explicitly trust this endpoint, as injecting unknown third-party scripts is a severe security and performance risk.

## Author

**Muhammad Tanvir Akhtar (Tanvir)**  
Registered Optometrist & Developer  
South Africa  

## License

This project is open source and available under the [MIT License](LICENSE).