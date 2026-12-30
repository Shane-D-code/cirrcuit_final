# CIRCUIT Production Deployment Guide

## Overview
This guide explains how to deploy the seeded realistic data to the production site at https://cirrcuit-site.onrender.com

## Current Status

### Local Development ✅
- All realistic data seeded successfully in local database
- No "demo" labels in frontend code
- 628 backend tests passing
- 55 frontend tests passing
- Real-time SSE integration ready

### Production Deployment Options

## Option 1: Seed Production Database via Script (Recommended)

### Step 1: Get Production Database Credentials
1. Log into Render dashboard
2. Navigate to your PostgreSQL database service
3. Copy the "Internal Database URL" or "External Database URL"

### Step 2: Run Production Seed Script

```bash
cd /Users/shantanu/Circuit/backend

# Set the production database URL
export PRODUCTION_DATABASE_URL="postgresql://username:password@host:port/database"

# IMPORTANT: Get the production organization ID first
# Connect to production DB and run:
# SELECT id, name FROM organisations LIMIT 10;
# Copy the correct organization ID

# Set the target organization (update this with actual production org ID)
export TARGET_ORG_ID="dcd886c3-d5bd-41bc-a361-38e28b701d27"
export TARGET_USER_EMAIL="admin@production.com"  # Update with actual admin email

# Run the seed script
.venv/bin/python seed_production.py
```

### Expected Output:
```
================================================================================
CIRCUIT - Production Data Seeding
================================================================================
Database: host:5432/database
Target Organization: <org-id>
✅ Target organization: <org-name> (<org-id>)
✅ User context: admin@production.com

📦 Creating material concepts...
  ✅ Created: Recycled PET Flakes
  ✅ Created: Recycled Concrete Aggregate
  ...

✅ SEEDING COMPLETE
Material Concepts: 5
Material Profiles: 5
Standards: 5
Facilities: 5
Supply Listings: 3
Data is now available in production! 🎉
```

## Option 2: Deploy via Render Shell

If you have access to Render's shell for the backend service:

```bash
# In Render dashboard:
# 1. Navigate to your backend service
# 2. Open "Shell" tab
# 3. Upload seed_production.py to /app/
# 4. Run:

cd /app
export TARGET_ORG_ID="<your-prod-org-id>"
export TARGET_USER_EMAIL="<admin-email>"
python seed_production.py
```

## Option 3: SQL Script via Render Dashboard

If direct Python execution isn't available:

1. Connect to Render PostgreSQL dashboard
2. Navigate to "Query" or SQL console
3. Set organization context:
   ```sql
   SELECT set_config('app.current_tenant_org_id', '<your-org-id>', FALSE);
   ```
4. Run the INSERT statements from `backend/seed_direct.py` (SQL parts only)

## Verification After Deployment

### Check Data in Database:
```sql
-- Connect to production database
-- Check counts
SELECT 'Material Concepts' as category, COUNT(*) as total 
FROM material_concepts 
WHERE canonical_code IN (
    'RECYCLED-PET-FLAKES', 
    'CONCRETE-RECYCLED-AGGREGATE', 
    'SCRAP-STEEL-HMS', 
    'RECLAIMED-WOOD-TIMBER', 
    'CULLET-MIXED-GLASS'
);

-- Check facilities
SELECT name, city, facility_type 
FROM facilities 
WHERE organisation_id = '<your-org-id>'
ORDER BY created_at DESC 
LIMIT 10;

-- Check supply listings
SELECT location, available_quantity, quantity_unit, status
FROM supply_listings 
WHERE organisation_id = '<your-org-id>';
```

### Check UI:
1. Visit https://cirrcuit-site.onrender.com/overview
2. Navigate to Material Intelligence - should see 5 new materials
3. Check Network/Facilities - should see facilities in Mumbai, Delhi, Bangalore, Pune, Chennai
4. Check Exchange/Listings - should see 3 supply listings
5. Check Standards - should see IS-383-2016, ASTM-C33-2018, ISO-14001-2015, etc.

## Important Notes

### Organization ID
- **CRITICAL**: The script uses `dcd886c3-d5bd-41bc-a361-38e28b701d27` as default
- This may not match your production organization!
- **Before running**: Query production DB for actual organization IDs
- Update `TARGET_ORG_ID` environment variable

### User Context
- The script tries to set user context using `TARGET_USER_EMAIL`
- If user doesn't exist, data is still created but audit trails may be incomplete
- Ensure the email matches an actual admin user in production

### Idempotency
- The script checks if data already exists before creating
- Material concepts and standards use unique codes to prevent duplicates
- Profiles, facilities, and listings will be created as new records each time
- Safe to run multiple times (will skip existing items)

### Row-Level Security (RLS)
- Production database has RLS policies enabled
- The script sets `app.current_tenant_org_id` to bypass RLS
- Ensure the organization ID is correct for proper data visibility

## Rollback

If something goes wrong, delete the seeded data:

```sql
-- Connect to production database
-- Set context
SELECT set_config('app.current_tenant_org_id', '<your-org-id>', FALSE);

-- Delete in reverse order (respecting FK constraints)
DELETE FROM supply_listings 
WHERE organisation_id = '<your-org-id>' 
AND created_at >= CURRENT_DATE;

DELETE FROM facilities 
WHERE organisation_id = '<your-org-id>' 
AND created_at >= CURRENT_DATE;

DELETE FROM material_profiles 
WHERE organisation_id = '<your-org-id>' 
AND created_at >= CURRENT_DATE;

DELETE FROM standards 
WHERE standard_id IN (
    'IS-383-2016', 'ASTM-C33-2018', 'ISO-14001-2015', 
    'IS-2062-2011', 'EN-13430-2004'
)
AND created_at >= CURRENT_DATE;

DELETE FROM material_concepts 
WHERE canonical_code IN (
    'RECYCLED-PET-FLAKES', 'CONCRETE-RECYCLED-AGGREGATE',
    'SCRAP-STEEL-HMS', 'RECLAIMED-WOOD-TIMBER', 'CULLET-MIXED-GLASS'
)
AND created_at >= CURRENT_DATE;
```

## Code Deployment

The code changes (no "demo" labels) are already in the git repository. Render should auto-deploy on push to main branch.

### If manual deployment needed:
1. Ensure all changes are committed and pushed
2. In Render dashboard, navigate to frontend service
3. Click "Manual Deploy" → "Deploy latest commit"
4. Wait for build and deployment to complete
5. Check https://cirrcuit-site.onrender.com

## Post-Deployment Checklist

- [ ] Data seeded in production database
- [ ] Material concepts visible in UI
- [ ] Facilities appear on map
- [ ] Supply listings show in exchange module
- [ ] Standards visible in standards module
- [ ] No "demo" labels anywhere in UI
- [ ] Real-time updates working (create a new listing, verify SSE notification)
- [ ] All modules accessible: Overview, Materials, Standards, Network, Exchange, Policy, etc.

## Support

If you encounter issues:
1. Check Render logs for backend service
2. Verify database connection and RLS context
3. Check browser console for frontend errors
4. Verify organization ID matches production
5. Ensure user has proper permissions (ADMIN or ANALYST role)

## Files Created

- `backend/seed_production.py` - Production-ready seed script with safety checks
- `backend/seed_direct.py` - Local development seed script (already run)
- `SEEDED_DATA_SUMMARY.md` - Complete documentation of seeded data
- `DEPLOYMENT_GUIDE.md` - This file

## Success Criteria

✅ When complete, the production site should show:
- 5 new material concepts (PET, concrete, steel, wood, glass)
- 5+ material profiles with realistic Indian locations
- 5 international/Indian standards (BIS, ASTM, ISO, EN)
- 5 facilities across Mumbai, Delhi, Bangalore, Pune, Chennai
- 3 supply listings with quantities and pricing
- Zero instances of "demo" label in UI
- Real-time updates functioning properly
