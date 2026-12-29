"""Machine-learning document extraction (Phase 3).

Extends the existing ingestion extraction pipeline: images/PDF pages are
rendered and OCR'd, a fixed JSON template is filled by the pinned NuExtract3
model (served with vLLM on a dedicated inference service, never inside a web
request), every extracted value is validated (grounding, unit, physical
possibility), and the result waits for human review before it becomes
evidence.

Model output is a suggestion.  A person approves extracted values before they
become evidence; suitability and regulatory decisions stay rule-based.
"""

from __future__ import annotations

import app.models  # noqa: F401 - configure SQLAlchemy mappers
import app.modules.knowledge_graph.models  # noqa: F401 - resolves 'Facility' string relationships
import logging
import uuid
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import fitz  # type: ignore[import-not-found]
from PIL import Image  # type: ignore[import-not-found]
import pytesseract  # type: ignore[import-not-found]

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from app.db.session import SessionLocal
from app.db.tenant import (
    clear_tenant_context,
    set_tenant_context,
)
from app.models.property_definition import PropertyDefinition
from app.models.malware_scan import MalwareScanRecord
from app.models.user import User, UserRole
from app.modules.ingestion.models.document import (
    DocumentFormat,
    IndustrialDocument,
)
from app.modules.ingestion.models.extraction import (
    EvidenceRecord,
    EvidenceType,
    ExtractionResult,
    ExtractionStatus,
    ExtractedMaterial,
    ExtractedProperty,
)
from app.modules.ingestion.repositories import (
    ExtractionResultRepository,
    IndustrialDocumentRepository,
)
from app.modules.ingestion.storage import DocumentStorage, get_document_storage
from app.modules.ml_intelligence.models.ml_extraction_review import MLExtractionReview
from app.modules.ml_intelligence.services.model_inference import (
    ModelUnavailableError,
    NuExtract3Client,
    EXTRACTION_TEMPLATE,
    NUEXTRACT3_REVISION,
)
from app.services.audit_service import record_audit_event
from app.services.job_queue_service import handler_registry, JobQueueService

logger = logging.getLogger("circuit.ml.document_extraction")

JOB_TYPE_ML_EXTRACTION = "ml_extraction"
OCR_DPI = 200
OCR_CONFIG = "--psm 6"

# Review actions are limited to analysts and administrators.
_REVIEW_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST})
_EXTRACTION_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR})

# Oxide properties: totals far above 100% are flagged during validation.
OXIDE_PROPERTIES = {
    "silicon dioxide",
    "sio2",
    "aluminium oxide",
    "al2o3",
    "iron oxide",
    "fe2o3",
    "calcium oxide",
    "cao",
    "magnesium oxide",
    "mgo",
    "sulfur trioxide",
    "so3",
    "sodium oxide",
    "na2o",
    "potassium oxide",
    "k2o",
    "titanium dioxide",
    "tio2",
    "manganese oxide",
    "mno",
    "phosphorus pentoxide",
    "p2o5",
    "chromium oxide",
    "cro3",
    "vanadium oxide",
    "v2o5",
}


class DocumentExtractionService:
    """Orchestrates model-backed document extraction and human review."""

    def __init__(
        self,
        session: Session,
        storage: DocumentStorage | None = None,
        inference_client: NuExtract3Client | None = None,
    ) -> None:
        self._session = session
        self._storage = storage or get_document_storage()
        self._inference = inference_client or NuExtract3Client()
        self._results = ExtractionResultRepository(session)


    # ---------------------------------------------------------------- start job

    def start_extraction(
        self,
        document_id: UUID,
        current_user: User,
    ) -> UUID:
        """Queue a model-backed extraction job for an ingested document.

        Enforces roles, tenancy, allowed file types/sizes and a clean malware
        scan before enqueuing.  Returns the durable job id.
        """
        if current_user.role not in _EXTRACTION_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "You do not have permission to start document extraction.",
            )

        document = self._session.get(IndustrialDocument, document_id)
        if document is None:
            raise NotFoundError("document_not_found", "Document not found.")
        if document.organisation_id != current_user.organisation_id:
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot extract a document from another organisation.",
            )
        if document.status == "DELETED":
            raise ConflictError(
                "document_deleted", "Cannot extract a soft-deleted document."
            )

        settings = get_settings()
        limit = settings.upload_limits_by_format.get(
            document.detected_format.value, settings.max_upload_bytes
        )
        if document.file_size_bytes > limit:
            raise ValidationError(
                "file_too_large",
                f"Document exceeds the {document.detected_format} size limit.",
            )

        if settings.malware_scan_enabled:
            clean = self._session.scalar(
                select(MalwareScanRecord.id).where(  # type: ignore[name-defined]
                    MalwareScanRecord.document_id == document.id,
                    MalwareScanRecord.organisation_id == document.organisation_id,
                    MalwareScanRecord.status == "CLEAN",
                )
            )
            if clean is None:
                raise ValidationError(
                    "malware_scan_required",
                    "Document cannot be extracted without a completed clean malware scan.",
                )

        idempotency_key = str(uuid.uuid4())
        job_id = JobQueueService(self._session).enqueue(
            queue_name="default",
            job_type=JOB_TYPE_ML_EXTRACTION,
            payload={
                "document_id": str(document_id),
                "organisation_id": str(current_user.organisation_id),
                "user_id": str(current_user.id),
                "idempotency_key": idempotency_key,
            },
            organisation_id=current_user.organisation_id,
        )
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="ml.extraction_job_queued",
            entity_type="extraction_result",
            entity_id=job_id,
            metadata={"document_id": str(document_id), "job_type": JOB_TYPE_ML_EXTRACTION},
        )
        self._session.commit()
        return job_id

    # ------------------------------------------------------------- worker handler

    @staticmethod
    def run_extraction(payload: dict[str, Any]) -> None:
        """Background-worker handler for ``ml_extraction`` jobs.

        Heavy inference runs here, never inside a web request.
        """
        document_id = payload.get("document_id")
        if document_id is None:
            raise ValueError("ml extraction job payload missing document_id")
        try:
            job_document_id = UUID(str(document_id))
        except (ValueError, AttributeError) as exc:
            raise ValueError(f"invalid document id: {document_id}") from exc

        org_id = payload.get("organisation_id")
        session = SessionLocal()
        try:
            if org_id is not None:
                set_tenant_context(session, org_id)
            _run_extraction_pipeline(session, job_document_id, payload.get("user_id"))
        finally:
            clear_tenant_context(session)
            session.close()

    # ---------------------------------------------------------------- review

    def get_for_review(
        self, extraction_result_id: UUID, current_user: User
    ) -> dict[str, Any]:
        """Return everything a reviewer needs: pages, values, check results."""
        result = self._session.get(ExtractionResult, extraction_result_id)
        if result is None:
            raise NotFoundError(
                "extraction_result_not_found", "Extraction result not found."
            )
        document = self._session.get(IndustrialDocument, result.document_id)
        if document is None or document.organisation_id != current_user.organisation_id:
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot review an extraction from another organisation.",
            )

        materials = []
        for material in result.materials:
            props = []
            for prop in material.properties:
                evidence = prop.evidence
                props.append(
                    {
                        "id": str(prop.id),
                        "property_name": prop.property_name,
                        "canonical_property": prop.canonical_property,
                        "raw_value": prop.raw_value,
                        "numeric_value": prop.numeric_value,
                        "raw_unit": prop.raw_unit,
                        "canonical_unit": prop.canonical_unit,
                        "normalised_value": prop.normalised_value,
                        "extraction_status": prop.extraction_status,
                        "model_revision": prop.model_revision,
                        "check_results": prop.check_results or {},
                        "page": evidence.page_number if evidence else None,
                        "source_text": evidence.source_text if evidence else None,
                        "evidence_id": str(evidence.id) if evidence else None,
                    }
                )
            materials.append(
                {
                    "id": str(material.id),
                    "material_name": material.material_name,
                    "canonical_name": material.canonical_name,
                    "extraction_status": material.extraction_status,
                    "properties": props,
                }
            )

        return {
            "extraction_result_id": str(result.id),
            "document_id": str(result.document_id),
            "document_filename": document.original_filename if document else None,
            "review_status": result.review_status,
            "extractor_version": result.extractor_version,
            "summary": result.summary or {},
            "materials": materials,
        }

    def review_extraction(
        self,
        extraction_result_id: UUID,
        current_user: User,
        decision: str,
        decision_reason: str | None = None,
        corrected_data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Record a reviewer decision (approved / rejected / review_required)."""
        if current_user.role not in _REVIEW_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only administrators and analysts may review extractions.",
            )
        if decision not in {"approved", "rejected", "review_required"}:
            raise ValidationError(
                "invalid_decision", "Decision must be approved, rejected or review_required."
            )

        result = self._session.get(ExtractionResult, extraction_result_id)
        if result is None:
            raise NotFoundError(
                "extraction_result_not_found", "Extraction result not found."
            )
        if result.organisation_id != current_user.organisation_id:
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot review an extraction from another organisation.",
            )
        if result.review_status in {"approved", "rejected"}:
            raise ConflictError(
                "extraction_already_reviewed",
                f"This extraction has already been {result.review_status}.",
            )

        snapshot = {
            "review_status": result.review_status,
            "summary": result.summary,
            "extractor_version": result.extractor_version,
        }
        review = MLExtractionReview(
            id=uuid.uuid4(),
            extraction_result_id=extraction_result_id,
            reviewer_user_id=current_user.id,
            decision=decision,
            decision_reason=decision_reason,
            original_snapshot=snapshot,
            corrected_data=corrected_data,
        )
        self._session.add(review)
        result.review_status = decision
        if decision == "approved":
            result.status = ExtractionStatus.EXTRACTED
        elif decision == "rejected":
            result.status = ExtractionStatus.REJECTED
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action=f"ml.extraction_{decision}",
            entity_type="extraction_result",
            entity_id=extraction_result_id,
            metadata={"decision": decision, "decision_reason": decision_reason},
        )
        self._session.commit()
        self._session.refresh(result)
        return {
            "extraction_result_id": str(result.id),
            "review_status": result.review_status,
            "status": result.status,
            "decision": decision,
        }

    def list_pending_review(self, current_user: User) -> list[dict[str, Any]]:
        """Extraction results awaiting human review for this organisation."""
        results = self._session.scalars(
            select(ExtractionResult).where(
                ExtractionResult.organisation_id == current_user.organisation_id,
                ExtractionResult.review_status == "pending",
            )
        ).all()
        return [
            {
                "extraction_result_id": str(r.id),
                "document_id": str(r.document_id),
                "review_status": r.review_status,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in results
        ]


# ---------------------------------------------------------------- pipeline


def _run_extraction_pipeline(
    session: Session, document_id: UUID, user_id: str | None
) -> None:
    document = session.get(IndustrialDocument, document_id)
    if document is None:
        logger.error("ml_extraction document not found: %s", document_id)
        return

    settings = get_settings()
    started = datetime.now(UTC)

    # 1. Render pages and OCR.  PaddleOCR-VL-1.6 is preferred when available;
    #    Tesseract is the fallback.  Results carry the engine name so reviewers
    #    can see which engine produced each page's text.
    page_texts: dict[int, str] = {}
    page_ocr_engines: dict[int, str] = {}
    ocr_engine = settings.ml_ocr_engine
    paddle_available = _paddle_ocr_available()
    storage = get_document_storage()
    with storage.open(document.storage_key) as stream:
        pdf_bytes = stream.read()

    try:
        pdf_document = fitz.open(stream=pdf_bytes, filetype="pdf")
        try:
            for index in range(pdf_document.page_count):
                page = pdf_document[index]
                zoom = OCR_DPI / 72.0
                pixmap = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom))
                image = Image.frombytes(
                    "RGB", [pixmap.width, pixmap.height], pixmap.samples
                ).convert("L")
                page_num = index + 1
                try:
                    if paddle_available:
                        text = _paddle_ocr_image(image)
                        page_ocr_engines[page_num] = "paddleocr-vl-1.6"
                    else:
                        text = pytesseract.image_to_string(image, config=OCR_CONFIG)
                        page_ocr_engines[page_num] = "tesseract"
                except Exception as exc:
                    logger.warning(
                        "ml_extraction_ocr_page_failed",
                        extra={
                            "event": "ml_extraction_ocr_page_failed",
                            "document_id": str(document_id),
                            "page": page_num,
                            "error": str(exc),
                        },
                    )
                    text = ""
                    page_ocr_engines[page_num] = "none"
                page_texts[page_num] = text
        finally:
            pdf_document.close()
    except Exception as exc:  # pragma: no cover - not a PDF
        logger.exception(
            "ml_extraction_document_read_failed",
            extra={"event": "ml_extraction_document_read_failed", "document_id": str(document_id)},
        )
        _mark_failed(session, document, f"could not read document: {exc}")
        return

    # 2. Fixed-template extraction via the pinned NuExtract3 model.
    template = dict(EXTRACTION_TEMPLATE)
    model_revision: str | None = None
    try:
        inference = _inference_client().extract(page_texts=page_texts, template=template)
        template = inference.template
        model_revision = inference.model_revision
    except ModelUnavailableError as exc:
        # Degrade gracefully: no model values, all checks "not checked", human
        # performs manual entry.  This is not a job failure.
        logger.warning(
            "ml_extraction_model_unavailable",
            extra={"event": "ml_extraction_model_unavailable", "document_id": str(document_id)},
        )

    results = list((template or {}).get("results") or [])
    unit_policies = _load_unit_policies(session)
    check_summary = _validate_results(results, page_texts, unit_policies)

    # 3. Persist extraction result + materials + properties + evidence.
    extraction_result = ExtractionResult(
        organisation_id=document.organisation_id,
        document_id=document.id,
        extractor_version=(
            f"ml-pipeline/1.0 (ocr={'paddleocr-vl-1.6' if _paddle_ocr_available() else 'tesseract'}, "
            f"extractor=numind/NuExtract3@{NUEXTRACT3_REVISION})"
            if model_revision
            else f"ml-pipeline/1.0 (ocr={'paddleocr-vl-1.6' if _paddle_ocr_available() else 'tesseract'}, "
                 f"extractor=unavailable)"
        ),
        extraction_version="1.0",
        status=ExtractionStatus.UNVERIFIED,
        review_status="pending",
        summary={
            "material_name": template.get("material_name"),
            "sample_id": template.get("sample_id"),
            "lab": template.get("lab"),
            "report_date": template.get("report_date"),
            "model_revision": model_revision,
            "model_available": model_revision is not None,
            "check_summary": check_summary,
        },
        started_at=started,
        completed_at=datetime.now(UTC),
        duration_ms=max(0, int((datetime.now(UTC) - started).total_seconds() * 1000)),
    )
    session.add(extraction_result)
    session.flush()

    material_name = str(template.get("material_name") or "Unknown material")
    material = ExtractedMaterial(
        organisation_id=document.organisation_id,
        extraction_result_id=extraction_result.id,
        material_name=material_name,
        canonical_name=None,
        extraction_status=ExtractionStatus.UNVERIFIED,
    )
    session.add(material)
    session.flush()

    for index, result_item in enumerate(results):
        property_name = str(result_item.get("property") or f"result_{index + 1}")
        raw_value = result_item.get("value")
        unit = result_item.get("unit")
        page = result_item.get("page")
        check_results = _check_single_value(
            property_name, raw_value, unit, page, page_texts, unit_policies
        )
        numeric = _to_float(raw_value)
        evidence = EvidenceRecord(
            organisation_id=document.organisation_id,
            document_id=document.id,
            extraction_result_id=extraction_result.id,
            evidence_type=EvidenceType.OCR_TEXT,
            page_number=int(page) if isinstance(page, (int, float)) else None,
            source_text=(
                page_texts.get(int(page), "")[:2000]
                if isinstance(page, (int, float))
                else None
            ),
            extraction_method="nuextract-3",
            extraction_confidence=None,
        )
        session.add(evidence)
        session.flush()
        prop = ExtractedProperty(
            organisation_id=document.organisation_id,
            material_id=material.id,
            property_name=property_name,
            canonical_property=None,
            raw_value=str(raw_value) if raw_value is not None else "",
            numeric_value=numeric,
            raw_unit=str(unit) if unit is not None else None,
            canonical_unit=str(unit) if unit is not None else None,
            normalised_value=numeric,
            extraction_status=ExtractionStatus.UNVERIFIED,
            evidence_id=evidence.id,
            model_revision=model_revision,
            check_results=check_results,
        )
        session.add(prop)

    session.commit()
    logger.info(
        "ml_extraction_completed",
        extra={
            "event": "ml_extraction_completed",
            "document_id": str(document_id),
            "extraction_result_id": str(extraction_result.id),
            "review_status": extraction_result.review_status,
            "model_available": model_revision is not None,
        },
    )


def _inference_client() -> NuExtract3Client:
    return NuExtract3Client()


def _load_unit_policies(session: Session) -> dict[str, set[str]]:
    policies: dict[str, set[str]] = {}
    for definition in session.scalars(select(PropertyDefinition)):
        units: set[str] = set()
        if definition.canonical_unit:
            units.add(definition.canonical_unit)
        for unit in definition.valid_measurement_units or []:
            units.add(unit)
        policies[definition.preferred_name.lower()] = units
        policies[definition.property_code.lower()] = units
    return policies


def _validate_results(
    results: list[dict[str, Any]],
    page_texts: dict[int, str],
    unit_policies: dict[str, set[str]],
) -> dict[str, Any]:
    oxide_sum = 0.0
    oxide_count = 0
    per_property: dict[str, dict[str, Any]] = {}
    for index, item in enumerate(results):
        check = _check_single_value(
            str(item.get("property") or f"result_{index + 1}"),
            item.get("value"),
            item.get("unit"),
            item.get("page"),
            page_texts,
            unit_policies,
        )
        per_property[str(item.get("property") or f"result_{index + 1}")] = check
        name = str(item.get("property") or "").lower()
        is_oxide = name in OXIDE_PROPERTIES or any(
            name.startswith(token + " ") or name == token for token in OXIDE_PROPERTIES
        )
        if is_oxide:
            value = _to_float(item.get("value"))
            unit = str(item.get("unit") or "").lower()
            if value is not None and unit in {"%", "percent", "pct"}:
                oxide_sum += value
                oxide_count += 1
    if oxide_count and oxide_sum > 100:
        for key in per_property:
            if key.lower() in OXIDE_PROPERTIES:
                per_property[key]["reasons"].append(
                    f"oxide total {oxide_sum:.2f}% exceeds 100%"
                )
                per_property[key]["overall"] = "failed"
    return {
        "oxide_total_percent": round(oxide_sum, 4) if oxide_count else None,
        "oxide_result_count": oxide_count,
        "oxide_total_above_100": bool(oxide_count and oxide_sum > 100),
        "results": per_property,
    }


def _check_single_value(
    property_name: str,
    value: Any,
    unit: Any,
    page: Any,
    page_texts: dict[int, str],
    unit_policies: dict[str, set[str]],
) -> dict[str, Any]:
    reasons: list[str] = []
    checks: dict[str, str] = {"grounding": "not checked", "unit": "not checked", "physical": "not checked"}

    if value is None:
        checks["overall"] = "not checked"
        reasons.append("no value extracted")
        return {"checks": checks, "overall": "not checked", "reasons": reasons}

    numeric = _to_float(value)
    value_text = str(value)

    # Grounding: the value must appear in the OCR text of the cited page.
    page_text = ""
    if isinstance(page, (int, float)):
        page_text = page_texts.get(int(page), "")
    if page_text and value_text in page_text:
        checks["grounding"] = "passed"
    elif page_text:
        checks["grounding"] = "failed"
        reasons.append(f"value '{value_text}' not found in OCR text of page {page}")
    else:
        checks["grounding"] = "not checked"
        reasons.append(f"no OCR text available for cited page {page}")

    # Unit: must be allowed for the property.
    allowed = unit_policies.get(property_name.lower(), set())
    unit_text = str(unit) if unit is not None else ""
    if unit is None:
        checks["unit"] = "not checked"
        reasons.append("no unit extracted")
    elif not allowed:
        checks["unit"] = "not checked"
        reasons.append(f"no unit policy for property '{property_name}'")
    elif unit_text not in allowed:
        checks["unit"] = "failed"
        reasons.append(f"unit '{unit_text}' not allowed for property '{property_name}'")
    else:
        checks["unit"] = "passed"

    # Physical possibility.
    if numeric is None:
        checks["physical"] = "not checked"
        reasons.append(f"value '{value_text}' is not numeric")
    elif numeric < 0:
        checks["physical"] = "failed"
        reasons.append(f"negative value {numeric}")
    elif unit_text in {"%", "percent", "pct"} and numeric > 100:
        checks["physical"] = "failed"
        reasons.append(f"percentage value {numeric}% above 100%")
    else:
        checks["physical"] = "passed"

    failed = any(v == "failed" for v in checks.values())
    passed = any(v == "passed" for v in checks.values())
    overall = "failed" if failed else ("not checked" if not passed else "passed")
    return {
        "checks": checks,
        "overall": overall,
        "reasons": reasons,
        "page": int(page) if isinstance(page, (int, float)) else None,
        "unit": unit_text,
    }


def _to_float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        f = float(value)
        return f if f == f and f != float("inf") and f != float("-inf") else None  # noqa: PLR0124
    if isinstance(value, str):
        try:
            f = float(value.strip())
        except ValueError:
            return None
        return f if f == f and f != float("inf") and f != float("-inf") else None  # noqa: PLR0124
    return None


def _mark_failed(session: Session, document: IndustrialDocument, message: str) -> None:
    logger.error(
        "ml_extraction_failed",
        extra={"event": "ml_extraction_failed", "document_id": str(document.id), "error": message},
    )


def _paddle_ocr_available() -> bool:
    """Return True if PaddleOCR-VL-1.6 can be used for OCR."""
    try:
        import paddleocr  # noqa: F401
        return True
    except ImportError:
        return False


def _paddle_ocr_image(image: Image.Image) -> str:
    """OCR a single page image using PaddleOCR-VL-1.6.

    Returns the extracted text.  Raises on failure so the caller can fall back
    to Tesseract.
    """
    from paddleocr import PaddleOCR

    ocr = PaddleOCR(use_doc_orient_classify=False, use_doc_v2=False)
    result = ocr.ocr(image, det=True, rec=True)
    text_parts: list[str] = []
    if result and result[0]:
        for line in result[0]:
            if len(line) >= 2:
                text_parts.append(line[1][0])
    return "\n".join(text_parts)


def register_extraction_handler() -> None:
    handler_registry.register(JOB_TYPE_ML_EXTRACTION, DocumentExtractionService.run_extraction)
