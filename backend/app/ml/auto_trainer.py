import os
import logging
from sqlalchemy.orm import Session
from app.models.ml_model import MLModel
from app.ml.trainer import run_training_pipeline, TARGET_CONFIGS

logger = logging.getLogger("smart_city.ml")


def auto_train_if_needed(db: Session):
    try:
        # Check if saved models exist on disk or in the database
        active_models = db.query(MLModel).filter(MLModel.is_active == True).count()
        saved_files_exist = all(
            os.path.exists(cfg["model_file"]) for cfg in TARGET_CONFIGS.values()
        )

        if active_models < len(TARGET_CONFIGS) or not saved_files_exist:
            logger.info("Initializing ML models auto-training from database records...")
            result = run_training_pipeline(db, target="all")
            logger.info(
                f"Auto-training completed successfully in {result['training_duration_seconds']}s with {len(result['models_trained'])} models."
            )
        else:
            logger.info("ML models verified and active.")
    except Exception as e:
        logger.error(f"Error during ML models auto-training: {e}")
