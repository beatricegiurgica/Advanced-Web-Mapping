# EverydayRadius

> **Choose a place by the life around it.**

Finding a new apartment or choosing a hotel shouldn't mean opening five different apps to investigate the area. EverydayRadius lets you enter any address and instantly see the neighbourhood through your own priorities — food, transport, schools, nightlife, and more — all within a real spatial radius on a live map.

**Live URL:** `https://everydayradius-app.azurewebsites.net`

---

## Table of Contents

1. [Tech Stack](#tech-stack)
2. [Architecture](#architecture)
3. [Project Structure](#project-structure)
4. [Database & PostGIS Models](#database--postgis-models)
5. [Five Spatial Queries](#five-spatial-queries)
6. [REST API (Django REST Framework)](#rest-api-django-rest-framework)
7. [DRF Serializers](#drf-serializers)
8. [Authentication — Dual System](#authentication--dual-system)
9. [External APIs](#external-apis)
10. [PWA — Progressive Web App](#pwa--progressive-web-app)
11. [Cordova Android App](#cordova-android-app)
12. [Docker & Azure Deployment](#docker--azure-deployment)
13. [Django Admin](#django-admin)
14. [Local Development](#local-development)

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Django 5.2 + GeoDjango + Django REST Framework 3.15 |
| Database | PostgreSQL 16 + PostGIS 3.4 (Supabase, GiST spatial index) |
| Frontend | Leaflet.js 1.9 + OpenStreetMap tiles |
| Spatial queries | GeoDjango ORM (`distance_lte`, `Distance`, `location__within`) + raw `ST_DWithin` |
| PWA | Web App Manifest + Service Worker (offline tiles, installable) |
| Mobile | Apache Cordova 12 + Android API 34 (APK) |
| Deployment | Docker (Azure Container Registry) + Azure App Service B1 (Linux) |
| Weather | XWeather API proxy (10-min cache) |
| Geocoding | Nominatim/OSM server-side proxy |
| Country data | World Bank REST API (24 h cache) |

---

## Architecture

```
Browser / Cordova APK (file:// origin)
        │
        │ HTTPS  JSON / GeoJSON
        ▼
  Azure App Service B1 — Sweden Central
  ┌──────────────────────────────────────────┐
  │  Docker container  python:3.12-slim      │
  │  ┌────────────────────────────────────┐  │
  │  │  Gunicorn  2 workers  port 8000    │  │
  │  │  Django 5.2 + GeoDjango            │  │
  │  │    ├── DRF (REST API + GeoJSON)    │  │
  │  │    ├── Leaflet templates (PWA)     │  │
  │  │    └── GDAL / GEOS / PROJ libs     │  │
  │  └────────────────────────────────────┘  │
  └──────────────────────────────────────────┘
        │
        │ SQL + PostGIS spatial queries
        ▼
  Supabase — PostgreSQL 16 + PostGIS 3.4
  aws-1-eu-west-1.pooler.supabase.com
  GiST index on location::geography
```

**Container Registry:** `everydayradiusacr.azurecr.io/everydayradius:latest`  
**Resource Group:** `everydayradius-rg` (Sweden Central)  
**App Service Plan:** B1

---

## Project Structure

```
Assignment 1/
├── EverydayRadius/                  ← Django project root
│   ├── config/
│   │   ├── settings.py              ← GDAL paths, DB config, installed apps
│   │   ├── urls.py                  ← root URL dispatcher
│   │   └── wsgi.py
│   ├── neighbourhoods/              ← main Django app
│   │   ├── models.py                ← PointOfInterest, SavedPlace, MobileToken
│   │   ├── views.py                 ← all views: pages, API, 5 spatial queries, auth
│   │   ├── serializers.py           ← 5 DRF serializers
│   │   ├── urls.py                  ← all URL patterns
│   │   ├── admin.py                 ← Django admin registration
│   │   ├── migrations/              ← DB migration history
│   │   ├── management/commands/
│   │   │   └── load_sample_data.py  ← seeds 300+ Dublin/Galway POIs
│   │   ├── templates/neighbourhoods/
│   │   │   ├── base.html            ← shared layout (navbar, sidebar)
│   │   │   ├── index.html           ← main map (Leaflet, search, weather)
│   │   │   ├── saved.html           ← saved places grid + mini map
│   │   │   ├── my_places.html       ← user-submitted POI form
│   │   │   ├── compare.html         ← side-by-side neighbourhood comparison
│   │   │   ├── login.html
│   │   │   └── register.html
│   │   └── static/neighbourhoods/
│   │       ├── manifest.json        ← PWA manifest
│   │       └── sw.js                ← service worker
│   ├── nginx/default.conf           ← nginx reverse-proxy config
│   ├── Dockerfile                   ← local dev container
│   ├── Dockerfile.azure             ← production Azure container
│   ├── docker-compose.yml           ← local: web + db + nginx + pgadmin
│   ├── compose.azure.yml            ← Azure deployment compose
│   └── requirements.txt
└── EverydayRadius-mobile/           ← Cordova project
    ├── www/index.html               ← entire mobile UI (single-page)
    ├── config.xml                   ← Cordova config, permissions, platform
    └── platforms/android/           ← generated Gradle Android project
```

---

## Database & PostGIS Models

**File:** `neighbourhoods/models.py`

### PointOfInterest

```python
class PointOfInterest(models.Model):
    CATEGORY_CHOICES = [
        ('food', 'Food & Drink'), ('supermarket', 'Supermarket'),
        ('transport', 'Public Transport'), ('park', 'Park & Green Space'),
        ('shopping', 'Shopping'), ('school', 'School & Education'),
        ('nightlife', 'Nightlife'), ('health', 'Health & Pharmacy'),
    ]

    name        = models.CharField(max_length=200)
    category    = models.CharField(max_length=50, choices=CATEGORY_CHOICES, db_index=True)
    address     = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True)
    location    = models.PointField(srid=4326)          # WGS84 — GiST indexed
    is_user_submitted = models.BooleanField(default=False)
    submitted_by      = models.ForeignKey(User, null=True, ...)
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['category'], name='poi_category_idx'),
            GistIndex(fields=['location'], name='poi_location_gist'),  # spatial index
        ]
```

The `location` field is a `PointField(srid=4326)` — WGS84 coordinates stored natively in PostGIS. The `GistIndex` on `location` means every spatial query (`ST_DWithin`, `distance_lte`, `location__within`) hits the R-tree index instead of doing a full table scan.

### SavedPlace

```python
class SavedPlace(models.Model):
    user        = models.ForeignKey(User, null=True, ...)   # authenticated users
    session_key = models.CharField(max_length=40, db_index=True)  # anonymous fallback
    poi         = models.ForeignKey(PointOfInterest, on_delete=CASCADE)
    saved_at    = models.DateTimeField(auto_now_add=True)
```

Dual-ownership: saved places are linked to a logged-in user by FK, or to an anonymous session by `session_key`. Both the browser and Cordova app use the same endpoint — the backend resolves the owner via `_saved_filter()`.

### MobileToken

```python
class MobileToken(models.Model):
    user       = models.ForeignKey(User, on_delete=CASCADE)
    token      = models.CharField(max_length=64, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
```

Generated with `secrets.token_hex(32)`. Token auth is necessary here because Cordova runs from `file://` — session cookies don't survive app restarts on mobile.

---

## Five Spatial Queries

**File:** `neighbourhoods/views.py`

All five queries use the GeoDjango ORM with the PostGIS backend. The GiST index on `location` is used by all of them.

| # | Query | Method | Endpoint |
|---|---|---|---|
| 1 | Radius search | `distance_lte` + `Distance` annotate | `GET /api/pois/radius/` |
| 2 | Nearest N | `annotate(Distance)` + `order_by` | `GET /api/pois/nearest/` |
| 3 | Polygon search | `location__within` | `POST /api/pois/within-polygon/` |
| 4 | ST_DWithin (geography) | Raw SQL, spheroid metres | `GET /api/pois/dwithin/` |
| 5 | Category density | `values` + `annotate(Count)` | `GET /api/pois/density/` |

### Query 1 — Radius Search (`distance_lte`)

**Endpoint:** `GET /api/pois/radius/?lat=&lon=&radius=&category=`

```python
center = Point(lon, lat, srid=4326)
qs = (
    PointOfInterest.objects
    .filter(location__distance_lte=(center, D(km=radius_km)))
    .annotate(distance=Distance('location', center))
    .order_by('distance')
)
```

Returns a GeoJSON `FeatureCollection` with a `distance_m` annotation on each feature. This is the main query powering the map — every marker and sidebar card comes from this endpoint.

![API — Query 1 radius response, GeoJSON FeatureCollection, HTTP 200](screenshots/26_api_query1_radius_response.png)

The map has three view modes — markers, cluster, and heatmap — all rendered on the client from the same GeoJSON response:

**Markers view** — individual colour-coded POI markers with popup on click:

![Map — Grafton Street, Food, Markers](screenshots/01_map_grafton_food_markers.png)

**Cluster view** — Leaflet.markercluster groups nearby markers at lower zoom levels:

![Map — Grafton Street, Food, Cluster](screenshots/02_map_grafton_food_cluster.png)

**Heatmap view** — Leaflet.heat renders POI density as a colour gradient:

![Map — Grafton Street, Food, Heatmap](screenshots/03_map_grafton_food_heatmap.png)

The Cork search below shows all 8 categories active at once, with the weather panel (XWeather API) and Neighbourhood Score sidebar visible:

![Map — Cork, all categories, weather](screenshots/17_map_cork_weather.png)

### Query 2 — Nearest N POIs (`annotate + Distance + order_by`)

**Endpoint:** `GET /api/pois/nearest/?lat=&lon=&limit=`

```python
center = Point(lon, lat, srid=4326)
qs = (
    PointOfInterest.objects
    .annotate(distance=Distance('location', center))
    .order_by('distance')
)[:limit]
```

Returns the closest N places regardless of category, sorted by distance. Used in the mobile app's nearby view.

![API — Query 2 nearest response, results sorted by distance_m, HTTP 200](screenshots/27_api_query2_nearest_response.png)

### Query 3 — Polygon Search (`location__within`)

**Endpoint:** `POST /api/pois/within-polygon/`

```python
polygon = GEOSGeometry(json.dumps(request.data['polygon']), srid=4326)
qs = PointOfInterest.objects.filter(location__within=polygon)
```

Accepts a GeoJSON `Polygon` geometry drawn via the Draw tool on the map. Returns all POIs whose `location` falls inside the polygon. The geometry is parsed with `GEOSGeometry` and passed directly into the ORM filter.

The polygon is drawn using `L.Draw.Polygon` (Leaflet.draw), configured in `index.html` under the `drawControl` initialisation block. Once drawn, vertices are editable — drag any handle to reshape the polygon and re-query (`L.EditToolbar.Edit`); the results panel updates live. The sidebar hint *"Drag handles or markers to edit features"* confirms edit mode is active.

![Polygon drawn over Galway — 160 POIs listed in sidebar](screenshots/30_polygon_draw.png)

![Edit mode — drag handles reshape the polygon; Save/Cancel toolbar visible](screenshots/31_polygon_edit.png)

### Query 4 — `ST_DWithin` on Geography Type (index-optimised, raw SQL)

**Endpoint:** `GET /api/pois/dwithin/?lat=&lon=&radius=&category=`

```python
with connection.cursor() as cursor:
    sql = """
        SELECT id, name, category, address,
               ST_Y(location::geometry) AS latitude,
               ST_X(location::geometry) AS longitude,
               ST_Distance(
                   location::geography,
                   ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography
               ) AS distance_m
        FROM neighbourhoods_pointofinterest
        WHERE ST_DWithin(
            location::geography,
            ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
            %s
        )
        ORDER BY distance_m
    """
    cursor.execute(sql, [lon, lat, lon, lat, radius_m])
```

The `::geography` cast makes PostGIS measure in **metres on the spheroid** rather than flat-plane degrees, giving more accurate results. It also uses the GiST index fully. The difference from Query 1 is that this one drops to raw SQL for direct control over the query execution.

![API — Query 4 ST_DWithin response, spheroid distances, HTTP 200](screenshots/28_api_query4_dwithin_response.png)

### Query 5 — Category Density (`annotate + Count`)

**Endpoint:** `GET /api/pois/density/?lat=&lon=&radius=`

```python
center = Point(lon, lat, srid=4326)
qs = (
    PointOfInterest.objects
    .filter(location__distance_lte=(center, D(km=radius_km)))
    .values('category')
    .annotate(count=Count('id'))
    .order_by('-count')
)
```

Groups POIs by category within the given radius and returns the counts. The UI uses this to draw the **Neighbourhood Score** bar chart in the sidebar — one spatial filter and one `GROUP BY`, all done in the database.

![API — Query 5 category density response, counts per category, HTTP 200](screenshots/29_api_query5_density_response.png)

---

## REST API (Django REST Framework)

**File:** `neighbourhoods/urls.py`  
**Base URL:** `https://everydayradius-app.azurewebsites.net`

### POI Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/pois/` | GET | List all POIs — filter: `?category=food`, `?is_user_submitted=true`, `?mine=true` |
| `/api/pois/` | POST | Create a user-submitted POI |
| `/api/pois/<id>/` | GET | Single POI detail |
| `/api/pois/<id>/` | PUT / PATCH | Update POI |
| `/api/pois/<id>/` | DELETE | Delete POI |
| `/api/pois/radius/` | GET | Spatial Query 1 — radius (km) |
| `/api/pois/nearest/` | GET | Spatial Query 2 — nearest N |
| `/api/pois/within-polygon/` | POST | Spatial Query 3 — polygon |
| `/api/pois/dwithin/` | GET | Spatial Query 4 — ST_DWithin (metres) |
| `/api/pois/density/` | GET | Spatial Query 5 — category density |

### Saved Places Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/saved/` | GET | List saved places (user or session) |
| `/api/saved/` | POST `{"poi_id": N}` | Save a place |
| `/api/saved/<poi_id>/` | DELETE | Remove saved place |

### Mobile Auth Endpoints (token-based, CSRF-exempt)

| Endpoint | Method | Description |
|---|---|---|
| `/api/auth/login/` | POST | Mobile login — returns `X-Mobile-Token` |
| `/api/auth/register/` | POST | Mobile register |
| `/api/auth/me/` | GET | Validate token, return username |

### Utility Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/health/` | GET | PostGIS version + status |
| `/api/weather/` | GET `?lat=&lon=` | XWeather proxy — current conditions |
| `/api/geocode/` | GET `?q=` | Nominatim geocoding proxy |
| `/api/country/` | GET `?name=Ireland` | World Bank country data |

---

## DRF Serializers

**File:** `neighbourhoods/serializers.py`

Five serialisers cover the full read/write surface:

| Serialiser | Purpose |
|---|---|
| `POIListSerializer` | Compact listing — name, category, lat/lon, `is_user_submitted` |
| `POIDetailSerializer` | Full detail — adds address, description, timestamps |
| `POIGeoJSONSerializer` | Extends `GeoFeatureModelSerializer` from `djangorestframework-gis` — native GeoJSON output |
| `POICreateSerializer` | Write endpoint — accepts `latitude`/`longitude` floats and converts to `Point(lon, lat, srid=4326)` |
| `SavedPlaceSerializer` | Nested `POIDetailSerializer` inside each saved record |

```python
class POICreateSerializer(serializers.ModelSerializer):
    latitude  = serializers.FloatField(write_only=True)
    longitude = serializers.FloatField(write_only=True)

    def create(self, validated_data):
        lat = validated_data.pop('latitude')
        lon = validated_data.pop('longitude')
        validated_data['location'] = Point(lon, lat, srid=4326)  # lon first — GIS convention
        return super().create(validated_data)
```

Using `GeoFeatureModelSerializer` for the GeoJSON serialiser means the geometry field is serialised automatically — no manual coordinate extraction needed.

---

## Authentication — Dual System

**File:** `neighbourhoods/views.py`

Two auth systems run in parallel — one for the browser, one for the Cordova app.

### Browser (Session-based)

```
GET/POST /accounts/login/      → Django authenticate() + login()
GET/POST /accounts/register/   → User.objects.create_user()
POST     /accounts/logout/     → Django logout()
```

Standard Django session cookies + CSRF tokens. The register page below shows the form — on submit it calls `User.objects.create_user()` and logs the user in straight away:

![Register page](screenshots/12_register_page.png)

### Mobile App (Token-based)

Cordova runs from `file://` — `Origin: null` on every request, so session cookies set by `Set-Cookie` don't persist when the app is closed.

```python
# On POST /api/auth/login/ — generates a 64-char hex token
MobileToken.objects.filter(user=user).delete()   # rotate: one token per user
token = secrets.token_hex(32)
MobileToken.objects.create(user=user, token=token)
return Response({'token': token, 'username': user.username})

# Token resolution helper (views.py)
def _token_user(request):
    token = request.headers.get('X-Mobile-Token', '').strip()
    if not token:
        return None
    return MobileToken.objects.select_related('user').get(token=token).user

# Used in every protected endpoint
user = _token_user(request) or request.user
```

The mobile app stores the token in `localStorage` and injects `X-Mobile-Token: <token>` on every `fetch()` call via a wrapper function:

```javascript
function apiFetch(url, opts) {
    opts = opts || {};
    if (mobileToken) {
        opts.headers = Object.assign({'X-Mobile-Token': mobileToken}, opts.headers || {});
    }
    return fetch(url, opts);
}
```

The login/register endpoints use `@authentication_classes([])` to skip DRF's SessionAuthentication CSRF check, since those endpoints are called from `file://`.

---

## External APIs

### XWeather (Weather Data)

**Where used:** Sidebar weather panel after a search — temperature °C, humidity %, wind m/s, description  
**Endpoint:** `GET /api/weather/?lat=&lon=`  
**Cache:** 10 minutes per coordinate (rounded to 3 decimal places)  
**Credentials:** `XWEATHER_CLIENT_ID` and `XWEATHER_CLIENT_SECRET` stored as Azure App Settings — not in Git

```python
cache_key = f'weather_{round(lat, 3)}_{round(lon, 3)}'
cached = cache.get(cache_key)
if cached:
    return Response(cached)
# ... fetch from XWeather, extract period[0], cache for 600s
```

The Cork screenshot above shows the weather panel live: **9.68°C, Partly Cloudy, Humidity 94%, Wind 2.22 m/s**.

### Nominatim (Geocoding)

**Where used:** Search bar — type any address → map flies to result  
**Endpoint:** `GET /api/geocode/?q=Grafton+Street+Dublin`  
**Why proxied:** OSM requires a valid `User-Agent` header; calls straight from the browser or from `file://` don't include one and get rate-limited

```python
req = urllib.request.Request(
    f'{NOMINATIM_URL}?{params}',
    headers={'User-Agent': 'EverydayRadius/1.0 (TU Dublin)'},
)
```

### World Bank API (Country Context)

**Where used:** Compare page → Country vs Country tab  
**Endpoint:** `GET /api/country/?name=Ireland`  
**Returns:** name, ISO codes, capital, region, income level, population, area km²  
**Cache:** 24 hours — country stats don't change day to day

The screenshot below shows Spain vs Germany pulled live from the World Bank API:

![Compare — Country vs Country (Spain vs Germany)](screenshots/10_compare_country_spain_germany.png)

---

## PWA — Progressive Web App

**Files:**
- `neighbourhoods/static/neighbourhoods/manifest.json` — app identity, icons, display mode
- `neighbourhoods/static/neighbourhoods/sw.js` — service worker

The app is installable on Chrome/Edge desktop and Android ("Add to Home Screen") and runs in `standalone` display mode (no browser chrome).

**Service Worker caching strategy:**

| Resource type | Strategy |
|---|---|
| OSM map tiles | Cache-first (`er-tiles-v1` cache) |
| `/api/*` endpoints | Network-first with cache fallback |
| `/static/` assets | Cache-first |
| HTML pages | Network-first with offline fallback |
| Precached pages | `/`, `/saved/`, `/my-places/`, `/about/` |

Tiles are cached so the map still works in areas already visited, even offline. API responses fall back to the last cached version if there's no network.

**To install on Chrome:**
1. Open `https://everydayradius-app.azurewebsites.net` in Chrome
2. Click the install icon (↓ or ⊕) in the address bar
3. App opens as a standalone window

The install prompt appears in the browser address bar once the manifest and service worker are detected:

![PWA — install prompt in Chrome](screenshots/23_pwa_install_prompt.png)

Once installed, the app runs in its own window with no browser chrome and its own dock icon:

![PWA — running as standalone app](screenshots/24_pwa_standalone_window.png)

---

## Cordova Android App

**Location:** `EverydayRadius-mobile/`  
**Target:** Android API 34 (Android 14)

The Cordova project wraps the same frontend in a native WebView and adds four plugins for device features:

| Plugin | Purpose |
|---|---|
| `cordova-plugin-geolocation` | GPS location (`navigator.geolocation`) — feeds search origin |
| `cordova-plugin-network-information` | Detect offline/online (`navigator.connection`) — shows offline banner |
| `cordova-plugin-device` | Device info (OS, model, UUID) |
| `cordova-plugin-statusbar` | Status bar colour and style on Android |

The whole mobile UI lives in `www/index.html` — Leaflet map, login modal, saved places, search bar — all rendered inside the WebView. Because it runs from `file://`, it uses token auth instead of session cookies.

The screenshots below show the Android APK running on a real device — Dawson Street, Dublin, Supermarket category, 1 km radius. The Neighbourhood Score is calculated from Query 5 (`category_density`) and shown below the map:

![Android — Dawson Street supermarkets, neighbourhood score](screenshots/15_android_dawson_supermarket_score.png)

Scrolling down, the View all button shows the full results list sorted by distance:

![Android — Dawson Street supermarket list](screenshots/16_android_dawson_supermarket_list.png)

**Build the APK:**

```bash
export JAVA_HOME="/Library/Java/JavaVirtualMachines/temurin-17.jdk/Contents/Home"
export ANDROID_HOME="$HOME/Library/Android/sdk"
export PATH="/opt/homebrew/opt/gradle@8/bin:$ANDROID_HOME/platform-tools:$PATH"

cd EverydayRadius-mobile
cordova build android

# Output: platforms/android/app/build/outputs/apk/debug/app-debug.apk
```

**Install on a device:**

```bash
adb install platforms/android/app/build/outputs/apk/debug/app-debug.apk
```

---

## Docker & Azure Deployment

### Dockerfile (`Dockerfile.azure`)

```dockerfile
FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
        binutils gdal-bin libgdal-dev libgeos-dev libproj-dev openssh-server \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000 2222

CMD ["sh", "-c",
  "/usr/sbin/sshd && \
   python manage.py migrate --noinput && \
   python manage.py load_sample_data && \
   python manage.py collectstatic --noinput && \
   gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 2 --timeout 120"]
```

The startup sequence runs `migrate` → `load_sample_data` → `collectstatic` → Gunicorn, so a fresh deployment always has data ready. GDAL, GEOS, and PROJ are installed from apt — GeoDjango requires these system libraries to work.

### Local docker-compose (`docker-compose.yml`)

Three containers run locally via `docker compose up`:

```
er_web    → Django + Gunicorn (Dockerfile.azure)
er_db     → postgis/postgis:16-3.4 with healthcheck
er_nginx  → nginx:1.27-alpine reverse proxy (port 80 → 8000)
```

The screenshot below shows `docker ps` with all three containers running locally:

![docker ps — local containers running](screenshots/18_docker_ps_local_containers.png)

The `er_db` and `er_web` containers share a private `backend` Docker network. The `er_web` and `er_nginx` containers share a `frontend` network. The database is never exposed on a public port.

### Azure Infrastructure

| Resource | Details |
|---|---|
| Resource Group | `everydayradius-rg` (Sweden Central) |
| App Service Plan | B1 (Linux) |
| Web App | `everydayradius-app` |
| Container Registry | `everydayradiusacr` (Basic) |
| Container image | `everydayradiusacr.azurecr.io/everydayradius:latest` |
| Database | Supabase PostgreSQL 16 + PostGIS 3.4 (eu-west-1) |

The Azure Overview page confirms the container is live — Status: **Running**, Runtime status: **Healthy**, Container Image: `everydayradiusacr.azurecr.io/everydayradius:latest`:

![Azure Overview — Running, Healthy](screenshots/19_azure_overview_running_healthy.png)

### Container Startup Logs (Azure)

The Deployment Center logs show the full startup sequence on Azure. Each restart runs migrations, seeds data, collects static files, then boots Gunicorn with 2 workers:

![Azure Deployment Center logs — Gunicorn startup](screenshots/20_azure_deployment_logs_gunicorn1.png)

![Azure Deployment Center logs — Gunicorn workers booted](screenshots/21_azure_deployment_logs_gunicorn2.png)

Key lines visible in the logs:
```
Running migrations: No migrations to apply.
Sample data already exists. Skipping.
175 static files copied to '/app/staticfiles'.
[INFO] Starting gunicorn 23.0.0
[INFO] Listening at: http://0.0.0.0:8000
[INFO] Booting worker with pid: 17
[INFO] Booting worker with pid: 18
```

### Rebuild & Deploy

```bash
az login
az acr login --name everydayradiusacr

# Build for AMD64 — required when building from Apple Silicon
docker buildx build --platform linux/amd64 -f Dockerfile.azure \
    -t everydayradiusacr.azurecr.io/everydayradius:latest .

docker push everydayradiusacr.azurecr.io/everydayradius:latest

az webapp restart --name everydayradius-app --resource-group everydayradius-rg
```

### Environment Variables (Azure App Settings)

| Setting | Description |
|---|---|
| `SECRET_KEY` | Django secret key |
| `DATABASE_URL` | Supabase PostgreSQL connection string |
| `XWEATHER_CLIENT_ID` | XWeather API client ID |
| `XWEATHER_CLIENT_SECRET` | XWeather API secret |
| `ALLOWED_HOSTS` | `everydayradius-app.azurewebsites.net` |

Credentials are set in Azure Portal → `everydayradius-app` → Configuration → Application settings. They are not stored in the Git repo or the Docker image.

![Azure Environment Variables — all credentials stored as App Settings](screenshots/22_azure_env_variables.png)

---

## Django Admin

The Django admin at `/admin/` gives full access to the database — all POIs, saved places, and registered users can be viewed and managed from there.

The Users list below shows all accounts registered through the web UI, including `beatrice_maria` which was created through the register form. Each user is added via `User.objects.create_user()` in `views.py` and shows up here immediately:

![Django Admin — Users list](screenshots/13_django_admin_users.png)

The Points of Interest list shows all seeded and user-submitted POIs, filterable by category:

![Django Admin — Points of Interest](screenshots/14_django_admin_pois.png)

---

## Saved Places & My Places

Registered users can save any POI to their account. Saved places are stored with a user FK in the `SavedPlace` model and are accessible from both the browser and the mobile app.

![Saved Places page](screenshots/05_saved_places_page.png)

Users can also submit their own POIs through the My Places form. It takes a name, category, description, address, and coordinates — either typed manually or placed as a pin on the embedded map:

![My Places — Add POI form](screenshots/06_my_places_add_poi.png)

After submitting, the POI appears in the "My submitted places" tab:

![My Places — submitted POI visible](screenshots/07_my_places_submitted.png)

---

## Compare Feature

The Compare page (`/compare/`) lets users compare two locations side by side across four modes: Address vs Address, Neighbourhood, City vs City, and Country vs Country.

**Neighbourhood comparison** — Rathmines vs Portobello, 1 km radius, weighted scoring sliders:

![Compare — Neighbourhood (Rathmines vs Portobello)](screenshots/11_compare_neighbourhood_rathmines_portobello.png)

**City vs City** — Dublin vs Milan, scoring based on the PostGIS `category_density` query at 5 km radius:

![Compare — City vs City (Dublin vs Milan)](screenshots/08_compare_city_dublin_milan.png)

**Scores and verdict** — weighted average across all 8 categories, with a final verdict:

![Compare — scores and verdict](screenshots/09_compare_city_scores_verdict.png)

---

## Local Development

**Prerequisites:** Python 3.12+, GDAL/GEOS/PROJ (`brew install gdal` on macOS), PostgreSQL + PostGIS

```bash
cd "Assignment 1/EverydayRadius"
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Configure DB in .env (copy from .env.example)
python manage.py migrate
python manage.py load_sample_data   # seeds 300+ Dublin/Galway POIs
python manage.py runserver
```

Open `http://127.0.0.1:8000`

**Django Admin:**

```bash
python manage.py createsuperuser
# then visit http://127.0.0.1:8000/admin/
```

**Health check** (confirms PostGIS is connected and running):

![Health check — PostGIS connected, GEOS and PROJ active](screenshots/25_health_check_postgis.png)
