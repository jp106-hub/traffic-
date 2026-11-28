from pydantic_settings import BaseSettings
from typing import List, Dict, Any
import os


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./smart_city.db"
    SECRET_KEY: str = "smartcity-super-secret-key-2024-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    CORS_ORIGINS: str = "http://localhost:5173"

    # Cloud Storage & AWS
    AWS_S3_BUCKET: str = ""
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = "us-east-1"

    # MQTT Broker
    MQTT_BROKER_HOST: str = "localhost"
    MQTT_BROKER_PORT: int = 1883
    MQTT_KEEP_ALIVE: int = 60

    # Google Gemini AI Configuration
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_TIMEOUT_SECONDS: float = 20.0
    AI_RATE_LIMIT_PER_MINUTE: int = 30

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    def validate_gemini_config(self) -> Dict[str, Any]:
        """Validate Gemini configuration without exposing the API key."""
        key = (self.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY", "")).strip()
        model = (self.GEMINI_MODEL or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")).strip()
        if not key:
            return {
                "configured": False,
                "status": "missing_api_key",
                "model": model,
                "message": "GEMINI_API_KEY is not configured in backend/.env. Using local SCIS analytics fallback.",
            }
        if len(key) < 20 or "your-" in key.lower() or "placeholder" in key.lower():
            return {
                "configured": False,
                "status": "invalid_format",
                "model": model,
                "message": "GEMINI_API_KEY in backend/.env appears to be a placeholder or malformed key.",
            }
        return {
            "configured": True,
            "status": "configured",
            "model": model,
            "message": f"Gemini API configured with model {model}.",
        }

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "allow"


settings = Settings()
