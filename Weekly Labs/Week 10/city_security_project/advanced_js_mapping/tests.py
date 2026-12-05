from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

from .models import AdvancedCity


class MappingPagesTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(username="searcher", password="test-password")
        self.client.force_login(user)

    def test_index_page_loads(self):
        response = self.client.get(reverse("advanced_js_mapping:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Advanced")

    def test_map_page_loads(self):
        response = self.client.get(reverse("advanced_js_mapping:map"))
        self.assertEqual(response.status_code, 200)

    def test_analytics_page_loads(self):
        response = self.client.get(reverse("advanced_js_mapping:analytics"))
        self.assertEqual(response.status_code, 200)

    def test_cities_api_returns_json(self):
        response = self.client.get(reverse("advanced_js_mapping:cities_api"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
