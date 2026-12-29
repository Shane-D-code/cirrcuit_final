import logging
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db.tenant import clear_tenant_context

settings = get_settings()
logger = logging.getLogger("circuit.db.session")

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=settings.db_pool_size,
    max_overflow=settings.db_max_overflow,
    pool_timeout=settings.db_pool_timeout,
    pool_recycle=settings.db_pool_recycle,
)

SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        # Clear transaction-local tenant context so it cannot leak across
        # pooled connections.
        clear_tenant_context(session)
        session.close()


def dispose_engine() -> None:
    """Dispose the connection pool (used by tests and worker shutdown)."""
    engine.dispose()
