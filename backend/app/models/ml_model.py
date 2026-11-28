from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text
from datetime import datetime, timezone
from app.core.database import Base


class MLModel(Base):
    __tablename__ = "ml_models"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    model_type = Column(String(100), nullable=True)
    target_variable = Column(String(100), nullable=True)
    algorithm = Column(String(100), nullable=True)
    accuracy_score = Column(Float, nullable=True)
    mae = Column(Float, nullable=True)
    rmse = Column(Float, nullable=True)
    r2_score = Column(Float, nullable=True)
    model_path = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True)
    trained_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class MLPrediction(Base):
    __tablename__ = "ml_predictions"

    id = Column(Integer, primary_key=True, index=True)
    model_id = Column(Integer, nullable=False)
    input_data = Column(Text, nullable=True)
    predicted_value = Column(Float, nullable=True)
    actual_value = Column(Float, nullable=True)
    prediction_type = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class MLTrainingRun(Base):
    __tablename__ = "ml_training_runs"

    id = Column(Integer, primary_key=True, index=True)
    model_id = Column(Integer, nullable=False)
    dataset_size = Column(Integer, nullable=True)
    training_duration_seconds = Column(Float, nullable=True)
    metrics = Column(Text, nullable=True)
    status = Column(String(50), default="pending")
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
