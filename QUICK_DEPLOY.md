# Quick Deploy to Render Production

## ⚡ Fast Track Deployment

### 1. Get Production DB Credentials
From Render dashboard → PostgreSQL service → Internal Database URL

### 2. Find Production Organization ID
```bash
# Connect to production DB and run:
SELECT id, name FROM organisations LIMIT 5;
# Copy the correct organization ID
```

### 3. Run Seed Script
```bash
cd /Users/shantanu/Circuit/backend

export PRODUCTION_DATABASE_URL="<your-render-db-url>"
export TARGET_ORG_ID="<your-prod-org-id>"
export TARGET_USER_EMAIL="<admin-email>"

.venv/bin/python seed_production.py
```

### 4. Verify in UI
Visit: https://cirrcuit-site.onrender.com/overview

Check:
- ✅ Material Intelligence → 5 new materials (PET, concrete, steel, wood, glass)
- ✅ Network → Facilities in Mumbai, Delhi, Bangalore, Pune, Chennai  
- ✅ Exchange → 3 supply listings
- ✅ Standards → IS-383, ASTM-C33, ISO-14001, IS-2062, EN-13430
- ✅ No "demo" labels anywhere

## 🎯 What Gets Deployed

**5 Material Concepts:**
- Recycled PET Flakes
- Recycled Concrete Aggregate  
- Heavy Melting Scrap Steel
- Reclaimed Wood Timber
- Mixed Glass Cullet

**5 Material Profiles:**
- PET Flakes - Western India
- Concrete Aggregate - Mumbai Metro
- Steel Scrap - Industrial Grade (Pan-India)
- Reclaimed Timber - Delhi NCR
- Glass Cullet - South India

**5 Standards:**
- IS-383-2016 (Indian aggregate)
- ASTM-C33-2018 (International concrete)
- ISO-14001-2015 (Environmental mgmt)
- IS-2062-2011 (Indian structural steel)
- EN-13430-2004 (EU packaging recycling)

**5 Facilities:**
- Mumbai Recycling Hub
- Delhi Construction Materials Exchange
- Bangalore Green Materials Processing
- Pune Steel Scrap Yard
- Chennai Glass Recovery Center

**3 Supply Listings:**
- 500 tonnes PET @ ₹45,000/tonne (Mumbai)
- 2,000 tonnes concrete @ ₹800/tonne (Delhi)
- 150 tonnes steel, POA (Pune)

## 📋 Pre-Deployment Checklist
- [ ] Have production database URL
- [ ] Know production organization ID
- [ ] Have admin user email
- [ ] Code already pushed to cirrcuit_final/main ✅
- [ ] All tests passing (628 + 55) ✅

## 🚨 Important
1. **Organization ID** - Default is `dcd886c3-d5bd-41bc-a361-38e28b701d27` - UPDATE if different!
2. **Script is idempotent** - Safe to run multiple times (checks for existing data)
3. **No demo labels** - All data appears as production content

## 📞 Need Help?
See full instructions in `DEPLOYMENT_GUIDE.md`
