import time
import random
import threading
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.sensor import SensorDevice, SensorReading
from app.models.traffic import TrafficRecord
from app.models.environment import PollutionRecord
from app.models.weather import WeatherRecord
from app.models.electricity import ElectricityRecord
from app.models.water import WaterRecord
from app.models.waste import WasteRecord
from app.models.notification import Notification


class SensorSimulator:
    def __init__(self):
        self._is_running = False
        self._interval = 10  # default seconds
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._readings_generated = 0
        self._ticks_count = 0
        self._last_tick_at: Optional[str] = None
        self._lock = threading.Lock()

    @property
    def is_running(self) -> bool:
        return self._is_running

    @property
    def interval(self) -> int:
        return self._interval

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "is_running": self._is_running,
                "interval_seconds": self._interval,
                "readings_generated": self._readings_generated,
                "ticks_count": self._ticks_count,
                "last_tick_at": self._last_tick_at,
            }

    def start(self, interval_seconds: int = 10) -> Dict[str, Any]:
        with self._lock:
            if self._is_running:
                return {"message": "Simulator is already running", "status": self.get_status()}

            self._interval = max(2, interval_seconds)
            self._is_running = True
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._run_loop, daemon=True)
            self._thread.start()

        return {"message": f"Sensor simulator started with {self._interval}s interval", "status": self.get_status()}

    def stop(self) -> Dict[str, Any]:
        with self._lock:
            if not self._is_running:
                return {"message": "Simulator is not running", "status": self.get_status()}

            self._is_running = False
            self._stop_event.set()

        return {"message": "Sensor simulator stopped", "status": self.get_status()}

    def _run_loop(self):
        while not self._stop_event.is_set():
            try:
                self.tick()
            except Exception as e:
                print(f"[SensorSimulator Error]: {e}")
            self._stop_event.wait(self._interval)

    def tick(self, db: Optional[Session] = None) -> Dict[str, Any]:
        owns_db = False
        if db is None:
            db = SessionLocal()
            owns_db = True

        generated_readings = []
        alerts_triggered = []

        try:
            sensors = db.query(SensorDevice).filter(
                SensorDevice.status.in_(["active", "online"])
            ).all()

            if not sensors:
                # If no online sensors found, fetch any sensors
                sensors = db.query(SensorDevice).limit(50).all()

            now = datetime.now(timezone.utc)

            for sensor in sensors:
                stype = (sensor.sensor_type or "").lower()
                sensor.last_reading_at = now

                # 1. Traffic Sensor
                if "traffic" in stype:
                    count = random.randint(40, 580)
                    speed = round(random.uniform(15.0, 85.0), 1)
                    congestion = "low"
                    if count > 420 or speed < 25:
                        congestion = "severe"
                    elif count > 300 or speed < 40:
                        congestion = "high"
                    elif count > 180:
                        congestion = "moderate"

                    r1 = SensorReading(
                        sensor_id=sensor.id,
                        reading_type="vehicle_count",
                        value=float(count),
                        unit="vph",
                        timestamp=now,
                        is_simulated=True,
                    )
                    r2 = SensorReading(
                        sensor_id=sensor.id,
                        reading_type="average_speed",
                        value=float(speed),
                        unit="km/h",
                        timestamp=now,
                        is_simulated=True,
                    )
                    db.add(r1)
                    db.add(r2)
                    generated_readings.extend([r1, r2])

                    if sensor.zone_id:
                        tr = TrafficRecord(
                            zone_id=sensor.zone_id,
                            vehicle_count=count,
                            avg_speed=speed,
                            congestion_level=congestion,
                            road_condition="dry" if random.random() > 0.2 else "wet",
                            incident_count=1 if congestion == "severe" else 0,
                            timestamp=now,
                            is_simulated=True,
                        )
                        db.add(tr)

                    if congestion == "severe":
                        alert = Notification(
                            title=f"Severe Congestion Detected: {sensor.name}",
                            message=f"Heavy bottleneck recorded with {count} vehicles/hr and avg speed of {speed} km/h.",
                            category="traffic",
                            severity="high",
                            is_read=False,
                            created_at=now,
                        )
                        db.add(alert)
                        alerts_triggered.append(alert.title)

                # 2. Air Quality / Environment Sensor
                elif "air" in stype or "pollution" in stype or "aqi" in stype:
                    # Occasional spike to trigger alert
                    spike = random.random() < 0.15
                    aqi = round(random.uniform(210.0, 260.0), 1) if spike else round(random.uniform(35.0, 140.0), 1)
                    pm25 = round(aqi * 0.45 + random.uniform(2.0, 10.0), 1)
                    pm10 = round(pm25 * 1.8 + random.uniform(5.0, 15.0), 1)
                    co2 = round(random.uniform(380.0, 950.0), 1)

                    r1 = SensorReading(
                        sensor_id=sensor.id,
                        reading_type="aqi",
                        value=aqi,
                        unit="index",
                        timestamp=now,
                        is_simulated=True,
                    )
                    r2 = SensorReading(
                        sensor_id=sensor.id,
                        reading_type="pm25",
                        value=pm25,
                        unit="ug/m3",
                        timestamp=now,
                        is_simulated=True,
                    )
                    db.add(r1)
                    db.add(r2)
                    generated_readings.extend([r1, r2])

                    if sensor.zone_id:
                        pr = PollutionRecord(
                            zone_id=sensor.zone_id,
                            aqi=aqi,
                            pm25=pm25,
                            pm10=pm10,
                            co2=co2,
                            no2=round(random.uniform(15.0, 65.0), 1),
                            so2=round(random.uniform(5.0, 25.0), 1),
                            ozone=round(random.uniform(20.0, 70.0), 1),
                            temperature=round(random.uniform(18.0, 32.0), 1),
                            humidity=round(random.uniform(40.0, 75.0), 1),
                            timestamp=now,
                            is_simulated=True,
                        )
                        db.add(pr)

                    if aqi > 200:
                        alert = Notification(
                            title=f"Hazardous AQI Spike: {sensor.name}",
                            message=f"Air Quality Index surged to {aqi} (PM2.5: {pm25} ug/m3). Advisory recommended for sensitive groups.",
                            category="environment",
                            severity="critical",
                            is_read=False,
                            created_at=now,
                        )
                        db.add(alert)
                        alerts_triggered.append(alert.title)

                # 3. Weather Sensor
                elif "weather" in stype:
                    temp = round(random.uniform(16.0, 34.0), 1)
                    humidity = round(random.uniform(35.0, 92.0), 1)
                    wind = round(random.uniform(4.0, 48.0), 1)
                    rain = round(random.uniform(0.0, 25.0), 1) if humidity > 75 else 0.0

                    r1 = SensorReading(
                        sensor_id=sensor.id,
                        reading_type="temperature",
                        value=temp,
                        unit="C",
                        timestamp=now,
                        is_simulated=True,
                    )
                    r2 = SensorReading(
                        sensor_id=sensor.id,
                        reading_type="humidity",
                        value=humidity,
                        unit="%",
                        timestamp=now,
                        is_simulated=True,
                    )
                    db.add(r1)
                    db.add(r2)
                    generated_readings.extend([r1, r2])

                    if sensor.zone_id:
                        cond = "Clear"
                        if rain > 10:
                            cond = "Heavy Rain"
                        elif rain > 0:
                            cond = "Light Showers"
                        elif humidity > 70:
                            cond = "Overcast"
                        elif wind > 35:
                            cond = "Windy"

                        wr = WeatherRecord(
                            zone_id=sensor.zone_id,
                            temperature=temp,
                            humidity=humidity,
                            wind_speed=wind,
                            rainfall=rain,
                            pressure=round(random.uniform(1008.0, 1022.0), 1),
                            visibility=round(random.uniform(6.0, 15.0), 1),
                            weather_condition=cond,
                            timestamp=now,
                            is_simulated=True,
                        )
                        db.add(wr)

                # 4. Electricity Sensor
                elif "electricity" in stype or "energy" in stype or "power" in stype:
                    surge = random.random() < 0.12
                    kwh = round(random.uniform(400.0, 1800.0), 1)
                    peak_kw = round(random.uniform(460.0, 520.0), 1) if surge else round(random.uniform(80.0, 350.0), 1)

                    r1 = SensorReading(
                        sensor_id=sensor.id,
                        reading_type="consumption_kwh",
                        value=kwh,
                        unit="kWh",
                        timestamp=now,
                        is_simulated=True,
                    )
                    r2 = SensorReading(
                        sensor_id=sensor.id,
                        reading_type="peak_load_kw",
                        value=peak_kw,
                        unit="kW",
                        timestamp=now,
                        is_simulated=True,
                    )
                    db.add(r1)
                    db.add(r2)
                    generated_readings.extend([r1, r2])

                    if sensor.zone_id:
                        er = ElectricityRecord(
                            zone_id=sensor.zone_id,
                            consumption_kwh=kwh,
                            peak_load_kw=peak_kw,
                            building_type=random.choice(["Commercial", "Industrial", "Residential"]),
                            meter_id=f"MTR-{sensor.device_id[-6:]}",
                            cost=round(kwh * 0.14, 2),
                            timestamp=now,
                            is_simulated=True,
                        )
                        db.add(er)

                    if peak_kw > 450:
                        alert = Notification(
                            title=f"Substation Peak Load Warning: {sensor.name}",
                            message=f"Substation load surged to {peak_kw} kW (>90% threshold). Load shedding or rerouting advised.",
                            category="electricity",
                            severity="medium",
                            is_read=False,
                            created_at=now,
                        )
                        db.add(alert)
                        alerts_triggered.append(alert.title)

                # 5. Water Sensor
                elif "water" in stype or "flood" in stype:
                    low_tank = random.random() < 0.12
                    tank_pct = round(random.uniform(8.0, 14.5), 1) if low_tank else round(random.uniform(45.0, 95.0), 1)
                    turbidity = round(random.uniform(0.6, 6.2), 2)
                    flow_liters = round(random.uniform(800.0, 6500.0), 1)

                    r1 = SensorReading(
                        sensor_id=sensor.id,
                        reading_type="tank_level",
                        value=tank_pct,
                        unit="%",
                        timestamp=now,
                        is_simulated=True,
                    )
                    r2 = SensorReading(
                        sensor_id=sensor.id,
                        reading_type="water_turbidity",
                        value=turbidity,
                        unit="NTU",
                        timestamp=now,
                        is_simulated=True,
                    )
                    db.add(r1)
                    db.add(r2)
                    generated_readings.extend([r1, r2])

                    if sensor.zone_id:
                        wr = WaterRecord(
                            zone_id=sensor.zone_id,
                            consumption_liters=flow_liters,
                            tank_level_percent=tank_pct,
                            water_quality_index=round(random.uniform(75.0, 98.0), 1),
                            ph_level=round(random.uniform(6.8, 7.8), 2),
                            turbidity=turbidity,
                            supply_status="normal" if tank_pct >= 20 else "low_pressure",
                            timestamp=now,
                            is_simulated=True,
                        )
                        db.add(wr)

                    if tank_pct < 15:
                        alert = Notification(
                            title=f"Critical Low Water Reservoir: {sensor.name}",
                            message=f"Water storage level dropped to {tank_pct}%. Emergency refill protocol recommended.",
                            category="water",
                            severity="high",
                            is_read=False,
                            created_at=now,
                        )
                        db.add(alert)
                        alerts_triggered.append(alert.title)

                # 6. Waste Sensor
                elif "waste" in stype:
                    fill = round(random.uniform(20.0, 98.0), 1)
                    kg = round(fill * 2.8 + random.uniform(5.0, 30.0), 1)

                    r1 = SensorReading(
                        sensor_id=sensor.id,
                        reading_type="fill_level",
                        value=fill,
                        unit="%",
                        timestamp=now,
                        is_simulated=True,
                    )
                    db.add(r1)
                    generated_readings.append(r1)

                    if sensor.zone_id:
                        wr = WasteRecord(
                            zone_id=sensor.zone_id,
                            waste_type=random.choice(["general", "recyclable", "organic"]),
                            quantity_kg=kg,
                            collection_status="completed" if fill < 40 else "pending",
                            vehicle_id="TRUCK-08",
                            collector_name="Metro Sanitation",
                            timestamp=now,
                        )
                        db.add(wr)

                    if fill > 90:
                        alert = Notification(
                            title=f"Dumpster Overfill Alert: {sensor.name}",
                            message=f"Waste container at {fill}% capacity ({kg} kg). Immediate dispatch recommended.",
                            category="waste",
                            severity="medium",
                            is_read=False,
                            created_at=now,
                        )
                        db.add(alert)
                        alerts_triggered.append(alert.title)

                # Default fallback reading
                else:
                    r1 = SensorReading(
                        sensor_id=sensor.id,
                        reading_type="telemetry_ping",
                        value=round(random.uniform(10.0, 99.0), 2),
                        unit="val",
                        timestamp=now,
                        is_simulated=True,
                    )
                    db.add(r1)
                    generated_readings.append(r1)

            db.commit()

            with self._lock:
                self._readings_generated += len(generated_readings)
                self._ticks_count += 1
                self._last_tick_at = now.isoformat()

            return {
                "success": True,
                "sensors_simulated": len(sensors),
                "readings_created": len(generated_readings),
                "alerts_triggered": alerts_triggered,
                "timestamp": now.isoformat(),
            }

        except Exception as e:
            db.rollback()
            raise e
        finally:
            if owns_db:
                db.close()


sensor_simulator = SensorSimulator()
