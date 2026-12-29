from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Any, Literal
from urllib.parse import quote

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    Query,
    Response,
    UploadFile,
    status,
)
from fastapi.responses import StreamingResponse

from app.api.dependencies import CurrentUser, DbSession, require_roles
from app.core.exceptions import NotFoundError
from app.models.user import User, UserRole
from app.modules.ingestion.models.document import (
    DocumentFormat,
    DocumentStatus,
    ProcessingStatus,
)
from app.modules.ingestion.models.extraction import (
    ExtractionStatus,
    ExtractionVersion,
    JobStage,
    QualityFinding,
)
from app.modules.ingestion.models.job import IngestionJobStatus, IngestionJobType
from app.modules.ingestion.schemas.document import (
    DocumentUploadResponse,
    IngestionDocumentList,
    IngestionDocumentRead,
    IngestionDocumentUpdate,
)
from app.modules.ingestion.schemas.event import ProcessingEventRead
from app.modules.ingestion.schemas.evidence import EvidenceRecordRead
from app.modules.ingestion.schemas.extraction import (
    ExtractedMeasurementRead,
    ExtractionResultList,
    ExtractionResultRead,
    ExtractionResultSummary,
    ExtractionStartResponse,
    ExtractionVersionCompare,
    ExtractionVersionRead,
    JobCancelResponse,
    JobRetryResponse,
    JobStageList,
    JobStageRead,
    MaterialCandidateRead,
    QualityFindingList,
    QualityFindingRead,
)
from app.modules.ingestion.schemas.job import (
    IngestionJobList,
    IngestionJobRead,
)
from app.modules.ingestion.services import (
    ExtractionObservationBridge,
    ExtractionService,
    IngestionOrchestrator,
    IngestionService,
)
from app.services.job_queue_service import JobQueueService

router = APIRouter(prefix="/ingestion", tags=["ingestion"])

UploadUser = Annotated[
    User,
    Depends(require_roles(UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR)),
]


def _content_disposition(filename: str) -> str:
    fallback = "".join(
        character
        if 32 <= ord(character) < 127 and character not in {'"', "\\", ";"}
        else "_"
        for character in filename
    ).strip()
    if not fallback:
        fallback = "document"
    return f"attachment; filename=\"{fallback}\"; filename*=UTF-8''{quote(filename, safe='')}"


@router.post(
    "/documents",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload an industrial document (PDF, DOCX, XLSX or CSV)",
)
def upload_document(
    actor: UploadUser,
    session: DbSession,
    file: UploadFile = File(...),  # noqa: B008 - FastAPI requires the default factory
    document_category: Annotated[str | None, Form(max_length=100)] = None,
    description: Annotated[str | None, Form(max_length=2000)] = None,
    source_reference: Annotated[str | None, Form(max_length=255)] = None,
) -> DocumentUploadResponse:
    service = IngestionService(session)
    result = service.upload_document(
        actor,
        file,
        document_category=document_category,
        description=description,
        source_reference=source_reference,
    )
    # Enqueue a durable background job via the Redis-backed job queue
    # (Module A). PostgreSQL is the source of truth; the worker process
    # claims and executes it independently of this request.
    job_queue = JobQueueService(session)
    job_queue.enqueue(
        queue_name="ingestion",
        job_type="ingestion",
        payload={"job_id": str(result.job.id), "idempotency_key": str(result.job.id)},
        organisation_id=actor.organisation_id,
    )
    # The queued job row and Redis dispatch must be committed before the
    # request session closes; otherwise the durable job row is rolled back
    # while the Redis id is orphaned.
    session.commit()
    document = result.document
    return DocumentUploadResponse(
        document_id=document.id,
        filename=document.original_filename,
        detected_format=document.detected_format,
        size=document.file_size_bytes,
        checksum=document.sha256_checksum,
        upload_status=document.processing_status.value,
        processing_job_id=result.job.id,
        processing_status=document.processing_status,
    )


@router.get(
    "/documents",
    response_model=IngestionDocumentList,
    summary="List documents for the caller's organisation",
)
def list_documents(
    actor: CurrentUser,
    session: DbSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[str | None, Query(max_length=255)] = None,
    file_format: Annotated[DocumentFormat | None, Query(alias="format")] = None,
    status_filter: Annotated[DocumentStatus | None, Query(alias="status")] = None,
    processing_status: Annotated[ProcessingStatus | None, Query()] = None,
    date_from: Annotated[datetime | None, Query()] = None,
    date_to: Annotated[datetime | None, Query()] = None,
    sort_by: Annotated[
        Literal["created_at", "original_filename", "file_size_bytes", "updated_at"],
        Query(),
    ] = "created_at",
    sort_order: Annotated[Literal["asc", "desc"], Query()] = "desc",
) -> IngestionDocumentList:
    service = IngestionService(session)
    return service.list_documents(
        actor,
        page=page,
        page_size=page_size,
        search=search.strip() if search else None,
        file_format=file_format,
        status=status_filter,
        processing_status=processing_status,
        date_from=date_from,
        date_to=date_to,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get(
    "/documents/{document_id}",
    response_model=IngestionDocumentRead,
    summary="Return document metadata and processing status",
)
def get_document(
    document_id: uuid.UUID,
    actor: CurrentUser,
    session: DbSession,
) -> IngestionDocumentRead:
    return IngestionService(session).get_document(actor, document_id)


@router.get(
    "/documents/{document_id}/download",
    summary="Download the original document",
)
def download_document(
    document_id: uuid.UUID,
    actor: CurrentUser,
    session: DbSession,
) -> StreamingResponse:
    service = IngestionService(session)
    document, stream = service.open_download(actor, document_id)

    def iterator():
        try:
            while True:
                chunk = stream.read(64 * 1024)
                if not chunk:
                    break
                yield chunk
        finally:
            stream.close()

    return StreamingResponse(
        iterator(),
        media_type=document.mime_type,
        headers={
            "Content-Disposition": _content_disposition(document.original_filename),
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )


@router.post(
    "/documents/{document_id}/archive",
    response_model=IngestionDocumentRead,
    summary="Archive a document without deleting its stored original",
)
def archive_document(
    document_id: uuid.UUID,
    actor: UploadUser,
    session: DbSession,
) -> IngestionDocumentRead:
    return IngestionService(session).archive_document(actor, document_id)


@router.delete(
    "/documents/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Soft-delete a document while retaining the stored original",
)
def delete_document(
    document_id: uuid.UUID,
    actor: UploadUser,
    session: DbSession,
) -> Response:
    IngestionService(session).delete_document(actor, document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch(
    "/documents/{document_id}",
    response_model=IngestionDocumentRead,
    summary="Update document metadata (category, description, source reference)",
)
def update_document_metadata(
    document_id: uuid.UUID,
    actor: UploadUser,
    session: DbSession,
    update_data: IngestionDocumentUpdate,
) -> IngestionDocumentRead:
    return IngestionService(session).update_document(actor, document_id, update_data)


@router.get(
    "/documents/{document_id}/jobs",
    response_model=IngestionJobList,
    summary="List ingestion jobs for a document",
)
def list_document_jobs(
    document_id: uuid.UUID,
    actor: CurrentUser,
    session: DbSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    status_filter: Annotated[IngestionJobStatus | None, Query(alias="status")] = None,
) -> IngestionJobList:
    return IngestionService(session).list_document_jobs(
        actor,
        document_id,
        page=page,
        page_size=page_size,
        status=status_filter,
    )


@router.get(
    "/documents/{document_id}/events",
    response_model=list[ProcessingEventRead],
    summary="Return chronological processing events for a document",
)
def list_document_events(
    document_id: uuid.UUID,
    actor: CurrentUser,
    session: DbSession,
    limit: Annotated[int, Query(ge=1, le=500)] = 200,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[ProcessingEventRead]:
    return IngestionService(session).list_document_events(
        actor, document_id, limit=limit, offset=offset
    )


@router.get(
    "/jobs",
    response_model=IngestionJobList,
    summary="List ingestion jobs for the caller's organisation",
)
def list_jobs(
    actor: CurrentUser,
    session: DbSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    document_id: Annotated[uuid.UUID | None, Query()] = None,
    status_filter: Annotated[IngestionJobStatus | None, Query(alias="status")] = None,
    job_type: Annotated[IngestionJobType | None, Query()] = None,
) -> IngestionJobList:
    return IngestionService(session).list_jobs(
        actor,
        page=page,
        page_size=page_size,
        document_id=document_id,
        status=status_filter,
        job_type=job_type,
    )


@router.get(
    "/jobs/{job_id}",
    response_model=IngestionJobRead,
    summary="Return a single ingestion job",
)
def get_job(
    job_id: uuid.UUID,
    actor: CurrentUser,
    session: DbSession,
) -> IngestionJobRead:
    return IngestionService(session).get_job(actor, job_id)


@router.post(
    "/documents/{document_id}/extract",
    response_model=ExtractionStartResponse,
    summary="Start scientific extraction for an ingested document",
)
def extract_document(
    document_id: uuid.UUID,
    actor: UploadUser,
    session: DbSession,
    force_ocr: Annotated[bool, Query()] = False,
) -> ExtractionStartResponse:
    service = ExtractionService(session)
    result = service.extract_document(actor, document_id, force_ocr=force_ocr)
    return ExtractionStartResponse(
        extraction_result_id=result.id,
        job_id=None,
        status=result.status.value,
        message="Extraction completed.",
    )


@router.get(
    "/documents/{document_id}/extraction",
    response_model=ExtractionResultRead,
    summary="Return the latest extraction result for a document",
)
def get_extraction(
    document_id: uuid.UUID,
    actor: CurrentUser,
    session: DbSession,
) -> ExtractionResultRead:
    service = ExtractionService(session)
    result = service._results.latest_for_document(actor.organisation_id, document_id)
    if result is None:
        raise NotFoundError(
            "extraction_result_not_found", "No extraction result found."
        )
    detail = service.get_result_detail(actor, result.id)
    return detail


@router.get(
    "/documents/{document_id}/extraction/history",
    response_model=ExtractionResultList,
    summary="Return versioned extraction history for a document",
)
def get_extraction_history(
    document_id: uuid.UUID,
    actor: CurrentUser,
    session: DbSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ExtractionResultList:
    service = ExtractionService(session)
    items, total = service.list_results_for_document(
        actor, document_id, page=page, page_size=page_size
    )
    return ExtractionResultList(
        items=[ExtractionResultSummary.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if total else 0,
    )


@router.get(
    "/documents/{document_id}/materials",
    response_model=list[MaterialCandidateRead],
    summary="Return extracted material candidates for a document",
)
def get_materials(
    document_id: uuid.UUID,
    actor: CurrentUser,
    session: DbSession,
) -> list[MaterialCandidateRead]:
    service = ExtractionService(session)
    result = service._results.latest_for_document(actor.organisation_id, document_id)
    if result is None:
        raise NotFoundError(
            "extraction_result_not_found", "No extraction result found."
        )
    materials = service.list_materials_for_result(actor, result.id)
    return [
        MaterialCandidateRead(
            name=m.material_name,
            canonical_name=m.canonical_name,
            category_candidate=m.material_category_candidate,
            source_text=m.material_name,
            page_number=None,
            confidence=0.8
            if m.extraction_status is ExtractionStatus.EXTRACTED
            else 0.5,
        )
        for m in materials
    ]


@router.get(
    "/documents/{document_id}/properties",
    response_model=list[ExtractedMeasurementRead],
    summary="Return extracted properties for a document",
)
def get_properties(
    document_id: uuid.UUID,
    actor: CurrentUser,
    session: DbSession,
) -> list[ExtractedMeasurementRead]:
    service = ExtractionService(session)
    result = service._results.latest_for_document(actor.organisation_id, document_id)
    if result is None:
        raise NotFoundError(
            "extraction_result_not_found", "No extraction result found."
        )
    materials = service.list_materials_for_result(actor, result.id)
    measurements: list[ExtractedMeasurementRead] = []
    for material in materials:
        properties = service.list_properties_for_material(actor, material.id)
        for prop in properties:
            measurements.append(
                ExtractedMeasurementRead(
                    property_name=prop.property_name,
                    canonical_property=prop.canonical_property,
                    raw_value=prop.raw_value,
                    numeric_value=prop.numeric_value,
                    raw_unit=prop.raw_unit,
                    canonical_unit=prop.canonical_unit,
                    normalised_value=prop.normalised_value,
                    measurement_basis=prop.measurement_basis,
                    source_text=prop.raw_value,
                    page_number=None,
                    table_identifier=None,
                    confidence=0.8
                    if prop.extraction_status is ExtractionStatus.EXTRACTED
                    else 0.5,
                )
            )
    return measurements


@router.post(
    "/documents/{document_id}/materialize",
    summary="Promote an extraction result into a material profile + observations.",
)
def materialize_extraction(
    document_id: uuid.UUID,
    actor: UploadUser,
    session: DbSession,
    promote_all: bool = False,
    profile_name: str | None = None,
    profile_type: str = "ORGANISATION",
) -> dict[str, Any]:
    """Materialize the latest extraction result for a document.

    Promotes extracted candidates into :class:`MaterialPropertyObservation`
    rows in ``PENDING_REVIEW`` status, linked to immutable evidence records,
    under a new (or existing) organisation material profile.  No observation
    becomes ``VERIFIED`` until a human reviews it through the observation
    review endpoint.
    """
    service = ExtractionService(session)
    result = service._results.latest_for_document(actor.organisation_id, document_id)
    if result is None:
        raise NotFoundError(
            "extraction_result_not_found", "No extraction result found."
        )
    bridge = ExtractionObservationBridge(session, actor=actor)
    return bridge.materialize_extraction(
        result.id,
        profile_name=profile_name,
        profile_type=profile_type,
        promote_all=promote_all,
    )


@router.get(
    "/evidence",
    summary="List persisted evidence records for the caller's organisation",
)
def list_evidence_records(
    actor: CurrentUser,
    session: DbSession,
    document_id: uuid.UUID | None = Query(default=None),
    review_status: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    """Return traceable evidence records joined with document, property, and observation review state."""
    from sqlalchemy import func, select

    from app.models.material_property_observation import MaterialPropertyObservation
    from app.modules.ingestion.models.document import IndustrialDocument
    from app.modules.ingestion.models.extraction import (
        EvidenceRecord,
        ExtractedMaterial,
        ExtractedProperty,
    )

    stmt = (
        select(
            EvidenceRecord,
            IndustrialDocument.original_filename,
            ExtractedProperty.property_name,
            ExtractedProperty.raw_value,
            ExtractedProperty.raw_unit,
            ExtractedProperty.canonical_property,
            ExtractedMaterial.material_name,
            MaterialPropertyObservation.id.label("observation_id"),
            MaterialPropertyObservation.observation_status.label("observation_status"),
            MaterialPropertyObservation.material_profile_id.label("profile_id"),
        )
        .join(
            IndustrialDocument,
            IndustrialDocument.id == EvidenceRecord.document_id,
        )
        .outerjoin(
            ExtractedProperty,
            ExtractedProperty.evidence_id == EvidenceRecord.id,
        )
        .outerjoin(
            ExtractedMaterial,
            ExtractedMaterial.id == ExtractedProperty.material_id,
        )
        .outerjoin(
            MaterialPropertyObservation,
            MaterialPropertyObservation.evidence_record_id == EvidenceRecord.id,
        )
        .where(EvidenceRecord.organisation_id == actor.organisation_id)
    )
    if document_id is not None:
        stmt = stmt.where(EvidenceRecord.document_id == document_id)
    if review_status:
        stmt = stmt.where(
            MaterialPropertyObservation.observation_status == review_status
        )
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            EvidenceRecord.source_text.ilike(pattern)
            | IndustrialDocument.original_filename.ilike(pattern)
            | ExtractedProperty.property_name.ilike(pattern)
            | ExtractedMaterial.material_name.ilike(pattern)
        )

    total = (
        session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    )
    rows = session.execute(
        stmt.order_by(EvidenceRecord.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    items = []
    for (
        ev,
        filename,
        prop_name,
        raw_val,
        raw_unit,
        canonical_prop,
        mat_name,
        obs_id,
        obs_status,
        profile_id,
    ) in rows:
        items.append(
            {
                "id": str(ev.id),
                "document_id": str(ev.document_id),
                "document_filename": filename,
                "extraction_result_id": str(ev.extraction_result_id),
                "evidence_type": ev.evidence_type.value
                if hasattr(ev.evidence_type, "value")
                else str(ev.evidence_type),
                "page_number": ev.page_number,
                "table_identifier": ev.table_identifier,
                "source_text": ev.source_text,
                "extraction_method": ev.extraction_method,
                "extraction_confidence": ev.extraction_confidence,
                "material_name": mat_name,
                "property_name": prop_name,
                "canonical_property": canonical_prop,
                "raw_value": raw_val,
                "raw_unit": raw_unit,
                "observation_id": str(obs_id) if obs_id else None,
                "observation_status": obs_status,
                "profile_id": str(profile_id) if profile_id else None,
                "created_at": ev.created_at.isoformat() if ev.created_at else None,
            }
        )

    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get(
    "/documents/{document_id}/evidence/{evidence_id}",
    response_model=EvidenceRecordRead,
    summary="Return a specific evidence record",
)
def get_evidence(
    document_id: uuid.UUID,
    evidence_id: uuid.UUID,
    actor: CurrentUser,
    session: DbSession,
) -> EvidenceRecordRead:
    service = ExtractionService(session)
    evidence = service.get_evidence(actor, evidence_id)
    return EvidenceRecordRead.model_validate(evidence)


@router.get(
    "/documents/{document_id}/stages",
    response_model=JobStageList,
    summary="Return processing stages for a document's latest job",
)
def get_document_stages(
    document_id: uuid.UUID,
    actor: CurrentUser,
    session: DbSession,
) -> JobStageList:
    service = IngestionOrchestrator(session)
    jobs, _ = service._jobs.list_for_organisation(
        organisation_id=actor.organisation_id,
        document_id=document_id,
        page=1,
        page_size=1,
    )
    if not jobs:
        raise NotFoundError("job_not_found", "Job not found.")
    stages = (
        service._session.query(JobStage)
        .filter(JobStage.job_id == jobs[0].id)
        .order_by(JobStage.created_at)
        .all()
    )
    return JobStageList(
        items=[JobStageRead.model_validate(s) for s in stages],
        total=len(stages),
    )


@router.get(
    "/jobs/{job_id}/stages",
    response_model=JobStageList,
    summary="Return processing stages for a job",
)
def get_job_stages(
    job_id: uuid.UUID,
    actor: CurrentUser,
    session: DbSession,
) -> JobStageList:
    service = IngestionOrchestrator(session)
    job = service._jobs.get_for_organisation(actor.organisation_id, job_id)
    if job is None:
        raise NotFoundError("job_not_found", "Job not found.")
    stages = (
        service._session.query(JobStage)
        .filter(JobStage.job_id == job.id)
        .order_by(JobStage.created_at)
        .all()
    )
    return JobStageList(
        items=[JobStageRead.model_validate(s) for s in stages],
        total=len(stages),
    )


@router.post(
    "/jobs/{job_id}/retry",
    response_model=JobRetryResponse,
    summary="Retry a failed or partial ingestion job",
)
def retry_job(
    job_id: uuid.UUID,
    actor: CurrentUser,
    session: DbSession,
) -> JobRetryResponse:
    service = IngestionOrchestrator(session)
    job = service.retry_job(actor, job_id)
    return JobRetryResponse(
        job_id=job.id,
        status=job.status.value,
        message="Job retried.",
    )


@router.post(
    "/jobs/{job_id}/cancel",
    response_model=JobCancelResponse,
    summary="Cancel a running or queued ingestion job",
)
def cancel_job(
    job_id: uuid.UUID,
    actor: CurrentUser,
    session: DbSession,
) -> JobCancelResponse:
    service = IngestionOrchestrator(session)
    job = service.cancel_job(actor, job_id)
    return JobCancelResponse(
        job_id=job.id,
        status=job.status.value,
        message="Job cancelled.",
    )


@router.post(
    "/documents/{document_id}/reprocess",
    response_model=JobRetryResponse,
    summary="Request reprocessing of a document",
)
def reprocess_document(
    document_id: uuid.UUID,
    actor: UploadUser,
    session: DbSession,
) -> JobRetryResponse:
    service = IngestionOrchestrator(session)
    job = service.create_extraction_job(actor, document_id)
    service.run_job(job.id)
    return JobRetryResponse(
        job_id=job.id,
        status=job.status.value,
        message="Reprocessing started.",
    )


@router.get(
    "/documents/{document_id}/extraction/compare",
    response_model=ExtractionVersionCompare,
    summary="Compare two extraction versions",
)
def compare_extraction_versions(
    document_id: uuid.UUID,
    actor: CurrentUser,
    session: DbSession,
    from_version: uuid.UUID = Query(alias="from"),  # noqa: B008
    to_version: uuid.UUID = Query(alias="to"),  # noqa: B008
) -> ExtractionVersionCompare:
    service = IngestionOrchestrator(session)
    v_from = (
        service._session.query(ExtractionVersion)
        .filter(
            ExtractionVersion.id == from_version,
            ExtractionVersion.document_id == document_id,
        )
        .first()
    )
    v_to = (
        service._session.query(ExtractionVersion)
        .filter(
            ExtractionVersion.id == to_version,
            ExtractionVersion.document_id == document_id,
        )
        .first()
    )
    if v_from is None or v_to is None:
        raise NotFoundError(
            "extraction_version_not_found", "One or both extraction versions not found."
        )

    from_materials = {m.material_name for m in v_from.extraction_result.materials}
    to_materials = {m.material_name for m in v_to.extraction_result.materials}
    from_props = {
        (m.material_name, p.property_name)
        for m in v_from.extraction_result.materials
        for p in m.properties
    }
    to_props = {
        (m.material_name, p.property_name)
        for m in v_to.extraction_result.materials
        for p in m.properties
    }

    return ExtractionVersionCompare(
        from_version=ExtractionVersionRead.model_validate(v_from),
        to_version=ExtractionVersionRead.model_validate(v_to),
        materials_added=list(to_materials - from_materials),
        materials_removed=list(from_materials - to_materials),
        properties_added=list(to_props - from_props),
        properties_removed=list(from_props - to_props),
        properties_changed=[
            {
                "material": k[0],
                "property": k[1],
            }
            for k in (from_props & to_props)
        ],
    )


@router.get(
    "/documents/{document_id}/quality-findings",
    response_model=QualityFindingList,
    summary="Return quality findings for a document's latest extraction",
)
def get_quality_findings(
    document_id: uuid.UUID,
    actor: CurrentUser,
    session: DbSession,
) -> QualityFindingList:
    service = IngestionOrchestrator(session)
    result = service._results.latest_for_document(actor.organisation_id, document_id)
    if result is None:
        raise NotFoundError(
            "extraction_result_not_found", "No extraction result found."
        )
    findings = (
        service._session.query(QualityFinding)
        .filter(QualityFinding.extraction_result_id == result.id)
        .all()
    )
    return QualityFindingList(
        items=[QualityFindingRead.model_validate(f) for f in findings],
        total=len(findings),
    )
