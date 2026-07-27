import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings

settings.environment = "test"
settings.encryption_key = Fernet.generate_key().decode()

from app.accounts.models import Account  # noqa: F401,E402
from app.alerts.models import Alert  # noqa: F401,E402
from app.auth.models import RefreshToken, User  # noqa: F401,E402
from app.budgets.models import Budget  # noqa: F401,E402
from app.categories.models import Category  # noqa: F401,E402
from app.core.db import Base, get_db  # noqa: E402
from app.core.outbox import OutboxEvent  # noqa: F401,E402
from app.goals.models import Goal  # noqa: F401,E402
from app.insights.models import Insight  # noqa: F401,E402
from app.institutions.models import Institution  # noqa: F401,E402
from app.investments.models import (  # noqa: F401,E402
    Holding,
    Security,
    SecurityPrice,
    Watchlist,
)
from app.main import app  # noqa: E402
from app.networth.models import NetWorthSnapshot  # noqa: F401,E402
from app.transactions.models import Transaction  # noqa: F401,E402


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)


@pytest.fixture()
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def registered_user(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "ada@example.com", "password": "correct-horse-battery"},
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture()
def auth_headers(registered_user):
    return {"Authorization": f"Bearer {registered_user['access_token']}"}
