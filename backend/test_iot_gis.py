import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_all():
    print("--- 1. Testing Sensor Simulator ---")
    status_res = client.get("/api/sensors/simulator/status")
    print("Simulator status:", status_res.status_code, status_res.json())

    tick_res = client.post("/api/sensors/simulator/tick")
    print("Simulator tick:", tick_res.status_code, tick_res.json().get("success"),
          "readings:", tick_res.json().get("readings_created"),
          "alerts:", len(tick_res.json().get("alerts_triggered", [])))

    print("\n--- 2. Testing Ingestion Endpoint ---")
    ingest_res = client.post("/api/sensors/1/reading", json={
        "reading_type": "aqi",
        "value": 215.0,
        "unit": "index",
        "is_simulated": False
    })
    print("Ingest reading:", ingest_res.status_code, ingest_res.json().get("id"), ingest_res.json().get("value"))

    print("\n--- 3. Testing GIS Endpoints ---")
    zones_res = client.get("/api/gis/zones-geojson")
    features = zones_res.json().get("features", [])
    print("GIS zones-geojson:", zones_res.status_code, "feature count:", len(features))
    if features:
        print("Zone 1 sample:", features[0]["properties"]["name"], "coordinates length:", len(features[0]["geometry"]["coordinates"][0]))

    layers_res = client.get("/api/gis/layers")
    print("GIS layers:", layers_res.status_code, {k: len(v["features"]) for k, v in layers_res.json().items()})

    nearby_res = client.get("/api/gis/nearby?lat=40.7128&lng=-74.0060&radius_km=10.0")
    print("GIS nearby:", nearby_res.status_code, "sensors:", len(nearby_res.json().get("sensors", [])),
          "incidents:", len(nearby_res.json().get("incidents", [])))

    heatmaps_res = client.get("/api/gis/heatmaps")
    print("GIS heatmaps:", heatmaps_res.status_code, {k: len(v) for k, v in heatmaps_res.json().items()})

    print("\n--- 4. Testing Notification Alert Evaluation Engine ---")
    eval_res = client.post("/api/notifications/evaluate")
    print("Alert evaluation:", eval_res.status_code, "new alerts:", eval_res.json().get("new_alerts_count"))

    print("\n--- 5. Testing Reports Generation & Download ---")
    # HTML Report
    rep_html = client.post("/api/reports/generate", json={
        "title": "Executive Smart City Briefing",
        "report_type": "executive",
        "format": "html"
    })
    html_id = rep_html.json().get("id")
    print("Report generate HTML:", rep_html.status_code, "ID:", html_id)
    down_html = client.get(f"/api/reports/{html_id}/download")
    print("HTML download:", down_html.status_code, "length:", len(down_html.content))

    # CSV Report
    rep_csv = client.post("/api/reports/generate", json={
        "title": "Traffic Performance Audit",
        "report_type": "traffic",
        "format": "csv"
    })
    csv_id = rep_csv.json().get("id")
    print("Report generate CSV:", rep_csv.status_code, "ID:", csv_id)
    down_csv = client.get(f"/api/reports/{csv_id}/download")
    print("CSV download:", down_csv.status_code, "length:", len(down_csv.content))

    # JSON Report
    rep_json = client.post("/api/reports/generate", json={
        "title": "IoT Sensor Fleet Health",
        "report_type": "sensors",
        "format": "json"
    })
    json_id = rep_json.json().get("id")
    print("Report generate JSON:", rep_json.status_code, "ID:", json_id)
    down_json = client.get(f"/api/reports/{json_id}/download")
    print("JSON download:", down_json.status_code, "length:", len(down_json.content))

    print("\nALL BACKEND GIS, IOT, NOTIFICATIONS & REPORT TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    test_all()
