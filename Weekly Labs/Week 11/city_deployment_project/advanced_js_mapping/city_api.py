import json
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib.gis.geos import Point

from .models import AdvancedCity
from .security import api_login_required
from .forms import CityAttributesForm, CityCreateForm

CREATE_FIELDS = {"name", "country", "population", "latitude", "longitude"}
UPDATE_FIELDS = {"name", "country", "population"}


@require_http_methods(["POST", "PUT"])
@api_login_required
def city_write(request, city_id=None):
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, ValueError):
        return JsonResponse({"error": "Invalid JSON."}, status=400)

    if request.method == "POST":
        if not request.user.has_perm("advanced_js_mapping.add_advancedcity"):
            return JsonResponse({"error": "Permission denied."}, status=403)

        extra = set(data.keys()) - CREATE_FIELDS
        if extra:
            return JsonResponse({"error": f"Unexpected fields: {', '.join(sorted(extra))}"}, status=400)

        form = CityCreateForm(data)
        if not form.is_valid():
            return JsonResponse({"error": form.errors}, status=400)

        cd = form.cleaned_data
        city = AdvancedCity.objects.create(
            name=cd["name"],
            country=cd["country"],
            population=cd["population"],
            location=Point(cd["longitude"], cd["latitude"], srid=4326),
        )
        return JsonResponse({"id": city.pk, "name": city.name}, status=201)

    # PUT
    if not request.user.has_perm("advanced_js_mapping.change_advancedcity"):
        return JsonResponse({"error": "Permission denied."}, status=403)

    if city_id is None:
        return JsonResponse({"error": "City ID required for update."}, status=400)

    extra = set(data.keys()) - UPDATE_FIELDS
    if extra:
        return JsonResponse({"error": f"Unexpected fields: {', '.join(sorted(extra))}"}, status=400)

    try:
        city = AdvancedCity.objects.get(pk=city_id)
    except AdvancedCity.DoesNotExist:
        return JsonResponse({"error": "City not found."}, status=404)

    form = CityAttributesForm(data)
    if not form.is_valid():
        return JsonResponse({"error": form.errors}, status=400)

    cd = form.cleaned_data
    city.name = cd["name"]
    city.country = cd["country"]
    city.population = cd["population"]
    city.save(update_fields=["name", "country", "population"])
    return JsonResponse({"id": city.pk, "name": city.name}, status=200)
