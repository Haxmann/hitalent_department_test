from sqlalchemy import create_engine
from app.core.config import settings

try:
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    with engine.connect() as connection:
        print("Database connection successful!")
except Exception as e:
    print(f"Database connection failed: {e}")
