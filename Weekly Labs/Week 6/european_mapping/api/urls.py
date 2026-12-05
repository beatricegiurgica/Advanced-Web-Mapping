from rest_framework.routers import DefaultRouter
from django.urls import path, include
from . import views

router = DefaultRouter()
router.register(r'cities', views.CityViewSet, basename='city')
router.register(r'regions', views.RegionViewSet, basename='region')

urlpatterns = [
    path('', include(router.urls)),
]
