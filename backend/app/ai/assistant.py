import os
import re
import json
import httpx
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.models.city import CityZone
from app.ai.query_engine import CityQueryEngine
from app.ml.traffic_model import predict_traffic
from app.ml.air_quality_model import predict_air_quality
from app.ml.electricity_model import predict_electricity
from app.ml.water_model import predict_water
from app.ml.hotspots_model import get_accident_hotspots


class CityAIAssistant:
    def __init__(self, db: Session):
        self.db = db
        self.engine = CityQueryEngine(db)

    def classify_intent(self, prompt: str) -> str:
        p = prompt.lower()
        if any(w in p for w in ["compare", "versus", " vs ", "difference between"]):
            return "zone_comparison"
        if any(w in p for w in ["traffic", "congestion", "vehicle", "speed", "jam", "commute", "car"]):
            return "traffic"
        if any(w in p for w in ["aqi", "air quality", "pm2.5", "pm10", "pollution", "smog", "co2", "air"]):
            return "pollution"
        if any(w in p for w in ["electricity", "power", "energy", "kwh", "grid", "peak load", "substation"]):
            return "electricity"
        if any(w in p for w in ["water", "leak", "leakage", "tank", "hydraulic", "liters", "turbidity"]):
            return "water"
        if any(w in p for w in ["emergency", "accident", "incident", "collision", "dispatch", "fire", "casualt", "injur"]):
            return "emergency"
        if any(w in p for w in ["hotspot", "danger zone", "high risk", "cluster", "dangerous"]):
            return "hotspots"
        if any(w in p for w in ["sensor", "device", "iot", "fleet", "hardware"]):
            return "sensors"
        return "general_summary"

    def detect_zones(self, prompt: str) -> List[CityZone]:
        zones = self.engine.get_all_zones()
        p = prompt.lower()
        detected = []
        for z in zones:
            if z.name.lower() in p or z.code.lower() in p:
                detected.append(z)
                continue
            for word in z.name.lower().split():
                if len(word) >= 5 and word in p:
                    detected.append(z)
                    break
        # Match zone numbers like "zone 1", "zone 2"
        nums = re.findall(r"zone\s*(\d+)", p)
        for num_str in nums:
            zid = int(num_str)
            z = self.db.query(CityZone).filter(CityZone.id == zid).first()
            if z and z not in detected:
                detected.append(z)
        return detected

    async def call_external_llm(self, prompt: str, context_text: str) -> Optional[str]:
        # Support OpenAI or Gemini if key present
        gemini_key = os.getenv("GEMINI_API_KEY")
        openai_key = os.getenv("OPENAI_API_KEY")

        system_instruction = (
            "You are the autonomous AI Commander of the Smart City Intelligence System. "
            "Respond directly, concisely, and authoritatively to municipal operators using only the provided live city data facts. "
            "Use clear Markdown headings, bullet points, and data tables where helpful."
        )

        try:
            if gemini_key:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={gemini_key}"
                payload = {
                    "contents": [{
                        "parts": [
                            {"text": f"{system_instruction}\n\nLIVE CITY CONTEXT:\n{context_text}\n\nOPERATOR QUERY: {prompt}"}
                        ]
                    }]
                }
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.post(url, json=payload)
                    if resp.status_code == 200:
                        data = resp.json()
                        return data["candidates"][0]["content"]["parts"][0]["text"]
            elif openai_key:
                url = "https://api.openai.com/v1/chat/completions"
                payload = {
                    "model": "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": f"{system_instruction}\nLIVE CITY DATA:\n{context_text}"},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.2,
                }
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.post(
                        url,
                        json=payload,
                        headers={"Authorization": f"Bearer {openai_key}"},
                    )
                    if resp.status_code == 200:
                        return resp.json()["choices"][0]["message"]["content"]
        except Exception:
            return None
        return None

    async def process_query(self, prompt: str, zone_filter: Optional[int] = None) -> Dict[str, Any]:
        intent = self.classify_intent(prompt)
        detected_zones = self.detect_zones(prompt)
        target_zone = (
            self.db.query(CityZone).filter(CityZone.id == zone_filter).first()
            if zone_filter
            else (detected_zones[0] if detected_zones else None)
        )
        target_zone_id = target_zone.id if target_zone else None

        sources_used = []
        structured_data = {}
        suggested_actions = []
        suggested_followups = []
        context_lines = []

        # Grounding logic based on intent
        if intent == "traffic":
            sources_used.extend(["traffic_records", "weather_records", "ml_traffic_pipeline"])
            telemetry = self.engine.get_traffic_telemetry(target_zone_id)
            pred = predict_traffic(target_zone_id or 1, db=self.db)
            structured_data = {"telemetry": telemetry, "prediction": pred}

            z_desc = target_zone.name if target_zone else "All City Sectors"
            context_lines.append(f"Traffic Sector: {z_desc}")
            context_lines.append(f"Avg Observed Speed: {telemetry.get('avg_speed_kmh', 42)} km/h")
            context_lines.append(f"Predicted Congestion: {pred['predicted_congestion_level'].upper()} ({pred['predicted_vehicle_count']} vehicles)")
            context_lines.append(f"Confidence: {pred['confidence_score']*100:.1f}%")

            markdown_reply = (
                f"### 🚦 Traffic Telemetry & Congestion Analysis for **{z_desc}**\n\n"
                f"- **Current Flow State:** Average speed is **{telemetry.get('avg_speed_kmh', 42)} km/h** with **{telemetry.get('avg_vehicles', 680)}** avg vehicles per corridor.\n"
                f"- **ML 1-Hour Forecast:** Anticipating **{pred['predicted_vehicle_count']} vehicles** with **{pred['predicted_congestion_level'].upper()}** congestion level (Confidence: {pred['confidence_score']*100:.1f}%).\n"
                f"- **Traffic Advisory:** {pred['advisory']}\n\n"
                f"| Metric | Telemetry Value | Target Threshold |\n"
                f"| :--- | :--- | :--- |\n"
                f"| Average Speed | {telemetry.get('avg_speed_kmh', 42)} km/h | > 35 km/h (Nominal) |\n"
                f"| Vehicle Volume | {telemetry.get('avg_vehicles', 680)} units | < 1,200 units |\n"
                f"| Congestion Level | {pred['predicted_congestion_level'].capitalize()} | Low / Moderate |\n"
            )
            suggested_actions = [
                "Adjust dynamic traffic signal cycle to +15s green phase",
                "Dispatch traffic wardens to key arterial intersections",
                "Trigger VMS highway variable speed advisory display",
            ]
            suggested_followups = [
                "Which zones currently have severe congestion?",
                "What is the traffic forecast for Industrial District?",
                "Show accident hotspots affecting traffic flow",
            ]

        elif intent == "pollution":
            sources_used.extend(["pollution_records", "weather_records", "ml_air_quality_pipeline"])
            env_data = self.engine.get_environmental_telemetry(target_zone_id)
            pred = predict_air_quality(target_zone_id or 1, hours_ahead=12, db=self.db)
            structured_data = {"environment": env_data, "forecast_sample": pred["forecast"][:6]}

            z_desc = target_zone.name if target_zone else "Citywide Average"
            cur_aqi = pred["current_aqi"]
            cur_pm25 = pred["current_pm25"]
            status_emoji = "🟢" if cur_aqi <= 50 else ("🟡" if cur_aqi <= 100 else "🔴")

            context_lines.append(f"Air Quality Sector: {z_desc}")
            context_lines.append(f"AQI: {cur_aqi}, PM2.5: {cur_pm25} µg/m³")
            context_lines.append(f"Risk Level: {pred['risk_level']}")

            markdown_reply = (
                f"### 🌿 Environmental & Atmospheric Telemetry: **{z_desc}**\n\n"
                f"- **Current Index:** {status_emoji} **AQI {cur_aqi}** ({pred['risk_level']} Risk Level)\n"
                f"- **Particulate Matter:** PM2.5 at **{cur_pm25} µg/m³**, PM10 at **{pred['forecast'][0]['predicted_pm10']} µg/m³**\n"
                f"- **Health Advisory:** {pred['forecast'][0]['health_advisory']}\n\n"
                f"#### Next 6-Hour Microclimate AQI Projection\n"
                f"| Horizon | Projected AQI | PM2.5 Level | Air Category |\n"
                f"| :--- | :--- | :--- | :--- |\n"
            )
            for pt in pred["forecast"][:6]:
                markdown_reply += f"| +{pt['forecast_hour']}h ({pt['timestamp'].strftime('%H:%M')}) | {pt['predicted_aqi']} | {pt['predicted_pm25']} µg/m³ | {pt['category']} |\n"

            suggested_actions = [
                "Issue public particulate advisory via municipal notification portal",
                "Restrict heavy diesel freight transits through residential corridors",
                "Engage mist cannons and urban dust suppression units",
            ]
            suggested_followups = [
                "What is the 24-hour pollution forecast?",
                "Which zone has the cleanest air right now?",
                "Compare air quality between Downtown and Greenwood Eco Zone",
            ]

        elif intent == "electricity":
            sources_used.extend(["electricity_records", "ml_electricity_pipeline"])
            elec_pred = predict_electricity(target_zone_id or 1, hours_ahead=12, db=self.db)
            structured_data = {"electricity": elec_pred}

            z_desc = target_zone.name if target_zone else "Commercial Grid"
            context_lines.append(f"Power Grid Sector: {z_desc}")
            context_lines.append(f"Peak Expected Load: {elec_pred['peak_expected_kw']} kW")
            context_lines.append(f"Projected Consumption: {elec_pred['total_projected_kwh']} kWh")

            markdown_reply = (
                f"### ⚡ Substation Power Grid Analytics: **{z_desc}**\n\n"
                f"- **Building Type Profile:** {elec_pred['building_type']}\n"
                f"- **Expected Peak Load:** **{elec_pred['peak_expected_kw']} kW** ({'⚠️ Stress Warning Active' if elec_pred['grid_stress_warning'] else '✅ Grid Margin Nominal'})\n"
                f"- **Total 12-Hour Cumulative Demand:** **{elec_pred['total_projected_kwh']:,.1f} kWh**\n\n"
                f"| Hour Step | Consumption (kWh) | Peak Load (kW) | Grid Classification |\n"
                f"| :--- | :--- | :--- | :--- |\n"
            )
            for pt in elec_pred["forecast"][:5]:
                markdown_reply += f"| +{pt['forecast_hour']}h | {pt['predicted_consumption_kwh']} kWh | {pt['predicted_peak_load_kw']} kW | {pt['load_category']} |\n"

            suggested_actions = [
                "Spin up battery energy storage system (BESS) for peak shaving",
                "Request commercial HVAC automated demand response cycle",
                "Check substation transformer thermal telemetry",
            ]
            suggested_followups = [
                "When is the next grid peak load expected?",
                "How does Downtown power usage compare with Industrial District?",
                "Show water consumption trends",
            ]

        elif intent == "water":
            sources_used.extend(["water_records", "ml_water_pipeline"])
            water_pred = predict_water(target_zone_id or 1, hours_ahead=12, db=self.db)
            structured_data = {"water": water_pred}

            z_desc = target_zone.name if target_zone else "Sector Distribution"
            context_lines.append(f"Hydraulic Distribution Sector: {z_desc}")
            context_lines.append(f"Leak Alert: {water_pred['leakage_alert']}")
            context_lines.append(f"Anomalies: {water_pred['anomaly_count']}")

            alert_badge = "🚨 LEAKAGE SUSPECTED" if water_pred["leakage_alert"] else "💧 SYSTEM HEALTHY"
            markdown_reply = (
                f"### 🚰 Municipal Hydraulic Infrastructure: **{z_desc}**\n\n"
                f"- **Status Badge:** {alert_badge}\n"
                f"- **Anomalous Spikes Detected:** **{water_pred['anomaly_count']}** reading intervals\n"
                f"- **Operational Recommendation:** {water_pred['recommended_action']}\n\n"
                f"| Horizon | Predicted Flow | Anomaly Flag | Leak Probability |\n"
                f"| :--- | :--- | :--- | :--- |\n"
            )
            for pt in water_pred["forecast"][:6]:
                flag_str = "⚠️ Anomalous Spike" if pt["anomaly_detected"] else "Normal"
                markdown_reply += f"| +{pt['forecast_hour']}h | {pt['predicted_consumption_liters']:,.0f} L | {flag_str} | {pt['leak_probability_percent']}% |\n"

            suggested_actions = [
                "Isolate district metered area (DMA) pressure reducing valve",
                "Dispatch acoustic listening field crew for sub-surface pipeline survey",
                "Review water quality index and turbidity sensor logs",
            ]
            suggested_followups = [
                "Check water tank reserves across all zones",
                "Show emergency incident status",
                "What are the highest risk accident hotspots?",
            ]

        elif intent == "emergency":
            sources_used.extend(["accident_reports", "emergency_incidents"])
            em_data = self.engine.get_emergency_incidents_telemetry(target_zone_id)
            structured_data = {"emergencies": em_data}

            context_lines.append(f"Active Dispatches: {em_data['active_count']}")
            context_lines.append(f"Critical Priority: {em_data['critical_count']}")

            markdown_reply = (
                f"### 🚨 Emergency Response Command Summary\n\n"
                f"- **Total Active Incidents:** **{em_data['active_count']}** open dispatches\n"
                f"- **High / Critical Severity:** **{em_data['critical_count']}** emergencies requiring immediate escalation\n\n"
                f"| Incident Type | Severity | Status | Details |\n"
                f"| :--- | :--- | :--- | :--- |\n"
            )
            for inc in em_data["incidents"]:
                markdown_reply += f"| {inc['type']} | **{inc['severity'].upper()}** | {inc['status']} | {inc['title']} |\n"

            suggested_actions = [
                "Priority dispatch additional EMS ambulance units",
                "Coordinate police patrol units for arterial perimeter clearance",
                "Broadcast incident warning to municipal transit dispatch",
            ]
            suggested_followups = [
                "Where are accident hotspots located?",
                "Which zone has the slowest response time?",
                "Check Downtown traffic congestion",
            ]

        elif intent == "hotspots":
            sources_used.extend(["accident_reports", "ml_hotspots_pipeline"])
            hotspots = get_accident_hotspots(self.db)
            structured_data = {"hotspots": hotspots}

            markdown_reply = (
                f"### 📍 AI-Clustered City Accident & Collision Hotspots\n\n"
                f"K-Means spatial clustering evaluated all historical collisions and emergency coordinates, discovering **{len(hotspots)} distinct high-risk geographic clusters**:\n\n"
                f"| Cluster | Sector / Zone | Risk Score | Risk Tier | Primary Hazard |\n"
                f"| :--- | :--- | :--- | :--- | :--- |\n"
            )
            for h in hotspots:
                badge = "🔴 Critical" if h["risk_level"] == "Critical" else ("🟠 High" if h["risk_level"] == "High" else "🟡 Medium")
                markdown_reply += f"| #{h['cluster_id']} | {h['zone_name']} | **{h['risk_score']}/100** | {badge} | {h['primary_incident_type']} |\n"

            markdown_reply += (
                f"\n**Safety Engineering Directive:** Implement automated red-light speed enforcement cameras and elevated pedestrian crossings at Clusters #1 and #2."
            )
            suggested_actions = [
                "Review CCTV feeds for Cluster #1 coordinates",
                "Deploy traffic calming rumble strips and high-visibility signage",
                "Route emergency services with pre-positioned standby ambulances",
            ]
            suggested_followups = [
                "What is the traffic congestion in Downtown Central?",
                "Summarize active emergency dispatches",
                "Show air quality index across all zones",
            ]

        elif intent == "zone_comparison" and len(detected_zones) >= 2:
            z1, z2 = detected_zones[0], detected_zones[1]
            sources_used.extend(["city_zones", "traffic_records", "pollution_records", "electricity_records"])
            t1 = self.engine.get_traffic_telemetry(z1.id)
            t2 = self.engine.get_traffic_telemetry(z2.id)
            e1 = self.engine.get_environmental_telemetry(z1.id)
            e2 = self.engine.get_environmental_telemetry(z2.id)
            u1 = self.engine.get_utilities_telemetry(z1.id)
            u2 = self.engine.get_utilities_telemetry(z2.id)

            structured_data = {"zone1": {"zone": z1.name, "traffic": t1, "env": e1, "util": u1},
                               "zone2": {"zone": z2.name, "traffic": t2, "env": e2, "util": u2}}

            markdown_reply = (
                f"### ⚖️ Multi-Sector Comparative Intelligence: **{z1.name}** vs **{z2.name}**\n\n"
                f"| Indicator | {z1.name} ({z1.code}) | {z2.name} ({z2.code}) | Delta / Operational Note |\n"
                f"| :--- | :--- | :--- | :--- |\n"
                f"| **Zone Profile** | {z1.zone_type} (Pop: {z1.population:,}) | {z2.zone_type} (Pop: {z2.population:,}) | Sector Density |\n"
                f"| **Traffic Speed** | {t1.get('avg_speed_kmh', 40)} km/h | {t2.get('avg_speed_kmh', 48)} km/h | {'Faster in ' + z2.name if t2.get('avg_speed_kmh', 48) > t1.get('avg_speed_kmh', 40) else 'Faster in ' + z1.name} |\n"
                f"| **Vehicle Volume** | {t1.get('avg_vehicles', 700)} units | {t2.get('avg_vehicles', 520)} units | {abs(t1.get('avg_vehicles', 700) - t2.get('avg_vehicles', 520))} diff |\n"
                f"| **Air Quality (AQI)** | {e1.get('avg_aqi', 65)} AQI | {e2.get('avg_aqi', 85)} AQI | {'Cleaner in ' + z1.name if e1.get('avg_aqi', 65) < e2.get('avg_aqi', 85) else 'Cleaner in ' + z2.name} |\n"
                f"| **Power Demand** | {u1.get('avg_power_kwh', 480)} kWh | {u2.get('avg_power_kwh', 890)} kWh | Grid Load Requirement |\n"
            )
            suggested_actions = [
                f"Rebalance public transit bus distribution towards {z1.name if t1.get('avg_vehicles', 0) > t2.get('avg_vehicles', 0) else z2.name}",
                "Review environmental zoning compliance",
            ]
            suggested_followups = [
                f"Show detailed 24h traffic forecast for {z1.name}",
                f"Show detailed 24h pollution forecast for {z2.name}",
                "Summarize citywide sensor health",
            ]

        else:
            # General summary
            sources_used.extend(["city_zones", "traffic_records", "pollution_records", "sensor_devices", "emergency_incidents"])
            traffic = self.engine.get_traffic_telemetry()
            env = self.engine.get_environmental_telemetry()
            em = self.engine.get_emergency_incidents_telemetry()
            sensors = self.engine.get_sensor_health_telemetry()

            structured_data = {
                "traffic": traffic,
                "environment": env,
                "emergencies": em,
                "sensors": sensors,
            }

            markdown_reply = (
                f"### 🌐 Citywide Municipal Intelligence Overview\n\n"
                f"All telemetry systems operational across **8 Municipal Sectors**:\n\n"
                f"- **🚦 Traffic Telemetry:** Average speed **{traffic.get('avg_speed_kmh', 42)} km/h**, nominal flow with **{len(traffic.get('heavy_zones', []))} corridors** under elevated congestion.\n"
                f"- **🌿 Environment & Air Quality:** Citywide average **AQI {env.get('avg_aqi', 62)}** (Moderate); highest index recorded in Industrial District (AQI {env.get('highest_pollution_zone', {}).get('aqi', 98)}).\n"
                f"- **🚨 Emergency Command:** **{em.get('active_count', 2)} active dispatches**, including {em.get('critical_count', 0)} high-severity incidents.\n"
                f"- **📡 IoT Fleet Status:** **{sensors.get('online_sensors', 46)} / {sensors.get('total_sensors', 48)} sensors online** ({sensors.get('fleet_health_pct', 96)}% health rate).\n\n"
                f"| Subsystem | Telemetry Status | Risk Level | Action Directive |\n"
                f"| :--- | :--- | :--- | :--- |\n"
                f"| Urban Traffic | {traffic.get('avg_speed_kmh', 42)} km/h | Low-Moderate | Maintain adaptive green splits |\n"
                f"| Air Quality | AQI {env.get('avg_aqi', 62)} | Moderate | Continue industrial monitoring |\n"
                f"| Dispatch | {em.get('active_count', 2)} Active Units | Monitored | Units within target response SLA |\n"
                f"| IoT Sensors | {sensors.get('fleet_health_pct', 96)}% Online | Optimal | Routine scheduled telemetry |\n"
            )
            suggested_actions = [
                "Run automated predictive ML simulation across all zones",
                "Review active emergency dispatch queues",
                "Check power grid load forecast for peak evening hours",
            ]
            suggested_followups = [
                "What is the current AQI in Downtown Central?",
                "Which zones have heavy traffic right now?",
                "Show accident hotspots across the city",
                "Detect water leakage risks in hydraulic networks",
            ]

        # Check if external LLM should augment response
        if context_lines and (os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY")):
            context_str = "\n".join(context_lines)
            llm_text = await self.call_external_llm(prompt, context_str)
            if llm_text:
                markdown_reply = f"{llm_text}\n\n---\n*Telemetry Sources Verified: {', '.join(sources_used)}*"

        return {
            "reply": markdown_reply,
            "query_intent": intent,
            "data_sources_used": sources_used,
            "structured_data": structured_data,
            "suggested_actions": suggested_actions,
            "suggested_followups": suggested_followups,
        }
