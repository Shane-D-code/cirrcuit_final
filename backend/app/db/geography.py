"""PostGIS geography column support without an additional ORM dependency.

CIRCUIT's PostGIS extension is provisioned by scripts/setup_macos.sh and verified
by /api/v1/health/ready. Facility and delivery-location coordinates are stored as
numeric latitude/longitude columns; a PostgreSQL generated column maintains the
PostGIS ``geography(Point,4326)`` value used for ST_Distance / ST_DWithin queries.
"""

from typing import Any

from sqlalchemy.types import UserDefinedType

GEOGRAPHY_EXPRESSION = (
    "CASE WHEN latitude IS NOT NULL AND longitude IS NOT NULL "
    "THEN ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)::geography "
    "ELSE NULL END"
)

POLYGON_GEOGRAPHY_SPEC = "geography(Polygon,4326)"


class GeographyPoint(UserDefinedType):
    """Read-only mapping for a PostGIS ``geography(Point,4326)`` generated column."""

    cache_ok = True

    def get_col_spec(self, **kw: Any) -> str:
        del kw
        return "geography(Point,4326)"


class GeographyPolygon(UserDefinedType):
    """Read-only mapping for a PostGIS ``geography(Polygon,4326)`` column."""

    cache_ok = True

    def get_col_spec(self, **kw: Any) -> str:
        del kw
        return POLYGON_GEOGRAPHY_SPEC
