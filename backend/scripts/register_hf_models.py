"""Register CIRCUIT's pinned Hugging Face models in the model registry (Phase 3).

Run: backend/.venv/bin/python backend/scripts/register_hf_models.py

Every model is pinned to a Hugging Face commit hash.  Licences were read from
the model cards before registration:

- PaddlePaddle/PaddleOCR-VL-1.6 @ 806a2faf97cd343d5b5072a34f38bcb8dc3fe2be (Apache-2.0)
- numind/NuExtract3 @ c99dc8f5641b866aa0192b6ea78f84bf9f3535f1 (Apache-2.0)
- BAAI/bge-small-en-v1.5 @ 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a (MIT)

No trust_remote_code is required by any of these models (the model cards carry
no trust_remote_code flag), so none is enabled.

Models are registered with organisation_id NULL (public reference models, kept
separate from tenant data) and deployment_status "candidate" -- not approved
for use until evaluated.  An operator flips them to "approved" via the model
toggle endpoint after reading the model card and confirming the licence.
"""

from __future__ import annotations

import json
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

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

import app.models  # noqa: F401 - configure SQLAlchemy mappers
import app.modules.knowledge_graph.models  # noqa: F401 - resolves 'Facility' string relationships
from app.db.session import SessionLocal  # noqa: E402
from app.db.tenant import clear_tenant_context, set_tenant_context  # noqa: E402
from app.models.organisation import Organisation  # noqa: E402
from app.modules.ml_intelligence.services.open_dataset_ingestion import (  # noqa: E402
    REFERENCE_ORG_ID,
)
from app.modules.policy.models.model_registry import ModelRegistry  # noqa: E402
from app.services.audit_service import record_audit_event  # noqa: E402

MODELS = [
    {
        "model_name": "PaddleOCR-VL-1.6",
        "model_version": "1.6",
        "model_type": "extraction",
        "hf_model_id": "PaddlePaddle/PaddleOCR-VL-1.6",
        "hf_revision": "806a2faf97cd343d5b5072a34f38bcb8dc3fe2be",
        "licence": "Apache-2.0",
        "description": "OCR and table extraction for document pages.",
        "known_limitations": (
            "CPU-only locally; served on a hosted GPU inference service in "
            "production. Model output is a suggestion, not evidence."
        ),
    },
    {
        "model_name": "NuExtract3",
        "model_version": "3",
        "model_type": "extraction",
        "hf_model_id": "numind/NuExtract3",
        "hf_revision": "c99dc8f5641b866aa0192b6ea78f84bf9f3535f1",
        "licence": "Apache-2.0",
        "description": "Fixed-template field extraction from document text.",
        "known_limitations": (
            "Requires the NuExtract3 vLLM inference service "
            "(ML_INFERENCE_URL). Without it, extraction degrades to manual "
            "entry and every value is recorded 'not checked'."
        ),
    },
    {
        "model_name": "bge-small-en-v1.5",
        "model_version": "1.5",
        "model_type": "embedding",
        "hf_model_id": "BAAI/bge-small-en-v1.5",
        "hf_revision": "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a",
        "licence": "MIT",
        "description": "Name similarity for material name matching.",
        "known_limitations": (
            "Similarity only; matching decisions remain rule-based "
            "(material, specification, quantity, distance, dates)."
        ),
    },
]


def main() -> int:
    session = SessionLocal()
    try:
        # Tenant context must be non-null for the insert policy; the stored
        # organisation_id is NULL (public reference models).  The reference
        # organisation is only visible when the tenant equals its id.
        set_tenant_context(session, REFERENCE_ORG_ID)
        reference = session.scalar(
            select(Organisation).where(Organisation.slug == "circuit-reference")
        )
        if reference is None:
            print("circuit-reference organisation missing; run ingest_open_datasets.py first")
            return 1
        now = datetime.now(UTC)
        registered = 0
        for spec in MODELS:
            statement = pg_insert(ModelRegistry).values(
                organisation_id=None,
                model_name=spec["model_name"],
                model_version=spec["model_version"],
                model_type=spec["model_type"],
                description=spec["description"],
                deployment_status="candidate",
                approval_status="candidate",
                known_limitations=spec["known_limitations"],
                evaluation_config=json.dumps(
                    {
                        "hf_model_id": spec["hf_model_id"],
                        "hf_revision": spec["hf_revision"],
                        "licence": spec["licence"],
                        "trust_remote_code": False,
                        "registered_at": now.isoformat(),
                    }
                ),
            )
            statement = statement.on_conflict_do_update(
                constraint="uq_model_registry_name_version_org",
                set_=dict(
                    description=statement.excluded.description,
                    deployment_status=statement.excluded.deployment_status,
                    approval_status=statement.excluded.approval_status,
                    known_limitations=statement.excluded.known_limitations,
                    evaluation_config=statement.excluded.evaluation_config,
                    updated_at=now,
                ),
            )
            session.execute(statement)
            registered += 1
        session.commit()
        print(f"registered {registered} pinned HF models (deployment_status=candidate)")
        return 0
    finally:
        clear_tenant_context(session)
        session.close()


if __name__ == "__main__":
    raise SystemExit(main())
