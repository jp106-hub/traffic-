import random
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.models.user import User, Role, Permission
from app.models.city import CityZone
from app.models.sensor import SensorDevice, SensorReading
from app.models.traffic import TrafficRecord
from app.models.environment import PollutionRecord
from app.models.weather import WeatherRecord
from app.models.emergency import AccidentReport, EmergencyIncident
from app.models.electricity import ElectricityRecord
from app.models.water import WaterRecord
from app.models.waste import WasteRecord
from app.models.notification import Notification
from app.models.audit import SystemSetting


def seed_database(db: Session):
    # Check if DB already seeded
    existing_admin = db.query(User).filter(User.email == "admin@smartcity.com").first()
    if existing_admin:
        return

    print("Seeding database...")

    # 1. Roles & Permissions
    roles_data = [
        ("super_admin", "Super Administrator with full system access"),
        ("city_admin", "City Administrator with municipal management access"),
        ("dept_operator", "Department Operator managing municipal utilities and incidents"),
        ("public_user", "Public citizen user with standard inquiry access"),
    ]
    roles = {}
    for r_name, r_desc in roles_data:
        role = Role(name=r_name, description=r_desc)
        db.add(role)
        roles[r_name] = role
    db.commit()

    # 2. Admin User
    admin_user = User(
        email="admin@smartcity.com",
        username="admin",
        hashed_password=get_password_hash("Admin@123"),
        full_name="System Super Administrator",
        is_active=True,
        is_superadmin=True,
    )
    admin_user.roles.append(roles["super_admin"])
    db.add(admin_user)

    operator_user = User(
        email="operator@smartcity.com",
        username="operator",
        hashed_password=get_password_hash("Operator@123"),
        full_name="Operations Manager",
        is_active=True,
        is_superadmin=False,
    )
    operator_user.roles.append(roles["dept_operator"])
    db.add(operator_user)
    db.commit()

    # 3. 8 City Zones
    zones_data = [
        {"name": "Downtown Central", "code": "DT-01", "description": "Core commercial and business district", "latitude": 40.7128, "longitude": -74.0060, "area_sq_km": 12.5, "population": 85000, "zone_type": "Commercial"},
        {"name": "Industrial District", "code": "IND-02", "description": "Heavy and light manufacturing hub", "latitude": 40.7300, "longitude": -74.0200, "area_sq_km": 25.0, "population": 15000, "zone_type": "Industrial"},
        {"name": "Residential North", "code": "RES-03", "description": "High-density suburban residential zone", "latitude": 40.7580, "longitude": -73.9855, "area_sq_km": 18.2, "population": 120000, "zone_type": "Residential"},
        {"name": "Innovation Tech Park", "code": "TECH-04", "description": "Technology corridors and research labs", "latitude": 40.7420, "longitude": -73.9920, "area_sq_km": 8.5, "population": 35000, "zone_type": "Commercial/Tech"},
        {"name": "Harbor & Port", "code": "PRT-05", "description": "Maritime logistics and freight shipping terminal", "latitude": 40.7000, "longitude": -74.0150, "area_sq_km": 15.0, "population": 5000, "zone_type": "Logistics"},
        {"name": "Greenwood Eco Zone", "code": "ECO-06", "description": "Urban parks, botanical gardens, and reserves", "latitude": 40.7250, "longitude": -73.9700, "area_sq_km": 22.0, "population": 8000, "zone_type": "Recreational/Green"},
        {"name": "University Campus District", "code": "EDU-07", "description": "Major universities, libraries, and student housing", "latitude": 40.7650, "longitude": -73.9600, "area_sq_km": 9.8, "population": 45000, "zone_type": "Educational"},
        {"name": "Southside Commercial Plaza", "code": "COM-08", "description": "Retail hubs, shopping centers, and markets", "latitude": 40.6900, "longitude": -73.9900, "area_sq_km": 11.0, "population": 60000, "zone_type": "Commercial"},
    ]

    zones = []
    for zd in zones_data:
        zone = CityZone(**zd, is_active=True)
        db.add(zone)
        zones.append(zone)
    db.commit()

    # 4. 50+ Sensor Devices across zones
    sensor_types = ["traffic", "air_quality", "weather", "water", "electricity", "waste"]
    sensor_devices = []
    sensor_counter = 1

    for zone in zones:
        for stype in sensor_types:
            num_sensors = random.randint(1, 2)
            for _ in range(num_sensors):
                dev_id = f"SN-{stype.upper()[:3]}-{zone.code}-{sensor_counter:03d}"
                name = f"{zone.name} {stype.replace('_', ' ').title()} Sensor #{sensor_counter}"
                sensor = SensorDevice(
                    device_id=dev_id,
                    name=name,
                    sensor_type=stype,
                    zone_id=zone.id,
                    latitude=zone.latitude + random.uniform(-0.01, 0.01),
                    longitude=zone.longitude + random.uniform(-0.01, 0.01),
                    status=random.choice(["active", "active", "active", "maintenance"]),
                    installed_at=datetime.now(timezone.utc) - timedelta(days=random.randint(60, 365)),
                    last_reading_at=datetime.now(timezone.utc) - timedelta(minutes=random.randint(1, 15)),
                )
                db.add(sensor)
                sensor_devices.append(sensor)
                sensor_counter += 1
    db.commit()

    # Add initial sensor readings
    for s in sensor_devices:
        val = random.uniform(10.0, 100.0)
        reading = SensorReading(
            sensor_id=s.id,
            reading_type=f"{s.sensor_type}_primary",
            value=round(val, 2),
            unit="unit",
            timestamp=datetime.now(timezone.utc) - timedelta(minutes=random.randint(5, 60)),
            is_simulated=True,
        )
        db.add(reading)
    db.commit()

    # 5. 200+ sample records spread across 30 days
    now = datetime.now(timezone.utc)

    # Traffic Records (40 records)
    congestion_levels = ["low", "moderate", "high", "severe"]
    for i in range(40):
        zone = random.choice(zones)
        dt = now - timedelta(days=random.randint(0, 30), hours=random.randint(0, 23))
        rec = TrafficRecord(
            zone_id=zone.id,
            vehicle_count=random.randint(150, 2500),
            avg_speed=round(random.uniform(15.0, 75.0), 1),
            congestion_level=random.choice(congestion_levels),
            road_condition=random.choice(["Good", "Dry", "Wet", "Construction"]),
            incident_count=random.choice([0, 0, 0, 1, 2]),
            timestamp=dt,
            is_simulated=True,
        )
        db.add(rec)

    # Pollution Records (40 records)
    for i in range(40):
        zone = random.choice(zones)
        dt = now - timedelta(days=random.randint(0, 30), hours=random.randint(0, 23))
        aqi_val = round(random.uniform(25.0, 180.0), 1)
        rec = PollutionRecord(
            zone_id=zone.id,
            aqi=aqi_val,
            pm25=round(random.uniform(10.0, 95.0), 1),
            pm10=round(random.uniform(20.0, 150.0), 1),
            co2=round(random.uniform(380.0, 600.0), 1),
            no2=round(random.uniform(10.0, 60.0), 1),
            so2=round(random.uniform(5.0, 35.0), 1),
            ozone=round(random.uniform(15.0, 55.0), 1),
            temperature=round(random.uniform(12.0, 34.0), 1),
            humidity=round(random.uniform(30.0, 85.0), 1),
            timestamp=dt,
            is_simulated=True,
        )
        db.add(rec)

    # Weather Records (40 records)
    conditions = ["Clear", "Partly Cloudy", "Overcast", "Light Rain", "Windy", "Sunny"]
    for i in range(40):
        zone = random.choice(zones)
        dt = now - timedelta(days=random.randint(0, 30), hours=random.randint(0, 23))
        rec = WeatherRecord(
            zone_id=zone.id,
            temperature=round(random.uniform(10.0, 35.0), 1),
            humidity=round(random.uniform(35.0, 90.0), 1),
            wind_speed=round(random.uniform(3.0, 30.0), 1),
            rainfall=round(random.uniform(0.0, 15.0), 1),
            pressure=round(random.uniform(1005.0, 1025.0), 1),
            visibility=round(random.uniform(5.0, 15.0), 1),
            weather_condition=random.choice(conditions),
            forecast_data='{"next_24h": "stable", "temp_trend": "increasing"}',
            timestamp=dt,
            is_simulated=True,
        )
        db.add(rec)

    # Electricity Records (40 records)
    b_types = ["Residential", "Commercial", "Industrial", "Municipal"]
    for i in range(40):
        zone = random.choice(zones)
        dt = now - timedelta(days=random.randint(0, 30), hours=random.randint(0, 23))
        kwh = round(random.uniform(500.0, 12000.0), 2)
        rec = ElectricityRecord(
            zone_id=zone.id,
            consumption_kwh=kwh,
            peak_load_kw=round(kwh * 0.15, 2),
            building_type=random.choice(b_types),
            meter_id=f"MTR-{random.randint(1000, 9999)}",
            cost=round(kwh * 0.14, 2),
            timestamp=dt,
            is_simulated=True,
        )
        db.add(rec)

    # Water Records (40 records)
    for i in range(40):
        zone = random.choice(zones)
        dt = now - timedelta(days=random.randint(0, 30), hours=random.randint(0, 23))
        rec = WaterRecord(
            zone_id=zone.id,
            consumption_liters=round(random.uniform(15000.0, 250000.0), 2),
            tank_level_percent=round(random.uniform(40.0, 98.0), 1),
            water_quality_index=round(random.uniform(70.0, 98.0), 1),
            ph_level=round(random.uniform(6.8, 7.8), 2),
            turbidity=round(random.uniform(0.5, 4.0), 2),
            supply_status="normal",
            timestamp=dt,
            is_simulated=True,
        )
        db.add(rec)

    # Waste Records (40 records)
    w_types = ["organic", "recyclable", "hazardous", "general"]
    for i in range(40):
        zone = random.choice(zones)
        dt = now - timedelta(days=random.randint(0, 30), hours=random.randint(0, 23))
        rec = WasteRecord(
            zone_id=zone.id,
            waste_type=random.choice(w_types),
            quantity_kg=round(random.uniform(250.0, 4500.0), 2),
            collection_status=random.choice(["completed", "completed", "in_progress", "pending"]),
            vehicle_id=f"WST-{random.randint(10, 50)}",
            collector_name=f"Driver #{random.randint(1, 10)}",
            scheduled_at=dt,
            collected_at=dt + timedelta(hours=2),
            timestamp=dt,
        )
        db.add(rec)

    # 6. 20+ Sample Incidents and Accidents
    acc_types = ["Rear-end collision", "Pedestrian involved", "Multi-vehicle pileup", "Side-impact collision"]
    severities = ["low", "medium", "high", "critical"]
    statuses = ["reported", "assigned", "in_progress", "resolved", "closed"]

    for i in range(12):
        zone = random.choice(zones)
        dt = now - timedelta(days=random.randint(0, 25), hours=random.randint(1, 20))
        resolved = dt + timedelta(hours=random.randint(1, 5)) if random.choice([True, False]) else None
        st = "resolved" if resolved else random.choice(["reported", "assigned", "in_progress"])
        acc = AccidentReport(
            zone_id=zone.id,
            title=f"Traffic Incident near {zone.name}",
            description=f"Accident reported on primary arterial road in {zone.name}.",
            severity=random.choice(severities),
            accident_type=random.choice(acc_types),
            latitude=zone.latitude + random.uniform(-0.005, 0.005),
            longitude=zone.longitude + random.uniform(-0.005, 0.005),
            casualties=random.choice([0, 0, 0, 1]),
            injuries=random.randint(0, 3),
            reported_by="Citizen Hotline",
            status=st,
            assigned_to="Emergency Unit Delta",
            response_time_minutes=round(random.uniform(4.0, 18.0), 1),
            timestamp=dt,
            resolved_at=resolved,
        )
        db.add(acc)

    inc_types = ["Power Grid Outage", "Water Main Break", "Hazardous Material Spill", "Flash Flood Warning", "Signal Failure"]
    for i in range(12):
        zone = random.choice(zones)
        dt = now - timedelta(days=random.randint(0, 25), hours=random.randint(1, 20))
        resolved = dt + timedelta(hours=random.randint(2, 8)) if random.choice([True, False]) else None
        st = "resolved" if resolved else random.choice(["reported", "assigned", "in_progress"])
        inc = EmergencyIncident(
            zone_id=zone.id,
            incident_type=random.choice(inc_types),
            severity=random.choice(severities),
            description=f"Incident dispatch active in {zone.name}.",
            latitude=zone.latitude + random.uniform(-0.005, 0.005),
            longitude=zone.longitude + random.uniform(-0.005, 0.005),
            status=st,
            reported_by="Smart City Monitoring Agent",
            assigned_to="Rapid Response Team",
            timestamp=dt,
            resolved_at=resolved,
        )
        db.add(inc)

    # 7. Sample Notifications
    notifs = [
        ("High Congestion Alert", "Downtown corridor experiencing high delays.", "traffic", "warning"),
        ("Air Quality Warning", "Industrial District AQI elevated above 150.", "environment", "alert"),
        ("Grid Maintenance Scheduled", "Residential North substation maintenance on Sunday.", "utility", "info"),
        ("Severe Weather Alert", "Heavy rain and thunderstorms expected this evening.", "weather", "warning"),
        ("System Optimization Completed", "Automated traffic light timing sync finished.", "system", "info"),
    ]
    for title, msg, cat, sev in notifs:
        n = Notification(
            user_id=admin_user.id,
            title=title,
            message=msg,
            category=cat,
            severity=sev,
            is_read=False,
            created_at=now - timedelta(hours=random.randint(1, 48)),
        )
        db.add(n)

    # 8. System settings
    settings_data = [
        ("site_name", "Smart City Intelligence System", "Main portal name"),
        ("alert_threshold_aqi", "100", "AQI threshold to trigger public warnings"),
        ("traffic_speed_limit_default", "50", "Default urban speed limit km/h"),
        ("emergency_hotline", "911", "Central dispatch emergency contact"),
    ]
    for k, v, d in settings_data:
        setting = SystemSetting(key=k, value=v, description=d)
        db.add(setting)

    db.commit()
    print("Database seeding completed successfully.")
