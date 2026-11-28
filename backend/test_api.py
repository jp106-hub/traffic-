import threading
import time
import urllib.request
import urllib.error
import urllib.parse
import json
import sys
import uvicorn

BASE_URL = "http://127.0.0.1:8000"


def make_request(path, method="GET", data=None, token=None):
    url = f"{BASE_URL}{path}"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    body = None
    if data:
        body = json.dumps(data).encode("utf-8")

    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as response:
            res_body = response.read().decode("utf-8")
            return response.status, json.loads(res_body) if res_body else {}
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8")
        try:
            return e.code, json.loads(err_body)
        except Exception:
            return e.code, err_body
    except Exception as e:
        return 0, str(e)


def run_tests():
    print("=== STARTING UVICORN SERVER IN THREAD ===")
    config = uvicorn.Config("app.main:app", host="127.0.0.1", port=8000, log_level="warning")
    server = uvicorn.Server(config)
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    time.sleep(3)

    print("=== STARTING BACKEND API VERIFICATION ===")

    # 1. Health check
    code, res = make_request("/api/health")
    assert code == 200, f"Health check failed: {code} {res}"
    print(f" [PASS] /api/health -> {res}")

    # 2. Login as admin
    login_payload = {"email": "admin@smartcity.com", "password": "Admin@123"}
    code, res = make_request("/api/auth/login", method="POST", data=login_payload)
    assert code == 200, f"Login failed: {code} {res}"
    token = res.get("access_token")
    assert token, "No access token returned!"
    print(f" [PASS] /api/auth/login -> token generated for {res['user']['email']}")

    # 3. Get /api/auth/me
    code, res = make_request("/api/auth/me", token=token)
    assert code == 200, f"/api/auth/me failed: {code} {res}"
    print(f" [PASS] /api/auth/me -> {res['email']} (superadmin={res['is_superadmin']})")

    # 4. Dashboard Stats
    code, res = make_request("/api/dashboard/stats")
    assert code == 200, f"/api/dashboard/stats failed: {code} {res}"
    print(f" [PASS] /api/dashboard/stats -> zones={res['total_zones']}, sensors={res['total_sensors']}, traffic={res['total_traffic_records']}, aqi={res['avg_aqi']}")
    assert res['total_zones'] >= 8, f"Expected at least 8 zones, got {res['total_zones']}"
    assert res['total_sensors'] >= 50, f"Expected at least 50 sensors, got {res['total_sensors']}"

    # 5. Dashboard Summary
    code, res = make_request("/api/dashboard/summary")
    assert code == 200, f"/api/dashboard/summary failed: {code} {res}"
    print(f" [PASS] /api/dashboard/summary -> {len(res['recent_incidents'])} recent incidents, {len(res['zone_summary'])} zones")

    # 6. Zones CRUD
    code, zones = make_request("/api/zones")
    assert code == 200, f"Get zones failed: {code} {zones}"
    print(f" [PASS] GET /api/zones -> returned {len(zones)} zones")

    # 7. Traffic Summary & Records
    code, traf_summary = make_request("/api/traffic/summary")
    assert code == 200, f"Traffic summary failed: {code} {traf_summary}"
    code, traf_records = make_request("/api/traffic?limit=5")
    assert code == 200, f"Traffic records failed: {code} {traf_records}"
    print(f" [PASS] /api/traffic -> total={traf_summary['total_records']}, avg_speed={traf_summary['avg_speed']}")

    # 8. Environment Summary & Records
    code, env_summary = make_request("/api/environment/summary")
    assert code == 200, f"Environment summary failed: {code} {env_summary}"
    print(f" [PASS] /api/environment -> total={env_summary['total_records']}, avg_aqi={env_summary['avg_aqi']}")

    # 9. Weather Current & Records
    code, cur_weather = make_request("/api/weather/current")
    assert code == 200, f"Current weather failed: {code} {cur_weather}"
    print(f" [PASS] /api/weather/current -> temp={cur_weather['temperature']}C, cond={cur_weather['weather_condition']}")

    # 10. Incidents & Accidents
    code, incidents = make_request("/api/incidents?limit=5")
    assert code == 200, f"Incidents failed: {code} {incidents}"
    code, accidents = make_request("/api/incidents/accidents?limit=5")
    assert code == 200, f"Accidents failed: {code} {accidents}"
    print(f" [PASS] /api/incidents -> {len(incidents)} incidents, {len(accidents)} accidents")

    # 11. Utilities Summaries
    code, elec_sum = make_request("/api/electricity/summary")
    assert code == 200, f"Electricity summary failed: {code} {elec_sum}"
    code, water_sum = make_request("/api/water/summary")
    assert code == 200, f"Water summary failed: {code} {water_sum}"
    code, waste_sum = make_request("/api/waste/summary")
    assert code == 200, f"Waste summary failed: {code} {waste_sum}"
    print(f" [PASS] Utilities -> Elec total={elec_sum['total_consumption_kwh']} kWh, Water total records={water_sum['total_records']}, Waste total={waste_sum['total_quantity_kg']} kg")

    # 12. Sensors & Readings
    code, sensors = make_request("/api/sensors?limit=5")
    assert code == 200, f"Sensors failed: {code} {sensors}"
    s_id = sensors[0]["id"]
    code, readings = make_request(f"/api/sensors/readings/{s_id}")
    assert code == 200, f"Sensor readings failed: {code} {readings}"
    print(f" [PASS] /api/sensors -> sensor #{s_id} ({sensors[0]['name']}) has {len(readings)} readings")

    # 13. Notifications
    code, notifs = make_request("/api/notifications", token=token)
    assert code == 200, f"Notifications failed: {code} {notifs}"
    print(f" [PASS] /api/notifications -> retrieved {len(notifs)} notifications")

    # 14. Admin Settings & Audit
    code, settings_list = make_request("/api/admin/system-settings", token=token)
    assert code == 200, f"Admin system settings failed: {code} {settings_list}"
    print(f" [PASS] /api/admin/system-settings -> retrieved {len(settings_list)} settings")

    # 15. OpenAPI docs
    code, openapi = make_request("/openapi.json")
    assert code == 200, f"OpenAPI failed: {code} {openapi}"
    print(f" [PASS] /openapi.json -> title='{openapi['info']['title']}', paths={len(openapi['paths'])}")

    print("\n ALL 15 VERIFICATION SUITES PASSED ACCORDING TO SPEC! ")
    server.should_exit = True
    return True


if __name__ == "__main__":
    run_tests()
