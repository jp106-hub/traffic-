import os
import sys
import time
import json
import threading
import urllib.request
import urllib.error
import uvicorn

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.core.database import Base, engine
import app.models

PORT = 8002
BASE_URL = f"http://127.0.0.1:{PORT}"


def make_request(path: str, method: str = "GET", data: dict = None):
    url = f"{BASE_URL}{path}"
    headers = {"Content-Type": "application/json"}
    body = json.dumps(data).encode("utf-8") if data else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw
    except Exception as e:
        return 0, str(e)


def run_tests():
    print("=== STARTING UVICORN SERVER ON PORT 8002 ===")
    config = uvicorn.Config("app.main:app", host="127.0.0.1", port=PORT, log_level="warning")
    server = uvicorn.Server(config)
    th = threading.Thread(target=server.run, daemon=True)
    th.start()

    # Wait for server to be responsive
    print("Waiting for server to initialize and complete auto-training...")
    for i in range(25):
        time.sleep(1)
        st, res = make_request("/api/health")
        if st == 200:
            print(f"Server is up and healthy after {i+1} seconds!")
            break
    else:
        raise RuntimeError("Uvicorn server failed to start within 25 seconds.")

    print("\n--- 1. Testing GET /api/predictions/models ---")
    status, models = make_request("/api/predictions/models")
    assert status == 200, f"Expected 200, got {status}: {models}"
    assert isinstance(models, list)
    assert len(models) >= 5
    model_names = [m["name"] for m in models]
    print(f"PASS: Found {len(models)} models: {model_names}")

    print("\n--- 2. Testing POST /api/predictions/traffic ---")
    status, tr_res = make_request(
        "/api/predictions/traffic",
        method="POST",
        data={"zone_id": 1, "weather_condition": "Clear"},
    )
    assert status == 200, f"Expected 200, got {status}: {tr_res}"
    assert tr_res["zone_id"] == 1
    assert "predicted_vehicle_count" in tr_res
    assert tr_res["predicted_congestion_level"] in ["low", "moderate", "high", "severe"]
    print(f"PASS: Predicted {tr_res['predicted_vehicle_count']} vehicles, congestion {tr_res['predicted_congestion_level']}")

    print("\n--- 3. Testing POST /api/predictions/pollution ---")
    status, pol_res = make_request(
        "/api/predictions/pollution",
        method="POST",
        data={"zone_id": 1, "hours_ahead": 12},
    )
    assert status == 200, f"Expected 200, got {status}: {pol_res}"
    assert len(pol_res["forecast"]) == 12
    assert "predicted_aqi" in pol_res["forecast"][0]
    print(f"PASS: Pollution forecast points: {len(pol_res['forecast'])}, current AQI: {pol_res['current_aqi']}")

    print("\n--- 4. Testing POST /api/predictions/electricity ---")
    status, elec_res = make_request(
        "/api/predictions/electricity",
        method="POST",
        data={"zone_id": 1, "hours_ahead": 12, "ambient_temp_c": 23.5},
    )
    assert status == 200, f"Expected 200, got {status}: {elec_res}"
    assert len(elec_res["forecast"]) == 12
    assert "peak_expected_kw" in elec_res
    print(f"PASS: Electricity forecast: peak expected {elec_res['peak_expected_kw']} kW")

    print("\n--- 5. Testing POST /api/predictions/water ---")
    status, wtr_res = make_request(
        "/api/predictions/water",
        method="POST",
        data={"zone_id": 1, "hours_ahead": 12},
    )
    assert status == 200, f"Expected 200, got {status}: {wtr_res}"
    assert len(wtr_res["forecast"]) == 12
    assert "anomaly_count" in wtr_res
    print(f"PASS: Water forecast: {len(wtr_res['forecast'])} intervals, anomalies detected: {wtr_res['anomaly_count']}")

    print("\n--- 6. Testing GET /api/predictions/hotspots ---")
    status, hotspots = make_request("/api/predictions/hotspots")
    assert status == 200, f"Expected 200, got {status}: {hotspots}"
    assert isinstance(hotspots, list)
    assert len(hotspots) >= 3
    print(f"PASS: Hotspots count: {len(hotspots)}, first cluster: {hotspots[0]['zone_name']} (Risk: {hotspots[0]['risk_score']})")

    print("\n--- 7. Testing POST /api/predictions/train ---")
    status, train_res = make_request(
        "/api/predictions/train",
        method="POST",
        data={"target": "traffic"},
    )
    assert status == 200, f"Expected 200, got {status}: {train_res}"
    assert train_res["status"] == "success"
    print(f"PASS: Train response: {train_res['status']} in {train_res['training_duration_seconds']}s")

    print("\n--- 8. Testing POST /api/ai/chat (Traffic Intent) ---")
    status, chat_res = make_request(
        "/api/ai/chat",
        method="POST",
        data={"prompt": "What is the current traffic congestion and vehicle volume in Downtown Central?"},
    )
    assert status == 200, f"Expected 200, got {status}: {chat_res}"
    assert chat_res["query_intent"] == "traffic"
    assert len(chat_res["reply"]) > 50
    assert len(chat_res["suggested_actions"]) > 0
    print(f"PASS: AI Chat replied with {len(chat_res['reply'])} chars, intent: {chat_res['query_intent']}")

    print("\n--- 9. Testing POST /api/ai/chat (Pollution Intent) ---")
    status, chat_pol = make_request(
        "/api/ai/chat",
        method="POST",
        data={"prompt": "What is the air quality index and PM2.5 in Industrial District?"},
    )
    assert status == 200, f"Expected 200, got {status}: {chat_pol}"
    assert chat_pol["query_intent"] == "pollution"
    print(f"PASS: AI Chat pollution inquiry handled successfully.")

    print("\n--- 10. Testing AI Conversations Flow (Create, List, Message, Delete) ---")
    # Create conversation
    status, new_conv = make_request("/api/ai/conversations", method="POST", data={"title": "Commander Strategy Session"})
    assert status == 200, f"Expected 200, got {status}: {new_conv}"
    conv_id = new_conv["id"]

    # List conversations
    status, conv_list = make_request("/api/ai/conversations")
    assert status == 200
    assert any(c["id"] == conv_id for c in conv_list)

    # Chat in conversation
    status, msg_res = make_request(
        "/api/ai/chat",
        method="POST",
        data={"prompt": "Show emergency incident telemetry", "conversation_id": conv_id},
    )
    assert status == 200
    assert msg_res["conversation_id"] == conv_id

    # Get conversation detail
    status, conv_detail = make_request(f"/api/ai/conversations/{conv_id}")
    assert status == 200
    assert len(conv_detail["messages"]) >= 2

    # Delete conversation
    status, del_res = make_request(f"/api/ai/conversations/{conv_id}", method="DELETE")
    assert status == 200
    print("PASS: AI Conversations full lifecycle test passed.")

    print("\n--- 11. Testing GET /api/ai/insights ---")
    status, insights = make_request("/api/ai/insights")
    assert status == 200, f"Expected 200, got {status}: {insights}"
    assert isinstance(insights, list)
    assert len(insights) > 0
    print(f"PASS: Retrieved {len(insights)} proactive city insights. First: '{insights[0]['title']}'")

    print("\n==========================================")
    print(">>> ALL 11 TEST SUITES PASSED COMPLETELY! <<<")
    print("==========================================\n")


if __name__ == "__main__":
    run_tests()
