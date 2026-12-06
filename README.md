# 14-Day Weather Forecast & Prayer Times

A high-performance, mobile-responsive web application that delivers 14-day weather forecasts, interactive map views, historical weather data, and localized Islamic prayer times. Built with HTML, CSS, and vanilla JavaScript, it runs entirely as a static site.

**Live Demo:** [https://gbps.me/](https://gbps.me/)

## Table of Contents
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Local Development](#local-development)
- [Data and Privacy](#data-and-privacy)
- [Operational Considerations](#operational-considerations)
- [License](#license)
- [Author](#author)

## Features

- **14-Day Forecast:** Daily high and low temperatures, conditions, wind speed, and precipitation probability.
- **Hourly Charts:** Temperature trends and precipitation overlays for the selected day.
- **Prayer Times:** Daily Fajr, Sunrise, Dhuhr, Asr, Maghrib, and Isha times, Hijri date support, and Standard/Hanafi Asr calculation options.
- **Dynamic Sky Arc:** A visual sun path with markers for relevant prayer times.
- **Interactive Map:** Click or search locations using Leaflet and OpenStreetMap to retrieve local weather data.
- **Historical Weather:** View recent observations and archive data from Open-Meteo.
- **Location Detection:** Use IP-based geolocation or precise browser GPS.
- **Weather Themes:** Background gradients that adapt to sunny, cloudy, rainy, stormy, and nighttime conditions.
- **Unit Preferences:** Switch between Celsius and Fahrenheit. Preferences are saved in local storage.

## Tech Stack

- **Frontend:** HTML5, CSS3, Vanilla JavaScript (ES6+)
- **Mapping:** [Leaflet.js](https://leafletjs.com/) and [OpenStreetMap](https://www.openstreetmap.org/) tiles
- **Weather Data:** [Open-Meteo API](https://open-meteo.com/)
- **Prayer Times:** [Aladhan API](https://aladhan.com/prayer-times-api)
- **Location Data:** BigDataCloud and IpWho
- **Icons:** Font Awesome and Unicode emoji

## Local Development

The application is static and does not require a build step or backend server.

1. Clone the repository:
```bash
   git clone https://github.com/optco/test.git
   cd test
```
   *Note: Update this URL to match your actual repository.*

2. Start a local HTTP server:
```bash
   python3 -m http.server 8000
```
   Alternatively, with Node.js:
```bash
   npx serve
```

3. Open `http://localhost:8000` in your browser, or use the URL printed by `npx serve`.

*Serving over HTTP or HTTPS is required for location and browser API features. Opening `index.html` directly via the `file://` protocol will block geolocation and fetch requests due to browser security restrictions.*

## Data and Privacy

- Weather and prayer time requests are sent to third-party APIs.
- IP-based location detection estimates location and may not be accurate.
- Browser GPS requires explicit user permission and is strictly optional.
- No API keys are stored in this repository.
- User preferences, such as temperature units, are stored locally in the browser.

## Operational Considerations

- IP geolocation may resolve to an ISP hub rather than the user's exact city. The interface allows switching to browser GPS for precision.
- Open-Meteo and Aladhan are external services subject to fair-use limits and potential temporary unavailability.
- Historical weather availability and archive data may lag behind the current date.
- Third-party scripts and font assets require an active internet connection.

## License

This project is currently unlicensed. All rights are reserved by the author. 
*(If you intend for others to use, modify, or distribute this code, replace this text with an appropriate open-source license, such as MIT or Apache 2.0).*

## Author

**Muhammad Tanvir Akhtar**  
Registered Optometrist & Developer  
South Africa