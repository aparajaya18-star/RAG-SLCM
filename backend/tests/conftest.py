import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import config, main
from app.embeddings.limits import DailyBudget
from app.db import Base, get_db
from app.security import limiter


@pytest.fixture(autouse=True)
def isolated_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False)

    def override():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    main.app.dependency_overrides[get_db] = override
    yield
    main.app.dependency_overrides.pop(get_db, None)


@pytest.fixture(autouse=True)
def open_mode(monkeypatch):
    monkeypatch.setattr(config, "AUTH_DISABLED", True)
    limiter.reset()


@pytest.fixture(autouse=True)
def isolated_budget(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "budget", DailyBudget(tmp_path / "embed_budget.json"))
