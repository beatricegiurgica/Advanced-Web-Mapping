from django.core.management.base import BaseCommand
from django.contrib.gis.geos import MultiPolygon, Polygon
from regions.models import Region


REGIONS_DATA = [
    {
        'name': 'Greater London',
        'country': 'United Kingdom',
        'region_code': 'UKI',
        'region_type': 'state',
        'total_population': 9648110,
        'population_year': 2023,
        'population_density': 5700,
        'area_km2': 1572,
        'gdp_per_capita': 55000,
        'unemployment_rate': 4.2,
        'urban_population_pct': 100.0,
        'admin_level': 2,
        'data_source': 'ONS',
        'bounds': (-0.5103, 51.2868, 0.3340, 51.6919),
    },
    {
        'name': 'Île-de-France',
        'country': 'France',
        'region_code': 'FR1',
        'region_type': 'state',
        'total_population': 12271794,
        'population_year': 2023,
        'population_density': 1020,
        'area_km2': 12012,
        'gdp_per_capita': 58000,
        'unemployment_rate': 7.6,
        'urban_population_pct': 97.0,
        'admin_level': 2,
        'data_source': 'INSEE',
        'bounds': (1.4469, 48.1197, 3.5569, 49.2423),
    },
    {
        'name': 'Bavaria',
        'country': 'Germany',
        'region_code': 'DE2',
        'region_type': 'state',
        'total_population': 13369393,
        'population_year': 2023,
        'population_density': 189,
        'area_km2': 70550,
        'gdp_per_capita': 51000,
        'unemployment_rate': 3.3,
        'urban_population_pct': 77.0,
        'admin_level': 2,
        'data_source': 'Destatis',
        'bounds': (8.9762, 47.2701, 13.8395, 50.5648),
    },
    {
        'name': 'Community of Madrid',
        'country': 'Spain',
        'region_code': 'ES3',
        'region_type': 'state',
        'total_population': 6751251,
        'population_year': 2023,
        'population_density': 836,
        'area_km2': 8028,
        'gdp_per_capita': 35000,
        'unemployment_rate': 11.5,
        'urban_population_pct': 93.0,
        'admin_level': 2,
        'data_source': 'INE',
        'bounds': (-4.5765, 39.8847, -3.0518, 41.1657),
    },
    {
        'name': 'Lazio',
        'country': 'Italy',
        'region_code': 'ITI4',
        'region_type': 'state',
        'total_population': 5879082,
        'population_year': 2023,
        'population_density': 341,
        'area_km2': 17232,
        'gdp_per_capita': 32000,
        'unemployment_rate': 9.5,
        'urban_population_pct': 83.0,
        'admin_level': 2,
        'data_source': 'ISTAT',
        'bounds': (11.4476, 41.1726, 14.0272, 42.8408),
    },
]


def make_polygon_from_bounds(bounds):
    minx, miny, maxx, maxy = bounds
    ring = [
        (minx, miny), (maxx, miny), (maxx, maxy), (minx, maxy), (minx, miny)
    ]
    return MultiPolygon(Polygon(ring, srid=4326), srid=4326)


class Command(BaseCommand):
    help = 'Populate regions with European region data'

    def add_arguments(self, parser):
        parser.add_argument('--clear', action='store_true', help='Clear existing data before loading')

    def handle(self, *args, **options):
        if options['clear']:
            Region.objects.all().delete()
            self.stdout.write('Cleared existing regions')

        created = 0
        updated = 0
        for data in REGIONS_DATA:
            bounds = data.pop('bounds')
            geometry = make_polygon_from_bounds(bounds)
            data['geometry'] = geometry

            obj, is_new = Region.objects.update_or_create(
                region_code=data['region_code'],
                defaults=data,
            )
            if is_new:
                created += 1
            else:
                updated += 1

        self.stdout.write(self.style.SUCCESS(
            f'Regions loaded: {created} created, {updated} updated'
        ))
