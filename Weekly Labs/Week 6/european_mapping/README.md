# Advanced Web Mapping — Lab 6

## Submission Evidence

### 1. Django unit tests passing (30/30)

![Tests passing](screenshots/01_tests_passing.png)

---

### 2. Integration test script passing (4/4)

![Integration tests passing](screenshots/17_integration_tests.png)

---

### 3. Map dashboard — cities layer

![Map dashboard with city markers and sidebar](screenshots/02_map_dashboard.png)

---

### 4. Map dashboard — regions layer toggled on

![Map dashboard with region polygons overlaid](screenshots/03_map_regions_layer.png)

---

### 5. Map dashboard — city popup

![City popup showing name, country, population and type](screenshots/04_map_city_popup.png)

---

### 6. Map dashboard — country filter applied (Germany, Major)

![Filtered map showing German major cities with popup](screenshots/05_map_filter_germany.png)

---

### 7. Analytics dashboard

![Analytics dashboard — stat cards and breakdown tables](screenshots/06_analytics_dashboard.png)

![Analytics dashboard — region statistics by country](screenshots/06b_analytics_regions_table.png)

---

### 8. Cities API (`/api/cities/`) — GeoJSON FeatureCollection

![City list API — 1](screenshots/07_api_cities_list_1.png)

![City list API — 2](screenshots/07_api_cities_list_2.png)

![City list API — 3](screenshots/07_api_cities_list_3.png)

![City list API — 4](screenshots/07_api_cities_list_4.png)

![City list API — 5](screenshots/07_api_cities_list_5.png)

![City list API — 6](screenshots/07_api_cities_list_6.png)

---

### 9. Cities API filtered (`/api/cities/?country=Germany`)

![Cities filtered by Germany — 1](screenshots/08_api_cities_geojson_germany_1.png)

![Cities filtered by Germany — 2](screenshots/08_api_cities_geojson_germany_2.png)

![Cities filtered by Germany — 3](screenshots/08_api_cities_geojson_germany_3.png)

---

### 10. Regions API (`/api/regions/`) — GeoJSON FeatureCollection

![Regions GeoJSON — 1](screenshots/09_api_regions_geojson_1.png)

![Regions GeoJSON — 2](screenshots/09_api_regions_geojson_2.png)

![Regions GeoJSON — 3](screenshots/09_api_regions_geojson_3.png)

![Regions GeoJSON — 4](screenshots/09_api_regions_geojson_4.png)

![Regions GeoJSON — 5](screenshots/09_api_regions_geojson_5.png)

---

### 11. Statistics endpoint (`/api/cities/statistics/`)

![Statistics — summary and by-country breakdown](screenshots/10_statistics_1.png)

![Statistics — by-country breakdown continued](screenshots/10_statistics_2.png)

---

### 12. Nearby endpoint (`GET /api/cities/nearby/?lat=53.3&lng=-6.2&distance=500`)

![Nearby endpoint — 1](screenshots/12_nearest_endpoint_13.png)

![Nearby endpoint — 2](screenshots/12_nearest_endpoint_2.png)

![Nearby endpoint — 3](screenshots/12_nearest_endpoint_3.png)

---

### 13. Within-bounds endpoint (`POST /api/cities/within_bounds/`)

![Within-bounds endpoint result](screenshots/16_api_bbox.png)

---

### 14. PostGIS verification — spatial column types

![PostGIS column types — cities and regions tables](screenshots/13_postgis_columns.png)

---

### 15. PostGIS verification — GiST spatial indexes

![PostGIS GiST spatial indexes](screenshots/14_postgis_indexes.png)

---

### 16. PostGIS verification — ST_AsText queries

![ST_AsText — city points](screenshots/15_postgis_st_astext_cities.png)

![ST_AsText — region centroids](screenshots/15b_postgis_st_astext_regions.png)
