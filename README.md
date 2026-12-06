```markdown
# 14-Day Weather Forecast & Prayer Times

A high-performance, mobile-responsive web application that delivers 14-day weather forecasts, interactive map views, historical weather data, and localized Islamic prayer times. It is built with HTML, CSS, and vanilla JavaScript and runs as a static site.

**Live demo:** [https://gbps.me/](https://gbps.me/)

## Features

- **14-day forecast:** Daily high and low temperatures, conditions, wind speed, and precipitation probability.
- **Hourly charts:** Temperature trends and precipitation overlays for the selected day.
- **Prayer times:** Daily Fajr, Sunrise, Dhuhr, Asr, Maghrib, and Isha times, Hijri date support, and Standard/Hanafi Asr calculation options.
- **Dynamic sky arc:** A visual sun path with markers for relevant prayer times.
- **Interactive map:** Click or search locations using Leaflet and OpenStreetMap to retrieve local weather data.
- **Historical weather:** View recent observations and archive data from Open-Meteo.
- **Location detection:** Use IP-based geolocation or precise browser GPS.
- **Weather themes:** Background gradients that adapt to sunny, cloudy, rainy, stormy, and nighttime conditions.
- **Unit preferences:** Switch between Celsius and Fahrenheit; preferences are saved in local storage.

## Tech Stack

- **Frontend:** HTML5, CSS3, and vanilla JavaScript (ES6+)
- **Mapping:** [Leaflet.js](https://leafletjs.com/) and [OpenStreetMap](https://www.openstreetmap.org/) tiles
- **Weather data:** [Open-Meteo API](https://open-meteo.com/)
- **Prayer times:** [Aladhan API](https://aladhan.com/prayer-times-api)
- **Location data:** BigDataCloud and IpWho
- **Icons:** Font Awesome and Unicode emoji

## Local Development

The application is static and does not require a build step or backend server.

1. Clone the repository:

   ```bash
   git clone https://github.com/optco/test.git
   cd test
   ```

2. Start a local HTTP server:

   ```bash
   python3 -m http.server 8000
   ```

   Alternatively, with Node.js:

   ```bash
   npx serve
   ```

3. Open `http://localhost:8000` in your browser, or use the URL printed by `npx serve`.

Serving over HTTP or HTTPS is recommended for location and browser API features. Opening `index.html` directly may prevent some APIs or browser features from working due to security restrictions.

## Data and Privacy

- Weather and prayer-time requests are sent to third-party APIs.
- IP-based location detection estimates location and may not be accurate.
- Browser GPS requires location permission and is optional.
- No API keys are stored in this repository.
- Preferences such as temperature units are stored in the browser's local storage.

## Operational Considerations

- IP geolocation may resolve to an ISP hub rather than the user's exact city. If available, the interface allows switching to browser GPS.
- Open-Meteo and Aladhan are external services that may apply fair-use limits or become temporarily unavailable.
- Historical weather availability and archive data may lag behind the current date.
- Third-party scripts and font assets require an internet connection.

## Author

**Muhammad Tanvir Akhtar (Tanvir)**  
Registered Optometrist & Developer  
South Africa
```