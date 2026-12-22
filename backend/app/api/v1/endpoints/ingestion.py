from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Literal
from urllib.parse import quote

from fastapi import (
    APIRouter,
    BackgroundTasks,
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
from app.models.user import User, UserRole
from app.modules.ingestion.models.document import (
    DocumentFormat,
    DocumentStatus,
    ProcessingStatus,
)
from app.modules.ingestion.models.job import IngestionJobStatus, IngestionJobType
from app.modules.ingestion.schemas.document import (
    DocumentUploadResponse,
    IngestionDocumentList,
    IngestionDocumentRead,
)
from app.modules.ingestion.schemas.event import ProcessingEventRead
from app.modules.ingestion.schemas.job import IngestionJobList, IngestionJobRead
from app.modules.ingestion.services import IngestionService
from app.modules.ingestion.workers.scheduler import BackgroundJobScheduler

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
    background_tasks: BackgroundTasks,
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
    BackgroundJobScheduler().schedule(background_tasks, result.job.id)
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
