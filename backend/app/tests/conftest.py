import itertools
import os
import shutil
import tempfile
import uuid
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
os.environ["DATABASE_URL"] = _test_database_url
os.environ["MIGRATION_DATABASE_URL"] = "postgresql+psycopg://circuit_user:circuit_pass@localhost:5432/circuit_test"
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
if _setting("JWT_SECRET_KEY"):
    os.environ["JWT_SECRET_KEY"] = _setting("JWT_SECRET_KEY") or ""
if _setting("REFRESH_COOKIE_SECURE") is None:
    os.environ["REFRESH_COOKIE_SECURE"] = "false"

# Rate limiting stays enabled in the test environment (the code path is still
# exercised) but the limits are relaxed so the suite can register and authenticate
# many isolated organisations without throttling legitimate test traffic. This
# only affects the isolated test database/environment - production keeps its own
# strict limits.
os.environ["RATE_LIMIT_ENABLED"] = "true"
os.environ["RATE_LIMIT_REGISTER_PER_MINUTE"] = "600"
os.environ["RATE_LIMIT_LOGIN_PER_MINUTE"] = "600"
os.environ["RATE_LIMIT_REFRESH_PER_MINUTE"] = "600"
os.environ["RATE_LIMIT_API_PER_MINUTE"] = "6000"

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
    alembic_config.set_main_option("sqlalchemy.url", _test_database_url)

    # Grant the application role access before migration so that FORCE RLS
    # policies and functions can reference tables during migration. Admin
    # operations run as circuit_user (superuser) so grants succeed on all
    # tables, including those created by earlier migrations.
    import psycopg as _psycopg
    _admin_dsn = "postgresql://circuit_user:circuit_pass@localhost:5432/circuit_test"
    _admin_conn = _psycopg.connect(_admin_dsn)
    _admin_conn.autocommit = True
    _admin_cur = _admin_conn.cursor()
    _admin_cur.execute("GRANT ALL PRIVILEGES ON SCHEMA public TO circuit_app")
    _admin_cur.execute("GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO circuit_app")
    _admin_cur.execute("GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO circuit_app")
    _admin_cur.execute("GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public TO circuit_app")
    _admin_cur.close()
    _admin_conn.close()

    command.upgrade(alembic_config, "head")

    # Re-grant after migration (new tables may have been created).
    _admin_conn = _psycopg.connect(_admin_dsn)
    _admin_conn.autocommit = True
    _admin_cur = _admin_conn.cursor()
    # circuit_user owns the migration-created SECURITY DEFINER functions
    # (e.g. circuit_auth_email_exists) that must see all rows regardless of RLS
    # tenant context.
    _admin_cur.execute("ALTER ROLE circuit_user SUPERUSER")
    _admin_cur.execute("ALTER ROLE circuit_definer SUPERUSER")
    _admin_cur.execute("GRANT ALL PRIVILEGES ON SCHEMA public TO circuit_app")
    _admin_cur.execute("GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO circuit_app")
    _admin_cur.execute("GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO circuit_app")
    _admin_cur.execute("GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public TO circuit_app")
    _admin_cur.close()
    _admin_conn.close()
    # Migrations run as circuit_user (superuser) so that RLS-protected DDL
    # (e.g. function ownership changes) can execute; the application itself
    # connects as circuit_app and needs ordinary table privileges.
    import psycopg as _psycopg
    _admin_dsn = _test_database_url.replace("postgresql+psycopg://", "postgresql://")
    _admin_conn = _psycopg.connect(_admin_dsn)
    _admin_conn.autocommit = True
    _admin_cur = _admin_conn.cursor()
    _admin_cur.execute("GRANT ALL PRIVILEGES ON SCHEMA public TO circuit_app")
    _admin_cur.execute("GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO circuit_app")
    _admin_cur.execute("GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO circuit_app")
    _admin_cur.execute("GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public TO circuit_app")
    _admin_cur.close()
    _admin_conn.close()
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


@pytest.fixture
def material_concept_factory(
    db_session: Session,
) -> Callable[..., Any]:
    from app.db.tenant import clear_tenant_context, set_tenant_context
    from app.models.material_concept import MaterialConcept

    counter = itertools.count(1)

    def _create(
        *,
        canonical_code: str | None = None,
        preferred_name: str | None = None,
        ontology_version: str = "1.0",
    ) -> MaterialConcept:
        sequence = next(counter)
        had_ctx = bool(db_session.info.get("tenant_org_id"))
        if not had_ctx:
            set_tenant_context(db_session, "00000000-0000-0000-0000-000000000000")
        concept = MaterialConcept(
            canonical_code=canonical_code or f"MAT-{uuid.uuid4().hex[:10]}-{sequence}",
            preferred_name=preferred_name or f"Test Material {sequence}",
            ontology_version=ontology_version,
            lifecycle_status="ACTIVE",
        )
        db_session.add(concept)
        db_session.flush()
        db_session.commit()
        if not had_ctx:
            clear_tenant_context(db_session)
        return concept

    return _create


@pytest.fixture
def property_definition_factory(
    db_session: Session,
) -> Callable[..., Any]:
    from app.db.tenant import clear_tenant_context, set_tenant_context
    from app.models.property_definition import PropertyDefinition

    counter = itertools.count(1)

    def _create(
        *,
        property_code: str | None = None,
        preferred_name: str | None = None,
        property_category: str = "physical",
        data_type: str = "NUMERIC",
        canonical_unit: str | None = "percentage",
        measurement_dimension: str = "ratio",
        ontology_version: str = "1.0",
    ) -> PropertyDefinition:
        sequence = next(counter)
        had_ctx = bool(db_session.info.get("tenant_org_id"))
        if not had_ctx:
            set_tenant_context(db_session, "00000000-0000-0000-0000-000000000000")
        definition = PropertyDefinition(
            property_code=property_code or f"PROP-{uuid.uuid4().hex[:10]}-{sequence}",
            preferred_name=preferred_name or f"Test Property {sequence}",
            property_category=property_category,
            data_type=data_type,
            canonical_unit=canonical_unit,
            measurement_dimension=measurement_dimension,
            ontology_version=ontology_version,
        )
        db_session.add(definition)
        db_session.flush()
        db_session.commit()
        if not had_ctx:
            clear_tenant_context(db_session)
        return definition

    return _create


@pytest.fixture
def provenance_factory(db_session: Session) -> Callable[..., dict[str, Any]]:
    """Create a minimal document -> extraction -> evidence provenance chain."""

    def _create(
        *, organisation_id: str | uuid.UUID, user_id: str | uuid.UUID
    ) -> dict[str, Any]:
        from app.db.tenant import set_tenant_context

        set_tenant_context(db_session, organisation_id)
        doc_id = uuid.uuid4()
        result_id = uuid.uuid4()
        version_id = uuid.uuid4()
        evidence_id = uuid.uuid4()
        sha = uuid.uuid4().hex + uuid.uuid4().hex
        db_session.execute(
            text(
                """
                INSERT INTO industrial_documents
                    (id, organisation_id, uploaded_by, original_filename, storage_key,
                     mime_type, detected_format, file_extension, file_size_bytes, sha256_checksum)
                VALUES
                    (:id, :org, :user_id, 'evidence.pdf', :storage_key,
                     'application/pdf', 'PDF', '.pdf', 1024, :sha)
                """
            ),
            {
                "id": doc_id,
                "org": organisation_id,
                "user_id": user_id,
                "storage_key": f"test/{doc_id}.pdf",
                "sha": sha,
            },
        )
        db_session.execute(
            text(
                """
                INSERT INTO extraction_results
                    (id, organisation_id, document_id, extractor_version, extraction_version)
                VALUES (:id, :org, :doc, '1.0', '1.0')
                """
            ),
            {"id": result_id, "org": organisation_id, "doc": doc_id},
        )
        db_session.execute(
            text(
                """
                INSERT INTO extraction_versions
                    (id, extraction_result_id, organisation_id, document_id,
                     pipeline_version, extraction_status)
                VALUES (:id, :result, :org, :doc, '1.0', 'EXTRACTED')
                """
            ),
            {
                "id": version_id,
                "result": result_id,
                "org": organisation_id,
                "doc": doc_id,
            },
        )
        db_session.execute(
            text(
                """
                INSERT INTO evidence_records
                    (id, organisation_id, document_id, extraction_result_id,
                     evidence_type, page_number, source_text)
                VALUES (:id, :org, :doc, :result, 'TEXT', 1, 'Source evidence text')
                """
            ),
            {
                "id": evidence_id,
                "org": organisation_id,
                "doc": doc_id,
                "result": result_id,
            },
        )
        db_session.flush()
        db_session.commit()
        return {
            "document_id": doc_id,
            "extraction_result_id": result_id,
            "extraction_version_id": version_id,
            "evidence_record_id": evidence_id,
        }

    return _create


@pytest.fixture
def set_user_role(db_session: Session) -> Callable[..., Any]:
    from app.models.user import User, UserRole

    def _set(user_id: str | uuid.UUID, role: UserRole) -> User:
        user = db_session.get(User, uuid.UUID(str(user_id)))
        assert user is not None
        user.role = role
        db_session.flush()
        db_session.commit()
        return user

    return _set


@pytest.fixture
def organisation_id(db_session: Session) -> uuid.UUID:
    """Create and return a real organisation id for knowledge-graph tests."""
    from app.db.tenant import set_tenant_context
    from app.models.organisation import Organisation

    org_id = uuid.uuid4()
    set_tenant_context(db_session, org_id)
    db_session.add(
        Organisation(
            id=org_id,
            name="Test Organisation",
            slug=f"test-org-{uuid.uuid4().hex[:8]}",
        )
    )
    db_session.flush()
    return org_id


@pytest.fixture
def material_workspace(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
    login: Callable[..., dict[str, Any]],
    material_concept_factory: Callable[..., Any],
    property_definition_factory: Callable[..., Any],
    set_user_role: Callable[..., Any],
) -> Callable[..., dict[str, Any]]:
    """Provision an authenticated organisation with material ontology fixtures."""
    from app.models.user import UserRole

    counter = itertools.count(1)

    def _create(
        *,
        email: str | None = None,
        role: UserRole | None = None,
        full_name: str = "Ada Lovelace",
    ) -> dict[str, Any]:
        sequence = next(counter)
        org_resp = register_organisation(
            email=email or f"material{sequence}@example.com",
            full_name=full_name,
        )
        user = org_resp["user"]
        if role is not None:
            set_user_role(user["id"], role)
        login_resp = login(user["email"])
        token = login_resp["access_token"]
        concept = material_concept_factory()
        definition = property_definition_factory()
        return {
            "user": user,
            "email": user["email"],
            "user_id": user["id"],
            "organisation_id": user["organisation_id"],
            "token": token,
            "headers": {"Authorization": f"Bearer {token}"},
            "concept": concept,
            "definition": definition,
        }

    return _create
