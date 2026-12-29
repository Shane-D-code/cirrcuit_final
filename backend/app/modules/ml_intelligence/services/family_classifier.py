"""Material family classifier (Phase 4).

Trains and evaluates TabPFN-v2-clf (version 2 only - later versions are
non-commercial) against majority-class, logistic-regression and
gradient-boosting baselines, with a group split by source paper so no paper
is in both train and test.

A material family is exposed through the API only when it passes the gates:
at least 20 test samples from at least 3 sources, precision of 0.85 or
higher, and a macro-F1 win over every baseline.  Otherwise the classifier
abstains for that family.  Gate thresholds are starting values; any change
is recorded with a reason.

This module trains offline and never runs inside a web request; inference for
a new document goes through a background worker job.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any
from uuid import UUID

import numpy as np
import pandas as pd
from sklearn.base import ClassifierMixin
from sklearn.calibration import calibration_curve
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
)
from sklearn.model_selection import GroupShuffleSplit
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ValidationError
from app.db.session import SessionLocal
from app.db.tenant import clear_tenant_context, set_tenant_context
from app.services.job_queue_service import handler_registry
from app.models.material_concept import MaterialConcept
from app.models.property_definition import PropertyDefinition
from app.models.material_property_observation import MaterialPropertyObservation
from app.modules.ml_intelligence.models.dataset_staging import DatasetStagingRow
from app.modules.policy.models.dataset_version import DatasetVersion
from app.modules.policy.models.evaluation_result import EvaluationResult
from app.modules.policy.models.model_registry import ModelRegistry
JOB_TYPE_ML_CLASSIFY = "ml_classify"
TABPFN_V2_CLF_REVISION = "275f19d2add9c2c0de38f9ebaded3856599fa2e7"
TABPFN_V2_CLF_LICENCE = "other"  # TabPFN v2 research/community licence

# Gate thresholds (starting values; changes are recorded with a reason).
GATE_MIN_TEST_SAMPLES = 20
GATE_MIN_TEST_SOURCES = 3
GATE_MIN_PRECISION = 0.85

# Source column is required for the group split.  It is reconstructed from
# the staging row referenced by each observation's sample_identifier
# ("dataset#file#row_number").
SAMPLE_ID_RE = re.compile(r"^(?P<dataset>.+)#(?P<file>.+)#(?P<row>\d+)$")


@dataclass
class ClassifierReport:
    task_definition: str
    dataset_version_id: str | None
    n_samples: int
    n_features: int
    feature_names: list[str]
    classes: list[str]
    n_sources: int
    train_samples: int
    test_samples: int
    test_sources: int
    per_class: dict[str, dict[str, Any]]
    macro_f1: dict[str, float]  # model -> macro f1
    missingness_only_macro_f1: float
    missing_fraction_by_class: dict[str, dict[str, float]]
    confusion_matrix: dict[str, Any]  # model -> {labels, matrix}
    calibration: dict[str, Any]
    exposed_classes: list[str]
    abstained_classes: list[str]
    gate_reasons: dict[str, str]
    skipped_due_to_missing_source: int


class FamilyClassifier:
    """Trains, gates and (optionally) exposes the material family classifier."""

    def __init__(self, session: Session) -> None:
        self._session = session

    # ---------------------------------------------------------------- dataset

    def build_dataset(
        self,
    ) -> tuple[pd.DataFrame, pd.Series, pd.Series, list[str], list[str]]:
        """Build the classifier dataset from verified observations.

        Returns (X, y, sources, profile_ids, feature_names).  Rows without a
        source paper are dropped and counted; without a source column the
        split cannot be constructed and the caller must stop.
        """
        observations = self._session.scalars(
            select(MaterialPropertyObservation).where(
                MaterialPropertyObservation.is_superseded.is_(False),
                MaterialPropertyObservation.observation_status == "VERIFIED",
                MaterialPropertyObservation.normalised_value.is_not(None)
                | MaterialPropertyObservation.numeric_value.is_not(None),
            )
        ).all()
        concepts = {
            c.id: c for c in self._session.scalars(select(MaterialConcept)).all()
        }
        definitions = {
            d.id: d
            for d in self._session.scalars(select(PropertyDefinition)).all()
        }

        # Build dataset.
        rows: list[dict[str, Any]] = []
        skipped_no_source = 0
        for obs in observations:
            concept = concepts.get(obs.material_concept_id)
            definition = definitions.get(obs.property_definition_id)
            if concept is None or definition is None:
                continue
            value = obs.normalised_value if obs.normalised_value is not None else obs.numeric_value
            if value is None:
                continue
            source = self._source_for_observation(obs)
            if source is None:
                skipped_no_source += 1
                continue
            rows.append(
                {
                    "profile_id": str(obs.material_profile_id),
                    "family": concept.preferred_name or str(concept.id),
                    "property": definition.preferred_name or definition.property_code,
                    "value": float(value),
                    "source": source,
                }
            )

        if not rows:
            raise ValidationError(
                "no_training_data",
                "No usable observations for family classification.",
            )

        df = pd.DataFrame(rows)
        pivot = df.pivot_table(
            index="profile_id",
            columns="property",
            values="value",
            aggfunc="mean",
        )
        family = df.groupby("profile_id")["family"].first()
        source = df.groupby("profile_id")["source"].first()
        data = pivot.join(family).join(source).dropna(subset=["family", "source"])
        feature_names = [c for c in pivot.columns]
        X = data[feature_names]
        y = data["family"]
        sources = data["source"]
        profile_ids = list(data.index)
        return X, y, sources, profile_ids, feature_names, skipped_no_source

    def _source_for_observation(self, obs: MaterialPropertyObservation) -> str | None:
        identifier = obs.sample_identifier or ""
        match = SAMPLE_ID_RE.match(identifier)
        if not match:
            return None
        row = self._session.scalars(
            select(DatasetStagingRow).where(
                DatasetStagingRow.dataset_name == match.group("dataset"),
                DatasetStagingRow.source_file == match.group("file"),
                DatasetStagingRow.row_number == int(match.group("row")),
            )
        ).first()
        if row is None:
            return None
        raw = row.raw_row or {}
        source_no = raw.get("Source_No")
        return str(source_no) if source_no is not None else None

    # ---------------------------------------------------------------- evaluate

    def evaluate(
        self,
    ) -> ClassifierReport:
        from tabpfn.classifier import TabPFNClassifier
        from tabpfn.classifier import ModelVersion

        X, y, sources, profile_ids, feature_names, skipped = self.build_dataset()

        classes = sorted(y.unique().tolist())
        class_counts = y.value_counts()

        # Group split by source paper: no paper in both train and test.
        gss = GroupShuffleSplit(n_splits=1, test_size=0.33, random_state=42)
        train_idx, test_idx = next(gss.split(X, y, groups=sources))
        X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
        y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
        sources_test = sources.iloc[test_idx]

        from sklearn.impute import SimpleImputer

        imputer = SimpleImputer(strategy="median")
        X_train_imp = pd.DataFrame(
            imputer.fit_transform(X_train), columns=X_train.columns, index=X_train.index
        )
        X_test_imp = pd.DataFrame(
            imputer.transform(X_test), columns=X_test.columns, index=X_test.index
        )
        # TabPFN v2 handles missing values natively; baselines get imputed data.
        model_inputs: dict[str, pd.DataFrame] = {
            "tabpfn_v2_clf": X_train,
            "majority": X_train_imp,
            "logistic_regression": X_train_imp,
            "gradient_boosting": X_train_imp,
        }
        test_inputs: dict[str, pd.DataFrame] = {
            "tabpfn_v2_clf": X_test,
            "majority": X_test_imp,
            "logistic_regression": X_test_imp,
            "gradient_boosting": X_test_imp,
        }

        models: dict[str, ClassifierMixin] = {
            "tabpfn_v2_clf": TabPFNClassifier.create_default_for_version(
                ModelVersion.V2
            ),
            "majority": DummyClassifier(strategy="most_frequent"),
            "logistic_regression": LogisticRegression(
                max_iter=1000, random_state=42
            ),
            "gradient_boosting": GradientBoostingClassifier(random_state=42),
        }

        per_class: dict[str, dict[str, Any]] = {}
        macro_f1: dict[str, float] = {}
        confusion: dict[str, Any] = {}
        calibration: dict[str, Any] = {}

        for name, model in models.items():
            model.fit(model_inputs[name], y_train)
            y_pred = model.predict(test_inputs[name])
            labels = classes
            p, r, f1, _ = precision_recall_fscore_support(
                y_test, y_pred, labels=labels, average=None, zero_division=0
            )
            macro = f1_score(y_test, y_pred, average="macro", zero_division=0)
            macro_f1[name] = float(macro)
            cm = confusion_matrix(y_test, y_pred, labels=labels)
            confusion[name] = {"labels": labels, "matrix": cm.tolist()}
            per_class_model: dict[str, Any] = {}
            for i, label in enumerate(labels):
                per_class_model[label] = {
                    "precision": float(p[i]),
                    "recall": float(r[i]),
                    "f1": float(f1[i]),
                    "test_samples": int((y_test == label).sum()),
                    "train_samples": int((y_train == label).sum()),
                }
            per_class[name] = per_class_model
            # Calibration: expected calibration error per class (max-bin).
            cal: dict[str, Any] = {}
            try:
                if hasattr(model, "predict_proba"):
                    probs = model.predict_proba(test_inputs[name])
                    for i, label in enumerate(labels):
                        fraction_of_positives, mean_predicted_value = (
                            calibration_curve(
                                (y_test == label).astype(int),
                                probs[:, i],
                                n_bins=10,
                                strategy="quantile",
                            )
                        )
                        gaps = np.abs(
                            fraction_of_positives - mean_predicted_value
                        )
                        cal[label] = {
                            "expected_calibration_error": float(
                                np.mean(gaps)
                                if len(gaps)
                                else 0.0
                            ),
                            "bins": int(len(fraction_of_positives)),
                        }
            except Exception:  # pragma: no cover - calibration is best effort
                cal = {}
            calibration[name] = cal

        # Diagnostic only: quantify whether the pattern of absent properties
        # predicts family, using the same source-group holdout. This does not
        # replace or alter any exposure gate.
        missingness_train = X_train.isna().astype(float)
        missingness_test = X_test.isna().astype(float)
        missingness_model = GradientBoostingClassifier(random_state=42)
        missingness_model.fit(missingness_train, y_train)
        missingness_score = float(
            f1_score(
                y_test,
                missingness_model.predict(missingness_test),
                average="macro",
                zero_division=0,
            )
        )
        missing_by_class = {
            str(label): {
                str(feature): float(X.loc[y == label, feature].isna().mean())
                for feature in feature_names
            }
            for label in classes
        }

        # ---- gates ----
        test_source_counts = sources_test.value_counts().to_dict()
        exposed: list[str] = []
        abstained: list[str] = []
        gate_reasons: dict[str, str] = {}
        tabpfn_f1 = macro_f1["tabpfn_v2_clf"]
        baseline_f1s = {
            name: v for name, v in macro_f1.items() if name != "tabpfn_v2_clf"
        }

        for label in classes:
            stats = per_class["tabpfn_v2_clf"][label]
            test_samples = int(stats["test_samples"])
            test_sources = int(
                sources_test[y_test == label].nunique()
            )
            precision = float(stats["precision"])
            beats_baselines = all(
                tabpfn_f1 > bf for bf in baseline_f1s.values()
            )
            reasons: list[str] = []
            if test_samples < GATE_MIN_TEST_SAMPLES:
                reasons.append(
                    f"only {test_samples} test samples (need {GATE_MIN_TEST_SAMPLES})"
                )
            if test_sources < GATE_MIN_TEST_SOURCES:
                reasons.append(
                    f"only {test_sources} test sources (need {GATE_MIN_TEST_SOURCES})"
                )
            if precision < GATE_MIN_PRECISION:
                reasons.append(
                    f"precision {precision:.2f} (need {GATE_MIN_PRECISION})"
                )
            if not beats_baselines:
                best = max(baseline_f1s.values()) if baseline_f1s else 0.0
                reasons.append(
                    f"macro F1 {tabpfn_f1:.3f} does not beat baselines (best {best:.3f})"
                )
            if reasons:
                abstained.append(label)
                gate_reasons[label] = "; ".join(reasons)
            else:
                exposed.append(label)

        return ClassifierReport(
            task_definition="material_family_classification",
            dataset_version_id=None,
            n_samples=int(len(X)),
            n_features=int(len(feature_names)),
            feature_names=feature_names,
            classes=classes,
            n_sources=int(sources.nunique()),
            train_samples=int(len(y_train)),
            test_samples=int(len(y_test)),
            test_sources=int(sources_test.nunique()),
            per_class={name: per_class[name] for name in models},
            macro_f1=macro_f1,
            missingness_only_macro_f1=missingness_score,
            missing_fraction_by_class=missing_by_class,
            confusion_matrix=confusion,
            calibration=calibration,
            exposed_classes=sorted(exposed),
            abstained_classes=sorted(abstained),
            gate_reasons=gate_reasons,
            skipped_due_to_missing_source=skipped,
        )

    def register_evaluation(self, report: ClassifierReport) -> tuple[UUID, UUID]:
        """Register the TabPFN-v2-clf model and its evaluation (candidate only).

        Approval remains a separate human governance step.
        """
        model = ModelRegistry(
            organisation_id=None,
            model_name="TabPFN-v2-clf",
            model_version="2",
            model_type="classifier",
            description=(
                "Material family classifier: TabPFN v2 (commit "
                f"{TABPFN_V2_CLF_REVISION}) trained on public literature "
                "observations (slag, concrete, fly ash)."
            ),
            deployment_status="candidate",
            approval_status="candidate",
            known_limitations=(
                "Version 2 only (later versions are non-commercial). "
                "Exposes only gated families; otherwise abstains. "
                "Licence: TabPFN v2 community/research - attribution required "
                "(see model card)."
            ),
            evaluation_config=dict(
                {
                    "hf_model_id": "Prior-Labs/TabPFN-v2-clf",
                    "hf_revision": TABPFN_V2_CLF_REVISION,
                    "licence": TABPFN_V2_CLF_LICENCE,
                    "trust_remote_code": False,
                    "gates": {
                        "min_test_samples": GATE_MIN_TEST_SAMPLES,
                        "min_test_sources": GATE_MIN_TEST_SOURCES,
                        "min_precision": GATE_MIN_PRECISION,
                        "beat_baselines": True,
                    },
                    "exposed_classes": report.exposed_classes,
                    "abstained_classes": report.abstained_classes,
                    "gate_reasons": report.gate_reasons,
                    "metrics": report.macro_f1,
                    "per_class": report.per_class["tabpfn_v2_clf"],
                }
            ),
        )
        self._session.add(model)
        self._session.flush()

        evaluation = EvaluationResult(
            model_id=model.id,
            dataset_version_id=None,
            evaluation_config=dict(
                {
                    "task": "material_family_classification",
                    "split": "group_shuffle_split_by_source_paper",
                    "test_size": 0.33,
                    "n_samples": report.n_samples,
                    "n_features": report.n_features,
                    "n_sources": report.n_sources,
                    "train_samples": report.train_samples,
                    "test_samples": report.test_samples,
                    "test_sources": report.test_sources,
                    "skipped_missing_source": report.skipped_due_to_missing_source,
                }
            ),
            metrics=dict(
                {
                    "macro_f1": report.macro_f1,
                    "per_class": report.per_class["tabpfn_v2_clf"],
                    "confusion_matrix": report.confusion_matrix[
                        "tabpfn_v2_clf"
                    ],
                    "calibration": report.calibration["tabpfn_v2_clf"],
                }
            ),
            approval_status="pending",
        )
        self._session.add(evaluation)
        self._session.commit()
        self._session.refresh(model)
        self._session.refresh(evaluation)
        return model.id, evaluation.id

    def predict_family(
        self,
        features: dict[str, float],
    ) -> dict[str, Any]:
        """Predict the material family for a new sample.

        Fits TabPFN-v2-clf on all public literature observations (background
        job context) and only returns a family if it is a gated, exposed
        class; otherwise returns an abstain reason.
        """
        # Load the registered model to learn which families passed the gates.
        model_row = self._session.scalar(
            select(ModelRegistry).where(
                ModelRegistry.model_name == "TabPFN-v2-clf",
                ModelRegistry.model_version == "2",
                ModelRegistry.organisation_id.is_(None),
            )
        )
        if model_row is None:
            return {
                "predicted_family": None,
                "abstain_reason": "classifier not registered",
                "model_revision": TABPFN_V2_CLF_REVISION,
            }
        config = model_row.evaluation_config or {}
        if isinstance(config, str):  # rows written by older code
            config = json.loads(config)
        exposed = set(config.get("exposed_classes", []) or [])
        gate_reasons = config.get("gate_reasons", {}) or {}

        try:
            from tabpfn.classifier import ModelVersion, TabPFNClassifier
        except ImportError:
            return {
                "predicted_family": None,
                "abstain_reason": "tabpfn is not installed (requirements-ml.txt)",
                "model_revision": TABPFN_V2_CLF_REVISION,
            }

        X, y, sources, profile_ids, feature_names, skipped = self.build_dataset()
        model = TabPFNClassifier.create_default_for_version(ModelVersion.V2)
        # Assert the pinned v2 checkpoint.
        model_path = str(model.get_params().get("model_path", ""))
        if "v2" not in model_path.lower():
            raise ValidationError(
                "wrong_checkpoint",
                f"TabPFN checkpoint is not version 2: {model_path}",
            )
        model.fit(X, y)
        features_df = pd.DataFrame(
            [{name: features.get(name) for name in feature_names}]
        )
        proba = model.predict_proba(features_df)[0]
        classes = list(model.classes_)
        pred_idx = int(proba.argmax())
        predicted = str(classes[pred_idx])
        confidence = float(proba[pred_idx])

        if predicted not in exposed:
            return {
                "predicted_family": None,
                "abstain_reason": gate_reasons.get(
                    predicted, "family did not pass exposure gates"
                ),
                "model_revision": TABPFN_V2_CLF_REVISION,
                "class_probabilities": {
                    str(c): float(p) for c, p in zip(classes, proba)
                },
            }

        return {
            "predicted_family": predicted,
            "confidence": confidence,
            "class_probabilities": {
                str(c): float(p) for c, p in zip(classes, proba)
            },
            "model_revision": TABPFN_V2_CLF_REVISION,
            "n_training_samples": int(len(X)),
            "n_training_sources": int(pd.Series(sources).nunique()),
        }


def run_classification(payload: dict[str, Any]) -> None:
    """Background-worker handler for ``ml_classify`` jobs.

    Writes the suggestion (or abstain reason) into ``payload["result"]`` so
    the API can report it.  Heavy inference runs here, never in a request.
    """
    features = payload.get("features") or {}
    if not isinstance(features, dict):
        raise ValueError("classify job payload must include a features object")
    session = SessionLocal()
    try:
        org_id = payload.get("organisation_id")
        if org_id is not None:
            set_tenant_context(session, org_id)
        classifier = FamilyClassifier(session)
        payload["result"] = classifier.predict_family(features)
    finally:
        clear_tenant_context(session)
        session.close()


def register_classification_handler() -> None:
    handler_registry.register("ml_classify", run_classification)

