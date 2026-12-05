import json
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType

from .models import AdvancedCity


def _make_city():
    from django.contrib.gis.geos import Point
    return AdvancedCity.objects.create(
        name="TestCity",
        country="Testland",
        population=100000,
        location=Point(10.0, 50.0, srid=4326),
    )


class CitySecurityTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.viewer = User.objects.create_user(username="viewer", password="viewer-pass")
        self.editor = User.objects.create_user(username="editor", password="editor-pass")

        ct = ContentType.objects.get_for_model(AdvancedCity)
        add_perm = Permission.objects.get(content_type=ct, codename="add_advancedcity")
        change_perm = Permission.objects.get(content_type=ct, codename="change_advancedcity")
        self.editor.user_permissions.add(add_perm, change_perm)

        self.city = _make_city()
        self.csrf_client = Client(enforce_csrf_checks=True)

    def test_anonymous_polygon_search_returns_401(self):
        payload = json.dumps({"coordinates": [[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]})
        response = self.client.post(
            reverse("advanced_js_mapping:polygon_search"),
            data=payload,
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)

    def test_viewer_can_polygon_search(self):
        self.client.force_login(self.viewer)
        payload = json.dumps({"coordinates": [[-180, -90], [180, -90], [180, 90], [-180, 90], [-180, -90]]})
        response = self.client.post(
            reverse("advanced_js_mapping:polygon_search"),
            data=payload,
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)

    def test_viewer_cannot_create_city(self):
        self.client.force_login(self.viewer)
        payload = json.dumps({
            "name": "NewCity", "country": "Nowhere",
            "population": 5000, "latitude": 51.0, "longitude": 0.0,
        })
        response = self.client.post(
            reverse("advanced_js_mapping:city_create"),
            data=payload,
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    def test_editor_can_update_city(self):
        self.client.force_login(self.editor)
        payload = json.dumps({"name": "UpdatedCity", "country": "Testland", "population": 200000})
        response = self.client.put(
            reverse("advanced_js_mapping:city_update", kwargs={"city_id": self.city.pk}),
            data=payload,
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.city.refresh_from_db()
        self.assertEqual(self.city.name, "UpdatedCity")

    def test_cities_api_rejects_post(self):
        self.client.force_login(self.viewer)
        response = self.client.post(reverse("advanced_js_mapping:cities_api"))
        self.assertEqual(response.status_code, 405)

    def test_login_logout_flow(self):
        response = self.client.post(
            reverse("login"),
            {"username": "viewer", "password": "viewer-pass"},
        )
        self.assertRedirects(response, reverse("advanced_js_mapping:map"), fetch_redirect_response=False)

        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("advanced_js_mapping:map"), fetch_redirect_response=False)
