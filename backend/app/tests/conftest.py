import itertools
import os
import shutil
import tempfile
from collections.abc import Callable, Generator
from pathlib import Path
from typing import Any

import pytest
from alembic.config import Config
from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from alembic import command

BACKEND_DIR = Path(__file__).resolve().parents[2]
_file_env = dotenv_values(BACKEND_DIR / ".env")


def _setting(name: str) -> str | None:
    return os.environ.get(name) or _file_env.get(name)


_test_database_url = _setting("TEST_DATABASE_URL")
if not _test_database_url:
    raise RuntimeError(
        "TEST_DATABASE_URL is not configured. Copy backend/.env.example to backend/.env "
        "or export TEST_DATABASE_URL before running pytest."
    )

_parsed_test_url = make_url(_test_database_url)
if not (_parsed_test_url.database or "").endswith("_test"):
    raise RuntimeError(
        "Refusing to run tests: the test database name must end with '_test'."
    )

# Force the application to use the isolated test database and test environment before any
# application module captures settings.
os.environ["APP_ENV"] = "test"
os.environ["DEBUG"] = "false"
os.environ["DATABASE_URL"] = _test_database_url
if _setting("JWT_SECRET_KEY"):
    os.environ["JWT_SECRET_KEY"] = _setting("JWT_SECRET_KEY") or ""
if _setting("REFRESH_COOKIE_SECURE") is None:
    os.environ["REFRESH_COOKIE_SECURE"] = "false"

# Tests never write uploaded files into the development storage directory and never run
# background processing implicitly; job engine tests invoke the runner explicitly.
_TEST_STORAGE_DIR = Path(tempfile.mkdtemp(prefix="circuit-test-storage-"))
os.environ["DOCUMENT_STORAGE_PATH"] = str(_TEST_STORAGE_DIR / "documents")
os.environ["INGESTION_AUTO_PROCESS"] = "false"

from app.api.dependencies import get_db
from app.core.config import get_settings

get_settings.cache_clear()

from app.db.session import engine
from app.main import app

TEST_PASSWORD = "CircuitTest!2026"


@pytest.fixture(scope="session", autouse=True)
def migrated_database() -> Generator[None, None, None]:
    """Rebuild the isolated test schema through the real Alembic migrations."""
    engine.dispose()
    alembic_config = Config(str(BACKEND_DIR / "alembic.ini"))
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "head")
    yield
    engine.dispose()
    shutil.rmtree(_TEST_STORAGE_DIR, ignore_errors=True)


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    """Provide a session wrapped in an outer transaction that is rolled back after each test."""
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False,
        autoflush=False,
    )
    try:
        yield session
    finally:
        session.close()
        if transaction.is_active:
            transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        except Exception:
            db_session.rollback()
            raise

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def register_organisation(
    client: TestClient,
) -> Callable[..., dict[str, Any]]:
    counter = itertools.count(1)

    def _register(
        *,
        email: str | None = None,
        organisation_name: str | None = None,
        full_name: str = "Ada Lovelace",
        password: str = TEST_PASSWORD,
    ) -> dict[str, Any]:
        sequence = next(counter)
        payload = {
            "email": email or f"admin{sequence}@example.com",
            "password": password,
            "full_name": full_name,
            "organisation_name": organisation_name or f"Circular Works {sequence}",
        }
        response = client.post("/api/v1/auth/register", json=payload)
        assert response.status_code == 201, response.text
        return {"payload": payload, "user": response.json()}

    return _register


@pytest.fixture
def login(client: TestClient) -> Callable[..., dict[str, Any]]:
    def _login(email: str, password: str = TEST_PASSWORD) -> dict[str, Any]:
        response = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
        )
        assert response.status_code == 200, response.text
        return response.json()

    return _login


@pytest.fixture
def auth_headers() -> Callable[[str], dict[str, str]]:
    def _headers(access_token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {access_token}"}

    return _headers


@pytest.fixture
def alembic_head(db_session: Session) -> str:
    revision = db_session.scalar(text("SELECT version_num FROM alembic_version"))
    assert revision is not None
    return str(revision)
