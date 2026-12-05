# Real-Time Weather Map

## Project Overview
Interactive Leaflet map showing real-time weather for 10 major world cities. Clicking a marker fetches current temperature, humidity, wind speed, and conditions from XWeather via a Django server-side proxy — the API key never reaches the browser.

## Submission Evidence

### 1. Automated tests passing (7/7)

![7/7 tests passing](screenshots/00_tests_passing.png)

---

### 2. Live map — New York weather popup

![New York weather popup](screenshots/01_map_new_york.png)

---

### 3. Live map — Paris weather popup

![Paris weather popup](screenshots/02_map_paris.png)

---

### 4. Database — weathermap_city table (pgAdmin)

![weathermap_city table with 10 cities](screenshots/03_pgadmin_cities.png)

---

## Setup Instructions
```bash
# 1. Copy env template and add your credentials
cp .env.example .env
# Edit .env: set passwords, XWEATHER_CLIENT_ID, XWEATHER_CLIENT_SECRET

# 2. Build the image and start the database
docker compose build
docker compose up -d db pgadmin

# 3. Run migrations and populate cities
docker compose run --rm web python manage.py migrate
docker compose run --rm web python manage.py populate_cities

# 4. Create a superuser (optional, for admin)
docker compose run --rm web python manage.py createsuperuser

# 5. Start the web server
docker compose up -d web
```

Open http://localhost:8000/

## API Keys
1. Sign up at https://www.xweather.com/ for a free account
2. Create a new application to get a Client ID and Client Secret
3. Add both to `.env` as `XWEATHER_CLIENT_ID` and `XWEATHER_CLIENT_SECRET`
4. Run `docker compose up -d web` to pass the new values into the container

The key is stored only in `.env` (excluded from Git) and in the container environment. It never appears in source code, templates, or browser responses.

## Features
- Interactive Leaflet map centred on the world
- 10 pre-loaded world cities (extend via admin or populate command)
- Click any marker to fetch live weather from XWeather
- Weather popup: temperature, feels-like, humidity, wind speed, pressure, description, icon
- 10-minute server-side response cache (LocMemCache)
- Safe error handling — API credentials never leak to the browser
- Django admin for managing cities

## Technologies Used
- **Django 5** — web framework and ORM
- **PostgreSQL/PostGIS** — database (via Docker)
- **Leaflet.js 1.9.4** — interactive map
- **XWeather API** — real-time weather data
- **Docker Compose** — containerised development stack
- **Python requests** — server-side HTTP calls

## Challenges Faced
- XWeather response structure differs from OpenWeatherMap; fixed by reading `response[0].periods[0]`
- API credentials must stay server-side; solved with Django proxy view
- `localhost` inside the container refers to the container itself, not the host; fixed by using service name `db` for the database

## Future Improvements
- 3-day forecast tab in the popup
- City search box
- Celsius/Fahrenheit toggle
- Redis shared cache (survives container restarts)
- Marker clustering for large city sets
