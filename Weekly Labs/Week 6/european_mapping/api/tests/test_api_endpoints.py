from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.gis.geos import Point, MultiPolygon, Polygon
from cities.models import City
from regions.models import Region


def make_city(**kwargs):
    defaults = {
        'name': 'TestCity',
        'country': 'TestCountry',
        'population': 1000000,
        'latitude': 51.5,
        'longitude': -0.1,
        'city_type': 'major',
        'gdp_per_capita': 40000,
        'unemployment_rate': 5.0,
    }
    defaults.update(kwargs)
    return City.objects.create(**defaults)


def make_region(**kwargs):
    bounds = kwargs.pop('bounds', (-1, 51, 1, 52))
    minx, miny, maxx, maxy = bounds
    ring = [(minx, miny), (maxx, miny), (maxx, maxy), (minx, maxy), (minx, miny)]
    geom = MultiPolygon(Polygon(ring, srid=4326), srid=4326)
    defaults = {
        'name': 'TestRegion',
        'country': 'TestCountry',
        'region_code': 'TR01',
        'region_type': 'state',
        'total_population': 5000000,
        'population_density': 200,
        'area_km2': 25000,
        'geometry': geom,
    }
    defaults.update(kwargs)
    return Region.objects.create(**defaults)


class CityListAPITest(APITestCase):
    def setUp(self):
        make_city(name='London', country='United Kingdom', population=9000000, city_type='capital')
        make_city(name='Berlin', country='Germany', population=3700000, city_type='capital')
        make_city(name='Munich', country='Germany', population=1500000, city_type='major')

    def test_list_returns_200(self):
        resp = self.client.get('/api/cities/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_list_returns_feature_collection(self):
        resp = self.client.get('/api/cities/')
        self.assertEqual(resp.data['type'], 'FeatureCollection')

    def test_list_returns_all_cities(self):
        resp = self.client.get('/api/cities/')
        self.assertEqual(len(resp.data['features']), 3)

    def test_filter_by_country(self):
        resp = self.client.get('/api/cities/?country=Germany')
        self.assertEqual(len(resp.data['features']), 2)

    def test_filter_by_city_type(self):
        resp = self.client.get('/api/cities/?city_type=capital')
        self.assertEqual(len(resp.data['features']), 2)

    def test_filter_by_population_min(self):
        resp = self.client.get('/api/cities/?population_min=5000000')
        names = [f['properties']['name'] for f in resp.data['features']]
        self.assertIn('London', names)
        self.assertNotIn('Munich', names)


class CityGeoJSONFeatureTest(APITestCase):
    def setUp(self):
        make_city(name='Paris', country='France', population=10000000, city_type='capital')

    def test_response_is_feature_collection(self):
        resp = self.client.get('/api/cities/')
        self.assertEqual(resp.data['type'], 'FeatureCollection')

    def test_features_have_geometry(self):
        resp = self.client.get('/api/cities/')
        for feature in resp.data['features']:
            self.assertEqual(feature['type'], 'Feature')
            self.assertIn('geometry', feature)
            self.assertEqual(feature['geometry']['type'], 'Point')

    def test_features_have_properties(self):
        resp = self.client.get('/api/cities/')
        for feature in resp.data['features']:
            self.assertIn('properties', feature)
            self.assertIn('name', feature['properties'])


class CityNearbyAPITest(APITestCase):
    def setUp(self):
        make_city(name='London', country='UK', latitude=51.5, longitude=-0.1, population=9000000)
        make_city(name='Paris', country='France', latitude=48.8, longitude=2.3, population=10000000)
        make_city(name='Athens', country='Greece', latitude=37.9, longitude=23.7, population=3000000)

    def test_nearby_valid_returns_200(self):
        resp = self.client.get('/api/cities/nearby/?lat=51.5&lng=-0.1&distance=50')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_nearby_returns_feature_collection(self):
        resp = self.client.get('/api/cities/nearby/?lat=51.5&lng=-0.1&distance=50')
        self.assertEqual(resp.data['type'], 'FeatureCollection')

    def test_nearby_missing_lat_returns_400(self):
        resp = self.client.get('/api/cities/nearby/?lng=-0.1')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_nearby_missing_lng_returns_400(self):
        resp = self.client.get('/api/cities/nearby/?lat=51.5')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)


class RegionListAPITest(APITestCase):
    def setUp(self):
        make_region(name='Greater London', country='United Kingdom', region_code='UKI',
                    total_population=9000000, area_km2=1572, population_density=5700)
        make_region(name='Bavaria', country='Germany', region_code='DE2',
                    total_population=13000000, area_km2=70550, population_density=189,
                    bounds=(8.9, 47.2, 13.8, 50.5))

    def test_list_returns_200(self):
        resp = self.client.get('/api/regions/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_list_returns_feature_collection(self):
        resp = self.client.get('/api/regions/')
        self.assertEqual(resp.data['type'], 'FeatureCollection')

    def test_list_returns_all_regions(self):
        resp = self.client.get('/api/regions/')
        self.assertEqual(len(resp.data['features']), 2)

    def test_filter_by_country(self):
        resp = self.client.get('/api/regions/?country=Germany')
        names = [f['properties']['name'] for f in resp.data['features']]
        self.assertIn('Bavaria', names)
        self.assertNotIn('Greater London', names)


class RegionGeoJSONAPITest(APITestCase):
    def setUp(self):
        make_region(name='Île-de-France', country='France', region_code='FR1')

    def test_geojson_returns_200(self):
        resp = self.client.get('/api/regions/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_geojson_type_is_feature_collection(self):
        resp = self.client.get('/api/regions/')
        self.assertEqual(resp.data['type'], 'FeatureCollection')

    def test_geojson_geometry_is_multipolygon(self):
        resp = self.client.get('/api/regions/')
        for feature in resp.data['features']:
            self.assertEqual(feature['geometry']['type'], 'MultiPolygon')


class CityStatisticsAPITest(APITestCase):
    def setUp(self):
        make_city(name='A', country='UK', population=5000000, gdp_per_capita=50000)
        make_city(name='B', country='DE', population=3000000, gdp_per_capita=42000)

    def test_statistics_returns_200(self):
        resp = self.client.get('/api/cities/statistics/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_statistics_has_total_cities(self):
        resp = self.client.get('/api/cities/statistics/')
        self.assertIn('total_cities', resp.data)
        self.assertEqual(resp.data['total_cities'], 2)

    def test_statistics_has_population_stats(self):
        resp = self.client.get('/api/cities/statistics/')
        self.assertIn('population_stats', resp.data)
        self.assertIn('min', resp.data['population_stats'])
        self.assertIn('max', resp.data['population_stats'])


class CityWithinBoundsAPITest(APITestCase):
    def setUp(self):
        make_city(name='London', country='UK', latitude=51.5, longitude=-0.1, population=9000000)
        make_city(name='Athens', country='Greece', latitude=37.9, longitude=23.7, population=3000000)

    def test_within_bounds_valid_returns_200(self):
        resp = self.client.post('/api/cities/within_bounds/',
                                {'west': -1, 'south': 50, 'east': 1, 'north': 53},
                                format='json')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_within_bounds_returns_only_cities_inside(self):
        resp = self.client.post('/api/cities/within_bounds/',
                                {'west': -1, 'south': 50, 'east': 1, 'north': 53},
                                format='json')
        names = [f['properties']['name'] for f in resp.data['features']]
        self.assertIn('London', names)
        self.assertNotIn('Athens', names)

    def test_within_bounds_missing_field_returns_400(self):
        resp = self.client.post('/api/cities/within_bounds/',
                                {'west': -1, 'south': 50, 'east': 1},
                                format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_within_bounds_invalid_coords_returns_400(self):
        resp = self.client.post('/api/cities/within_bounds/',
                                {'west': 'abc', 'south': 50, 'east': 1, 'north': 53},
                                format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)


class RegionStatisticsAPITest(APITestCase):
    def setUp(self):
        make_region(name='Greater London', country='UK', region_code='UKI',
                    total_population=9000000, area_km2=1572, population_density=5700)
        make_region(name='Bavaria', country='Germany', region_code='DE2',
                    total_population=13000000, area_km2=70550, population_density=189,
                    bounds=(8.9, 47.2, 13.8, 50.5))

    def test_statistics_returns_200(self):
        resp = self.client.get('/api/regions/statistics/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_statistics_has_total_regions(self):
        resp = self.client.get('/api/regions/statistics/')
        self.assertIn('total_regions', resp.data)
        self.assertEqual(resp.data['total_regions'], 2)

    def test_statistics_has_region_types_distribution(self):
        resp = self.client.get('/api/regions/statistics/')
        self.assertIn('region_types_distribution', resp.data)
