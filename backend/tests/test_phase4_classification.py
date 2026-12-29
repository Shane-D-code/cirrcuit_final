"""Phase 4 smoke tests: range checks + family classification (expect abstain)."""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
BACKEND = REPO_ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

import app.models  # noqa: F401 - configure SQLAlchemy mappers
import app.modules.knowledge_graph.models  # noqa: F401 - resolves 'Facility' string relationships
from app.db.session import SessionLocal  # noqa: E402
from app.db.tenant import clear_tenant_context, set_tenant_context  # noqa: E402
from app.modules.ml_intelligence.services.family_classifier import (  # noqa: E402
    FamilyClassifier,
    run_classification,
)
from app.modules.ml_intelligence.services.range_check_service import (  # noqa: E402
    MIN_SAMPLES,
    RangeCheckService,
)

REFERENCE_ORG_ID = "6310d4be-fd75-44ff-9778-b70c8f636ac7"


def main() -> int:
    session = SessionLocal()
    try:
        set_tenant_context(session, REFERENCE_ORG_ID)

        # 1. Range check with sufficient data.
        rc = RangeCheckService(session).range_check(
            material_concept_id=uuid4(),  # will raise - use real concept below
            property_code="SILICON_DIOXIDE",
        )
    except Exception as exc:  # concept not found - expected for uuid4
        print("unknown concept correctly rejected:", type(exc).__name__)

    # Find the EAF-SLAG concept id.
    from sqlalchemy import select  # noqa: E402
    from app.models.material_concept import MaterialConcept  # noqa: E402

    concept = session.scalar(
        select(MaterialConcept).where(
            MaterialConcept.canonical_code == "EAF-SLAG"
        )
    )
    assert concept is not None

    # 2. Sufficient range check.
    rc = RangeCheckService(session).range_check(
        material_concept_id=concept.id, property_code="SILICON_DIOXIDE"
    )
    assert rc["status"] == "ok", rc
    assert rc["sample_count"] >= MIN_SAMPLES, rc
    assert rc["basis"] == "literature"
    print("range check OK:", rc)

    # 3. Not-enough-data property (VANADIUM_OXIDE has 2 obs).
    rc2 = RangeCheckService(session).range_check(
        material_concept_id=concept.id, property_code="VANADIUM_OXIDE"
    )
    assert rc2["status"] == "not_enough_data", rc2
    print("not-enough-data OK:", rc2["message"])

    # 4. Classification job - must abstain (no exposed classes).
    payload = {
        "job_id": str(uuid4()),
        "features": {
            "SiO2_pct": 35.0,
            "CaO_pct": 40.0,
            "Al2O3_pct": 12.0,
            "Fe2O3_pct": 20.0,
            "MgO_pct": 6.0,
        },
        "organisation_id": REFERENCE_ORG_ID,
        "user_id": str(uuid4()),
    }
    run_classification(payload)
    result = payload["result"]
    print("classification result:", result)
    assert result["predicted_family"] is None, result
    assert "abstain_reason" in result, result
    assert result["model_revision"] == "275f19d2add9c2c0de38f9ebaded3856599fa2e7"

    print("ALL PHASE 4 SMOKE TESTS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
