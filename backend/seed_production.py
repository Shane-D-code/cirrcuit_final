#!/usr/bin/env python3
"""Seed realistic industrial circular economy data for production deployment.

This script can be run against the production database on Render.
Set the PRODUCTION_DATABASE_URL environment variable to connect.

Usage:
    PRODUCTION_DATABASE_URL="postgresql://..." python seed_production.py
    
Or if the .env has DATABASE_URL set to production:
    python seed_production.py
"""

import os
import sys
import uuid
from datetime import date
from decimal import Decimal
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Get database URL from environment
DATABASE_URL = os.getenv("PRODUCTION_DATABASE_URL") or os.getenv("DATABASE_URL")

if not DATABASE_URL:
    print("❌ Error: No database URL found.")
    print("   Set PRODUCTION_DATABASE_URL or DATABASE_URL environment variable.")
    sys.exit(1)

# Replace psycopg:// with postgresql+psycopg:// if needed
if DATABASE_URL.startswith("postgresql://") and "+psycopg" not in DATABASE_URL:
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://")
elif DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

# Target organization - this should be updated to match production org
# You can find this by querying: SELECT id, name FROM organisations LIMIT 5;
ORG_ID_ENV = os.getenv("TARGET_ORG_ID", "dcd886c3-d5bd-41bc-a361-38e28b701d27")
try:
    ORG_ID = uuid.UUID(ORG_ID_ENV)
except ValueError:
    print(f"❌ Error: Invalid ORG_ID: {ORG_ID_ENV}")
    sys.exit(1)

USER_EMAIL_ENV = os.getenv("TARGET_USER_EMAIL", "sanjaynasl30@gmail.com")


def verify_organization(session) -> bool:
    """Verify the target organization exists."""
    result = session.execute(
        text("SELECT name FROM organisations WHERE id = :org_id"),
        {"org_id": ORG_ID}
    ).first()
    
    if not result:
        print(f"❌ Organization {ORG_ID} not found in database!")
        print("   Available organizations:")
        orgs = session.execute(text("SELECT id, name FROM organisations LIMIT 10")).fetchall()
        for org in orgs:
            print(f"   - {org[0]}: {org[1]}")
        return False
    
    print(f"✅ Target organization: {result[0]} ({ORG_ID})")
    return True


def create_material_concepts(session) -> list[uuid.UUID]:
    """Create material concepts."""
    print("\n📦 Creating material concepts...")
    
    concepts_data = [
        ("RECYCLED-PET-FLAKES", "Recycled PET Flakes", "Post-consumer recycled polyethylene terephthalate flakes", "polymer", "post-consumer", "flakes"),
        ("CONCRETE-RECYCLED-AGGREGATE", "Recycled Concrete Aggregate", "Crushed concrete from demolished structures", "aggregate", "construction-demolition", "granular"),
        ("SCRAP-STEEL-HMS", "Heavy Melting Scrap Steel", "Heavy melting scrap HMS grade 1 and 2", "ferrous-metal", "post-industrial", "bulk"),
        ("RECLAIMED-WOOD-TIMBER", "Reclaimed Wood Timber", "Salvaged timber from demolition projects", "wood", "reclaimed", "solid"),
        ("CULLET-MIXED-GLASS", "Mixed Glass Cullet", "Crushed waste glass from various sources", "glass", "post-consumer", "granular"),
    ]
    
    created_ids = []
    for canonical_code, preferred_name, description, material_type, resource_classification, physical_form in concepts_data:
        existing = session.execute(
            text("SELECT id FROM material_concepts WHERE canonical_code = :code"),
            {"code": canonical_code}
        ).first()
        
        if existing:
            created_ids.append(uuid.UUID(str(existing[0])))
            print(f"  ℹ️  Exists: {preferred_name}")
        else:
            concept_id = uuid.uuid4()
            session.execute(
                text("""
                    INSERT INTO material_concepts (
                        id, canonical_code, preferred_name, description,
                        material_type, resource_classification, physical_form,
                        canonical_unit_category, ontology_version, lifecycle_status,
                        organisation_id, created_at, updated_at
                    ) VALUES (
                        :id, :code, :name, :desc,
                        :mat_type, :res_class, :phys_form,
                        'mass', '1.0', 'ACTIVE',
                        NULL, NOW(), NOW()
                    )
                """),
                {
                    "id": concept_id,
                    "code": canonical_code,
                    "name": preferred_name,
                    "desc": description,
                    "mat_type": material_type,
                    "res_class": resource_classification,
                    "phys_form": physical_form
                }
            )
            session.commit()
            created_ids.append(concept_id)
            print(f"  ✅ Created: {preferred_name}")
    
    return created_ids


def create_material_profiles(session, concept_ids: list[uuid.UUID]) -> list[uuid.UUID]:
    """Create material profiles."""
    print("\n📋 Creating material profiles...")
    
    profiles_data = [
        (concept_ids[0], "Post-Consumer PET Flakes - India West", "High-quality recycled PET flakes from beverage bottles", "Western India", "Recycling"),
        (concept_ids[1], "Recycled Concrete Aggregate - Mumbai Metro", "RCA from metro construction, 20mm nominal size", "Mumbai Metropolitan Region", "Construction"),
        (concept_ids[2], "Heavy Melting Scrap - Industrial Grade", "HMS 1/2 mix from manufacturing", "Pan-India", "Metal Recycling"),
        (concept_ids[3], "Reclaimed Teak and Hardwood Timber", "Salvaged timber from heritage buildings", "Delhi NCR", "Construction"),
        (concept_ids[4], "Mixed Glass Cullet - Container Grade", "Crushed container glass, sorted by color", "South India", "Glass Recycling"),
    ]
    
    created_ids = []
    for concept_id, profile_name, description, geo_scope, sector in profiles_data:
        profile_id = uuid.uuid4()
        session.execute(
            text("""
                INSERT INTO material_profiles (
                    id, material_concept_id, organisation_id, profile_type,
                    profile_name, description, geographic_scope, industrial_sector,
                    source_classification, profile_status, created_at, updated_at
                ) VALUES (
                    :id, :concept_id, :org_id, 'ORGANISATION',
                    :name, :desc, :geo, :sector,
                    'post-consumer', 'ACTIVE', NOW(), NOW()
                )
            """),
            {
                "id": profile_id,
                "concept_id": concept_id,
                "org_id": ORG_ID,
                "name": profile_name,
                "desc": description,
                "geo": geo_scope,
                "sector": sector
            }
        )
        created_ids.append(profile_id)
        print(f"  ✅ Created: {profile_name}")
    
    session.commit()
    return created_ids


def create_standards(session) -> list[uuid.UUID]:
    """Create standards."""
    print("\n📜 Creating standards...")
    
    standards_data = [
        ("IS-383-2016", "Coarse and Fine Aggregate for Concrete", "Bureau of Indian Standards", "India", "Construction", "aggregate", ORG_ID),
        ("ASTM-C33-2018", "Standard Specification for Concrete Aggregates", "ASTM International", "International", "Construction", "aggregate", None),
        ("ISO-14001-2015", "Environmental Management Systems", "ISO", "International", "General", None, None),
        ("IS-2062-2011", "Hot Rolled Medium and High Tensile Structural Steel", "Bureau of Indian Standards", "India", "Manufacturing", "steel", ORG_ID),
        ("EN-13430-2004", "Requirements for Packaging Recoverable by Material Recycling", "CEN", "European Union", "Packaging", "polymer", None),
    ]
    
    created_ids = []
    for std_id, title, publisher, jurisdiction, industry, mat_category, org_id in standards_data:
        existing = session.execute(
            text("SELECT id FROM standards WHERE standard_id = :std_id"),
            {"std_id": std_id}
        ).first()
        
        if existing:
            created_ids.append(uuid.UUID(str(existing[0])))
            print(f"  ℹ️  Exists: {std_id}")
        else:
            standard_uuid = uuid.uuid4()
            session.execute(
                text("""
                    INSERT INTO standards (
                        id, standard_id, title, publisher, jurisdiction, industry,
                        material_category, verification_status, status,
                        is_global_reference, organisation_id, created_at, updated_at
                    ) VALUES (
                        :id, :std_id, :title, :publisher, :jurisdiction, :industry,
                        :mat_cat, 'verified', 'PUBLISHED',
                        :is_global, :org_id, NOW(), NOW()
                    )
                """),
                {
                    "id": standard_uuid,
                    "std_id": std_id,
                    "title": title,
                    "publisher": publisher,
                    "jurisdiction": jurisdiction,
                    "industry": industry,
                    "mat_cat": mat_category,
                    "is_global": org_id is None,
                    "org_id": org_id
                }
            )
            session.commit()
            created_ids.append(standard_uuid)
            print(f"  ✅ Created: {std_id} - {title}")
    
    return created_ids


def create_facilities(session) -> list[uuid.UUID]:
    """Create facilities."""
    print("\n🏭 Creating facilities...")
    
    facilities_data = [
        ("Mumbai Recycling Hub", "recycling_center", "Waste Management", "Turbhe MIDC, Navi Mumbai", "India", "Maharashtra", "Mumbai", 19.0760, 72.8777),
        ("Delhi Construction Materials Exchange", "warehouse", "Construction", "Narela Industrial Area, Delhi", "India", "Delhi", "New Delhi", 28.8512, 77.0898),
        ("Bangalore Green Materials Processing", "processing_facility", "Recycling", "Peenya Industrial Area, Bangalore", "India", "Karnataka", "Bangalore", 13.0280, 77.5171),
        ("Pune Steel Scrap Yard", "collection_point", "Metal Recycling", "Chakan Industrial Zone, Pune", "India", "Maharashtra", "Pune", 18.7571, 73.8626),
        ("Chennai Glass Recovery Center", "recycling_center", "Glass Recycling", "Ambattur Industrial Estate, Chennai", "India", "Tamil Nadu", "Chennai", 13.1143, 80.1548),
    ]
    
    created_ids = []
    for name, fac_type, sector, address, country, state, city, lat, lon in facilities_data:
        facility_id = uuid.uuid4()
        session.execute(
            text("""
                INSERT INTO facilities (
                    id, organisation_id, name, facility_type, industrial_sector,
                    address, country, state, city, latitude, longitude,
                    status, description, verification_status, data_source,
                    created_at, updated_at
                ) VALUES (
                    :id, :org_id, :name, :fac_type, :sector,
                    :address, :country, :state, :city, :lat, :lon,
                    'ACTIVE', 'Industrial facility for circular economy operations', 'VERIFIED', 'USER_ENTERED',
                    NOW(), NOW()
                )
            """),
            {
                "id": facility_id,
                "org_id": ORG_ID,
                "name": name,
                "fac_type": fac_type,
                "sector": sector,
                "address": address,
                "country": country,
                "state": state,
                "city": city,
                "lat": lat,
                "lon": lon
            }
        )
        created_ids.append(facility_id)
        print(f"  ✅ Created: {name} ({city})")
    
    session.commit()
    return created_ids


def create_supply_listings(session, profile_ids: list[uuid.UUID], facility_ids: list[uuid.UUID], concept_ids: list[uuid.UUID]) -> list[uuid.UUID]:
    """Create supply listings."""
    print("\n🛒 Creating supply listings...")
    
    today = date.today()
    
    listings_data = [
        (facility_ids[0], profile_ids[0], concept_ids[0], Decimal("500.0"), "TONNE", "GRANULAR", "Mumbai, Maharashtra", Decimal("45000.00"), "High-quality recycled PET flakes"),
        (facility_ids[1], profile_ids[1], concept_ids[1], Decimal("2000.0"), "TONNE", "GRANULAR", "Delhi NCR", Decimal("800.00"), "Recycled concrete aggregate 20mm"),
        (facility_ids[3], profile_ids[2], concept_ids[2], Decimal("150.0"), "TONNE", "BULK", "Pune, Maharashtra", None, "Heavy melting scrap HMS 1/2"),
    ]
    
    created_ids = []
    for facility_id, profile_id, concept_id, qty, unit, form, location, price, desc in listings_data:
        listing_id = uuid.uuid4()
        
        pricing_type = "FIXED" if price else "POA"
        price_val = price if price else Decimal("0.00")
        
        session.execute(
            text("""
                INSERT INTO supply_listings (
                    id, organisation_id, facility_id, material_profile_id, material_concept_id,
                    available_quantity, quantity_unit, minimum_order_quantity,
                    supply_frequency, physical_form, packaging,
                    availability_date, expected_recurring_availability, location,
                    pricing_type, asking_price, price_basis, currency,
                    listing_description, status, created_at, updated_at
                ) VALUES (
                    :id, :org_id, :fac_id, :prof_id, :conc_id,
                    :qty, :unit, :min_qty,
                    'MONTHLY', :form, '1-tonne bulk bags',
                    :avail_date, TRUE, :location,
                    :price_type, :price, 'PER_TONNE', 'INR',
                    :desc, 'DRAFT', NOW(), NOW()
                )
            """),
            {
                "id": listing_id,
                "org_id": ORG_ID,
                "fac_id": facility_id,
                "prof_id": profile_id,
                "conc_id": concept_id,
                "qty": qty,
                "unit": unit,
                "min_qty": qty / 10,
                "form": form,
                "avail_date": today,
                "location": location,
                "price_type": pricing_type,
                "price": price_val,
                "desc": desc
            }
        )
        created_ids.append(listing_id)
        print(f"  ✅ Created: {location} - {qty} {unit}")
    
    session.commit()
    return created_ids


def main():
    """Main execution."""
    print("=" * 80)
    print("CIRCUIT - Production Data Seeding")
    print("=" * 80)
    print(f"Database: {DATABASE_URL.split('@')[1] if '@' in DATABASE_URL else 'hidden'}")
    print(f"Target Organization: {ORG_ID}")
    
    session = SessionLocal()
    try:
        # Verify organization exists
        if not verify_organization(session):
            print("\n❌ Aborting: Organization not found")
            print("   Set TARGET_ORG_ID environment variable to the correct organization ID")
            sys.exit(1)
        
        # Set the organization context for RLS
        session.execute(
            text("SELECT set_config('app.current_tenant_org_id', :org_id, FALSE)"),
            {"org_id": str(ORG_ID)}
        )
        
        # Try to set user context if user exists
        user_result = session.execute(
            text("SELECT id FROM users WHERE email = :email LIMIT 1"),
            {"email": USER_EMAIL_ENV}
        ).first()
        
        if user_result:
            session.execute(
                text("SELECT set_config('app.current_user_id', :user_id, FALSE)"),
                {"user_id": str(user_result[0])}
            )
            print(f"✅ User context: {USER_EMAIL_ENV}")
        else:
            print(f"⚠️  User {USER_EMAIL_ENV} not found, continuing without user context")
        
        # Create data
        concept_ids = create_material_concepts(session)
        profile_ids = create_material_profiles(session, concept_ids)
        standard_ids = create_standards(session)
        facility_ids = create_facilities(session)
        listing_ids = create_supply_listings(session, profile_ids, facility_ids, concept_ids)
        
        # Summary
        print("\n" + "=" * 80)
        print("✅ SEEDING COMPLETE")
        print("=" * 80)
        print(f"Material Concepts: {len(concept_ids)}")
        print(f"Material Profiles: {len(profile_ids)}")
        print(f"Standards: {len(standard_ids)}")
        print(f"Facilities: {len(facility_ids)}")
        print(f"Supply Listings: {len(listing_ids)}")
        print("\nData is now available in production! 🎉")
        print("=" * 80)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        session.rollback()
        sys.exit(1)
    finally:
        session.close()


if __name__ == "__main__":
    main()
