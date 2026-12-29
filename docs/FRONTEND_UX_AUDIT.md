# FRONTEND UX AUDIT
# CIRCUIT Editorial Industrial Intelligence Redesign
# Phase A — Frontend Audit

## Executive Summary

The current CIRCUIT frontend has a solid technical foundation with React 19, TypeScript, Tailwind CSS, and modern state management (Zustand, TanStack Query). However, the user experience suffers from navigation complexity, inconsistent visual hierarchy, and a lack of cohesive editorial identity.

## 1. CURRENT ARCHITECTURE

### 1.1 Technology Stack
- ✅ **React 19** with TypeScript
- ✅ **Vite** build system
- ✅ **Tailwind CSS** with design tokens already implemented
- ✅ **React Router** with complex nested routing
- ✅ **TanStack Query** for API data
- ✅ **Zustand** for client state
- ✅ **Lucide React** icons
- ✅ **Recharts** for visualizations
- ✅ **Maplibre GL** for maps
- ✅ **Cytoscape** for graph visualizations

### 1.2 Directory Structure
```
frontend/src/
├── app/              # App router, providers, routing
├── components/       # UI components
│   ├── ui/          # Base UI components
│   ├── workspace/   # Feature-specific components
│   ├── layout/      # Layout components
│   └── common/      # Shared components
├── features/         # Feature modules (organized by domain)
├── design/           # Design tokens (already exists)
├── services/         # API services
├── stores/          # Zustand stores
├── hooks/           # Custom hooks
├── types/           # TypeScript type definitions
└── utils/           # Utility functions
```

### 1.3 Design Tokens Status
✅ **Design tokens already implemented** in `/src/design/tokens.ts`
✅ **Tailwind config** already includes editorial palette
✅ **Color palette** matches PLM reference screenshot specification
✅ **Typography** system with serif/sans-serif/mono defined

## 2. NAVIGATION PROBLEMS

### 2.1 Overly Complex Navigation Hierarchy
- **8 primary navigation sections**: Overview, Materials & Resources, Compliance & Standards, Industrial Network, Exchange, Transactions & Logistics, Intelligence, Administration
- **Deep nesting**: Some sections have 5-6 sub-items
- **Redundant routes**: Multiple paths to same content (e.g., `/commercial`, `/transactions/quotes`)
- **Inconsistent naming**: "Materials & Resources" vs "Resources" in breadcrumbs

### 2.2 Navigation Pain Points
1. **Cognitive overload**: Too many choices in primary nav
2. **Poor discoverability**: Hidden workflows behind multiple clicks
3. **Inconsistent grouping**: "Transactions" and "Commercial" overlap
4. **Missing contextual navigation**: No secondary nav for complex workspaces
5. **Role confusion**: Some sections show/hide based on roles

### 2.3 Proposed Navigation Structure
Based on user tasks rather than backend modules:
1. **Overview** - Dashboard/home
2. **Materials** - All material-related functions
3. **Compliance** - Standards, obligations, assessments
4. **Network** - Organisations, facilities, processes, flows
5. **Exchange** - Listings, opportunities, matching
6. **Transactions** - Quotes, orders, shipments, logistics
7. **Intelligence** - Phase 9: quality, forecasting, recovery, predictive

## 3. VISUAL INCONSISTENCIES

### 3.1 Color Usage Issues
- ✅ **Palette exists** but not consistently applied
- ❌ **Background treatments**: Some pages use pure white instead of paper (#FFFDF8)
- ❌ **Border consistency**: Mixed border styles and radii
- ❌ **Accent application**: Sage, pink, cyan used inconsistently

### 3.2 Typography Problems
- ✅ **Fonts loaded**: DM Serif Display, Inter, IBM Plex Mono
- ❌ **Inconsistent heading sizes**: No clear typography scale
- ❌ **Serif/sans-serif mixing**: Unclear rules for when to use each
- ❌ **Line heights**: Varying across components

### 3.3 Component Inconsistencies
- **Card designs**: Multiple card styles (feature-card-sage, feature-card-pink, etc.)
- **Button variants**: Multiple button styles without clear purpose
- **Form controls**: Inconsistent styling across forms
- **Table designs**: Multiple table implementations
- **Status indicators**: Different badge/status designs

### 3.4 Spacing & Layout Issues
- **Inconsistent padding**: Varies across sections
- **Grid misalignment**: No consistent grid system
- **Section gaps**: Inconsistent vertical spacing
- **Responsive breaks**: Inconsistent mobile adaptations

## 4. REDUNDANT PAGES

### 4.1 Route Consolidation Opportunities
1. **/commercial** → **/transactions** (already redirected)
2. **/fulfilment** → **/transactions** (already redirected)
3. **/matches** → **/exchange/opportunities** (already redirected)
4. **/policy** → **/compliance/obligations** (already redirected)
5. **/standards** → **/compliance/standards** (already redirected)

### 4.2 Feature Overlap
- **Material Explorer** exists in multiple places
- **Assessment workflows** spread across resources/assessments
- **Compliance functions** split across standards/policy

## 5. WORKFLOW FRICTION

### 5.1 Common User Journeys
1. **Material investigation**: Upload → Extract → Characterise → Assess → Report (6 steps, unclear progress)
2. **Compliance check**: Standards search → Clause review → Obligation mapping → Assessment → Evidence (complex)
3. **Opportunity discovery**: Browse listings → Check quality → Verify compliance → Create quote → Negotiate (fragmented)

### 5.2 Friction Points
- **Context switching**: Users must navigate between sections for related tasks
- **Information scattering**: Material details spread across properties/evidence/quality tabs
- **Lack of progression**: No clear "next step" guidance
- **State confusion**: Hard to understand current status

## 6. PHASE 9 INTEGRATION GAPS

### 6.1 Material Quality Intelligence
- ✅ **MaterialDetailPage** includes quality tab
- ❌ **Anomaly dashboard** missing
- ❌ **Property prediction UI** incomplete
- ❌ **Quality history visualization** basic

### 6.2 Supply & Demand Forecasting
- ✅ **SupplyDemandForecastPage** exists
- ❌ **Gap analysis visualization** missing
- ❌ **Forecast confidence display** insufficient
- ❌ **Regional opportunity views** not implemented

### 6.3 Resource Recovery Intelligence
- ✅ **ResourceRecoveryPage** exists
- ❌ **Material-to-application recommendations** UI incomplete
- ❌ **Suitability explanation panels** missing
- ❌ **Alternative application explorer** basic

### 6.4 Predictive Exchange Intelligence
- ✅ **PredictiveExchangePage** exists
- ❌ **Predictive match ranking UI** incomplete
- ❌ **Conversion prediction display** missing
- ❌ **Fulfilment risk visualization** not implemented

### 6.5 Model & Data Governance
- ✅ **ModelGovernancePage** exists
- ❌ **Model registry interface** basic
- ❌ **Dataset version comparison** missing
- ❌ **Drift monitoring visualization** not implemented

## 7. RESPONSIVE ISSUES

### 7.1 Mobile Navigation
- ❌ **Sidebar navigation** collapses on mobile
- ❌ **Primary navigation** not optimized for mobile
- ❌ **Complex tables** overflow horizontally
- ❌ **Form layouts** break on small screens

### 7.2 Tablet Layouts
- ❌ **Multi-column layouts** don't adapt well
- ❌ **Feature cards** don't reflow properly
- ❌ **Dashboard metrics** overflow container

### 7.3 Desktop Optimization
- ✅ **Wide layouts** generally work
- ❌ **Information density** could be improved
- ❌ **White space** inconsistent

## 8. ACCESSIBILITY ISSUES

### 8.1 Screen Reader Support
- ✅ **Semantic HTML** generally used
- ❌ **ARIA labels** inconsistent
- ❌ **Focus management** needs improvement
- ❌ **Live regions** for dynamic updates missing

### 8.2 Keyboard Navigation
- ✅ **Focusable elements** generally accessible
- ❌ **Focus trapping** in modals inconsistent
- ❌ **Skip links** missing
- ❌ **Complex widget keyboard support** incomplete

### 8.3 Color & Contrast
- ✅ **Design tokens** provide good contrast ratios
- ❌ **Some interactive states** lack sufficient contrast
- ❌ **Error states** need improvement
- ❌ **Focus indicators** inconsistent

## 9. PERFORMANCE CONSIDERATIONS

### 9.1 Bundle Size
- ✅ **Code splitting** via React.lazy()
- ❌ **Some large dependencies** (Maplibre, Cytoscape)
- ❌ **Font loading** could be optimized

### 9.2 Render Performance
- ✅ **React 19** provides good performance
- ❌ **Some complex pages** may have render bottlenecks
- ❌ **List virtualization** not implemented for large datasets

## 10. ACTION PLAN

### 10.1 Immediate Priorities
1. **Simplify navigation structure** (Phase B)
2. **Implement consistent design system** (Phase C)
3. **Redesign global application shell** (Phase D)
4. **Fix Phase 9 integration gaps** (Phase F)

### 10.2 Quick Wins
1. **Apply consistent paper background** (#FFFDF8)
2. **Standardize typography scale**
3. **Fix mobile navigation**
4. **Add graph-paper background utility**

### 10.3 Long-term Improvements
1. **Workflow simplification**
2. **Advanced Phase 9 visualizations**
3. **Performance optimizations**
4. **Enhanced accessibility**

## 11. RISK ASSESSMENT

### 11.1 Technical Risks
- **Breaking changes** to navigation URLs
- **Component library regression**
- **Performance degradation** from new styles

### 11.2 UX Risks
- **User disorientation** from navigation changes
- **Feature discoverability** issues
- **Learning curve** for new design patterns

### 11.3 Mitigation Strategies
1. **Preserve all existing URLs** with redirects
2. **Gradual rollout** of design changes
3. **User testing** of navigation changes
4. **Comprehensive documentation** of new patterns

---
**Audit Completed**: 2025-01-01  
**Next Phase**: Information Architecture (Phase B)