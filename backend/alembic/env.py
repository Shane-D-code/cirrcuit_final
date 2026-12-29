import sys
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import engine_from_config, pool

from alembic import context

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import app.models
import app.models.application_requirement_version
import app.models.fulfilment
import app.models.listing
import app.models.matching
import app.models.material_alias
import app.modules.ingestion.models
import app.modules.knowledge_graph.models  # noqa: F401 - knowledge graph tables
import app.modules.ml_intelligence.models  # noqa: F401 - ml intelligence tables
from app.core.config import get_settings
from app.db.base import Base
from app.db.geography import GeographyPoint, GeographyPolygon

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

settings = get_settings()
_migration_url = settings.migration_database_url or settings.database_url
# ConfigParser treats "%" as interpolation syntax; escape it for URL-encoded passwords.
config.set_main_option("sqlalchemy.url", _migration_url.replace("%", "%%"))

# PostGIS extension is provisioned outside Alembic (scripts/setup_macos.sh) and
# verified by /api/v1/health/ready. Generated geography columns are maintained by
# PostgreSQL from latitude/longitude; dialect-specific type expressions are not
# compared by autogenerate (see _compare_type / _compare_server_default).
target_metadata = Base.metadata


def include_object(
    obj: object,
    name: str | None,
    type_: str,
    reflected: bool,
    compare_to: object,
) -> bool:
    """Ignore objects owned by extensions such as PostGIS's spatial_ref_sys table."""
    del obj, compare_to
    return not (type_ == "table" and reflected and name not in target_metadata.tables)


def _compare_type(
    context: object,
    inspector_column: object,
    metadata_column: object,
    reflected_type: object,
    metadata_type: object,
) -> bool | None:
    """Skip dialect comparison for PostGIS geography generated columns."""
    del context, inspector_column, reflected_type
    if isinstance(metadata_type, (GeographyPoint, GeographyPolygon)):
        return False
    return None


def _compare_server_default(
    context: object,
    inspector_column: object,
    metadata_column: object,
    rendered_metadata_default: object,
    rendered_column_default: object,
) -> bool | None:
    """Skip generated-expression comparison for PostGIS geography columns."""
    del context, inspector_column, rendered_metadata_default, rendered_column_default
    if getattr(metadata_column, "name", None) == "location_geography":
        return False
    return None


def run_migrations_offline() -> None:
    context.configure(
        url=_migration_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=_compare_type,
        compare_server_default=_compare_server_default,
        include_object=include_object,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
            include_object=include_object,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
