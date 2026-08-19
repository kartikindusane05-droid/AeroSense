import sys
from pathlib import Path

# Add backend directory to Python path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.config import settings
from app.locations import get_location_by_name
from app.services.air_quality import AirQualityService
from app.services.weather import WeatherService
from app.services.exceptions import ExternalAPIError


def main():
    print("=" * 60)
    print(" AeroSense Phase 2B - Manual Integration Test ")
    print("=" * 60)

    # 1. Verify API Key load without printing the key
    try:
        _ = settings.openweather_api_key
        print("[OK] OpenWeather API Key loaded successfully from configuration.")
    except Exception as e:
        print(f"[FAIL] OpenWeather API Key loading error: {e}")
        sys.exit(1)

    # 2. Retrieve Nashik coordinates
    nashik = get_location_by_name("Nashik")
    if not nashik:
        print("[FAIL] Nashik location not found in configured locations list.")
        sys.exit(1)

    print(f"[INFO] Testing location: {nashik.name}, {nashik.country} (Lat: {nashik.latitude}, Lon: {nashik.longitude})")
    print("-" * 60)

    # 3. Test Air Quality Service
    air_quality_service = AirQualityService()
    try:
        aq_data = air_quality_service.get_air_quality(latitude=nashik.latitude, longitude=nashik.longitude)
        print("\n=== AIR QUALITY RESULT ===")
        print(f"Timestamp: {aq_data.timestamp.isoformat()}")
        print(f"Latitude:  {aq_data.latitude}")
        print(f"Longitude: {aq_data.longitude}")
        print(f"PM2.5:     {aq_data.pm25} µg/m³")
        print(f"PM10:      {aq_data.pm10} µg/m³")
        print(f"NO2:       {aq_data.no2} µg/m³")
        print(f"O3:        {aq_data.o3} µg/m³")
        print(f"CO:        {aq_data.co} µg/m³")
        print(f"SO2:       {aq_data.so2} µg/m³")
        print(f"AQI:       {aq_data.aqi} (source-provided index)")
    except ExternalAPIError as e:
        print(f"\n=== AIR QUALITY RESULT ===")
        print(f"[ERROR] Air Quality retrieval failed: {e}")
    except Exception as e:
        print(f"\n=== AIR QUALITY RESULT ===")
        print(f"[UNEXPECTED ERROR] {e}")

    # 4. Test Weather Service
    weather_service = WeatherService()
    try:
        w_data = weather_service.get_weather(latitude=nashik.latitude, longitude=nashik.longitude)
        print("\n=== WEATHER RESULT ===")
        print(f"Timestamp:   {w_data.timestamp.isoformat()}")
        print(f"Latitude:    {w_data.latitude}")
        print(f"Longitude:   {w_data.longitude}")
        print(f"Temperature: {w_data.temperature} °C")
        print(f"Humidity:    {w_data.humidity} %")
        print(f"Wind Speed:  {w_data.wind_speed} m/s")
        print(f"Pressure:    {w_data.pressure} hPa")
    except ExternalAPIError as e:
        print(f"\n=== WEATHER RESULT ===")
        print(f"[ERROR] Weather retrieval failed: {e}")
    except Exception as e:
        print(f"\n=== WEATHER RESULT ===")
        print(f"[UNEXPECTED ERROR] {e}")

    print("\n" + "=" * 60)
    print(" Manual Integration Test Complete ")
    print("=" * 60)


if __name__ == "__main__":
    main()
