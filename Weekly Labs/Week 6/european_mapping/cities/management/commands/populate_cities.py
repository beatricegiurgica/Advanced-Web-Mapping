from django.core.management.base import BaseCommand
from cities.models import City


CITIES_DATA = [
    {'name': 'London', 'country': 'United Kingdom', 'population': 9648110, 'latitude': 51.5074, 'longitude': -0.1278,
     'city_type': 'capital', 'elevation': 11, 'gdp_per_capita': 55000, 'unemployment_rate': 4.2,
     'urban_area_km2': 1572, 'population_density': 5700, 'green_space_percentage': 33.0,
     'region_code': 'UKI', 'population_year': 2023, 'data_source': 'ONS'},
    {'name': 'Paris', 'country': 'France', 'population': 10858852, 'latitude': 48.8566, 'longitude': 2.3522,
     'city_type': 'capital', 'elevation': 35, 'gdp_per_capita': 58000, 'unemployment_rate': 7.1,
     'urban_area_km2': 2845, 'population_density': 3550, 'green_space_percentage': 14.0,
     'region_code': 'FR1', 'population_year': 2023, 'data_source': 'INSEE'},
    {'name': 'Berlin', 'country': 'Germany', 'population': 3677472, 'latitude': 52.5200, 'longitude': 13.4050,
     'city_type': 'capital', 'elevation': 34, 'gdp_per_capita': 42000, 'unemployment_rate': 8.9,
     'urban_area_km2': 892, 'population_density': 4100, 'green_space_percentage': 44.0,
     'region_code': 'DE3', 'population_year': 2023, 'data_source': 'Destatis'},
    {'name': 'Madrid', 'country': 'Spain', 'population': 6751251, 'latitude': 40.4168, 'longitude': -3.7038,
     'city_type': 'capital', 'elevation': 657, 'gdp_per_capita': 35000, 'unemployment_rate': 11.5,
     'urban_area_km2': 604, 'population_density': 5400, 'green_space_percentage': 20.0,
     'region_code': 'ES3', 'population_year': 2023, 'data_source': 'INE'},
    {'name': 'Rome', 'country': 'Italy', 'population': 4342212, 'latitude': 41.9028, 'longitude': 12.4964,
     'city_type': 'capital', 'elevation': 21, 'gdp_per_capita': 32000, 'unemployment_rate': 9.2,
     'urban_area_km2': 1285, 'population_density': 2200, 'green_space_percentage': 15.0,
     'region_code': 'ITI4', 'population_year': 2023, 'data_source': 'ISTAT'},
    {'name': 'Warsaw', 'country': 'Poland', 'population': 1861975, 'latitude': 52.2297, 'longitude': 21.0122,
     'city_type': 'capital', 'elevation': 100, 'gdp_per_capita': 28000, 'unemployment_rate': 3.1,
     'urban_area_km2': 517, 'population_density': 3400, 'green_space_percentage': 23.0,
     'region_code': 'PL91', 'population_year': 2023, 'data_source': 'GUS'},
    {'name': 'Amsterdam', 'country': 'Netherlands', 'population': 921402, 'latitude': 52.3676, 'longitude': 4.9041,
     'city_type': 'capital', 'elevation': -2, 'gdp_per_capita': 52000, 'unemployment_rate': 4.6,
     'urban_area_km2': 219, 'population_density': 4900, 'green_space_percentage': 12.0,
     'region_code': 'NL32', 'population_year': 2023, 'data_source': 'CBS'},
    {'name': 'Vienna', 'country': 'Austria', 'population': 1897491, 'latitude': 48.2082, 'longitude': 16.3738,
     'city_type': 'capital', 'elevation': 171, 'gdp_per_capita': 48000, 'unemployment_rate': 11.1,
     'urban_area_km2': 415, 'population_density': 4600, 'green_space_percentage': 50.0,
     'region_code': 'AT13', 'population_year': 2023, 'data_source': 'Statistics Austria'},
    {'name': 'Brussels', 'country': 'Belgium', 'population': 1211127, 'latitude': 50.8503, 'longitude': 4.3517,
     'city_type': 'capital', 'elevation': 56, 'gdp_per_capita': 45000, 'unemployment_rate': 14.0,
     'urban_area_km2': 161, 'population_density': 7400, 'green_space_percentage': 18.0,
     'region_code': 'BE1', 'population_year': 2023, 'data_source': 'Statbel'},
    {'name': 'Stockholm', 'country': 'Sweden', 'population': 975551, 'latitude': 59.3293, 'longitude': 18.0686,
     'city_type': 'capital', 'elevation': 28, 'gdp_per_capita': 55000, 'unemployment_rate': 7.4,
     'urban_area_km2': 188, 'population_density': 5000, 'green_space_percentage': 42.0,
     'region_code': 'SE11', 'population_year': 2023, 'data_source': 'SCB'},
    {'name': 'Munich', 'country': 'Germany', 'population': 1512491, 'latitude': 48.1351, 'longitude': 11.5820,
     'city_type': 'major', 'elevation': 519, 'gdp_per_capita': 65000, 'unemployment_rate': 4.3,
     'urban_area_km2': 310, 'population_density': 4600, 'green_space_percentage': 38.0,
     'region_code': 'DE21', 'population_year': 2023, 'data_source': 'Destatis'},
    {'name': 'Hamburg', 'country': 'Germany', 'population': 1853935, 'latitude': 53.5753, 'longitude': 10.0153,
     'city_type': 'major', 'elevation': 6, 'gdp_per_capita': 55000, 'unemployment_rate': 7.2,
     'urban_area_km2': 755, 'population_density': 2400, 'green_space_percentage': 16.0,
     'region_code': 'DE60', 'population_year': 2023, 'data_source': 'Destatis'},
    {'name': 'Barcelona', 'country': 'Spain', 'population': 5600000, 'latitude': 41.3851, 'longitude': 2.1734,
     'city_type': 'major', 'elevation': 12, 'gdp_per_capita': 33000, 'unemployment_rate': 10.8,
     'urban_area_km2': 101, 'population_density': 15800, 'green_space_percentage': 7.0,
     'region_code': 'ES51', 'population_year': 2023, 'data_source': 'INE'},
    {'name': 'Milan', 'country': 'Italy', 'population': 3144473, 'latitude': 45.4654, 'longitude': 9.1859,
     'city_type': 'major', 'elevation': 120, 'gdp_per_capita': 42000, 'unemployment_rate': 5.2,
     'urban_area_km2': 1575, 'population_density': 1900, 'green_space_percentage': 20.0,
     'region_code': 'ITC4', 'population_year': 2023, 'data_source': 'ISTAT'},
    {'name': 'Lisbon', 'country': 'Portugal', 'population': 2994031, 'latitude': 38.7223, 'longitude': -9.1393,
     'city_type': 'capital', 'elevation': 2, 'gdp_per_capita': 25000, 'unemployment_rate': 5.6,
     'urban_area_km2': 84, 'population_density': 6400, 'green_space_percentage': 23.0,
     'region_code': 'PT17', 'population_year': 2023, 'data_source': 'INE PT'},
    {'name': 'Prague', 'country': 'Czech Republic', 'population': 1357326, 'latitude': 50.0755, 'longitude': 14.4378,
     'city_type': 'capital', 'elevation': 177, 'gdp_per_capita': 32000, 'unemployment_rate': 2.4,
     'urban_area_km2': 496, 'population_density': 2700, 'green_space_percentage': 56.0,
     'region_code': 'CZ01', 'population_year': 2023, 'data_source': 'CZSO'},
    {'name': 'Budapest', 'country': 'Hungary', 'population': 1752286, 'latitude': 47.4979, 'longitude': 19.0402,
     'city_type': 'capital', 'elevation': 102, 'gdp_per_capita': 22000, 'unemployment_rate': 3.5,
     'urban_area_km2': 525, 'population_density': 3300, 'green_space_percentage': 28.0,
     'region_code': 'HU11', 'population_year': 2023, 'data_source': 'KSH'},
    {'name': 'Athens', 'country': 'Greece', 'population': 3153355, 'latitude': 37.9838, 'longitude': 23.7275,
     'city_type': 'capital', 'elevation': 70, 'gdp_per_capita': 20000, 'unemployment_rate': 11.0,
     'urban_area_km2': 412, 'population_density': 7200, 'green_space_percentage': 4.0,
     'region_code': 'EL30', 'population_year': 2023, 'data_source': 'ELSTAT'},
    {'name': 'Dublin', 'country': 'Ireland', 'population': 1173179, 'latitude': 53.3498, 'longitude': -6.2603,
     'city_type': 'capital', 'elevation': 20, 'gdp_per_capita': 72000, 'unemployment_rate': 4.3,
     'urban_area_km2': 115, 'population_density': 4850, 'green_space_percentage': 21.0,
     'region_code': 'IE06', 'population_year': 2023, 'data_source': 'CSO Ireland'},
    {'name': 'Zurich', 'country': 'Switzerland', 'population': 434008, 'latitude': 47.3769, 'longitude': 8.5417,
     'city_type': 'major', 'elevation': 408, 'gdp_per_capita': 90000, 'unemployment_rate': 2.4,
     'urban_area_km2': 92, 'population_density': 4600, 'green_space_percentage': 25.0,
     'region_code': 'CH04', 'population_year': 2023, 'data_source': 'FSO'},
    {'name': 'Copenhagen', 'country': 'Denmark', 'population': 794128, 'latitude': 55.6761, 'longitude': 12.5683,
     'city_type': 'capital', 'elevation': 5, 'gdp_per_capita': 60000, 'unemployment_rate': 5.0,
     'urban_area_km2': 86, 'population_density': 7100, 'green_space_percentage': 29.0,
     'region_code': 'DK01', 'population_year': 2023, 'data_source': 'Statistics Denmark'},
    {'name': 'Oslo', 'country': 'Norway', 'population': 697549, 'latitude': 59.9139, 'longitude': 10.7522,
     'city_type': 'capital', 'elevation': 23, 'gdp_per_capita': 75000, 'unemployment_rate': 3.9,
     'urban_area_km2': 480, 'population_density': 1500, 'green_space_percentage': 68.0,
     'region_code': 'NO01', 'population_year': 2023, 'data_source': 'SSB'},
    {'name': 'Helsinki', 'country': 'Finland', 'population': 656920, 'latitude': 60.1699, 'longitude': 24.9384,
     'city_type': 'capital', 'elevation': 26, 'gdp_per_capita': 48000, 'unemployment_rate': 7.1,
     'urban_area_km2': 213, 'population_density': 3100, 'green_space_percentage': 48.0,
     'region_code': 'FI1B', 'population_year': 2023, 'data_source': 'Statistics Finland'},
    {'name': 'Bucharest', 'country': 'Romania', 'population': 2161347, 'latitude': 44.4268, 'longitude': 26.1025,
     'city_type': 'capital', 'elevation': 55, 'gdp_per_capita': 16000, 'unemployment_rate': 4.0,
     'urban_area_km2': 228, 'population_density': 8400, 'green_space_percentage': 7.0,
     'region_code': 'RO32', 'population_year': 2023, 'data_source': 'INS Romania'},
    {'name': 'Sofia', 'country': 'Bulgaria', 'population': 1308412, 'latitude': 42.6977, 'longitude': 23.3219,
     'city_type': 'capital', 'elevation': 550, 'gdp_per_capita': 14000, 'unemployment_rate': 3.9,
     'urban_area_km2': 492, 'population_density': 2700, 'green_space_percentage': 29.0,
     'region_code': 'BG41', 'population_year': 2023, 'data_source': 'NSI Bulgaria'},
    {'name': 'Lyon', 'country': 'France', 'population': 522250, 'latitude': 45.7640, 'longitude': 4.8357,
     'city_type': 'regional', 'elevation': 173, 'gdp_per_capita': 40000, 'unemployment_rate': 8.0,
     'urban_area_km2': 44, 'population_density': 10400, 'green_space_percentage': 16.0,
     'region_code': 'FRK2', 'population_year': 2023, 'data_source': 'INSEE'},
    {'name': 'Marseille', 'country': 'France', 'population': 861635, 'latitude': 43.2965, 'longitude': 5.3698,
     'city_type': 'major', 'elevation': 24, 'gdp_per_capita': 28000, 'unemployment_rate': 14.0,
     'urban_area_km2': 240, 'population_density': 3600, 'green_space_percentage': 7.0,
     'region_code': 'FRL0', 'population_year': 2023, 'data_source': 'INSEE'},
    {'name': 'Cologne', 'country': 'Germany', 'population': 1083498, 'latitude': 50.9333, 'longitude': 6.9500,
     'city_type': 'major', 'elevation': 44, 'gdp_per_capita': 42000, 'unemployment_rate': 9.0,
     'urban_area_km2': 405, 'population_density': 2700, 'green_space_percentage': 20.0,
     'region_code': 'DEA23', 'population_year': 2023, 'data_source': 'Destatis'},
    {'name': 'Frankfurt', 'country': 'Germany', 'population': 773068, 'latitude': 50.1109, 'longitude': 8.6821,
     'city_type': 'major', 'elevation': 112, 'gdp_per_capita': 65000, 'unemployment_rate': 7.1,
     'urban_area_km2': 248, 'population_density': 3100, 'green_space_percentage': 23.0,
     'region_code': 'DE712', 'population_year': 2023, 'data_source': 'Destatis'},
    {'name': 'Rotterdam', 'country': 'Netherlands', 'population': 651446, 'latitude': 51.9244, 'longitude': 4.4777,
     'city_type': 'major', 'elevation': -2, 'gdp_per_capita': 48000, 'unemployment_rate': 7.3,
     'urban_area_km2': 324, 'population_density': 3000, 'green_space_percentage': 20.0,
     'region_code': 'NL33', 'population_year': 2023, 'data_source': 'CBS'},
]


class Command(BaseCommand):
    help = 'Populate cities with European city data'

    def add_arguments(self, parser):
        parser.add_argument('--clear', action='store_true', help='Clear existing data before loading')

    def handle(self, *args, **options):
        if options['clear']:
            City.objects.all().delete()
            self.stdout.write('Cleared existing cities')

        created = 0
        updated = 0
        for data in CITIES_DATA:
            obj, is_new = City.objects.update_or_create(
                name=data['name'],
                country=data['country'],
                defaults=data,
            )
            if is_new:
                created += 1
            else:
                updated += 1

        self.stdout.write(self.style.SUCCESS(
            f'Cities loaded: {created} created, {updated} updated'
        ))
