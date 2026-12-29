"""Train, gate and register the TabPFN-v2 material family classifier (Phase 4).

Run: backend/.venv/bin/python backend/scripts/train_family_classifier.py

Prints the full evaluation report (macro F1, per-class precision/recall,
confusion matrix, calibration, gate decisions) and registers the model plus
its evaluation in the model registry as "candidate" (not approved).

The classifier exposes only gated families; everything else abstains.
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
BACKEND = REPO_ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

import app.models  # noqa: F401 - configure SQLAlchemy mappers
import app.modules.knowledge_graph.models  # noqa: F401 - resolves 'Facility' string relationships
from app.db.session import SessionLocal  # noqa: E402
from app.db.tenant import clear_tenant_context  # noqa: E402
from app.modules.ml_intelligence.services.family_classifier import (  # noqa: E402
    FamilyClassifier,
    GATE_MIN_PRECISION,
    GATE_MIN_TEST_SAMPLES,
    GATE_MIN_TEST_SOURCES,
    TABPFN_V2_CLF_REVISION,
)
from app.modules.ml_intelligence.services.open_dataset_ingestion import (  # noqa: E402
    OpenDatasetIngestionService,
)


def main() -> int:
    session = SessionLocal()
    try:
        OpenDatasetIngestionService(session)._set_reference_tenant()
        classifier = FamilyClassifier(session)
        report = classifier.evaluate()
        print(json.dumps({
            "task": report.task_definition,
            "n_samples": report.n_samples,
            "n_features": report.n_features,
            "feature_names": report.feature_names,
            "classes": report.classes,
            "n_sources": report.n_sources,
            "train_samples": report.train_samples,
            "test_samples": report.test_samples,
            "test_sources": report.test_sources,
            "skipped_missing_source": report.skipped_due_to_missing_source,
            "macro_f1": report.macro_f1,
            "missingness_only_macro_f1": report.missingness_only_macro_f1,
            "missing_fraction_by_class": report.missing_fraction_by_class,
            "per_class": report.per_class,
            "confusion_matrix": report.confusion_matrix,
            "calibration": report.calibration,
            "exposed_classes": report.exposed_classes,
            "abstained_classes": report.abstained_classes,
            "gate_reasons": report.gate_reasons,
            "gates": {
                "min_test_samples": GATE_MIN_TEST_SAMPLES,
                "min_test_sources": GATE_MIN_TEST_SOURCES,
                "min_precision": GATE_MIN_PRECISION,
            },
        }, indent=2))

        if not report.exposed_classes:
            print("\nNo family passed the exposure gates - classifier abstains for all families.")
            print("NOT REGISTERED: no exposed class to deploy.")
            return 0

        model_id, evaluation_id = classifier.register_evaluation(report)
        print(f"\nRegistered model TabPFN-v2-clf id={model_id} (deployment_status=candidate)")
        print(f"Evaluation id={evaluation_id} (approval_status=pending)")
        return 0
    except Exception as exc:  # report what blocked training
        print(f"CLASSIFIER TRAINING BLOCKED: {type(exc).__name__}: {exc}")
        return 1
    finally:
        clear_tenant_context(session)
        session.close()


if __name__ == "__main__":
    raise SystemExit(main())
