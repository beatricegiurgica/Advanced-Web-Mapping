import json
import logging
import secrets
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.geos import GEOSGeometry, Point
from django.contrib.gis.measure import D
from django.core.cache import cache
from django.db import connection
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from rest_framework import generics, status
from rest_framework.decorators import api_view, authentication_classes
from rest_framework.response import Response

from .models import MobileToken, PointOfInterest, SavedPlace
from .serializers import (
    POICreateSerializer,
    POIDetailSerializer,
    POIGeoJSONSerializer,
    POIListSerializer,
    SavedPlaceSerializer,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_or_create_session(request):
    """Ensure the session has a key so we can use it as an identifier."""
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key


def _token_user(request):
    """Resolve X-Mobile-Token header to a User via DB, or None."""
    token = request.headers.get('X-Mobile-Token', '').strip()
    if not token:
        return None
    try:
        return MobileToken.objects.select_related('user').get(token=token).user
    except MobileToken.DoesNotExist:
        return None


def _saved_filter(request):
    """Return kwargs to filter SavedPlace for the current user or session."""
    user = _token_user(request) or request.user
    if user and user.is_authenticated:
        return {'user': user}
    return {'session_key': _get_or_create_session(request)}


def _validate_coords(lat, lon):
    """Return (lat_float, lon_float) or raise ValueError with a message."""
    try:
        lat = float(lat)
        lon = float(lon)
    except (TypeError, ValueError):
        raise ValueError("lat and lon must be numeric.")
    if not (-90 <= lat <= 90):
        raise ValueError("lat must be between -90 and 90.")
    if not (-180 <= lon <= 180):
        raise ValueError("lon must be between -180 and 180.")
    return lat, lon


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def home(request):
    _get_or_create_session(request)
    return render(request, 'neighbourhoods/index.html')


def saved_places_page(request):
    _get_or_create_session(request)
    return render(request, 'neighbourhoods/saved.html')


def my_places_page(request):
    _get_or_create_session(request)
    return render(request, 'neighbourhoods/my_places.html')


def about_page(request):
    return render(request, 'neighbourhoods/about.html')


def compare_page(request):
    response = render(request, 'neighbourhoods/compare.html')
    response['Cache-Control'] = 'no-store, no-cache, must-revalidate'
    response['Pragma'] = 'no-cache'
    return response


# ---------------------------------------------------------------------------
# Authentication views
# ---------------------------------------------------------------------------

def login_view(request):
    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect(request.GET.get('next', '/'))
        error = 'Invalid username or password.'
    return render(request, 'neighbourhoods/login.html', {'error': error})


def logout_view(request):
    logout(request)
    return redirect('/')


def register_view(request):
    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')
        if not username or not password1:
            error = 'Username and password are required.'
        elif password1 != password2:
            error = 'Passwords do not match.'
        elif User.objects.filter(username=username).exists():
            error = 'That username is already taken.'
        elif len(password1) < 8:
            error = 'Password must be at least 8 characters.'
        else:
            user = User.objects.create_user(username=username, password=password1)
            login(request, user)
            return redirect('/')
    return render(request, 'neighbourhoods/register.html', {'error': error})


# ---------------------------------------------------------------------------
# Mobile API — CSRF-exempt JSON login/register for Cordova app
# ---------------------------------------------------------------------------

@csrf_exempt
@api_view(['POST'])
@authentication_classes([])
def api_login(request):
    username = request.data.get('username', '').strip()
    password = request.data.get('password', '')
    if not username or not password:
        return Response({'error': 'Username and password required.'}, status=400)
    user = authenticate(request, username=username, password=password)
    if user is None:
        return Response({'error': 'Invalid username or password.'}, status=401)
    login(request, user)
    MobileToken.objects.filter(user=user).delete()
    token = secrets.token_hex(32)
    MobileToken.objects.create(user=user, token=token)
    return Response({'username': user.username, 'ok': True, 'token': token})


@csrf_exempt
@api_view(['POST'])
@authentication_classes([])
def api_register(request):
    username = request.data.get('username', '').strip()
    password = request.data.get('password', '')
    if not username or not password:
        return Response({'error': 'Username and password required.'}, status=400)
    if len(password) < 8:
        return Response({'error': 'Password must be at least 8 characters.'}, status=400)
    if User.objects.filter(username=username).exists():
        return Response({'error': 'That username is already taken.'}, status=400)
    user = User.objects.create_user(username=username, password=password)
    login(request, user)
    token = secrets.token_hex(32)
    MobileToken.objects.create(user=user, token=token)
    return Response({'username': user.username, 'ok': True, 'token': token})


@csrf_exempt
@api_view(['GET'])
@authentication_classes([])
def api_me(request):
    user = _token_user(request) or request.user
    if user and user.is_authenticated:
        token_obj = MobileToken.objects.filter(user=user).order_by('-created_at').first()
        if not token_obj:
            token_obj = MobileToken.objects.create(user=user, token=secrets.token_hex(32))
        return Response({'username': user.username, 'authenticated': True, 'token': token_obj.token})
    return Response({'authenticated': False})



@api_view(['GET'])
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT PostGIS_Version();")
            postgis_version = cursor.fetchone()[0]
        return Response({'status': 'ok', 'postgis': postgis_version})
    except Exception as exc:
        logger.error("Health check failed: %s", exc)
        return Response({'status': 'error', 'detail': str(exc)}, status=503)


# ---------------------------------------------------------------------------
# CRUD — Points of Interest
# ---------------------------------------------------------------------------

class POIListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/pois/          — paginated list; filter by ?category=food&search=tesco&mine=true
    POST /api/pois/          — create a user-submitted POI (login required)
    """
    filterset_fields = ['category', 'is_user_submitted']
    search_fields = ['name', 'address', 'description']
    ordering_fields = ['name', 'category', 'created_at']

    def get_queryset(self):
        qs = PointOfInterest.objects.all()
        if self.request.query_params.get('mine') == 'true' and self.request.user.is_authenticated:
            qs = qs.filter(submitted_by=self.request.user)
        return qs

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return POICreateSerializer
        return POIListSerializer

    def perform_create(self, serializer):
        user = self.request.user if self.request.user.is_authenticated else None
        serializer.save(is_user_submitted=True, submitted_by=user)


class POIDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET/PUT/PATCH/DELETE  /api/pois/<pk>/
    """
    queryset = PointOfInterest.objects.all()

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return POICreateSerializer
        return POIDetailSerializer


# ---------------------------------------------------------------------------
# Spatial Query 1 — POIs within a radius  (PostGIS: ST_DWithin on geography)
# ---------------------------------------------------------------------------

@api_view(['GET'])
def pois_within_radius(request):
    """
    GET /api/pois/radius/?lat=&lon=&radius=&category=

    Uses ST_DWithin on the geography cast so the GiST index is used and
    distances are computed in metres on the earth's surface.
    """
    lat_raw = request.query_params.get('lat')
    lon_raw = request.query_params.get('lon')
    radius_raw = request.query_params.get('radius', '1.0')
    category = request.query_params.get('category', '').strip()

    if not lat_raw or not lon_raw:
        return Response(
            {'error': 'lat and lon are required.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        lat, lon = _validate_coords(lat_raw, lon_raw)
        radius_km = float(radius_raw)
        if radius_km <= 0 or radius_km > 100:
            raise ValueError("radius must be between 0 and 100 km.")
    except ValueError as exc:
        return Response({'error': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    center = Point(lon, lat, srid=4326)
    qs = (
        PointOfInterest.objects
        .filter(location__distance_lte=(center, D(km=radius_km)))
        .annotate(distance=Distance('location', center))
        .order_by('distance')
    )
    if category:
        qs = qs.filter(category=category)

    saved_ids = set(
        SavedPlace.objects.filter(**_saved_filter(request))
        .values_list('poi_id', flat=True)
    )

    features = []
    for poi in qs:
        features.append({
            'type': 'Feature',
            'geometry': {'type': 'Point', 'coordinates': [poi.location.x, poi.location.y]},
            'properties': {
                'id': poi.id,
                'name': poi.name,
                'category': poi.category,
                'category_display': poi.get_category_display(),
                'address': poi.address,
                'description': poi.description,
                'distance_m': round(poi.distance.m, 1),
                'is_saved': poi.id in saved_ids,
                'is_user_submitted': poi.is_user_submitted,
            },
        })

    return Response({
        'type': 'FeatureCollection',
        'center': {'lat': lat, 'lon': lon},
        'radius_km': radius_km,
        'count': len(features),
        'features': features,
    })


# ---------------------------------------------------------------------------
# Spatial Query 2 — Nearest N POIs
# ---------------------------------------------------------------------------

@api_view(['GET'])
def nearest_pois(request):
    """
    GET /api/pois/nearest/?lat=&lon=&limit=&category=
    """
    lat_raw = request.query_params.get('lat')
    lon_raw = request.query_params.get('lon')
    limit_raw = request.query_params.get('limit', '5')
    category = request.query_params.get('category', '').strip()

    if not lat_raw or not lon_raw:
        return Response({'error': 'lat and lon are required.'}, status=400)

    try:
        lat, lon = _validate_coords(lat_raw, lon_raw)
        limit = int(limit_raw)
        if limit < 1 or limit > 50:
            raise ValueError("limit must be between 1 and 50.")
    except ValueError as exc:
        return Response({'error': str(exc)}, status=400)

    center = Point(lon, lat, srid=4326)
    qs = (
        PointOfInterest.objects
        .annotate(distance=Distance('location', center))
        .order_by('distance')
    )
    if category:
        qs = qs.filter(category=category)
    qs = qs[:limit]

    return Response({
        'center': {'lat': lat, 'lon': lon},
        'count': qs.count(),
        'results': [
            {
                'id': poi.id,
                'name': poi.name,
                'category': poi.category,
                'category_display': poi.get_category_display(),
                'address': poi.address,
                'latitude': poi.location.y,
                'longitude': poi.location.x,
                'distance_m': round(poi.distance.m, 1),
            }
            for poi in qs
        ],
    })


# ---------------------------------------------------------------------------
# Spatial Query 3 — POIs within a drawn polygon
# ---------------------------------------------------------------------------

@api_view(['POST'])
@csrf_exempt
def pois_within_polygon(request):
    """
    POST /api/pois/within-polygon/
    Body: {"polygon": <GeoJSON Polygon geometry>, "category": "food"}
    """
    geojson = request.data.get('polygon')
    category = request.data.get('category', '').strip()

    if not geojson:
        return Response(
            {'error': 'A GeoJSON polygon geometry is required in the "polygon" field.'},
            status=400,
        )

    try:
        polygon = GEOSGeometry(json.dumps(geojson), srid=4326)
        if polygon.geom_type not in ('Polygon', 'MultiPolygon'):
            raise ValueError("Geometry must be Polygon or MultiPolygon.")
    except Exception as exc:
        return Response({'error': f'Invalid GeoJSON polygon: {exc}'}, status=400)

    qs = PointOfInterest.objects.filter(location__within=polygon)
    if category:
        qs = qs.filter(category=category)

    saved_ids = set(
        SavedPlace.objects.filter(**_saved_filter(request))
        .values_list('poi_id', flat=True)
    )

    features = [
        {
            'type': 'Feature',
            'geometry': {'type': 'Point', 'coordinates': [p.location.x, p.location.y]},
            'properties': {
                'id': p.id,
                'name': p.name,
                'category': p.category,
                'category_display': p.get_category_display(),
                'address': p.address,
                'description': p.description,
                'is_saved': p.id in saved_ids,
            },
        }
        for p in qs
    ]

    return Response({
        'type': 'FeatureCollection',
        'count': len(features),
        'features': features,
    })


# ---------------------------------------------------------------------------
# Spatial Query 4 — ST_DWithin on geography type (index-optimised)
# ---------------------------------------------------------------------------

@api_view(['GET'])
def pois_dwithin(request):
    """
    GET /api/pois/dwithin/?lat=&lon=&radius=&category=

    Intentional raw SQL to demonstrate ST_DWithin on the geography cast directly.
    The GeoDjango ORM's distance_lte uses a geometry cast (flat-plane degrees),
    whereas ST_DWithin on ::geography measures true metres on the spheroid and
    uses the GiST index more efficiently for large datasets.
    """
    lat_raw = request.query_params.get('lat')
    lon_raw = request.query_params.get('lon')
    radius_raw = request.query_params.get('radius', '1000')
    category = request.query_params.get('category', '').strip()

    if not lat_raw or not lon_raw:
        return Response({'error': 'lat and lon are required.'}, status=400)

    try:
        lat, lon = _validate_coords(lat_raw, lon_raw)
        radius_m = float(radius_raw)
        if radius_m <= 0 or radius_m > 100000:
            raise ValueError("radius must be between 0 and 100,000 metres.")
    except ValueError as exc:
        return Response({'error': str(exc)}, status=400)

    # ST_DWithin on geography columns uses the GiST index and measures in metres
    with connection.cursor() as cursor:
        sql = """
            SELECT
                id,
                name,
                category,
                address,
                description,
                ST_Y(location::geometry)  AS latitude,
                ST_X(location::geometry)  AS longitude,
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
            {category_filter}
            ORDER BY distance_m
        """.format(
            category_filter="AND category = %s" if category else ""
        )
        params = [lon, lat, lon, lat, radius_m]
        if category:
            params.append(category)
        cursor.execute(sql, params)
        cols = [c.name for c in cursor.description]
        rows = [dict(zip(cols, row)) for row in cursor.fetchall()]

    return Response({
        'query': 'ST_DWithin (geography, GiST-indexed)',
        'center': {'lat': lat, 'lon': lon},
        'radius_m': radius_m,
        'count': len(rows),
        'results': rows,
    })


# ---------------------------------------------------------------------------
# Spatial Query 5 — Category density within radius
# ---------------------------------------------------------------------------

@api_view(['GET'])
def category_density(request):
    """
    GET /api/pois/density/?lat=&lon=&radius=

    Returns a count of POIs per category within the given radius.
    Useful for neighbourhood scoring / heatmap visualisation.
    """
    lat_raw = request.query_params.get('lat')
    lon_raw = request.query_params.get('lon')
    radius_raw = request.query_params.get('radius', '2.0')

    if not lat_raw or not lon_raw:
        return Response({'error': 'lat and lon are required.'}, status=400)

    try:
        lat, lon = _validate_coords(lat_raw, lon_raw)
        radius_km = float(radius_raw)
    except ValueError as exc:
        return Response({'error': str(exc)}, status=400)

    center = Point(lon, lat, srid=4326)
    qs = (
        PointOfInterest.objects
        .filter(location__distance_lte=(center, D(km=radius_km)))
        .values('category')
        .annotate(count=Count('id'))
        .order_by('-count')
    )

    category_labels = dict(PointOfInterest.CATEGORY_CHOICES)
    return Response({
        'center': {'lat': lat, 'lon': lon},
        'radius_km': radius_km,
        'density': [
            {
                'category': row['category'],
                'label': category_labels.get(row['category'], row['category']),
                'count': row['count'],
            }
            for row in qs
        ],
    })


# ---------------------------------------------------------------------------
# Saved Places — user-based (authenticated) or session-based (anonymous)
# ---------------------------------------------------------------------------

@csrf_exempt
@api_view(['GET', 'POST'])
def saved_places(request):
    """
    GET  /api/saved/     — list saved places for this user or session
    POST /api/saved/     — save a POI  body: {"poi_id": 42}
    """
    filter_kwargs = _saved_filter(request)

    if request.method == 'GET':
        qs = SavedPlace.objects.filter(**filter_kwargs).select_related('poi')
        serializer = SavedPlaceSerializer(qs, many=True)
        return Response({'count': qs.count(), 'results': serializer.data})

    # POST — require authentication to save
    user = _token_user(request) or request.user
    if not (user and user.is_authenticated):
        return Response({'error': 'Login required to save places.', 'login_required': True}, status=401)

    poi_id = request.data.get('poi_id')
    if not poi_id:
        return Response({'error': 'poi_id is required.'}, status=400)

    poi = get_object_or_404(PointOfInterest, pk=poi_id)
    saved, created = SavedPlace.objects.get_or_create(
        user=user,
        poi=poi,
    )
    if not created:
        return Response({'error': 'Already saved.'}, status=400)

    return Response(SavedPlaceSerializer(saved).data, status=201)


@csrf_exempt
@api_view(['DELETE'])
def saved_place_delete(request, poi_id):
    """
    DELETE /api/saved/<poi_id>/   — remove a saved place
    """
    user = _token_user(request) or request.user
    if not (user and user.is_authenticated):
        return Response({'error': 'Login required.', 'login_required': True}, status=401)
    deleted, _ = SavedPlace.objects.filter(user=user, poi_id=poi_id).delete()
    if deleted == 0:
        return Response({'error': 'Not found in your saved places.'}, status=404)
    return Response(status=204)


# ---------------------------------------------------------------------------
# Weather — proxies XWeather API
# ---------------------------------------------------------------------------

XWEATHER_URL = "https://data.api.xweather.com/conditions/closest"


@api_view(['GET'])
def weather(request):
    """
    GET /api/weather/?lat=&lon=

    Proxies XWeather API to fetch current conditions for a coordinate.
    Proxies XWeather API with a 10-minute server-side cache.
    """
    lat_raw = request.query_params.get('lat')
    lon_raw = request.query_params.get('lon')

    if not lat_raw or not lon_raw:
        return Response({'error': 'lat and lon are required.'}, status=400)

    try:
        lat, lon = _validate_coords(lat_raw, lon_raw)
    except ValueError as exc:
        return Response({'error': str(exc)}, status=400)

    cache_key = f'weather_{round(lat, 3)}_{round(lon, 3)}'
    cached = cache.get(cache_key)
    if cached:
        return Response(cached)

    client_id = getattr(settings, 'XWEATHER_CLIENT_ID', '')
    client_secret = getattr(settings, 'XWEATHER_CLIENT_SECRET', '')

    if not client_id or not client_secret:
        return Response(
            {'error': 'Weather API credentials not configured. Set XWEATHER_CLIENT_ID and XWEATHER_CLIENT_SECRET.'},
            status=503,
        )

    try:
        params = urllib.parse.urlencode({
            'p': f'{lat},{lon}',
            'client_id': client_id,
            'client_secret': client_secret,
            'units': 'metric',
        })
        with urllib.request.urlopen(f'{XWEATHER_URL}?{params}', timeout=5) as resp:
            data = json.loads(resp.read().decode())
        period = data['response'][0]['periods'][0]
        result = {
            'temperature': period.get('tempC'),
            'feels_like': period.get('feelslikeC'),
            'humidity': period.get('humidity'),
            'wind_speed': period.get('windSpeedMPS'),
            'description': period.get('weather'),
            'icon': period.get('icon'),
        }
        cache.set(cache_key, result, 600)
        return Response(result)
    except urllib.error.HTTPError as exc:
        code = exc.code
        if code == 401:
            msg = 'XWeather rejected the credentials.'
        elif code == 400:
            msg = 'No weather data available for this location.'
        else:
            msg = f'XWeather returned HTTP {code}.'
        return Response({'error': msg}, status=502)
    except urllib.error.URLError:
        return Response({'error': 'Could not reach the weather service.'}, status=502)
    except (KeyError, IndexError):
        return Response({'error': 'Unexpected weather response format.'}, status=502)


# ---------------------------------------------------------------------------
# Geocode proxy — wraps Nominatim with a server-side User-Agent + caching
# ---------------------------------------------------------------------------

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"


@api_view(['GET'])
def geocode_proxy(request):
    """
    GET /api/geocode/?q=Grafton+Street+Dublin&limit=1
    Proxies Nominatim so the mobile app doesn't get rate-limited from file:// origin.
    """
    q = request.query_params.get('q', '').strip()
    if not q:
        return Response({'error': 'q is required.'}, status=400)
    limit = min(int(request.query_params.get('limit', 1)), 10)

    cache_key = f'geocode_{q.lower()}_{limit}'
    cached = cache.get(cache_key)
    if cached is not None:
        return Response(cached)

    params = urllib.parse.urlencode({
        'q': q, 'format': 'json', 'limit': limit, 'addressdetails': 1,
    })
    req = urllib.request.Request(
        f'{NOMINATIM_URL}?{params}',
        headers={
            'User-Agent': 'EverydayRadius/1.0 (TU Dublin FYP; contact=student@tudublin.ie)',
            'Accept-Language': 'en',
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode())
        cache.set(cache_key, data, 300)
        return Response(data)
    except urllib.error.URLError:
        return Response({'error': 'Geocoding service unavailable.'}, status=502)


# ---------------------------------------------------------------------------
# Country lookup — proxies World Bank API
# ---------------------------------------------------------------------------

WB_COUNTRY_URL = "https://api.worldbank.org/v2/country"
WB_POP_URL = "https://api.worldbank.org/v2/country/{iso}/indicator/SP.POP.TOTL"
WB_AREA_URL = "https://api.worldbank.org/v2/country/{iso}/indicator/AG.SRF.TOTL.K2"


@api_view(['GET'])
def country_lookup(request):
    """
    GET /api/country/?name=Ireland

    Proxies World Bank API to fetch country metadata.
    Cached for 24 hours — country data rarely changes.
    """
    name = request.query_params.get('name', '').strip()
    if not name or len(name) > 100:
        return Response({'error': 'name parameter required (max 100 chars).'}, status=400)

    cache_key = f'country_{name.lower()}'
    cached = cache.get(cache_key)
    if cached:
        return Response(cached)

    try:
        # Search World Bank by country name
        url = f'{WB_COUNTRY_URL}?format=json&per_page=300'
        with urllib.request.urlopen(url, timeout=8) as resp:
            raw = json.loads(resp.read().decode())
        countries_list = raw[1] if len(raw) > 1 else []

        # Find best match (case-insensitive)
        query = name.lower()
        match = None
        for c in countries_list:
            if c.get('name', '').lower() == query:
                match = c
                break
        if not match:
            for c in countries_list:
                if query in c.get('name', '').lower():
                    match = c
                    break
        if not match:
            return Response({'error': f'Country not found: "{name}"'}, status=404)

        iso = match['id']

        # Fetch population and area
        population = None
        area = None
        try:
            pop_url = WB_POP_URL.format(iso=iso) + '?format=json&mrv=1'
            with urllib.request.urlopen(pop_url, timeout=8) as r:
                pop_data = json.loads(r.read().decode())
            if len(pop_data) > 1 and pop_data[1]:
                population = pop_data[1][0].get('value')
        except Exception:
            pass
        try:
            area_url = WB_AREA_URL.format(iso=iso) + '?format=json&mrv=1'
            with urllib.request.urlopen(area_url, timeout=8) as r:
                area_data = json.loads(r.read().decode())
            if len(area_data) > 1 and area_data[1]:
                area = area_data[1][0].get('value')
        except Exception:
            pass

        result = {
            'name': match.get('name'),
            'iso2': match.get('iso2Code'),
            'iso3': match.get('id'),
            'capital': match.get('capitalCity') or '—',
            'region': match.get('region', {}).get('value') or '—',
            'income_level': match.get('incomeLevel', {}).get('value') or '—',
            'latitude': match.get('latitude'),
            'longitude': match.get('longitude'),
            'population': population,
            'area_km2': round(area) if area else None,
        }
        cache.set(cache_key, result, 86400)  # 24h
        return Response(result)

    except urllib.error.URLError:
        return Response({'error': 'Could not reach the World Bank API.'}, status=502)
