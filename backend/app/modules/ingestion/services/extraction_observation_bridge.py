"""Bridge from ingestion extraction results to material intelligence observations.

Completes the document-to-intelligence persistence chain:

    Document -> Extraction run -> Extracted candidate -> Evidence ->
    Material (concept) -> Property definition -> Property observation ->
    Material profile

Design principles (see RC4.2 Phase 3):
- Extracted candidates are promoted to ``MaterialPropertyObservation`` rows in
  ``PENDING_REVIEW`` status.  They do NOT become verified until a human
  approves them, so uncertain OCR/table candidates never silently influence a
  verified material profile.
- Evidence records are immutable: this service only ever reads them and never
  mutates or deletes them.
- The operation is idempotent: re-running for the same extraction result does
  not duplicate observations.  An observation is created at most once per
  (evidence record, property definition) pair.
- Tenant/organisation context is enforced through RLS: every write is executed
  with the caller's organisation set via :func:`set_tenant_context`.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.tenant import set_actor_role, set_tenant_context
from app.models.material_concept import MaterialConcept
from app.models.material_property_observation import MaterialPropertyObservation
from app.models.material_profile import MaterialProfile
from app.models.property_definition import PropertyDefinition
from app.models.user import User, UserRole
from app.modules.ingestion.models.extraction import (
    EvidenceRecord,
    ExtractedMaterial,
    ExtractedProperty,
    ExtractionResult,
    ExtractionStatus,
)
from app.modules.ingestion.repositories import (
    ExtractionResultRepository,
    IndustrialDocumentRepository,
)
from app.services.audit_service import record_audit_event

logger = logging.getLogger("circuit.ingestion.bridge")

# Canonical property code hints derived from the semantic extractor's
# _CANONICAL_PROPERTY map, upper-cased to match property_code conventions.
_CANONICAL_TO_PROPERTY_CODE: dict[str, str] = {
    "silicon_dioxide": "SILICON_DIOXIDE",
    "aluminium_oxide": "ALUMINIUM_OXIDE",
    "iron_oxide": "IRON_OXIDE",
    "calcium_oxide": "CALCIUM_OXIDE",
    "magnesium_oxide": "MAGNESIUM_OXIDE",
    "sodium_oxide": "SODIUM_OXIDE",
    "potassium_oxide": "POTASSIUM_OXIDE",
    "sulfur_trioxide": "SULFUR_TRIOXIDE",
    "titanium_dioxide": "TITANIUM_DIOXIDE",
    "loss_on_ignition": "LOSS_ON_IGNITION",
    "moisture": "MOISTURE",
    "density": "DENSITY",
    "particle_size": "PARTICLE_SIZE",
}

# Observation status used for newly promoted candidates: awaiting human review.
_PENDING_REVIEW_STATUS = "PENDING_REVIEW"

_WRITE_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR})


class ExtractionObservationBridge:
    """Promotes extracted candidates into traceable material observations."""

    def __init__(
        self,
        session: Session,
        actor: User | None = None,
        organisation_id: UUID | None = None,
    ) -> None:
        self._session = session
        self._actor = actor
        if actor is not None:
            self._organisation_id = actor.organisation_id
        elif organisation_id is not None:
            self._organisation_id = organisation_id
        else:
            raise ValueError("actor or organisation_id is required")
        self._results = ExtractionResultRepository(session)
        self._documents = IndustrialDocumentRepository(session)

    # ------------------------------------------------------------------ entry point

    def materialize_extraction(
        self,
        extraction_result_id: UUID,
        *,
        profile_name: str | None = None,
        profile_type: str = "ORGANISATION",
        promote_all: bool = False,
    ) -> dict[str, Any]:
        """Promote an extraction result into a material profile + observations.

        Parameters
        ----------
        promote_all:
            When False (default), only candidates that can be mapped to a known
            property definition are promoted, keeping the profile free of OCR
            false positives.  When True, every extracted property is promoted
            (still in PENDING_REVIEW, awaiting human review).
        """
        self._require_role()
        self._bind_tenant_context()

        result = self._results.get_for_organisation(
            self._organisation_id, extraction_result_id
        )
        if result is None:
            from app.core.exceptions import NotFoundError

            raise NotFoundError(
                "extraction_result_not_found", "Extraction result not found."
            )

        document = self._session.get(result.document.__class__, result.document_id)
        if document is None or document.organisation_id != self._organisation_id:
            from app.core.exceptions import NotFoundError

            raise NotFoundError(
                "document_not_found", "Document not found for this organisation."
            )

        # Load materials, properties and evidence for this result.
        materials = self._session.scalars(
            select(ExtractedMaterial).where(
                ExtractedMaterial.extraction_result_id == result.id
            )
        ).all()
        properties: list[ExtractedProperty] = []
        evidence_by_id: dict[UUID, EvidenceRecord] = {}
        for material in materials:
            for prop in material.properties:
                properties.append(prop)
                if prop.evidence_id is not None:
                    evidence = self._session.get(EvidenceRecord, prop.evidence_id)
                    if evidence is not None:
                        evidence_by_id[prop.evidence_id] = evidence

        # 1 & 2. Ensure MaterialConcept + MaterialProfile for every detected material.
        usable_materials = [
            m
            for m in materials
            if (m.material_name or "").strip().lower() != "unknown material"
        ]
        if not usable_materials:
            usable_materials = list(materials)

        material_targets: dict[UUID, tuple[MaterialConcept, MaterialProfile]] = {}
        for idx, mat in enumerate(usable_materials):
            c = self._ensure_material_concept([mat], document)
            p_name = (
                profile_name
                if (idx == 0 and profile_name)
                else (mat.material_name or self._default_profile_name([mat]))
            )
            p = self._ensure_material_profile(c, document, p_name)
            material_targets[mat.id] = (c, p)

        if usable_materials:
            concept, profile = material_targets[usable_materials[0].id]
        else:
            concept = self._ensure_material_concept([], document)
            profile = self._ensure_material_profile(
                concept, document, profile_name or self._default_profile_name([])
            )

        # 3. Promote candidates to observations (PENDING_REVIEW) on their material's profile.
        created: list[dict[str, Any]] = []
        skipped: list[dict[str, Any]] = []
        touched_profile_ids: set[UUID] = set()
        for prop in properties:
            target_concept, target_profile = material_targets.get(
                prop.material_id, (concept, profile)
            )
            observation = self._promote_property(
                target_profile,
                target_concept,
                prop,
                evidence_by_id.get(prop.evidence_id) if prop.evidence_id else None,
                result,
                promote_all=promote_all,
            )
            if observation is not None:
                touched_profile_ids.add(target_profile.id)
                created.append(
                    {
                        "observation_id": str(observation.id),
                        "profile_id": str(target_profile.id),
                        "property_name": observation.property_name,
                        "canonical_property": observation.canonical_property,
                        "raw_value": observation.raw_value,
                        "numeric_value": observation.numeric_value,
                        "raw_unit": observation.raw_unit,
                        "observation_status": observation.observation_status,
                        "evidence_record_id": (
                            str(observation.evidence_record_id)
                            if observation.evidence_record_id
                            else None
                        ),
                    }
                )
            else:
                skipped.append(
                    {
                        "property_name": prop.property_name,
                        "reason": "no_matching_property_definition",
                    }
                )

        # 4. Flag affected suitability assessments and emit real-time events.
        from app.core.realtime import emit_outbox_and_realtime

        if evidence_by_id:
            emit_outbox_and_realtime(
                self._session,
                organisation_id=self._organisation_id,
                event_type="evidence.created",
                aggregate_type="extraction_result",
                aggregate_id=result.id,
                payload={
                    "document_id": str(document.id),
                    "extraction_result_id": str(result.id),
                    "evidence_count": len(evidence_by_id),
                    "observations_created": len(created),
                },
            )
        for pid in touched_profile_ids:
            emit_outbox_and_realtime(
                self._session,
                organisation_id=self._organisation_id,
                event_type="material.profile.updated",
                aggregate_type="material_profile",
                aggregate_id=pid,
                payload={
                    "document_id": str(document.id),
                    "profile_id": str(pid),
                    "observations_created": len(created),
                },
            )

        self._session.commit()

        record_audit_event(
            self._session,
            organisation_id=self._organisation_id,
            actor_user_id=self._actor.id if self._actor is not None else None,
            action="document.extraction_materialized",
            entity_type="material_profile",
            entity_id=profile.id,
            metadata={
                "extraction_result_id": str(extraction_result_id),
                "document_id": str(document.id),
                "profile_id": str(profile.id),
                "concept_id": str(concept.id),
                "observations_created": len(created),
                "observations_skipped": len(skipped),
                "promote_all": promote_all,
            },
        )

        return {
            "extraction_result_id": str(extraction_result_id),
            "document_id": str(document.id),
            "concept_id": str(concept.id),
            "profile_id": str(profile.id),
            "profile_name": profile.profile_name,
            "profile_type": profile.profile_type,
            "organisation_id": str(self._organisation_id),
            "observations_created": len(created),
            "observations_skipped": len(skipped),
            "observations": created,
            "skipped": skipped,
        }

    # ------------------------------------------------------------------ concept

    def _ensure_material_concept(
        self, materials: list[ExtractedMaterial], document: Any
    ) -> MaterialConcept:
        """Return (creating if needed) the canonical concept for the material."""
        # Prefer a canonical name from the extracted materials.
        canonical_name = None
        preferred_name = None
        for material in materials:
            if material.canonical_name:
                canonical_name = material.canonical_name
                preferred_name = material.material_name
                break
        if not canonical_name:
            canonical_name = "PROCESSED-STEEL-SLAG-AGGREGATES"
            preferred_name = "Processed Steel Slag Aggregates"

        code = str(canonical_name).strip().upper().replace(" ", "-")
        code = "".join(ch for ch in code if ch.isalnum() or ch == "-")[:64]

        existing = self._session.scalar(
            select(MaterialConcept).where(MaterialConcept.canonical_code == code)
        )
        if existing is not None:
            return existing

        concept = MaterialConcept(
            id=uuid.uuid4(),
            canonical_code=code,
            preferred_name=preferred_name or code,
            description=(
                "Material concept extracted from document "
                f"{document.original_filename} (ingestion extraction)."
            ),
            material_type="slag",
            resource_classification="industrial_byproduct",
            physical_form="aggregate",
            ontology_version="1.0",
            lifecycle_status="ACTIVE",
            organisation_id=self._organisation_id,
        )
        self._session.add(concept)
        self._session.flush()
        return concept

    # ------------------------------------------------------------------ profile

    def _ensure_material_profile(
        self,
        concept: MaterialConcept,
        document: Any,
        profile_name: str,
    ) -> MaterialProfile:
        """Return (creating if needed) the organisation material profile."""
        existing = self._session.scalar(
            select(MaterialProfile).where(
                MaterialProfile.material_concept_id == concept.id,
                MaterialProfile.organisation_id == self._organisation_id,
                MaterialProfile.profile_type == "ORGANISATION",
                MaterialProfile.profile_name == profile_name,
            )
        )
        if existing is not None:
            return existing

        profile = MaterialProfile(
            id=uuid.uuid4(),
            material_concept_id=concept.id,
            organisation_id=self._organisation_id,
            profile_type="ORGANISATION",
            profile_name=profile_name,
            description=(
                f"Organisation profile for {preferred_name_or_code(concept)} "
                f"populated from document {document.original_filename}."
            ),
            geographic_scope=None,
            industrial_sector="construction",
            facility_reference=None,
            source_classification="document_extraction",
            profile_status="ACTIVE",
        )
        self._session.add(profile)
        self._session.flush()
        return profile

    # ------------------------------------------------------------------ observation

    def _promote_property(
        self,
        profile: MaterialProfile,
        concept: MaterialConcept,
        prop: ExtractedProperty,
        evidence: EvidenceRecord | None,
        result: ExtractionResult,
        *,
        promote_all: bool,
    ) -> MaterialPropertyObservation | None:
        """Create a PENDING_REVIEW observation for one extracted property, or None."""
        definition = self._resolve_property_definition(prop)
        if definition is None:
            if not promote_all:
                return None
            definition = self._create_property_definition(prop)

        # Idempotency: do not duplicate an observation for the same
        # (profile, property definition, evidence) triple.
        existing = self._session.scalar(
            select(MaterialPropertyObservation).where(
                MaterialPropertyObservation.material_profile_id == profile.id,
                MaterialPropertyObservation.property_definition_id == definition.id,
                MaterialPropertyObservation.evidence_record_id
                == (evidence.id if evidence is not None else None),
            )
        )
        if existing is not None:
            return existing

        observation = MaterialPropertyObservation(
            id=uuid.uuid4(),
            material_profile_id=profile.id,
            material_concept_id=concept.id,
            property_definition_id=definition.id,
            property_name=prop.property_name,
            canonical_property=prop.canonical_property,
            raw_value=prop.raw_value,
            numeric_value=prop.numeric_value,
            raw_unit=prop.raw_unit,
            canonical_unit=prop.canonical_unit,
            normalised_value=prop.normalised_value,
            measurement_basis=prop.measurement_basis,
            measurement_method=None,
            test_standard=None,
            observed_at=datetime.now(UTC),
            source_type="document_extraction",
            evidence_record_id=evidence.id if evidence is not None else None,
            extraction_version_id=None,
            organisation_id=self._organisation_id,
            facility_reference=None,
            observation_status=_PENDING_REVIEW_STATUS,
            confidence_score=(
                float(evidence.extraction_confidence)
                if evidence is not None and evidence.extraction_confidence is not None
                else None
            ),
        )
        self._session.add(observation)
        self._session.flush()
        logger.info(
            "observation_created",
            extra={
                "event": "observation_created",
                "observation_id": str(observation.id),
                "profile_id": str(profile.id),
                "property_definition_id": str(definition.id),
                "evidence_record_id": (
                    str(evidence.id) if evidence is not None else None
                ),
            },
        )
        return observation

    # ------------------------------------------------------------------ property definition

    def _resolve_property_definition(
        self, prop: ExtractedProperty
    ) -> PropertyDefinition | None:
        if prop.canonical_property:
            code = _CANONICAL_TO_PROPERTY_CODE.get(
                str(prop.canonical_property).lower()
            )
            if code:
                row = self._session.scalar(
                    select(PropertyDefinition).where(
                        PropertyDefinition.property_code == code
                    )
                )
                if row is not None:
                    return row
        return None

    def _create_property_definition(self, prop: ExtractedProperty) -> PropertyDefinition:
        code = (
            str(prop.canonical_property or prop.property_name)
            .strip()
            .upper()
            .replace(" ", "_")
        )
        code = "".join(ch for ch in code if ch.isalnum() or ch == "_")[:64]

        # Reuse an existing definition (global or current organisation) rather
        # than duplicating a unique property_code.
        existing = self._session.scalar(
            select(PropertyDefinition).where(
                PropertyDefinition.property_code == code
            )
        )
        if existing is not None:
            return existing

        definition = PropertyDefinition(
            id=uuid.uuid4(),
            property_code=code,
            preferred_name=prop.property_name or code,
            description=(
                "Property definition created during extraction materialization "
                f"for {prop.property_name}."
            ),
            property_category="physical",
            data_type="NUMERIC" if prop.numeric_value is not None else "TEXT",
            canonical_unit=prop.canonical_unit,
            measurement_dimension="dimensionless",
            measurement_method=None,
            is_quantitative=prop.numeric_value is not None,
            is_condition_dependent=False,
            is_identity_defining=False,
            applicable_material_types=[],
            valid_measurement_units=(
                [prop.canonical_unit] if prop.canonical_unit else None
            ),
            min_value=None,
            max_value=None,
            ontology_version="1.0",
            organisation_id=self._organisation_id,
        )
        self._session.add(definition)
        self._session.flush()
        return definition

    # ------------------------------------------------------------------ helpers

    def _default_profile_name(self, materials: list[ExtractedMaterial]) -> str:
        for material in materials:
            return material.material_name or "Extracted Material"
        return "Extracted Material"

    def _require_role(self) -> None:
        if self._actor is not None and self._actor.role not in _WRITE_ROLES:
            from app.core.exceptions import ForbiddenError

            raise ForbiddenError(
                "insufficient_permissions",
                "You do not have permission to materialize extractions.",
            )

    def _bind_tenant_context(self) -> None:
        set_tenant_context(self._session, self._organisation_id)
        if self._actor is not None:
            set_actor_role(self._session, self._actor.role.value)


def preferred_name_or_code(concept: MaterialConcept) -> str:
    return concept.preferred_name or concept.canonical_code
