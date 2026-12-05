from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.gis.geos import Point
from cities_api.models import City

class CityAPITestCase(APITestCase):
    """Test cases for Cities API"""

    def setUp(self):
        """Create test data"""
        self.dublin = City.objects.create(
            name='Dublin',
            country='Ireland',
            population=1400000,
            location=Point(-6.2603, 53.3498, srid=4326),
            is_capital=True
        )

        self.london = City.objects.create(
            name='London',
            country='United Kingdom',
            population=9000000,
            location=Point(-0.1278, 51.5074, srid=4326),
            is_capital=True
        )

    def test_city_list(self):
        """Test city list endpoint"""
        url = reverse('cities_api:city-list-create')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)
        self.assertIn('results', response.data)

    def test_city_detail(self):
        """Test city detail endpoint"""
        url = reverse('cities_api:city-detail', kwargs={'pk': self.dublin.pk})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Dublin')
        self.assertEqual(response.data['country'], 'Ireland')

    def test_city_creation(self):
        """Test creating a new city"""
        url = reverse('cities_api:city-list-create')
        data = {
            'name': 'Paris',
            'country': 'France',
            'population': 11000000,
            'latitude': 48.8566,
            'longitude': 2.3522,
            'is_capital': True
        }
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(City.objects.count(), 3)

    def test_city_filtering(self):
        """Test city filtering"""
        url = reverse('cities_api:city-list-create')
        response = self.client.get(url, {'country': 'Ireland'})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['name'], 'Dublin')

    def test_geojson_format(self):
        """Test GeoJSON output"""
        url = reverse('cities_api:city-geojson')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['type'], 'FeatureCollection')
        self.assertIn('features', response.data)

    def test_within_radius_query(self):
        """Test spatial within radius query"""
        url = reverse('cities_api:cities-within-radius')
        data = {
            'latitude': 53.0,
            'longitude': -6.0,
            'radius_km': 100
        }
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('cities', response.data)
        self.assertGreater(response.data['count'], 0)

    def test_statistics_endpoint(self):
        """Test statistics endpoint"""
        url = reverse('cities_api:city-statistics')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_cities'], 2)
        self.assertEqual(response.data['capitals_count'], 2)


# ── Week 5: Proximity Search Tests ───────────────────────────────────────────

class ProximitySearchTestCase(APITestCase):
    """Tests for the Week 5 nearest-city and radius proximity endpoints."""

    def setUp(self):
        self.dublin = City.objects.create(
            name='Dublin', country='Ireland', population=1400000,
            location=Point(-6.2603, 53.3498, srid=4326), is_capital=True,
        )
        self.london = City.objects.create(
            name='London', country='United Kingdom', population=9000000,
            location=Point(-0.1278, 51.5074, srid=4326), is_capital=True,
        )
        self.paris = City.objects.create(
            name='Paris', country='France', population=11000000,
            location=Point(2.3522, 48.8566, srid=4326), is_capital=True,
        )

    # ── /api/cities/nearest/ ─────────────────────────────────────────────────

    def test_nearest_valid_returns_200(self):
        url = reverse('cities_api:find-nearest-cities')
        resp = self.client.post(url, {'lat': 53.3498, 'lng': -6.2603}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('nearest_cities', resp.data)
        self.assertIn('total_found', resp.data)

    def test_nearest_ordered_by_distance(self):
        url = reverse('cities_api:find-nearest-cities')
        resp = self.client.post(url, {'lat': 53.3498, 'lng': -6.2603}, format='json')
        cities = resp.data['nearest_cities']
        # First result should be Dublin (distance ~ 0)
        self.assertEqual(cities[0]['name'], 'Dublin')
        # Distances must be non-decreasing
        distances = [c['distance_km'] for c in cities]
        self.assertEqual(distances, sorted(distances))

    def test_nearest_at_most_ten_results(self):
        url = reverse('cities_api:find-nearest-cities')
        resp = self.client.post(url, {'lat': 53.3498, 'lng': -6.2603}, format='json')
        self.assertLessEqual(resp.data['total_found'], 10)

    def test_nearest_missing_lat(self):
        url = reverse('cities_api:find-nearest-cities')
        resp = self.client.post(url, {'lng': -6.2603}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_nearest_non_numeric_coords(self):
        url = reverse('cities_api:find-nearest-cities')
        resp = self.client.post(url, {'lat': 'abc', 'lng': -6.2603}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_nearest_lat_out_of_range(self):
        url = reverse('cities_api:find-nearest-cities')
        resp = self.client.post(url, {'lat': 95.0, 'lng': -6.2603}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_nearest_lng_out_of_range(self):
        url = reverse('cities_api:find-nearest-cities')
        resp = self.client.post(url, {'lat': 53.3498, 'lng': 200.0}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    # ── /api/cities/radius/ ──────────────────────────────────────────────────

    def test_radius_valid_returns_200(self):
        url = reverse('cities_api:cities-within-radius-v2')
        resp = self.client.post(
            url, {'lat': 53.3498, 'lng': -6.2603, 'radius_km': 1000}, format='json'
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('cities', resp.data)
        self.assertIn('total_found', resp.data)
        self.assertIn('radius_km', resp.data)

    def test_radius_only_cities_inside_returned(self):
        url = reverse('cities_api:cities-within-radius-v2')
        # 1 km — only Dublin should come back
        resp = self.client.post(
            url, {'lat': 53.3498, 'lng': -6.2603, 'radius_km': 1}, format='json'
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        names = [c['name'] for c in resp.data['cities']]
        self.assertIn('Dublin', names)
        self.assertNotIn('London', names)
        self.assertNotIn('Paris', names)

    def test_radius_ordered_by_distance(self):
        url = reverse('cities_api:cities-within-radius-v2')
        resp = self.client.post(
            url, {'lat': 53.3498, 'lng': -6.2603, 'radius_km': 2000}, format='json'
        )
        distances = [c['distance_km'] for c in resp.data['cities']]
        self.assertEqual(distances, sorted(distances))

    def test_radius_default_100km_when_omitted(self):
        url = reverse('cities_api:cities-within-radius-v2')
        resp = self.client.post(url, {'lat': 53.3498, 'lng': -6.2603}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['radius_km'], 100.0)

    def test_radius_negative_rejected(self):
        url = reverse('cities_api:cities-within-radius-v2')
        resp = self.client.post(
            url, {'lat': 53.3498, 'lng': -6.2603, 'radius_km': -50}, format='json'
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_radius_zero_rejected(self):
        url = reverse('cities_api:cities-within-radius-v2')
        resp = self.client.post(
            url, {'lat': 53.3498, 'lng': -6.2603, 'radius_km': 0}, format='json'
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_radius_exceeds_20000_rejected(self):
        url = reverse('cities_api:cities-within-radius-v2')
        resp = self.client.post(
            url, {'lat': 53.3498, 'lng': -6.2603, 'radius_km': 25000}, format='json'
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_radius_non_numeric_radius_rejected(self):
        url = reverse('cities_api:cities-within-radius-v2')
        resp = self.client.post(
            url, {'lat': 53.3498, 'lng': -6.2603, 'radius_km': 'far'}, format='json'
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_radius_invalid_coords_rejected(self):
        url = reverse('cities_api:cities-within-radius-v2')
        resp = self.client.post(
            url, {'lat': -100, 'lng': -6.2603, 'radius_km': 500}, format='json'
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)