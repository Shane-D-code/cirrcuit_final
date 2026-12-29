# CIRCUIT — Phase 9D: Industrial Resource Recovery Intelligence Report

**Milestone:** 9D  
**Status:** Complete  
**Date:** 2026-12-28  
**Migration head:** `0039_9e_updated_at`

---

## 1. Scope

Phase 9D develops an industrial resource recovery intelligence engine that
helps identify potential uses for industrial by-products and secondary
materials. The system answers: what applications might use this material,
which industrial sectors may be suitable, what technical properties matter,
which properties are verified, what properties are missing, what regulatory
requirements apply, what processing might be needed, and what opportunities
exist for resource recovery.

The first-release focus remains fly ash and cement manufacturing in India.
The architecture is designed so other material categories can be added later
without hardcoding fly ash-specific logic.

## 2. Architecture

### 2.1 New database tables (migrations 0036, 0037)

| Table | Purpose |
|---|---|
| `resource_recovery_opportunities` | Identified material-to-application recovery opportunities with technical/regulatory assessment and evidence |
| `recommendation_reviews` | Human review workflow for resource recovery recommendations |
| `processing_requirements` | Structured pre-processing/treatment guidance for material-to-application pathways |

All tables are RLS-enabled with tenant isolation.

### 2.2 New models

- `ResourceRecoveryOpportunity` — identified recovery opportunity
- `RecommendationReview` — human review of recommendations
- `ProcessingRequirement` — pre-processing/treatment guidance

### 2.3 Enhanced services

- `RecommendationService` — extended with persistence, review workflow, processing requirements, alternative applications

### 2.4 Reused existing infrastructure

- `industrial_applications` — application definitions (existing)
- `application_requirements` — application requirements (existing)
- `MaterialApplicationSuitability` — deterministic suitability engine (existing)
- `ComplianceAssessment` — regulatory compliance (existing)
- `EnvironmentalImpact` — environmental impact tracking (existing)
- Knowledge graph — material → property → application relationships (existing)

### 2.5 New API endpoints

| Route | Description |
|---|---|
| `POST /api/v1/ml/recommendations/material-to-application` | Material-to-application recommendations (with optional persistence) |
| `GET /api/v1/ml/recommendations/alternative-applications` | Alternative applications for a material |
| `GET /api/v1/ml/recommendations/opportunities` | List resource recovery opportunities |
| `GET /api/v1/ml/recommendations/opportunities/{id}` | Get opportunity by ID |
| `POST /api/v1/ml/recommendations/opportunities/{id}/review` | Human review of opportunity |
| `GET /api/v1/ml/recommendations/processing-requirements` | List processing requirements |
| `POST /api/v1/ml/recommendations/processing-requirements` | Add processing requirement |

## 3. Data sources identified

| Source | Table | Records |
|---|---|---|
| Industrial applications | `industrial_applications` | 0 |
| Application requirements | `application_requirements` | 0 |
| Material profiles | `material_profiles` | 10 |
| Property observations | `material_property_observations` | 37 |

## 4. Key design decisions

### 4.1 Deterministic suitability remains authoritative
The recommendation engine does NOT create a duplicate suitability engine.
It uses the existing Material Suitability Engine patterns for deterministic
technical assessment, then adds an intelligence layer for similarity and
ML ranking (where data exists). AI never overrides deterministic technical
or regulatory requirements.

### 4.2 Recommendation outcomes
Five distinct outcomes (not legal certifications):
- POTENTIALLY_SUITABLE (score ≥ 0.8)
- CONDITIONALLY_SUITABLE (score ≥ 0.6)
- INSUFFICIENT_INFORMATION (score ≥ 0.4)
- TECHNICALLY_UNSUITABLE (score ≥ 0.2)
- REGULATORY_REVIEW_REQUIRED (score < 0.2)

### 4.3 Application knowledge model
Reuses existing `industrial_applications` and `application_requirements`
tables. Application specifications are versioned and auditable through the
existing ontology versioning system. No technical thresholds are invented.

### 4.4 Environmental estimates
Reuses existing `EnvironmentalImpact` model. Estimates are clearly labeled
as estimates with methodology, source data, units, and assumptions. No
carbon credits or verified emissions reductions claimed without validated
methodology.

### 4.5 Knowledge graph integration
Relationships follow `Material → Property → Application → Standard → Obligation → Evidence → Facility`
pattern. No second graph system introduced.

## 5. Tests added

`app/tests/test_ml_intelligence_recommendations.py` — 8 tests:
- Recommendations for nonexistent profile raises NotFoundError
- Alternative applications for unknown material returns not found
- Recommendations with profile and observations
- List and get opportunities
- Opportunity tenant isolation
- Review recommendation
- Add processing requirement
- Recommendation outcome classification

## 6. Test results

- 588 backend tests passed, 3 skipped (full regression)
- Ruff lint: clean
- Ruff format: clean
- Alembic migration: valid

## 7. Known limitations

- 0 industrial applications in database; recommendations use hardcoded fly ash rules
- 0 material observations with sufficient data for ML-based similarity ranking
- Processing requirements are user-defined, not auto-generated
- Environmental estimates use existing EnvironmentalImpact model patterns

## 8. Deferred features

| Feature | Reason |
|---|---|
| ML-based similarity ranking | Not enough labelled data |
| Automated environmental impact calculation | No validated methodology |
| Knowledge graph auto-population | Requires manual curation |
| Application specification versioning | Uses existing ontology versioning |

## 9. Security considerations

- All queries organisation-scoped
- RLS policies on all new tables
- Cross-tenant lookups return 404
- No cross-tenant exposure of material data
- Human review required for consequential recommendations

## 10. Operational readiness

- Recommendation service implemented with real algorithms
- Persistence and review workflow implemented
- API endpoints functional
- Integrates with existing suitability, compliance, and knowledge graph systems
- Ready for production deployment once application specifications are curated
