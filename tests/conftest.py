"""
Shared fixtures for all tests.
Uses an in-process SQLite database so no Postgres required for CI.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.models.bug import User, BugReport, UserRole, Severity, Category
from app.core.security import hash_password, create_access_token

TEST_DB_URL = "sqlite:///./test.db"

engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db():
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture()
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ── User factories ────────────────────────────────────────────────────────────

def make_user(db, username="testdev", email="dev@test.com", role=UserRole.DEVELOPER, password="password123"):
    user = User(
        username=username,
        email=email,
        hashed_password=hash_password(password),
        role=role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def auth_headers(user: User) -> dict:
    token = create_access_token({"sub": str(user.id), "username": user.username, "role": user.role.value})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_user(db):
    return make_user(db, username="admin", email="admin@test.com", role=UserRole.ADMIN)


@pytest.fixture()
def developer_user(db):
    return make_user(db, username="developer", email="dev@test.com", role=UserRole.DEVELOPER)


@pytest.fixture()
def viewer_user(db):
    return make_user(db, username="viewer", email="viewer@test.com", role=UserRole.VIEWER)


@pytest.fixture()
def admin_headers(admin_user):
    return auth_headers(admin_user)


@pytest.fixture()
def dev_headers(developer_user):
    return auth_headers(developer_user)


@pytest.fixture()
def viewer_headers(viewer_user):
    return auth_headers(viewer_user)


# ── Bug factories ─────────────────────────────────────────────────────────────

def make_bug(db, reporter_id, title="Login button not working", description="Clicking login gives 500 error"):
    bug = BugReport(
        title=title,
        description=description,
        reporter_id=reporter_id,
        tags=[],
    )
    db.add(bug)
    db.commit()
    db.refresh(bug)
    return bug


@pytest.fixture()
def sample_bug(db, developer_user):
    return make_bug(db, reporter_id=developer_user.id)
