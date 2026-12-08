from django.contrib.gis import admin
from django.contrib.gis.forms import OSMWidget
from .models import PointOfInterest, SavedPlace


@admin.register(PointOfInterest)
class PointOfInterestAdmin(admin.GISModelAdmin):
    list_display = ['name', 'category', 'address', 'is_user_submitted', 'created_at']
    list_filter = ['category', 'is_user_submitted']
    search_fields = ['name', 'address', 'description']
    ordering = ['category', 'name']
    gis_widget = OSMWidget


@admin.register(SavedPlace)
class SavedPlaceAdmin(admin.ModelAdmin):
    list_display = ['poi', 'session_key', 'saved_at']
    list_filter = ['poi__category']
    search_fields = ['poi__name', 'session_key']
    ordering = ['-saved_at']
    readonly_fields = ['saved_at']
