import requests
import json


class EuropeanMappingAPITester:
    def __init__(self, base_url='http://127.0.0.1:8000'):
        self.base_url = base_url
        self.session = requests.Session()

    def test_server_connectivity(self):
        print("🔗 Testing server connectivity...")
        try:
            response = self.session.get(self.base_url, timeout=5)
            print(f"✅ Server accessible: HTTP {response.status_code}")
            return True
        except requests.exceptions.RequestException as e:
            print(f"❌ Server not accessible: {e}")
            return False

    def test_cities_endpoint(self):
        print("\n🏙️ Testing Cities Endpoint...")
        try:
            response = self.session.get(f'{self.base_url}/api/cities/')
            print(f"Status Code: {response.status_code}")

            if response.status_code != 200:
                print(f"❌ Expected 200, got {response.status_code}")
                print(f"Response: {response.text[:500]}")
                return False

            data = response.json()

            if not isinstance(data, dict):
                print("❌ Response is not a JSON object")
                return False

            if data.get('type') != 'FeatureCollection':
                print(f"❌ Expected 'FeatureCollection', got '{data.get('type')}'")
                return False

            features = data.get('features', [])
            print(f"Number of features: {len(features)}")

            if len(features) == 0:
                print("⚠️  No cities found in database")
                return True

            feature = features[0]
            for key in ['type', 'geometry', 'properties']:
                if key not in feature:
                    print(f"❌ Missing required key: {key}")
                    return False

            geom = feature['geometry']
            if geom['type'] != 'Point':
                print(f"❌ Expected Point geometry, got {geom['type']}")
                return False

            props = feature['properties']
            for prop in ['name', 'country', 'population']:
                if prop not in props:
                    print(f"❌ Missing required property: {prop}")
                    return False

            print(f"✅ Cities endpoint working correctly")
            print(f"Sample city: {props['name']}, {props['country']} (Pop: {props['population']:,})")
            return True

        except Exception as e:
            print(f"❌ Error: {e}")
            return False

    def test_regions_endpoint(self):
        print("\n🗺️ Testing Regions Endpoint...")
        try:
            response = self.session.get(f'{self.base_url}/api/regions/')
            print(f"Status Code: {response.status_code}")

            if response.status_code != 200:
                print(f"❌ Expected 200, got {response.status_code}")
                return False

            data = response.json()

            if data.get('type') != 'FeatureCollection':
                print(f"❌ Expected 'FeatureCollection', got '{data.get('type')}'")
                return False

            features = data.get('features', [])
            print(f"Number of features: {len(features)}")

            if len(features) == 0:
                print("⚠️  No regions found in database")
                return True

            props = features[0]['properties']
            print(f"✅ Regions endpoint working correctly")
            print(f"Sample region: {props.get('name', 'Unknown')}, {props.get('country', 'Unknown')}")
            return True

        except Exception as e:
            print(f"❌ Error testing regions: {e}")
            return False

    def test_statistics_endpoints(self):
        print("\n📊 Testing Statistics Endpoints...")
        endpoints = ['/api/cities/statistics/', '/api/regions/statistics/']
        success = True
        for endpoint in endpoints:
            try:
                response = self.session.get(f'{self.base_url}{endpoint}')
                print(f"{endpoint}: HTTP {response.status_code}")
                if response.status_code == 200:
                    data = response.json()
                    print(f"  Stats keys: {list(data.keys())}")
                else:
                    print(f"  Failed: {response.text[:200]}")
                    success = False
            except Exception as e:
                print(f"❌ Error: {e}")
                success = False
        return success

    def test_filtering(self):
        print("\n🔍 Testing Filtering...")
        test_filters = [
            ('population_min=100000', 'Population filter'),
            ('country=Germany', 'Country filter'),
            ('city_type=capital', 'City type filter'),
        ]
        for filter_param, description in test_filters:
            try:
                response = self.session.get(f'{self.base_url}/api/cities/?{filter_param}')
                if response.status_code == 200:
                    data = response.json()
                    count = len(data.get('features', []))
                    print(f"✅ {description}: {count} results")
                else:
                    print(f"❌ {description} failed: HTTP {response.status_code}")
            except Exception as e:
                print(f"❌ {description} error: {e}")
        return True

    def run_all_tests(self):
        print("🧪 Starting European Mapping API Tests")
        print("=" * 50)

        if not self.test_server_connectivity():
            print("❌ Server not accessible. Make sure Django is running.")
            return False

        results = {
            'cities': self.test_cities_endpoint(),
            'regions': self.test_regions_endpoint(),
            'statistics': self.test_statistics_endpoints(),
            'filtering': self.test_filtering(),
        }

        print("\n" + "=" * 50)
        print("📋 Test Results Summary:")

        passed = sum(results.values())
        total = len(results)

        for test_name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"  {test_name.title()}: {status}")

        print(f"\n🎯 Overall: {passed}/{total} tests passed")

        if passed == total:
            print("🎉 All tests passed!")
        else:
            print("🔧 Some tests failed. Check the output above for details.")

        return passed == total


if __name__ == "__main__":
    tester = EuropeanMappingAPITester()
    tester.run_all_tests()
