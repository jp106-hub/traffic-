from app.core.database import SessionLocal, Base, engine
from app.services.seed_service import seed_database
import app.models  # Ensure all models are registered with Base.metadata


def run_seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
