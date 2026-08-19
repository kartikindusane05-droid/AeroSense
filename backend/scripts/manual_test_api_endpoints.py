import sys
import json
from pathlib import Path
from fastapi.testclient import TestClient

backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.main import app


def main():
    client = TestClient(app)

    print("=" * 60)
    print(" AeroSense Phase 2C - Real API Verification Test ")
    print("=" * 60)

    # 1. Test GET /api/v1/locations
    print("\n--- 1. Testing GET /api/v1/locations ---")
    resp_locations = client.get("/api/v1/locations")
    print(f"Status Code: {resp_locations.status_code}")
    if resp_locations.status_code == 200:
        locations = resp_locations.json()
        print(f"Count of locations: {len(locations)}")
        for loc in locations:
            print(f" - {loc['name']}, {loc['country']} (Lat: {loc['latitude']}, Lon: {loc['longitude']})")
    else:
        print(f"[FAIL] /api/v1/locations failed with status {resp_locations.status_code}")

    # 2. Test GET /api/v1/data/nashik
    print("\n--- 2. Testing GET /api/v1/data/nashik ---")
    resp_data = client.get("/api/v1/data/nashik")
    print(f"Status Code: {resp_data.status_code}")
    if resp_data.status_code == 200:
        data = resp_data.json()
        print("\nJSON Response Payload:")
        print(json.dumps(data, indent=2))

        # Verify key requirements
        assert data["location"]["name"] == "Nashik"
        assert "air_quality" in data
        assert "weather" in data
        assert "pm25" in data["air_quality"]
        assert "temperature" in data["weather"]

        # Ensure API key is nowhere in json output string
        raw_text = json.dumps(data)
        assert "appid" not in raw_text
        print("\n[SUCCESS] Live data retrieval for Nashik succeeded! No API key exposed.")
    else:
        print(f"[FAIL] /api/v1/data/nashik failed: {resp_data.text}")

    print("\n" + "=" * 60)
    print(" Real API Verification Complete ")
    print("=" * 60)


if __name__ == "__main__":
    main()
