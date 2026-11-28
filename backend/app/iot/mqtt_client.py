import json
import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Any

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.sensor import SensorDevice, SensorReading
from app.models.notification import Notification

logger = logging.getLogger("mqtt_client")

try:
    import paho.mqtt.client as mqtt
    PAHO_AVAILABLE = True
except ImportError:
    mqtt = None
    PAHO_AVAILABLE = False


class CityMQTTClient:
    def __init__(self):
        self.host = getattr(settings, "MQTT_BROKER_HOST", "localhost")
        self.port = getattr(settings, "MQTT_BROKER_PORT", 1883)
        self.keepalive = getattr(settings, "MQTT_KEEP_ALIVE", 60)
        self.client = None
        self.is_connected = False

    def connect(self) -> bool:
        if not PAHO_AVAILABLE:
            logger.warning("[MQTT] paho-mqtt is not installed. MQTT client running in simulation/mock mode.")
            return False

        try:
            # Paho MQTT 2.x and 1.x compatibility
            if hasattr(mqtt, "CallbackAPIVersion"):
                self.client = mqtt.Client(
                    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
                    client_id="smart-city-backend-iot",
                )
            else:
                self.client = mqtt.Client(client_id="smart-city-backend-iot")

            self.client.on_connect = self._on_connect
            self.client.on_disconnect = self._on_disconnect
            self.client.on_message = self._on_message

            logger.info(f"[MQTT] Attempting to connect to broker at {self.host}:{self.port}...")
            self.client.connect_async(self.host, self.port, self.keepalive)
            self.client.loop_start()
            return True
        except Exception as e:
            logger.warning(f"[MQTT] Broker connection failed: {e}. Running in standalone mode.")
            self.is_connected = False
            return False

    def disconnect(self):
        if self.client:
            try:
                self.client.loop_stop()
                self.client.disconnect()
            except Exception as e:
                logger.warning(f"[MQTT] Disconnect error: {e}")
            self.is_connected = False

    def _on_connect(self, client, userdata, flags, rc, properties=None):
        if rc == 0:
            self.is_connected = True
            logger.info("[MQTT] Successfully connected to broker.")
            # Subscribe to all sensor topics: city/<zone>/sensors/<sensor_type>/<device_id>
            client.subscribe("city/+/sensors/#")
            logger.info("[MQTT] Subscribed to topic: city/+/sensors/#")
        else:
            self.is_connected = False
            logger.warning(f"[MQTT] Connect returned error code: {rc}")

    def _on_disconnect(self, client, userdata, rc, properties=None):
        self.is_connected = False
        logger.warning(f"[MQTT] Disconnected from broker (code {rc}).")

    def _on_message(self, client, userdata, msg):
        try:
            payload_str = msg.payload.decode("utf-8")
            data = json.loads(payload_str)
            self.process_payload(msg.topic, data)
        except Exception as e:
            logger.error(f"[MQTT] Failed to parse message on {msg.topic}: {e}")

    def process_payload(self, topic: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Processes an incoming payload from MQTT or REST ingestion.
        Data format:
        {
            "device_id": "SN-TRA-DT-01-001",
            "reading_type": "vehicle_count",
            "value": 120.0,
            "unit": "vph",
            "is_simulated": false
        }
        """
        db = SessionLocal()
        try:
            device_id = data.get("device_id")
            if not device_id:
                # Try inferring from topic city/ZONE/sensors/TYPE/DEVICE_ID
                parts = topic.split("/")
                if len(parts) >= 5:
                    device_id = parts[4]

            if not device_id:
                logger.warning(f"[MQTT] Received reading with no device_id on topic {topic}")
                return None

            sensor = db.query(SensorDevice).filter(SensorDevice.device_id == device_id).first()
            if not sensor:
                logger.warning(f"[MQTT] Sensor device {device_id} not found in database.")
                return None

            now = datetime.now(timezone.utc)
            sensor.last_reading_at = now
            sensor.status = "active"

            reading = SensorReading(
                sensor_id=sensor.id,
                reading_type=data.get("reading_type", "telemetry"),
                value=float(data.get("value", 0.0)),
                unit=data.get("unit", ""),
                timestamp=now,
                is_simulated=bool(data.get("is_simulated", False)),
            )
            db.add(reading)

            # Check abnormal thresholds
            val = float(reading.value)
            rtype = reading.reading_type.lower()
            if rtype == "aqi" and val > 150:
                notif = Notification(
                    title=f"External Ingest AQI Alert: {sensor.name}",
                    message=f"Received external AQI report of {val:.1f} exceeding safe baseline.",
                    category="environment",
                    severity="critical" if val > 200 else "high",
                    is_read=False,
                    created_at=now,
                )
                db.add(notif)

            db.commit()
            db.refresh(reading)
            return {
                "id": reading.id,
                "sensor_id": reading.sensor_id,
                "reading_type": reading.reading_type,
                "value": reading.value,
                "unit": reading.unit,
                "timestamp": reading.timestamp.isoformat(),
            }
        except Exception as e:
            db.rollback()
            logger.error(f"[MQTT] Ingestion error: {e}")
            return None
        finally:
            db.close()


mqtt_client = CityMQTTClient()
