# City Deployment Project

## Request Path

A browser request to `http://localhost:8080` hits Nginx on port 80. For `/static/` paths, Nginx serves files directly from the shared `static_files` volume without touching Django. For all other paths, Nginx proxies the request to Gunicorn on `web:8000` over the internal Docker frontend network. Gunicorn passes it to the Django application, which queries PostGIS over the internal backend network. The response travels back the same way.

## Release Steps

1. Build the application image: `docker compose -p week10lab -f compose.deploy.yaml build web`
2. Start the database: `docker compose -p week10lab -f compose.deploy.yaml up -d db`
3. Run migrations: `docker compose -p week10lab -f compose.deploy.yaml run --rm web python manage.py migrate`
4. Collect static files: `docker compose -p week10lab -f compose.deploy.yaml run --rm web python manage.py collectstatic --noinput`
5. Populate cities: `docker compose -p week10lab -f compose.deploy.yaml run --rm web python manage.py populate_cities`
6. Create superuser: `docker compose -p week10lab -f compose.deploy.yaml run --rm web python manage.py createsuperuser`
7. Bring full stack up: `docker compose -p week10lab -f compose.deploy.yaml up -d`

## Submission Evidence

### Admin signed in — polygon search working
![Admin search](screenshots/01_admin_search.png)

### Anonymous user — polygon draw returns 401 Unauthorized
![Anonymous 401](screenshots/02_anonymous_401.png)

### Viewer role — search works, no City Editor bar
![Viewer search](screenshots/03_viewer_search_no_editor.png)

### Editor role — search works, City Editor visible
![Editor search](screenshots/04_editor_search_with_editor.png)

### Editor after saving Munich population edit
![Editor after save](screenshots/05_editor_search_after_save.png)

### Anonymous 401 on polygon search
![Anonymous 401](screenshots/06_anonymous_401_again.png)

### Munich population persisted (1,590,000) after page reload
![Munich edit persisted](screenshots/07_munich_edit_persisted.png)

### curl verification — health 200, static CSS 200, bad Host 400
![Curl checks](screenshots/08_curl_checks.png)

### Tests passing with deployment settings (10/10)
![Tests passing](screenshots/09_tests_passing.png)

## Cloud Security Changes

Before deploying to Azure or any public cloud the following would need to change:

- Configure a real DNS name, trusted TLS termination, and update `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`
- Enable `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, HTTPS redirects and HSTS after verifying the HTTPS setup
- Use a cloud secret store (e.g. Azure Key Vault) instead of a plaintext `.env` file
- Use least-privilege managed identities rather than a password-based database user
- Plan database networking, backups, migration strategy and monitoring
- Run `python manage.py check --deploy` and address all warnings

## Extension Discussion

**How would you split a geocoding or spatial-analysis service from the Django application?**

**API contract** — the service would expose a small HTTP API, for example `POST /geocode` accepting a JSON body with an address string and returning coordinates, or `POST /spatial/polygon-search` accepting GeoJSON and returning matched city IDs. Django would call this internal API rather than running the query itself. The contract needs to be versioned so both sides can evolve independently.

**Authentication** — since this is an internal service and not exposed to the browser, I would use a shared secret passed as a header (e.g. `X-Internal-Token`) or a service account JWT. The secret would be injected via environment variable on both sides, never hard-coded or committed.

**Failure handling** — Django must treat the spatial service as an unreliable dependency. Every call needs a timeout, and if the service is down or slow Django should return a clear error to the user (e.g. HTTP 503) rather than hanging. A circuit breaker pattern would prevent Django from hammering a failing service on every request.

**Data ownership** — the city data lives in the PostGIS database, which Django owns. The spatial service should not get its own copy of that data, as that creates two sources of truth. Instead it should either query the same database with read-only credentials, or Django should pass the relevant geometry data in the request payload and let the service do the computation without storing anything. Only if the service needs its own state (e.g. a geocoding cache) should it have its own database, and that data should be considered derived and disposable.

Before calling it a microservice, all four of these concerns — contract, authentication, failure handling and data ownership — need to be clearly defined. Without them it is just a distributed monolith with extra network hops.
