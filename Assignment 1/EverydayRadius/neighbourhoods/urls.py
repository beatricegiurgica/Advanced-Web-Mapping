from django.urls import path
from . import views

app_name = "neighbourhoods"

urlpatterns = [
    # --- Pages ---
    path("", views.home, name="home"),
    path("saved/", views.saved_places_page, name="saved-page"),
    path("my-places/", views.my_places_page, name="my-places-page"),
    path("about/", views.about_page, name="about-page"),
    path("compare/", views.compare_page, name="compare-page"),

    # --- Auth ---
    path("accounts/login/", views.login_view, name="login"),
    path("accounts/logout/", views.logout_view, name="logout"),
    path("accounts/register/", views.register_view, name="register"),

    # --- Mobile API auth ---
    path("api/auth/login/", views.api_login, name="api-login"),
    path("api/auth/register/", views.api_register, name="api-register"),
    path("api/auth/me/", views.api_me, name="api-me"),

    # --- Health ---
    path("health/", views.health, name="health"),

    # --- CRUD ---
    path("api/pois/", views.POIListCreateView.as_view(), name="poi-list-create"),
    path("api/pois/<int:pk>/", views.POIDetailView.as_view(), name="poi-detail"),

    # --- Spatial queries ---
    path("api/pois/radius/", views.pois_within_radius, name="poi-radius"),
    path("api/pois/nearest/", views.nearest_pois, name="poi-nearest"),
    path("api/pois/within-polygon/", views.pois_within_polygon, name="poi-polygon"),
    path("api/pois/dwithin/", views.pois_dwithin, name="poi-dwithin"),
    path("api/pois/density/", views.category_density, name="poi-density"),

    # --- Saved places ---
    path("api/saved/", views.saved_places, name="saved-list-create"),
    path("api/saved/<int:poi_id>/", views.saved_place_delete, name="saved-delete"),

    # --- Weather proxy ---
    path("api/weather/", views.weather, name="weather"),

    # --- Geocode proxy (Nominatim with server-side User-Agent) ---
    path("api/geocode/", views.geocode_proxy, name="geocode-proxy"),

    # --- Country lookup (World Bank API proxy) ---
    path("api/country/", views.country_lookup, name="country-lookup"),
]
