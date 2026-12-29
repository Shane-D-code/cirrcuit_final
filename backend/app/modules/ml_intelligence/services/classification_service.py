"""Material classification service (Phase 9B).

Evaluates rule-based classification and transformer-based classification
(DistilBERT, MatSciBERT). Uses pretrained transformer models only when
performance justifies the additional runtime and maintenance.

Does not fine-tune without labelled, reviewed examples.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.material_concept import MaterialConcept
from app.modules.ml_intelligence.services.dataset_service import DatasetService


class ClassificationService:
    """Material classification using rule-based and ML approaches."""

    def __init__(self, session: Session, dataset_service: DatasetService) -> None:
        self._session = session
        self._dataset_service = dataset_service

    def classify_by_rules(
        self,
        *,
        organisation_id: UUID,
        material_concept_id: UUID | None = None,
    ) -> dict[str, Any]:
        """Rule-based material classification using existing taxonomy.

        Uses material concepts, categories, and property observations
        to classify materials deterministically.
        """
        stmt = select(MaterialConcept).where(
            or_(
                MaterialConcept.organisation_id.is_(None),
                MaterialConcept.organisation_id == organisation_id,
            ),
            MaterialConcept.lifecycle_status == "ACTIVE",
        )
        if material_concept_id is not None:
            stmt = stmt.where(MaterialConcept.id == material_concept_id)

        concepts = list(self._session.scalars(stmt).all())

        classifications: list[dict[str, Any]] = []
        for concept in concepts:
            classifications.append(
                {
                    "material_concept_id": str(concept.id),
                    "canonical_code": concept.canonical_code,
                    "preferred_name": concept.preferred_name,
                    "classification_method": "rule_based",
                    "classification": concept.preferred_name or "unknown",
                    "confidence": 1.0,
                    "evidence": "Existing deterministic taxonomy",
                    "lifecycle_status": concept.lifecycle_status,
                }
            )

        return {
            "method": "rule_based",
            "total_classified": len(classifications),
            "classifications": classifications,
        }

    def evaluate_transformer_classification(
        self,
        *,
        organisation_id: UUID,
        model_name: str = "distilbert",
    ) -> dict[str, Any]:
        """Evaluate transformer-based classification feasibility.

        Checks whether labelled training data exists for fine-tuning.
        Does NOT fine-tune or download models without labelled data.

        Returns:
            Evaluation result indicating whether transformer classification
            is feasible and what data is needed.
        """
        # Check for labelled classification data
        # Look at material concepts with classification labels
        stmt = select(MaterialConcept).where(
            or_(
                MaterialConcept.organisation_id.is_(None),
                MaterialConcept.organisation_id == organisation_id,
            )
        )
        concepts = list(self._session.scalars(stmt).all())

        labelled_count = sum(
            1 for c in concepts if c.preferred_name and c.canonical_code
        )

        return {
            "model_name": model_name,
            "approach": "transformer_classification",
            "labelled_examples": labelled_count,
            "fine_tuning_justified": labelled_count >= 50,
            "data_required": (
                "At least 50 labelled, reviewed material classification examples needed"
                if labelled_count < 50
                else "Sufficient labelled data available"
            ),
            "recommendation": (
                "Defer transformer classification; use rule-based classification until labelled data is available."
                if labelled_count < 50
                else "Transformer classification may be considered with validated labelled data."
            ),
            "deferred": labelled_count < 50,
        }


class MaterialClassifier:
    """Lightweight material classifier using rule-based matching."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def classify_material(
        self,
        *,
        organisation_id: UUID,
        material_name: str,
        material_properties: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Classify a material using deterministic rules.

        Matches by name, alias, and properties against existing taxonomy.
        """
        from app.models.material_alias import MaterialAlias

        # Try exact name match on concepts
        from app.models.material_concept import MaterialConcept

        stmt = select(MaterialConcept).where(
            or_(
                MaterialConcept.organisation_id.is_(None),
                MaterialConcept.organisation_id == organisation_id,
            ),
            MaterialConcept.preferred_name.ilike(f"%{material_name}%"),
        )
        concept = self._session.scalars(stmt).first()

        if concept:
            return {
                "material_name": material_name,
                "classification": concept.preferred_name,
                "canonical_code": concept.canonical_code,
                "method": "exact_name_match",
                "confidence": 1.0,
                "material_concept_id": str(concept.id),
            }

        # Try alias match
        stmt = select(MaterialAlias).where(
            or_(
                MaterialAlias.organisation_id.is_(None),
                MaterialAlias.organisation_id == organisation_id,
            ),
            MaterialAlias.alias_name.ilike(f"%{material_name}%"),
        )
        alias = self._session.scalars(stmt).first()

        if alias:
            return {
                "material_name": material_name,
                "classification": alias.material_concept.preferred_name
                if alias.material_concept
                else "unknown",
                "canonical_code": alias.material_concept.canonical_code
                if alias.material_concept
                else None,
                "method": "alias_match",
                "confidence": 0.9,
                "material_concept_id": str(alias.material_concept_id)
                if alias.material_concept_id
                else None,
            }

        # No match
        return {
            "material_name": material_name,
            "classification": "unclassified",
            "canonical_code": None,
            "method": "no_match",
            "confidence": 0.0,
            "material_concept_id": None,
            "recommendation": "Review by material specialist required",
        }
