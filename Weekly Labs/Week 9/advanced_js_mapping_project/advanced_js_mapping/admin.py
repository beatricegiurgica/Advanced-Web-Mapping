from django.contrib import admin
from .models import AdvancedCity, PolygonAnalysis, SearchSession


@admin.register(AdvancedCity)
class AdvancedCityAdmin(admin.ModelAdmin):
    list_display = ['name', 'country', 'population', 'city_type', 'is_active']
    list_filter = ['country', 'city_type', 'is_active']
    search_fields = ['name', 'country']


@admin.register(PolygonAnalysis)
class PolygonAnalysisAdmin(admin.ModelAdmin):
    list_display = ['id', 'analysis_timestamp', 'cities_count', 'query_duration_ms']
    list_filter = ['analysis_type']


@admin.register(SearchSession)
class SearchSessionAdmin(admin.ModelAdmin):
    list_display = ['session_id', 'start_timestamp', 'total_analyses']
