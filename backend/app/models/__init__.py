from app.models.user import User, Role, Permission, user_roles
from app.models.city import CityZone
from app.models.sensor import SensorDevice, SensorReading
from app.models.traffic import TrafficRecord
from app.models.environment import PollutionRecord
from app.models.weather import WeatherRecord
from app.models.emergency import AccidentReport, EmergencyIncident
from app.models.electricity import ElectricityRecord
from app.models.water import WaterRecord
from app.models.waste import WasteRecord, WasteCollection
from app.models.notification import Notification
from app.models.complaint import Complaint
from app.models.ml_model import MLModel, MLPrediction, MLTrainingRun
from app.models.ai import AIConversation, AIMessage
from app.models.report import Report
from app.models.audit import AuditLog, SystemSetting, MaintenanceRecord

__all__ = [
    "User", "Role", "Permission", "user_roles",
    "CityZone",
    "SensorDevice", "SensorReading",
    "TrafficRecord",
    "PollutionRecord",
    "WeatherRecord",
    "AccidentReport", "EmergencyIncident",
    "ElectricityRecord",
    "WaterRecord",
    "WasteRecord", "WasteCollection",
    "Notification",
    "Complaint",
    "MLModel", "MLPrediction", "MLTrainingRun",
    "AIConversation", "AIMessage",
    "Report",
    "AuditLog", "SystemSetting", "MaintenanceRecord",
]
