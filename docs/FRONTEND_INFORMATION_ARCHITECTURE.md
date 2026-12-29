# FRONTEND INFORMATION ARCHITECTURE
# CIRCUIT Editorial Industrial Intelligence Redesign
# Phase B — Information Architecture

## Executive Summary

This document defines the simplified, task-oriented information architecture for CIRCUIT. The goal is to reduce navigation complexity, improve feature discoverability, and create clear user journeys while preserving all existing functionality.

## 1. PRIMARY NAVIGATION STRUCTURE

### 1.1 Simplified Navigation (7 Sections)

```
1. Overview          — Dashboard, metrics, activity, quick actions
2. Materials         — Material explorer, properties, evidence, quality
3. Compliance        — Standards, obligations, assessments, compliance
4. Network           — Organisations, facilities, processes, flows, graph
5. Exchange          — Listings, opportunities, matching, discovery
6. Transactions      — Quotes, orders, shipments, custody, logistics
7. Intelligence      — Quality, forecasting, recovery, predictive, governance
```

**Administration** remains accessible through organization/profile controls and a dedicated admin workspace for ADMIN role users.

### 1.2 Navigation Principles
1. **Task-oriented**: Organized around user workflows, not backend modules
2. **Flat hierarchy**: Maximum 2 levels deep
3. **Clear naming**: Self-explanatory, consistent terminology
4. **Role-aware**: Progressive disclosure based on permissions
5. **Contextual**: Secondary navigation appears when needed

---

## 2. DETAILED SECTION ARCHITECTURE

### 2.1 OVERVIEW

**Route**: `/overview`  
**Purpose**: Operational dashboard and platform entry point  
**Primary Users**: All roles

#### Content Structure
```
├── Editorial Hero Section
│   ├── Headline: "Make industrial resources work smarter"
│   ├── Description: Platform value proposition
│   └── Primary CTAs: Upload, Assess, Explore
├── Operational Metrics
│   ├── Active materials
│   ├── Verified organisations
│   ├── Open opportunities
│   └── Active orders
├── Feature Discovery Cards
│   ├── Material Explorer (sage)
│   ├── Quality Intelligence (pink)
│   ├── Compliance Assessment (cyan)
│   └── Exchange Opportunities (sage)
├── Action Queue
│   ├── Pending reviews
│   ├── Quality anomalies
│   └── Compliance alerts
└── Recent Activity Timeline
```

#### Key Interactions
- Quick access to common workflows
- Status overview at a glance
- Immediate action on pending items

---

### 2.2 MATERIALS

**Route**: `/materials`  
**Purpose**: Complete material investigation workspace  
**Primary Users**: ANALYST, OPERATOR

#### Navigation Structure
```
/materials
├── /explorer              # Browse and search materials
├── /library              # Material library (canonical identities)
├── /:materialId          # Material detail page
│   ├── /overview         # Identity, classification, metadata
│   ├── /properties       # Measured properties
│   ├── /evidence         # Source documents and citations
│   ├── /quality          # Quality profile, anomalies, predictions (Phase 9)
│   ├── /suitability      # Technical suitability assessments
│   └── /applications     # Alternative applications and recovery opportunities
├── /properties           # Property library
├── /evidence             # Evidence library
└── /documents            # Document ingestion and extraction
```

#### Content Strategy
- **Material Explorer**: Primary entry point with search, filters, and browse
- **Material Detail**: Unified view with contextual tabs
- **Quality Intelligence**: Integrated Phase 9 quality features
- **Evidence Traceability**: Clear source-to-claim chain

#### Key User Journeys
1. **Material Investigation**: Explorer → Detail → Properties → Evidence
2. **Quality Review**: Materials → Quality tab → Anomaly review → Resolution
3. **Document Processing**: Upload → Extract → Review → Approve

---

### 2.3 COMPLIANCE

**Route**: `/compliance`  
**Purpose**: Complete regulatory compliance workspace  
**Primary Users**: ANALYST, ADMIN

#### Navigation Structure
```
/compliance
├── /standards            # Standards library
│   ├── /library         # Browse standards
│   ├── /review-queue    # Review pending standards
│   ├── /create          # Add new standard
│   └── /:standardId     # Standard detail
├── /obligations          # Regulatory obligations
│   ├── /explorer        # Browse obligations
│   ├── /sources         # Regulatory sources
│   ├── /documents       # Policy documents
│   ├── /clauses         # Document clauses
│   └── /:obligationId   # Obligation detail
├── /applicability        # Applicability rules
│   ├── /rules           # Rule library
│   └── /create          # Create rule
├── /profiles             # Compliance profiles
│   ├── /organisation    # Organisation profiles
│   └── /facility        # Facility profiles
├── /assessments          # Compliance assessments
│   ├── /overview        # Assessment dashboard
│   ├── /create          # New assessment
│   └── /:assessmentId   # Assessment detail
└── /intelligence         # Regulatory change intelligence
    ├── /changes         # Change dashboard
    ├── /search          # Semantic search
    └── /assistant       # AI regulatory assistant
```

#### Content Strategy
- **Standards-first**: Standards library as foundation
- **Obligation mapping**: Clear source-to-obligation-to-rule chain
- **Assessment workflow**: Structured evaluation with evidence
- **Change monitoring**: Proactive regulatory intelligence

#### Key User Journeys
1. **Compliance Check**: Standards → Find requirement → Check applicability → Assess → Evidence
2. **Obligation Management**: Sources → Documents → Extract → Obligations → Rules
3. **Regulatory Monitoring**: Changes → Review impact → Update profiles

---

### 2.4 NETWORK

**Route**: `/network`  
**Purpose**: Industrial network discovery and mapping  
**Primary Users**: All roles

#### Navigation Structure
```
/network
├── /overview             # Network summary and metrics
├── /organisations        # Organisation directory
│   └── /:orgId          # Organisation detail
├── /facilities           # Facility directory
│   └── /:facilityId     # Facility detail
├── /processes            # Process library
│   └── /:processId      # Process detail
├── /flows                # Resource flows
│   ├── /potential       # Potential flows
│   └── /actual          # Actual transfers
├── /graph                # Knowledge graph explorer
└── /map                  # Geographic network view
```

#### Content Strategy
- **Discovery-focused**: Easy exploration of network participants
- **Geographic context**: Map integration where relevant
- **Process understanding**: Clear process-to-material-to-facility relationships
- **Network intelligence**: Flow visualization and opportunity identification

#### Key User Journeys
1. **Network Exploration**: Overview → Facilities → Facility detail → Processes
2. **Flow Analysis**: Flows → Filter by material → View potential connections
3. **Graph Navigation**: Graph explorer → Search → Traverse relationships

---

### 2.5 EXCHANGE

**Route**: `/exchange`  
**Purpose**: Supply-demand matching and opportunity discovery  
**Primary Users**: OPERATOR, ANALYST

#### Navigation Structure
```
/exchange
├── /overview             # Exchange dashboard
├── /opportunities        # Recommended opportunities (Phase 9 predictive)
│   └── /:opportunityId  # Opportunity detail with suitability + compliance
├── /listings             # Supply listings
│   ├── /browse          # Browse all listings
│   ├── /create          # Create supply listing
│   ├── /my-listings     # My organisation's listings
│   └── /:listingId      # Listing detail
├── /demand               # Demand listings
│   ├── /browse          # Browse demand
│   ├── /create          # Create demand listing
│   └── /:listingId      # Demand detail
├── /matching             # Deterministic matching
│   ├── /dashboard       # Match dashboard
│   ├── /recommended     # Recommended matches
│   ├── /compare         # Compare matches
│   └── /history         # Match history
└── /review-queue         # Listing review queue (ADMIN/ANALYST)
```

#### Content Strategy
- **Opportunity-first**: Predictive opportunities as primary discovery mechanism
- **Quality integration**: Material quality status visible in opportunities
- **Compliance awareness**: Regulatory readiness indicators
- **Transparent ranking**: Explanation for predictive recommendations

#### Key User Journeys
1. **Opportunity Discovery**: Opportunities → Review → Check compliance → Request quote
2. **Listing Management**: My listings → Create → Review → Publish
3. **Match Evaluation**: Matching → Recommended → Compare → Select

---

### 2.6 TRANSACTIONS

**Route**: `/transactions`  
**Purpose**: Complete commercial and logistics lifecycle  
**Primary Users**: OPERATOR, ADMIN

#### Navigation Structure
```
/transactions
├── /overview             # Transaction dashboard
├── /quotes               # Quote management
│   ├── /inbox           # Received quote requests
│   ├── /sent            # Sent quote requests
│   ├── /create          # New quote request
│   └── /:quoteId        # Quote detail
│       ├── /overview    # Quote summary
│       ├── /offers      # Offers and counter-offers
│       ├── /negotiation # Negotiation history
│       └── /compare     # Compare offers
├── /orders               # Orders
│   ├── /dashboard       # All orders
│   └── /:orderId        # Order detail
│       ├── /overview    # Order summary
│       ├── /terms       # Frozen commercial terms
│       ├── /shipments   # Related shipments
│       └── /activity    # Activity timeline
├── /shipments            # Shipments and logistics
│   ├── /dashboard       # All shipments
│   ├── /create          # Create shipment
│   ├── /map             # Shipment map view
│   └── /:shipmentId     # Shipment detail
│       ├── /overview    # Shipment summary
│       ├── /loads       # Load details
│       ├── /custody     # Custody timeline
│       ├── /documents   # Shipment documents
│       └── /delivery    # Delivery confirmation
├── /disputes             # Dispute resolution
└── /notifications        # Transaction notifications
```

#### Content Strategy
- **Unified workflow**: Quote → Order → Shipment → Delivery
- **Clear status**: Current state and next action always visible
- **Custody integrity**: Immutable event chain
- **Document management**: All transaction documents accessible

#### Key User Journeys
1. **Quote to Order**: Quotes inbox → Review → Negotiate → Accept → Order created
2. **Order Fulfillment**: Orders → Select → Create shipment → Track → Confirm delivery
3. **Dispute Resolution**: Delivery → Flag issue → Dispute → Resolve

---

### 2.7 INTELLIGENCE

**Route**: `/intelligence`  
**Purpose**: Phase 9 advanced intelligence features  
**Primary Users**: ANALYST, ADMIN

#### Navigation Structure
```
/intelligence
├── /overview             # Phase 9 intelligence dashboard
├── /quality              # Material quality intelligence (9B)
│   ├── /dashboard       # Quality overview
│   ├── /anomalies       # Anomaly detection and review
│   ├── /predictions     # Property predictions
│   └── /:materialId     # Material quality profile
├── /forecasting          # Supply & demand forecasting (9C)
│   ├── /supply          # Supply forecasts
│   ├── /demand          # Demand forecasts
│   ├── /gaps            # Supply-demand gap analysis
│   └── /regional        # Regional opportunities
├── /recovery             # Resource recovery intelligence (9D)
│   ├── /recommendations # Material-to-application recommendations
│   ├── /applications    # Alternative applications explorer
│   └── /suitability     # Processing requirements
├── /predictive           # Predictive exchange intelligence (9E)
│   ├── /matching        # Predictive match ranking
│   ├── /conversion      # Listing conversion predictions
│   ├── /risk            # Fulfilment risk
│   └── /opportunities   # Opportunity engine
└── /governance           # Model & data governance (ADMIN only)
    ├── /models          # Model registry
    ├── /datasets        # Dataset versions
    ├── /evaluations     # Evaluation results
    └── /monitoring      # Drift monitoring
```

#### Content Strategy
- **Insight-driven**: Focus on actionable intelligence, not raw data
- **Confidence transparency**: Always show model confidence and explanation
- **Contextual integration**: Intelligence appears in relevant workspaces
- **Governance visibility**: Model performance and data quality tracking

#### Key User Journeys
1. **Quality Investigation**: Quality → Anomalies → Review → Confirm/Dismiss
2. **Forecast Analysis**: Forecasting → Select region → View gaps → Identify opportunities
3. **Recovery Exploration**: Recovery → Material → View applications → Check suitability
4. **Model Monitoring**: Governance → Models → Check status → Review evaluations

---

## 3. ADMINISTRATION

**Route**: `/administration`  
**Access**: ADMIN role only  
**Integration**: Accessible from user profile menu

#### Navigation Structure
```
/administration
├── /organisation         # Organisation settings
├── /users                # Users and roles
├── /memberships          # Multi-organisation management
├── /invitations          # Pending invitations
├── /verification         # Organisation verification queue
├── /permits              # Facility permits
├── /evidence-access      # Document access control
├── /audit                # Audit trail
└── /health               # System health
```

---

## 4. CONTEXTUAL NAVIGATION PATTERNS

### 4.1 Workspace Secondary Navigation
Complex workspaces (Materials, Compliance, Transactions) use contextual secondary navigation:

```
Primary Nav: Materials
Secondary Nav (Material Detail): Overview | Properties | Evidence | Quality | Suitability | Applications
```

### 4.2 Breadcrumb Navigation
All pages show breadcrumb trail:
```
Materials > Material Explorer > Fly Ash Class F
Compliance > Standards > IS 3812:2013 > Clause 4.2
Transactions > Orders > ORD-2024-00123 > Shipments
```

### 4.3 Quick Actions
Persistent quick action menu in header:
- Upload document
- Create listing
- New assessment
- Search materials

---

## 5. ROUTE MAPPING

### 5.1 Legacy Route Redirects (Already Implemented)
```javascript
'/material-intelligence' → '/materials/library'
'/application-suitability' → '/materials/explorer' (with assessment action)
'/knowledge-graph' → '/network/graph'
'/standards' → '/compliance/standards'
'/policy' → '/compliance/obligations'
'/matches' → '/exchange/opportunities'
'/commercial' → '/transactions/quotes/inbox'
'/fulfilment' → '/transactions/shipments'
```

### 5.2 New Route Organization
All routes follow consistent pattern:
```
/{section}/{feature}/{id?}/{tab?}
```

Examples:
```
/materials/explorer
/materials/MAT-123/quality
/compliance/standards/create
/transactions/orders/ORD-456/shipments
/intelligence/quality/anomalies
```

---

## 6. ROLE-BASED VIEWS

### 6.1 ADMIN
**Full Access**: All sections, administration workspace, governance

### 6.2 ANALYST
**Access**: Overview, Materials, Compliance, Network, Exchange, Intelligence
**Restricted**: Transaction creation, administration

### 6.3 OPERATOR
**Access**: Overview, Materials, Network, Exchange, Transactions
**Restricted**: Intelligence (read-only), Compliance (limited), administration

### 6.4 VIEWER
**Access**: Read-only access to permitted materials and network
**Restricted**: All creation/modification, intelligence, administration

---

## 7. MOBILE & RESPONSIVE STRATEGY

### 7.1 Mobile Navigation
- Hamburger menu for primary navigation
- Contextual tabs for secondary navigation
- Bottom sheet for quick actions
- Persistent search in header

### 7.2 Tablet Navigation
- Collapsible sidebar for primary navigation
- Horizontal tabs for secondary navigation
- Responsive grid layouts

### 7.3 Desktop Navigation
- Compact horizontal primary navigation in header
- Contextual secondary navigation below header
- Multi-column layouts where appropriate

---

## 8. SEARCH & FILTERING

### 8.1 Global Search
- Always visible in header
- Searches across: documents, materials, organisations, standards
- Results grouped by type
- Recent searches saved

### 8.2 Section-Specific Search
- Each major section has contextual search
- Preserves section context
- Advanced filters available

---

## 9. IMPLEMENTATION PRIORITIES

### 9.1 Phase 1: Core Navigation
1. Implement simplified primary navigation
2. Create secondary navigation component
3. Update breadcrumb system
4. Implement mobile navigation

### 9.2 Phase 2: Section Redesign
1. Materials workspace
2. Compliance workspace
3. Transactions workspace
4. Intelligence workspace

### 9.3 Phase 3: Polish & Optimization
1. Quick actions menu
2. Advanced search
3. Responsive refinements
4. Accessibility improvements

---

## 10. SUCCESS METRICS

### 10.1 Navigation Efficiency
- **Target**: 3 clicks or less to any feature
- **Measure**: Click depth tracking

### 10.2 Feature Discoverability
- **Target**: 90% of users find key features without help
- **Measure**: Task success rate

### 10.3 User Satisfaction
- **Target**: 4.5/5 average satisfaction with navigation
- **Measure**: User surveys

---

**Architecture Completed**: 2025-01-01  
**Next Phase**: Design System Implementation (Phase C)
