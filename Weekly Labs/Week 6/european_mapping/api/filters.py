import django_filters
from cities.models import City
from regions.models import Region


class CityFilter(django_filters.FilterSet):
    country = django_filters.CharFilter(lookup_expr='iexact')
    city_type = django_filters.CharFilter(lookup_expr='iexact')
    min_population = django_filters.NumberFilter(field_name='population', lookup_expr='gte')
    max_population = django_filters.NumberFilter(field_name='population', lookup_expr='lte')
    min_gdp = django_filters.NumberFilter(field_name='gdp_per_capita', lookup_expr='gte')
    max_gdp = django_filters.NumberFilter(field_name='gdp_per_capita', lookup_expr='lte')
    min_unemployment = django_filters.NumberFilter(field_name='unemployment_rate', lookup_expr='gte')
    max_unemployment = django_filters.NumberFilter(field_name='unemployment_rate', lookup_expr='lte')
    min_elevation = django_filters.NumberFilter(field_name='elevation', lookup_expr='gte')
    max_elevation = django_filters.NumberFilter(field_name='elevation', lookup_expr='lte')
    name = django_filters.CharFilter(lookup_expr='icontains')
    region_code = django_filters.CharFilter(lookup_expr='iexact')

    class Meta:
        model = City
        fields = [
            'country', 'city_type', 'name', 'region_code',
            'min_population', 'max_population',
            'min_gdp', 'max_gdp',
            'min_unemployment', 'max_unemployment',
            'min_elevation', 'max_elevation',
        ]


class RegionFilter(django_filters.FilterSet):
    country = django_filters.CharFilter(lookup_expr='iexact')
    region_type = django_filters.CharFilter(lookup_expr='iexact')
    min_population = django_filters.NumberFilter(field_name='total_population', lookup_expr='gte')
    max_population = django_filters.NumberFilter(field_name='total_population', lookup_expr='lte')
    min_area = django_filters.NumberFilter(field_name='area_km2', lookup_expr='gte')
    max_area = django_filters.NumberFilter(field_name='area_km2', lookup_expr='lte')
    min_gdp = django_filters.NumberFilter(field_name='gdp_per_capita', lookup_expr='gte')
    max_gdp = django_filters.NumberFilter(field_name='gdp_per_capita', lookup_expr='lte')
    name = django_filters.CharFilter(lookup_expr='icontains')
    region_code = django_filters.CharFilter(lookup_expr='iexact')
    admin_level = django_filters.NumberFilter()

    class Meta:
        model = Region
        fields = [
            'country', 'region_type', 'name', 'region_code', 'admin_level',
            'min_population', 'max_population',
            'min_area', 'max_area',
            'min_gdp', 'max_gdp',
        ]
