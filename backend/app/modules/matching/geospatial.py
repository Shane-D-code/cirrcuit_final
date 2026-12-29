"""Module H: PostGIS-backed straight-line distance and nearby discovery.

CIRCUIT has PostGIS provisioned outside Alembic and exposes generated
``geography(Point,4326)`` columns on ``facilities`` and ``delivery_locations``.
ST_Distance returns a great-circle (straight-line) distance on the WGS84
spheroid. Road route distance and travel time are NOT available from this data;
they are left null and every result is explicitly labelled so straight-line
distance is never presented as freight route distance.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.listing import ListingStatus, SupplyListing

STRAIGHT_LINE_LABEL = (
    "Straight-line (great-circle) distance from PostGIS; "
    "not a freight route distance or travel-time estimate."
)

RESTRICTED_LOCATION_NOTE = (
    "Exact buyer delivery coordinates are restricted to the buying organisation; "
    "geographic distance is not disclosed to sellers."
)


def compute_straight_line_km(
    session: Session,
    *,
    from_latitude: float,
    from_longitude: float,
    to_latitude: float,
    to_longitude: float,
) -> float:
    """Return PostGIS ST_Distance in kilometres between two WGS84 points."""
    metres = session.execute(
        text(
            "SELECT ST_Distance("
            "CAST(ST_SetSRID(ST_MakePoint(:from_lon, :from_lat), 4326) AS geography), "
            "CAST(ST_SetSRID(ST_MakePoint(:to_lon, :to_lat), 4326) AS geography))"
        ),
        {
            "from_lon": float(from_longitude),
            "from_lat": float(from_latitude),
            "to_lon": float(to_longitude),
            "to_lat": float(to_latitude),
        },
    ).scalar_one()
    return round(float(metres) / 1000.0, 2)


def build_distance_estimate(
    *,
    from_facility_id: uuid.UUID | None = None,
    from_latitude: float | None = None,
    from_longitude: float | None = None,
    to_delivery_location_id: uuid.UUID | None = None,
    to_latitude: float | None = None,
    to_longitude: float | None = None,
    distance_km: float | None = None,
    perspective: str = "BUYER",
) -> dict[str, Any]:
    """Build a self-describing, non-misleading distance estimate payload."""
    if perspective == "SELLER":
        return {
            "distance_km": None,
            "method": "RESTRICTED",
            "is_freight_route_distance": False,
            "road_distance_km": None,
            "travel_time_minutes": None,
            "label": RESTRICTED_LOCATION_NOTE,
            "from_facility_id": str(from_facility_id) if from_facility_id else None,
            "to_delivery_location_id": None,
            "note": RESTRICTED_LOCATION_NOTE,
        }

    available = (
        from_latitude is not None
        and from_longitude is not None
        and to_latitude is not None
        and to_longitude is not None
        and distance_km is not None
    )
    return {
        "distance_km": round(float(distance_km), 2) if available else None,
        "method": "POSTGIS_STRAIGHT_LINE" if available else "UNAVAILABLE",
        "is_freight_route_distance": False,
        "road_distance_km": None,
        "travel_time_minutes": None,
        "label": STRAIGHT_LINE_LABEL
        if available
        else "Distance unavailable: coordinates missing.",
        "from_facility_id": str(from_facility_id) if from_facility_id else None,
        "from_coordinates": (
            {"latitude": from_latitude, "longitude": from_longitude}
            if from_latitude is not None and from_longitude is not None
            else None
        ),
        "to_delivery_location_id": (
            str(to_delivery_location_id) if to_delivery_location_id else None
        ),
        "to_coordinates": (
            {"latitude": to_latitude, "longitude": to_longitude}
            if to_latitude is not None and to_longitude is not None
            else None
        ),
    }


def find_nearby_supply_listings(
    session: Session,
    *,
    latitude: float,
    longitude: float,
    radius_km: float,
    limit: int = 50,
) -> list[tuple[SupplyListing, float]]:
    """Discover published supply listings whose facility is within radius_km.

    Uses PostGIS ``ST_DWithin`` on the generated geography column and the GiST
    index. Returned distances are straight-line kilometres, explicitly labelled
    as such by the API response.
    """
    rows = session.execute(
        text(
            """
            SELECT sl.id, ST_Distance(
                f.location_geography,
                CAST(ST_SetSRID(ST_MakePoint(:lon, :lat), 4326) AS geography)
            ) / 1000.0 AS distance_km
            FROM supply_listings sl
            JOIN facilities f ON f.id = sl.facility_id
            WHERE sl.status = :status
              AND f.location_geography IS NOT NULL
              AND ST_DWithin(
                  f.location_geography,
                  CAST(ST_SetSRID(ST_MakePoint(:lon, :lat), 4326) AS geography),
                  :radius_m
              )
            ORDER BY distance_km ASC, sl.id ASC
            LIMIT :limit
            """
        ),
        {
            "lat": float(latitude),
            "lon": float(longitude),
            "radius_m": float(radius_km) * 1000.0,
            "status": ListingStatus.PUBLISHED.value,
            "limit": int(limit),
        },
    ).all()
    listing_ids = [row[0] for row in rows]
    if not listing_ids:
        return []
    from sqlalchemy import select

    orm_listings = {
        item.id: item
        for item in session.scalars(
            select(SupplyListing).where(SupplyListing.id.in_(listing_ids))
        ).all()
    }
    return [
        (orm_listings[listing_id], round(float(distance_km), 2))
        for listing_id, distance_km in rows
        if listing_id in orm_listings
    ]
