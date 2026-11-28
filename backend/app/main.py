from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import engine, Base, SessionLocal
from app.services.seed_service import seed_database
import app.models  # Register all models with Base

# Import all API routers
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
from app.api.gis import router as gis_router
from app.api.predictions import router as predictions_router
from app.api.ai import router as ai_router
from app.iot.mqtt_client import mqtt_client
from app.ml.auto_trainer import auto_train_if_needed


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create all tables and run seed if DB is empty
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
        # Auto-train ML models if not already active
        auto_train_if_needed(db)
    finally:
        db.close()
    
    # Try connecting to MQTT broker if available
    try:
        mqtt_client.connect()
    except Exception as e:
        print(f"[Lifespan] MQTT initialization skipped: {e}")

    yield
    # Shutdown logic
    try:
        mqtt_client.disconnect()
    except Exception:
        pass


app = FastAPI(
    title="Smart City Intelligence System API",
    description="Intelligent Municipal Infrastructure & Urban Intelligence Monitoring API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all API routers
app.include_router(auth_router, prefix="/api")
app.include_router(users_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")
app.include_router(zones_router, prefix="/api")
app.include_router(traffic_router, prefix="/api")
app.include_router(environment_router, prefix="/api")
app.include_router(weather_router, prefix="/api")
app.include_router(incidents_router, prefix="/api")
app.include_router(electricity_router, prefix="/api")
app.include_router(water_router, prefix="/api")
app.include_router(waste_router, prefix="/api")
app.include_router(sensors_router, prefix="/api")
app.include_router(notifications_router, prefix="/api")
app.include_router(reports_router, prefix="/api")
app.include_router(admin_router, prefix="/api")
app.include_router(gis_router, prefix="/api")
app.include_router(predictions_router, prefix="/api")
app.include_router(ai_router, prefix="/api")


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "service": "Smart City Intelligence System API",
        "version": "1.0.0",
    }
