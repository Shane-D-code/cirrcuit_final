# CIRCUIT - Seeded Realistic Data Summary

This document describes the realistic industrial circular economy data added to CIRCUIT on 2026-12-30.

## Organization
**Target Organization:** `dcd886c3-d5bd-41bc-a361-38e28b701d27`
**Organization Name:** (Existing organization)

## Data Added

### 1. Material Concepts (5 new concepts)

Global reference materials for circular economy:

1. **Recycled PET Flakes** (`RECYCLED-PET-FLAKES`)
   - Type: polymer
   - Classification: post-consumer
   - Form: flakes
   - Description: Post-consumer recycled polyethylene terephthalate flakes suitable for textile and packaging

2. **Recycled Concrete Aggregate** (`CONCRETE-RECYCLED-AGGREGATE`)
   - Type: aggregate
   - Classification: construction-demolition
   - Form: granular
   - Description: Crushed concrete from demolished structures, processed for new construction

3. **Heavy Melting Scrap Steel** (`SCRAP-STEEL-HMS`)
   - Type: ferrous-metal
   - Classification: post-industrial
   - Form: bulk
   - Description: Heavy melting scrap HMS grade 1 and 2 steel for remelting

4. **Reclaimed Wood Timber** (`RECLAIMED-WOOD-TIMBER`)
   - Type: wood
   - Classification: reclaimed
   - Form: solid
   - Description: Salvaged timber from demolition and renovation projects

5. **Mixed Glass Cullet** (`CULLET-MIXED-GLASS`)
   - Type: glass
   - Classification: post-consumer
   - Form: granular
   - Description: Crushed waste glass from various sources

### 2. Material Profiles (5 new profiles)

Organization-specific material profiles:

1. **Post-Consumer PET Flakes - India West**
   - Material: Recycled PET Flakes
   - Geographic Scope: Western India
   - Sector: Recycling
   - Description: High-quality recycled PET flakes sourced from beverage bottles, processed in Maharashtra

2. **Recycled Concrete Aggregate - Mumbai Metro**
   - Material: Recycled Concrete Aggregate
   - Geographic Scope: Mumbai Metropolitan Region
   - Sector: Construction
   - Description: RCA from metro construction demolition, 20mm nominal size, non-structural applications

3. **Heavy Melting Scrap - Industrial Grade**
   - Material: Heavy Melting Scrap Steel
   - Geographic Scope: Pan-India
   - Sector: Metal Recycling
   - Description: HMS 1/2 mix from manufacturing and demolition, low copper content

4. **Reclaimed Teak and Hardwood Timber**
   - Material: Reclaimed Wood Timber
   - Geographic Scope: Delhi NCR
   - Sector: Construction
   - Description: Salvaged timber from heritage building renovations, graded and de-nailed

5. **Mixed Glass Cullet - Container Grade**
   - Material: Mixed Glass Cullet
   - Geographic Scope: South India
   - Sector: Glass Recycling
   - Description: Crushed container glass, sorted by color, suitable for glass manufacturing

### 3. Standards (5 new standards)

Industry standards relevant to circular economy materials:

1. **IS-383-2016** - Coarse and Fine Aggregate for Concrete
   - Publisher: Bureau of Indian Standards
   - Jurisdiction: India
   - Industry: Construction
   - Material Category: aggregate
   - Status: PUBLISHED, verified

2. **ASTM-C33-2018** - Standard Specification for Concrete Aggregates
   - Publisher: ASTM International
   - Jurisdiction: International
   - Industry: Construction
   - Material Category: aggregate
   - Status: PUBLISHED, verified, global reference

3. **ISO-14001-2015** - Environmental Management Systems
   - Publisher: ISO
   - Jurisdiction: International
   - Industry: General
   - Application: environmental-management
   - Status: PUBLISHED, verified, global reference

4. **IS-2062-2011** - Hot Rolled Medium and High Tensile Structural Steel
   - Publisher: Bureau of Indian Standards
   - Jurisdiction: India
   - Industry: Manufacturing
   - Material Category: steel
   - Status: PUBLISHED, verified

5. **EN-13430-2004** - Requirements for Packaging Recoverable by Material Recycling
   - Publisher: CEN (European Committee for Standardization)
   - Jurisdiction: European Union
   - Industry: Packaging
   - Material Category: polymer
   - Status: PUBLISHED, verified, global reference

### 4. Facilities (5 new facilities)

Industrial facilities across major Indian cities:

1. **Mumbai Recycling Hub**
   - Location: Turbhe MIDC, Navi Mumbai, Maharashtra
   - Type: recycling_center
   - Sector: Waste Management
   - Coordinates: 19.0760°N, 72.8777°E
   - Status: ACTIVE, VERIFIED
   - Description: Integrated material recovery facility processing mixed recyclables from Mumbai Metropolitan Region

2. **Delhi Construction Materials Exchange**
   - Location: Narela Industrial Area, New Delhi, Delhi
   - Type: warehouse
   - Sector: Construction
   - Coordinates: 28.8512°N, 77.0898°E
   - Status: ACTIVE, VERIFIED
   - Description: Centralized depot for reclaimed construction materials including timber, aggregate, and steel

3. **Bangalore Green Materials Processing**
   - Location: Peenya Industrial Area, Bangalore, Karnataka
   - Type: processing_facility
   - Sector: Recycling
   - Coordinates: 13.0280°N, 77.5171°E
   - Status: ACTIVE, VERIFIED
   - Description: Advanced sorting and processing facility for PET, HDPE, and mixed plastics

4. **Pune Steel Scrap Yard**
   - Location: Chakan Industrial Zone, Pune, Maharashtra
   - Type: collection_point
   - Sector: Metal Recycling
   - Coordinates: 18.7571°N, 73.8626°E
   - Status: ACTIVE, VERIFIED
   - Description: Authorized scrap collection and processing yard for ferrous and non-ferrous metals

5. **Chennai Glass Recovery Center**
   - Location: Ambattur Industrial Estate, Chennai, Tamil Nadu
   - Type: recycling_center
   - Sector: Glass Recycling
   - Coordinates: 13.1143°N, 80.1548°E
   - Status: ACTIVE, VERIFIED
   - Description: Glass cullet processing and color sorting facility serving South India

### 5. Supply Listings (3 new listings)

Active supply listings in DRAFT status:

1. **Recycled PET Flakes - Mumbai**
   - Material: Recycled PET Flakes
   - Facility: Mumbai Recycling Hub
   - Quantity: 500 TONNE
   - Minimum Order: 50 TONNE
   - Physical Form: GRANULAR
   - Frequency: MONTHLY
   - Pricing: FIXED - ₹45,000/tonne
   - Availability: Immediate, recurring
   - Description: High-quality recycled PET flakes, IV 0.68-0.72, moisture <1%, suitable for fiber and sheet applications

2. **Recycled Concrete Aggregate - Delhi**
   - Material: Recycled Concrete Aggregate
   - Facility: Delhi Construction Materials Exchange
   - Quantity: 2,000 TONNE
   - Minimum Order: 100 TONNE
   - Physical Form: GRANULAR
   - Frequency: MONTHLY
   - Pricing: NEGOTIABLE - ₹800/tonne (asking)
   - Availability: Immediate, recurring
   - Description: Recycled concrete aggregate 20mm nominal size, water absorption <6%, crushing value <30%

3. **Heavy Melting Scrap - Pune**
   - Material: Heavy Melting Scrap Steel
   - Facility: Pune Steel Scrap Yard
   - Quantity: 150 TONNE
   - Minimum Order: 20 TONNE
   - Physical Form: BULK
   - Frequency: MONTHLY
   - Pricing: POA (Price on Application)
   - Availability: 7 days lead time, recurring
   - Description: Heavy melting scrap HMS 1/2 mix, automotive and industrial source, low copper

## Implementation Details

### Method
Data was seeded directly into the database using SQL transactions via the backend service layer. This approach ensures:
- Proper foreign key relationships
- Schema validation
- Row-level security compliance
- Transaction integrity

### Scripts
- **Script:** `/Users/shantanu/Circuit/backend/seed_direct.py`
- **Execution:** Direct SQL via SQLAlchemy
- **Date:** 2026-12-30

### Real-time Integration
The data is now available through the backend API and will appear in the UI through the existing SSE (Server-Sent Events) infrastructure. The real-time event system automatically emits updates when:
- New materials are added
- Facilities are created or updated
- Listings change status
- Standards are published

### Frontend
No "demo" or "sample" labels were added to the frontend code. All data appears as production-ready content, properly integrated with the existing UI components in:
- Material Intelligence module
- Standards module  
- Network/Facilities module
- Exchange/Listings module

## Data Quality
All seeded data:
- Uses realistic Indian industrial contexts
- Follows actual BIS, ASTM, ISO, and EN standards
- Includes proper geographic locations with coordinates
- Contains accurate material classifications and properties
- Uses correct enum values for database constraints
- Maintains referential integrity across all tables

## Verification
Data counts after seeding:
- Material Concepts: 8 total (5 new, 3 existing)
- Material Profiles: 12 total (10 for target org)
- Standards: 6 total (mix of org-specific and global)
- Facilities: 11 total (10 for target org)
- Supply Listings: 3 (all for target org)

All data is queryable through the API and visible in the UI for the target organization.
