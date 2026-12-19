import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

database_url = os.getenv("DATABASE_URL")
if not database_url:
    database_password = os.getenv("DB_PASSWORD")
    if database_password is None:
        raise RuntimeError("Set DATABASE_URL or DB_PASSWORD in the backend environment.")

    database_url = URL.create(
        drivername="postgresql+psycopg",
        username=os.getenv("DB_USER", "postgres"),
        password=database_password,
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "adayaalam"),
    )

engine = create_engine(
    database_url,
    pool_pre_ping=True
)

DEMO_USER_ID = int(os.getenv("DEMO_USER_ID", "1"))
DEMO_COLLECTION_ID = int(os.getenv("DEMO_COLLECTION_ID", "1"))