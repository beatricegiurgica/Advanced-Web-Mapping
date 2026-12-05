# Advanced Web Mapping — Lab 5

## Submission Evidence

### 1. Tests passing (25/25)

![Tests passing](screenshots/01_tests_passing.png)

### 2. Nearest-city endpoint

![Nearest endpoint curl response](screenshots/02_nearest_endpoint.png)

### 3. Radius endpoint

![Radius endpoint curl response](screenshots/03_radius_endpoint.png)

### 4. Map — 10 Nearest search (Dublin)

![10 Nearest search result](screenshots/04_map_nearest.png)

### 5. Map — Within Radius search (Dublin, 1000 km)

![Within Radius search result](screenshots/05_map_radius.png)

### 6. Map — Reset View

![Map after Reset View](screenshots/06_map_reset.png)

### 7. Query plan

![Query plan output](screenshots/07_query_plan.png)

The query plan shows a sequential scan over all 20 rows. With a dataset this small, PostgreSQL does not use the spatial index as a full table scan is cheaper. The GiST index exists on the `location` field and would be used by the planner with a larger dataset. First query ran in ~44 ms cold, dropping to under 1 ms on subsequent runs once results were cached.
