import requests
from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import render

from .models import City

XWEATHERMAP_URL = "https://data.api.xweather.com/conditions/closest"


def map_view(request):
    return render(request, 'weathermap/map.html')


def get_cities_json(request):
    cities = City.objects.all().values('id', 'name', 'country', 'latitude', 'longitude')
    return JsonResponse(list(cities), safe=False)


def get_weather(request, city_id):
    cache_key = f'weather_{city_id}'
    cached_data = cache.get(cache_key)
    if cached_data:
        return JsonResponse(cached_data)

    try:
        city = City.objects.get(id=city_id)
    except City.DoesNotExist:
        return JsonResponse({'error': 'City not found'}, status=404)

    client_id = getattr(settings, 'XWEATHER_CLIENT_ID', None)
    client_secret = getattr(settings, 'XWEATHER_CLIENT_SECRET', None)

    if not client_id or not client_secret:
        return JsonResponse(
            {'error': 'XWeather API credentials (XWEATHER_CLIENT_ID and XWEATHER_CLIENT_SECRET) are not configured'},
            status=503
        )

    params = {
        'p': f"{city.latitude},{city.longitude}",
        'client_id': client_id,
        'client_secret': client_secret,
        'units': 'metric',
    }

    try:
        response = requests.get(XWEATHERMAP_URL, params=params, timeout=5)
        response.raise_for_status()
        weather_data = response.json()

        period = weather_data['response'][0]['periods'][0]

        result = {
            'city': city.name,
            'country': city.country,
            'temperature': period.get('tempC'),
            'feels_like': period.get('feelslikeC'),
            'humidity': period.get('humidity'),
            'pressure': period.get('pressureMB'),
            'wind_speed': period.get('windSpeedMPS'),
            'description': period.get('weather'),
            'icon': period.get('icon'),
        }

        cache.set(cache_key, result, 600)
        return JsonResponse(result)

    except requests.exceptions.HTTPError as e:
        status = e.response.status_code
        if status == 401:
            message = 'XWeather rejected the API credentials'
        else:
            message = f'XWeather returned HTTP {status}'
        return JsonResponse({'error': message}, status=502)
    except requests.exceptions.RequestException:
        return JsonResponse({'error': 'Could not get a response from XWeather'}, status=502)
    except (KeyError, IndexError):
        return JsonResponse({'error': 'Unexpected response format from XWeather'}, status=502)
