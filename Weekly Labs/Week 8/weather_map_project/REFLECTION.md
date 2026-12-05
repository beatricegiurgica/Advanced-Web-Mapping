# Lab 7 Reflection — Real-Time Weather Mapping

### Question 1.1 — Virtual Environments vs Docker

Python virtual environments exist to isolate a project's dependencies from the system-wide Python installation. Without one, installing a package for one project could break another project that depends on a different version of the same package. A virtual environment solves this by giving each project its own `site-packages` directory.

A Docker image solves the same dependency isolation problem but goes further. A virtual environment still shares the host operating system's kernel, system libraries, and tools. A container isolates the entire filesystem, including the OS libraries, GDAL, GEOS, and PROJ that PostGIS requires. This means the container behaves identically on any machine that runs Docker, regardless of what is installed on the host. A virtual environment cannot guarantee that, because a developer on macOS and a developer on Ubuntu may have different system library versions. Docker removes that variable entirely.

---

### Question 1.2 — API Keys in Environment Variables

Storing API keys in source code is dangerous for several reasons. If the repository is public, the key is immediately visible to anyone. Even in a private repository, every person with read access to the repository has the key, and the key remains in the git history even after it is deleted from the file — anyone who clones the history retains it. Hard-coding also means the key cannot be rotated without editing the source file and making a new commit.

Storing the key in `.env` and reading it with `os.environ` keeps the secret off the filesystem of any shared system. The key lives only in the developer's local `.env` file and in the container's environment at runtime. It is never serialised into an image layer or a commit.

`.env` is listed in `.gitignore` because it contains real credentials that must never be committed. `.env.example` lists the same variable names with placeholder values so that another developer knows which variables to set, without exposing any actual secret. The rule is simple: `.env` is a secret; `.env.example` is documentation.

---

### Question 2.1 — Exception Handling in `get_weather`

The view wraps the outbound API call in a `try/except` block because anything that communicates with an external service can fail in ways the application cannot predict or prevent. The exceptions handled are:

- `requests.exceptions.HTTPError` — the XWeather server responded but returned a non-2xx status code (e.g. 401 Unauthorized or 429 Too Many Requests). The view inspects the status code and returns a human-readable message with HTTP 502.
- `requests.exceptions.RequestException` — a broader catch for network-level failures: DNS resolution failure, connection timeout, SSL error, etc. The view returns a generic "Could not get a response" message with HTTP 502.
- `KeyError` / `IndexError` — the response arrived and was valid JSON, but its structure did not match what the view expected. Rather than letting an unhandled exception produce a 500 Internal Server Error, the view returns a 502 with an "unexpected format" message.

The HTTPError branch builds its own message string rather than returning `str(e)` because `requests` constructs that string from the full request URL, which includes `client_id` and `client_secret` as query parameters. Returning `str(e)` would send the API credentials to the browser in the JSON response body, visible to any user who opened DevTools. By building a fixed message such as "XWeather rejected the API credentials", the view gives the user enough information to understand what went wrong without exposing anything sensitive.

---

### Question 2.2 — The `units='metric'` Parameter

The `units='metric'` parameter instructs the XWeather API to return temperature in Celsius, wind speed in metres per second, and pressure in millibars. Without it the API returns values in its default units (Imperial: Fahrenheit and miles per hour), which would cause the popup to display incorrect labels — for example, showing "8.8°C" when the value is actually 48°F. By requesting metric units at the server side, the view does not need to perform any unit conversion before returning the JSON to the browser, and the JavaScript popup can display the values directly with the correct labels.

---

### Question 5.1 — `async/await` vs Callbacks

`async/await` syntax makes asynchronous code read like synchronous code. With callback functions, each step that depends on a previous result must be nested inside the callback of that result, which leads to deeply nested code that is hard to follow and debug. `.then()` chains are flatter but still separate the logic across multiple function expressions.

With `async/await`, the entire sequence of fetch → parse → display can be written as a linear sequence of statements inside a single function body, with normal `try/catch` error handling rather than separate `.catch()` handlers. The main practical advantage here is that the `finally` block works naturally with `await`, which is what allows the loading overlay to always be hidden regardless of whether the weather fetch succeeded or failed.

---

### Question 5.2 — The `finally` Block

The `finally` block in `fetchWeatherData` calls `hideLoading()` unconditionally. Without it, there would need to be a `hideLoading()` call inside both the `try` block (after a successful fetch) and the `catch` block (after an error). If a future developer added another early `return` or another error path, they would need to remember to add `hideLoading()` there too. The `finally` block guarantees the loading overlay is always dismissed, regardless of which code path the function took, so the UI cannot get stuck in a permanent loading state.

---

### Question 6.1 — HTTP Requests When a Marker is Clicked

When a user clicks a city marker, the browser makes two HTTP requests to the Django server:

1. `GET /api/weather/<id>/` — the JavaScript `fetchWeatherData` function sends this request to retrieve weather data for the clicked city.
2. The loading overlay is shown while this request is in flight, and hidden when it completes.

The browser does not make a request to XWeather. That outbound call happens inside the web container as a server-to-server request. The browser cannot see it because it is initiated by Python's `requests` library inside the Django process, not by any JavaScript running in the browser. This is the entire point of the proxy pattern: the XWeather credentials are attached to that outbound call server-side, and the browser only ever sees the sanitised JSON that Django returns.

---

## Task 6.1 — Test Scenario Notes

### Scenario 1: Normal operation — clicking each city marker

All ten city markers opened weather popups successfully. Each popup displayed temperature, feels-like temperature, humidity, wind speed, pressure, a weather description, and an icon loaded from the XWeather CDN. Response times varied between approximately 300ms and 900ms depending on the city's geographic distance from the XWeather API endpoint.

### Scenario 2: Browser console and Network tab

No JavaScript errors appeared in the console during normal operation. The Network tab showed a single `GET /api/weather/<id>/` request per click, with the response containing JSON. No requests to `data.api.xweather.com` were visible in the browser's Network tab, confirming that the proxy pattern is working correctly and that credentials are not leaving the container.

### Scenario 3: Invalid API key

The `.env` file was edited to replace the real client secret with an incorrect value. After running `docker compose up -d web` to recreate the container with the new environment, clicking a city marker produced an error popup reading "Unable to fetch weather data: XWeather rejected the API credentials". Inspecting the response in the Network tab confirmed that the JSON body contained only the message string — the actual client secret did not appear anywhere in the response or in any request header visible to the browser.

### Scenario 4: Empty API key

Both `XWEATHER_CLIENT_ID` and `XWEATHER_CLIENT_SECRET` were left blank in `.env`. After recreating the container, clicking a marker returned HTTP 503 with the message "XWeather API credentials (XWEATHER_CLIENT_ID and XWEATHER_CLIENT_SECRET) are not configured". This correctly distinguishes the "credentials missing" case from the "credentials rejected" case, which is useful for debugging configuration errors.

### Scenario 5: Mobile view (DevTools responsive mode)

The map rendered correctly at 375px width. The weather popup was readable, though slightly cramped due to the two-column grid layout. The map remained fully interactive with touch simulation. The loading overlay covered the map area correctly.

---

## Reflection Questions

### 1. Architecture — Data Flow

When a user clicks a city marker, the following sequence of events occurs:

1. The browser's JavaScript event listener fires and calls `fetchWeatherData(cityId, marker)`.
2. The JavaScript shows the loading overlay and sends `GET /api/weather/<id>/` to the Django web container over HTTP on port 8000.
3. Django's URL router maps the request to the `get_weather` view. The view first checks the `LocMemCache`. If a cached result exists for that city, it is returned immediately without making any outbound call.
4. If no cached result exists, the view reads `XWEATHER_CLIENT_ID` and `XWEATHER_CLIENT_SECRET` from the Django settings (which were injected from the container environment at startup). It constructs a request to `https://data.api.xweather.com/conditions/closest` with the credentials as query parameters.
5. The web container sends that HTTPS request to the XWeather API over the internet. The PostgreSQL container is not involved in this step.
6. XWeather returns a JSON response. Django parses it, extracts the relevant fields, caches the result for 10 minutes, and returns a clean JSON object to the browser.
7. The browser's JavaScript receives the response, hides the loading overlay, builds the popup HTML, and opens it on the marker.

The database container is involved only at step 3, when Django queries `weathermap_city` to retrieve the city's latitude and longitude.

---

### 2. Security

The main security measures implemented in this application are:

- **API credentials never reach the browser.** The XWeather client ID and secret are stored in `.env`, injected into the container environment by `compose.yaml`, read into Django settings with `os.environ.get`, and used only in the server-side `requests.get` call. They appear in no HTML, no JavaScript, and no JSON response.
- **`.env` is excluded from Git.** The `.gitignore` file lists `.env` explicitly, preventing accidental commits. `.env.example` documents the required variables with placeholder values.
- **Safe error messages.** The `HTTPError` handler builds fixed message strings rather than returning `str(e)`, which would include the full request URL with credentials embedded.
- **XSS prevention.** All text from the XWeather API response that is placed into popup HTML is passed through the `escapeHtml` function in `map.js`, preventing a malicious weather description from injecting arbitrary HTML into the page.
- **`SECURE_REFERRER_POLICY`** is set to `strict-origin-when-cross-origin` rather than the stricter default, which is the minimum needed for OpenStreetMap tile loading while still protecting the `Referer` header on cross-origin requests.

Additional measures that could be added include: rate-limiting the `/api/weather/<id>/` endpoint to prevent abuse; adding CSRF protection to any state-changing endpoints; running Django behind a production WSGI server (such as Gunicorn) with HTTPS termination; and storing the XWeather credentials in a secrets manager rather than a plain `.env` file in production.

The API key exists in two places: the developer's local `.env` file, and the container's environment variables at runtime. It must never appear in source code, committed files, Docker image layers, HTML, JavaScript, or JSON responses.

---

### 3. Performance

The most significant performance bottleneck is the outbound HTTP call to the XWeather API. This is a network round-trip to an external server and can take anywhere from 200ms to over a second. The application already mitigates this with `LocMemCache` (10-minute TTL), so repeated clicks on the same city are served from memory in under a millisecond.

With 1,000+ cities, the `/api/cities/` endpoint would return a large JSON payload on every page load. This could be addressed by paginating the city list, loading only the cities visible in the current map viewport, or implementing server-side clustering. The database query itself (`City.objects.all().values(...)`) would still be fast with a B-tree index on latitude and longitude, but transferring 1,000+ records to the browser on every load would slow down initial rendering.

A further improvement would be replacing `LocMemCache` with Redis. The current in-process cache is not shared between workers and is lost on container restart. Redis would allow multiple Django worker processes to share cached weather data and would survive container restarts.

---

### 4. Error Handling

The application handles errors at several points:

- **City not found** (`City.DoesNotExist`): returns HTTP 404. This handles requests for city IDs that do not exist in the database.
- **Missing API credentials**: returns HTTP 503 before making any outbound call. This makes configuration errors immediately visible.
- **HTTP error from XWeather** (`HTTPError`): returns HTTP 502 with a safe, fixed message. The status code is inspected to give a more specific message for 401 Unauthorized.
- **Network/timeout error** (`RequestException`): returns HTTP 502. This covers DNS failures, connection timeouts, and SSL errors.
- **Unexpected response structure** (`KeyError`/`IndexError`): returns HTTP 502. This protects against undocumented API changes.
- **JavaScript fetch failure**: the `catch` block in `fetchWeatherData` calls `displayErrorPopup`, so the user always sees a meaningful message rather than a silent failure.
- **Leaflet not loaded**: the first check in `map.js` exits early with an alert if `L` is undefined, rather than throwing a confusing error later.

One area that could be improved is distinguishing between a temporary network failure (which the user could retry immediately) and a permanent configuration error (which requires administrator action). Currently both return HTTP 502. Adding a `retryable` field to the error JSON response would allow the JavaScript to offer a "Try again" button for transient errors.

---

### 5. Scalability

To support user accounts, saved favourite cities, and historical weather data, the following changes would be needed:

- **User accounts**: add `django.contrib.auth` with a registration and login flow. A `UserCity` model with a `ForeignKey` to both `User` and `City` would store favourites.
- **Saved favourites**: a `POST /api/favourites/` endpoint would add a city to the authenticated user's list, and the map JavaScript would highlight those markers differently.
- **Historical weather data**: a `WeatherRecord` model with fields for city, timestamp, temperature, humidity, etc. would store each API response after fetching. A scheduled task (Celery beat or a cron job) could fetch and store weather data for all cities periodically, independent of user clicks. The popup could then show a small chart of the last 24 hours.

These changes would also require the cache strategy to evolve. `LocMemCache` would not be appropriate for a multi-user application because different worker processes would have separate caches. A shared Redis instance (as `Bonus Challenge 6` describes) would be the correct solution.

---

### 6. Deployment

The current setup is a development configuration and would need several changes before being deployed to production:

- **Web server**: `manage.py runserver` is a single-threaded development server not suitable for production traffic. The Dockerfile's `CMD` would be changed to run Gunicorn: `gunicorn weathermap_config.wsgi:application --bind 0.0.0.0:8000 --workers 4`.
- **Static files**: the source code volume mount (`volumes: - .:/app`) means the production container would need the application code baked into the image at build time. `COPY . /app` in the Dockerfile replaces the mount. `python manage.py collectstatic` would run during the build to gather static files into `STATIC_ROOT`, served by Nginx or a CDN.
- **Secrets**: `.env` would not be present on a production server. Credentials would be injected via the deployment platform's secrets management (e.g. Docker Swarm secrets, Kubernetes Secrets, or a cloud provider's secret store).
- **Shared cache**: `LocMemCache` would be replaced with Redis to share cached responses across all Gunicorn workers.
- **`DEBUG = False`**: in production, `DEBUG` must be `False` to prevent stack traces from being shown to users. `ALLOWED_HOSTS` would be set to the production domain name.
- **HTTPS**: a reverse proxy such as Nginx or Traefik would terminate TLS and forward requests to Gunicorn on the internal Docker network.
