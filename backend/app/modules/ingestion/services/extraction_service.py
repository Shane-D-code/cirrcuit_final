from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.user import User, UserRole
from app.modules.ingestion.extraction.pipeline import ExtractionPipeline
from app.modules.ingestion.extractors.router import ExtractorRouter
from app.modules.ingestion.models.document import DocumentStatus, IndustrialDocument
from app.modules.ingestion.models.extraction import (
    EvidenceRecord,
    EvidenceType,
    ExtractedMaterial,
    ExtractedProperty,
    ExtractionResult,
    ExtractionStatus,
)
from app.modules.ingestion.repositories import (
    ExtractionResultRepository,
    IndustrialDocumentRepository,
)
from app.modules.ingestion.storage import DocumentStorage
from app.services.audit_service import record_audit_event

logger = logging.getLogger("circuit.ingestion.service.extraction")

EXTRACTION_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR})


class ExtractionService:
    """Runs the extraction pipeline and persists evidence-backed results."""

    def __init__(
        self,
        session,
        storage: DocumentStorage | None = None,
        router: ExtractorRouter | None = None,
    ) -> None:
        self._session = session
        from app.modules.ingestion.storage import get_document_storage

        self._storage = storage or get_document_storage()
        self._router = router or ExtractorRouter()
        self._pipeline = ExtractionPipeline(self._router)
        self._documents = IndustrialDocumentRepository(session)
        self._results = ExtractionResultRepository(session)

    def _require_role(self, actor: User) -> None:
        if actor.role not in EXTRACTION_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "You do not have permission to run extractions.",
            )

    def extract_document(
        self,
        actor: User | None,
        document_id: UUID,
        *,
        force_ocr: bool = False,
        skip_auth: bool = False,
    ) -> ExtractionResult:
        if not skip_auth:
            self._require_role(actor)
            organisation_id = actor.organisation_id
        else:
            organisation_id = None

        document = self._documents.get_for_organisation(organisation_id, document_id)
        if document is None and skip_auth:
            # Job-runner context: no actor, resolve organisation from the document.
            document = self._session.get(IndustrialDocument, document_id)
            if document is None:
                raise NotFoundError("document_not_found", "Document not found.")
            organisation_id = document.organisation_id
        if document is None:
            raise NotFoundError("document_not_found", "Document not found.")
        if document.status is DocumentStatus.DELETED:
            raise ConflictError(
                "document_deleted",
                "Cannot extract a soft-deleted document.",
            )

        existing = self._results.latest_for_document(organisation_id, document_id)
        if existing is not None and existing.status in (
            ExtractionStatus.EXTRACTED,
            ExtractionStatus.AMBIGUOUS,
        ):
            logger.info(
                "Returning existing extraction result %s for document %s",
                existing.id,
                document_id,
            )
            return existing

        pipeline_package = self._pipeline.run(
            document_id=document.id,
            document_format=document.detected_format,
            storage_key=document.storage_key,
            storage=self._storage,
            force_ocr=force_ocr,
        )

        return self._persist_package(actor, document, pipeline_package, organisation_id)

    def _persist_package(
        self,
        actor: User | None,
        document: IndustrialDocument,
        package,
        organisation_id: UUID,
    ) -> ExtractionResult:
        result = ExtractionResult(
            id=uuid.uuid4(),
            organisation_id=organisation_id,
            document_id=document.id,
            job_id=None,
            extractor_version=package.extractor_version,
            extraction_version=package.extraction_version,
            status=ExtractionStatus.EXTRACTED
            if package.status == "COMPLETED"
            else ExtractionStatus.AMBIGUOUS
            if package.status == "PARTIAL"
            else ExtractionStatus.REJECTED,
            summary={
                "page_count": len(package.pages),
                "table_count": len(package.tables),
                "material_count": len(package.materials),
                "measurement_count": len(package.measurements),
                "has_scanned_pages": package.has_scanned_pages,
                "ocr_available": package.ocr_available,
            },
            error_information={"errors": package.errors} if package.errors else None,
            started_at=datetime.now(UTC),
            completed_at=datetime.now(UTC),
        )
        self._session.add(result)
        self._session.flush()

        evidence_map: dict[str, UUID] = {}
        for measurement in package.measurements:
            evidence_id = uuid.uuid4()
            evidence_type = self._evidence_type_for(measurement)
            evidence = EvidenceRecord(
                id=evidence_id,
                organisation_id=organisation_id,
                document_id=document.id,
                extraction_result_id=result.id,
                evidence_type=evidence_type,
                page_number=measurement.page_number,
                source_text=measurement.source_text,
                normalized_text=measurement.source_text,
                extraction_method=("table" if measurement.table_identifier else "text"),
                extraction_confidence=measurement.confidence,
            )
            self._session.add(evidence)
            self._session.flush()
            evidence_map[measurement.source_text] = evidence_id

        material_map: dict[str, UUID] = {}
        for material in package.materials:
            material_id = uuid.uuid4()
            material_record = ExtractedMaterial(
                id=material_id,
                organisation_id=organisation_id,
                extraction_result_id=result.id,
                material_name=material.name,
                canonical_name=material.canonical_name,
                material_category_candidate=material.category_candidate,
                source_evidence_id=evidence_map.get(material.source_text),
                extraction_status=ExtractionStatus.EXTRACTED,
            )
            self._session.add(material_record)
            self._session.flush()
            material_map[material.name] = material_id

        # Ensure every measurement attaches to a material. When no material was
        # detected, fall back to a single document-level material so properties
        # remain traceable (material_id is non-nullable).
        fallback_material_id: UUID | None = None

        for measurement in package.measurements:
            property_id = uuid.uuid4()
            material_id = self._find_material_id(
                material_map, measurement, package.materials
            )
            if material_id is None:
                if fallback_material_id is None:
                    fallback_material_id = uuid.uuid4()
                    fallback = ExtractedMaterial(
                        id=fallback_material_id,
                        organisation_id=organisation_id,
                        extraction_result_id=result.id,
                        material_name="Unknown material",
                        canonical_name=None,
                        material_category_candidate=None,
                        source_evidence_id=None,
                        extraction_status=ExtractionStatus.EXTRACTED,
                    )
                    self._session.add(fallback)
                    self._session.flush()
                    material_map["Unknown material"] = fallback_material_id
                material_id = fallback_material_id
            property_record = ExtractedProperty(
                id=property_id,
                organisation_id=organisation_id,
                material_id=material_id,
                property_name=measurement.property_name,
                canonical_property=measurement.canonical_property,
                raw_value=measurement.raw_value,
                numeric_value=measurement.numeric_value,
                raw_unit=measurement.raw_unit,
                canonical_unit=measurement.canonical_unit,
                normalised_value=measurement.normalised_value,
                measurement_basis=measurement.measurement_basis,
                extraction_status=(
                    ExtractionStatus.EXTRACTED
                    if measurement.confidence and measurement.confidence >= 0.6
                    else ExtractionStatus.AMBIGUOUS
                ),
                evidence_id=evidence_map.get(measurement.source_text),
            )
            self._session.add(property_record)

        record_audit_event(
            self._session,
            organisation_id=organisation_id,
            actor_user_id=actor.id if actor is not None else None,
            action="document.extracted",
            entity_type="extraction_result",
            entity_id=result.id,
            metadata={
                "document_id": str(document.id),
                "format": document.detected_format.value,
                "material_count": len(package.materials),
                "measurement_count": len(package.measurements),
                "status": result.status.value,
            },
        )
        self._session.commit()
        self._session.refresh(result)
        logger.info(
            "extraction_result_persisted",
            extra={
                "event": "extraction_result_persisted",
                "result_id": str(result.id),
                "document_id": str(document.id),
                "status": result.status.value,
            },
        )
        return result

    @staticmethod
    def _evidence_type_for(measurement) -> EvidenceType:
        if measurement.table_identifier:
            return EvidenceType.TABLE_CELL
        source = (measurement.source_text or "").lower()
        if "csv" in source:
            return EvidenceType.CSV_FIELD
        return EvidenceType.TEXT

    @staticmethod
    def _find_material_id(
        material_map: dict[str, UUID], measurement, materials
    ) -> UUID | None:
        source_lower = (measurement.source_text or "").lower()
        for material in materials:
            if (
                material.canonical_name
                and material.canonical_name.lower() in source_lower
            ):
                return material_map.get(material.name)
            if material.name.lower() in source_lower:
                return material_map.get(material.name)
        return None

    def get_result(self, actor: User, result_id: UUID) -> ExtractionResult:
        result = self._results.get_for_organisation(actor.organisation_id, result_id)
        if result is None:
            raise NotFoundError(
                "extraction_result_not_found", "Extraction result not found."
            )
        return result

    def get_result_detail(self, actor: User, result_id: UUID) -> dict[str, Any]:
        """Build a fully populated extraction-result read payload."""
        result = self.get_result(actor, result_id)
        materials = self._results.list_materials(actor.organisation_id, result.id)
        material_reads: list[dict[str, Any]] = []
        for material in materials:
            properties = self._results.list_properties(
                actor.organisation_id, material.id
            )
            property_reads: list[dict[str, Any]] = []
            for prop in properties:
                property_reads.append(
                    {
                        "property_name": prop.property_name,
                        "canonical_property": prop.canonical_property,
                        "raw_value": prop.raw_value,
                        "numeric_value": prop.numeric_value,
                        "raw_unit": prop.raw_unit,
                        "canonical_unit": prop.canonical_unit,
                        "normalised_value": prop.normalised_value,
                        "measurement_basis": prop.measurement_basis,
                        "source_text": prop.raw_value,
                        "page_number": None,
                        "table_identifier": None,
                        "confidence": 0.8
                        if prop.extraction_status is ExtractionStatus.EXTRACTED
                        else 0.5,
                    }
                )
            material_reads.append(
                {
                    "name": material.material_name,
                    "canonical_name": material.canonical_name,
                    "category_candidate": material.material_category_candidate,
                    "source_text": material.material_name,
                    "page_number": None,
                    "confidence": 0.8
                    if material.extraction_status is ExtractionStatus.EXTRACTED
                    else 0.5,
                    "properties": property_reads,
                }
            )

        measurements: list[dict[str, Any]] = []
        for m in material_reads:
            for p in m["properties"]:
                measurements.append(
                    {
                        "property_name": p["property_name"],
                        "canonical_property": p["canonical_property"],
                        "raw_value": p["raw_value"],
                        "numeric_value": p["numeric_value"],
                        "raw_unit": p["raw_unit"],
                        "canonical_unit": p["canonical_unit"],
                        "normalised_value": p["normalised_value"],
                        "measurement_basis": p["measurement_basis"],
                        "source_text": p["source_text"],
                        "page_number": p["page_number"],
                        "table_identifier": p["table_identifier"],
                        "confidence": p["confidence"],
                    }
                )

        return {
            "id": str(result.id),
            "organisation_id": str(result.organisation_id),
            "document_id": str(result.document_id),
            "job_id": str(result.job_id) if result.job_id else None,
            "extractor_version": result.extractor_version,
            "extraction_version": result.extraction_version,
            "status": result.status.value,
            "started_at": result.started_at,
            "completed_at": result.completed_at,
            "duration_ms": result.duration_ms,
            "summary": result.summary or {},
            "materials": material_reads,
            "measurements": measurements,
            "pages": [],
            "tables": [],
            "full_text": result.summary.get("full_text", ""),
            "has_scanned_pages": result.summary.get("has_scanned_pages", False),
            "warnings": result.summary.get("warnings", []),
            "errors": (result.error_information or {}).get("errors", []),
            "created_at": result.created_at,
        }

    def list_results_for_document(
        self,
        actor: User,
        document_id: UUID,
        *,
        page: int,
        page_size: int,
    ):
        document = self._documents.get_for_organisation(
            actor.organisation_id, document_id
        )
        if document is None:
            raise NotFoundError("document_not_found", "Document not found.")
        return self._results.list_for_document(
            actor.organisation_id, document_id, page=page, page_size=page_size
        )

    def get_evidence(self, actor: User, evidence_id: UUID) -> EvidenceRecord:
        evidence = self._results.get_evidence_for_organisation(
            actor.organisation_id, evidence_id
        )
        if evidence is None:
            raise NotFoundError("evidence_not_found", "Evidence record not found.")
        return evidence

    def list_materials_for_result(self, actor: User, result_id: UUID):
        self.get_result(actor, result_id)
        return self._results.list_materials(actor.organisation_id, result_id)

    def list_properties_for_material(self, actor: User, material_id: UUID):
        material = self._session.get(ExtractedMaterial, material_id)
        if material is None or material.organisation_id != actor.organisation_id:
            raise NotFoundError("material_not_found", "Material not found.")
        return self._results.list_properties(actor.organisation_id, material_id)


__all__ = ["ExtractionService"]
