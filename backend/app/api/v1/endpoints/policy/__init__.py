"""Policy Intelligence API endpoints package.

Aggregates the policy sub-routers (authorities, sources, documents, clauses,
extractions, obligations, applicability rules, compliance profiles,
compliance assessments, ML/retrieval, change intelligence) into a single
router for inclusion in the main API router.
"""

from fastapi import APIRouter

from app.api.v1.endpoints.policy import (
    applicability_rules,
    authorities,
    change_intelligence,
    clauses,
    compliance_assessments,
    compliance_profiles,
    documents,
    exchange_integration,
    extractions,
    ml,
    obligations,
    sources,
)

router = APIRouter()
router.include_router(authorities.router)
router.include_router(sources.router)
router.include_router(documents.router)
router.include_router(clauses.router)
router.include_router(extractions.router)
router.include_router(obligations.router)
router.include_router(applicability_rules.router)
router.include_router(compliance_profiles.router)
router.include_router(compliance_assessments.router)
router.include_router(ml.router)
router.include_router(change_intelligence.router)
router.include_router(exchange_integration.router)

__all__ = [
    "applicability_rules",
    "authorities",
    "change_intelligence",
    "clauses",
    "compliance_assessments",
    "compliance_profiles",
    "documents",
    "exchange_integration",
    "extractions",
    "ml",
    "obligations",
    "router",
    "sources",
]
