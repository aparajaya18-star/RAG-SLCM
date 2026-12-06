from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DB_PATH = Path(__file__).resolve().parents[1] / "slcm.db"

engine = create_engine(
    f"sqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(bind=engine, autoflush=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def migrate(engine):
    columns = {column["name"] for column in inspect(engine).get_columns("documents")}

    if "document_type" not in columns:
        with engine.begin() as connection:
            connection.execute(text(
                "ALTER TABLE documents ADD COLUMN document_type VARCHAR NOT NULL DEFAULT 'material'"
            ))