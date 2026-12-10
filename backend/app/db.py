from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app import config

DB_PATH = config.DATA_DIR / "slcm.db"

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

OWNED_TABLES = ("subjects", "study_sessions", "documents", "assessments")

def migrate(engine, default_owner: str = "local"):
    inspector = inspect(engine)
    columns = {
        table: {column["name"] for column in inspector.get_columns(table)}
        for table in OWNED_TABLES
    }

    with engine.begin() as connection:
        if "document_type" not in columns["documents"]:
            connection.execute(text(
                "ALTER TABLE documents ADD COLUMN document_type VARCHAR NOT NULL DEFAULT 'material'"
            ))

        for table in OWNED_TABLES:
            if "owner" not in columns[table]:
                connection.execute(text(f"ALTER TABLE {table} ADD COLUMN owner VARCHAR"))
            connection.execute(
                text(f"UPDATE {table} SET owner = :owner WHERE owner IS NULL"),
                {"owner": default_owner}
            )
