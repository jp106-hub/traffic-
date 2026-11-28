from app.api.auth import router as auth_router
from app.api.users import router as users_router
from app.api.dashboard import router as dashboard_router
from app.api.zones import router as zones_router
from app.api.traffic import router as traffic_router
from app.api.environment import router as environment_router
from app.api.weather import router as weather_router
from app.api.incidents import router as incidents_router
from app.api.electricity import router as electricity_router
from app.api.water import router as water_router
from app.api.waste import router as waste_router
from app.api.sensors import router as sensors_router
from app.api.notifications import router as notifications_router
from app.api.reports import router as reports_router
from app.api.admin import router as admin_router

__all__ = [
    "auth_router",
    "users_router",
    "dashboard_router",
    "zones_router",
    "traffic_router",
    "environment_router",
    "weather_router",
    "incidents_router",
    "electricity_router",
    "water_router",
    "waste_router",
    "sensors_router",
    "notifications_router",
    "reports_router",
    "admin_router",
]
