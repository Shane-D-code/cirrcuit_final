from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.ingestion.models.document import IndustrialDocument
from app.modules.ingestion.models.job import IngestionJob
from app.modules.ingestion.processors.errors import ProcessingError
from app.modules.ingestion.storage.base import (
    DocumentStorage,
    StorageError,
    StorageObjectNotFound,
    StoredObject,
)
from app.modules.ingestion.validators.file_validator import FORMAT_MIME_TYPES

EXPECTED_EXTENSIONS = {
    "PDF": ".pdf",
    "DOCX": ".docx",
    "XLSX": ".xlsx",
    "CSV": ".csv",
}


class BasicIngestionProcessor:
    """Prompt 01 processor: verifies stored bytes only. No scientific extraction happens here."""

    def __init__(self, session: Session, storage: DocumentStorage) -> None:
        self._session = session
        self._storage = storage

    def verify_storage(
        self, job: IngestionJob, document: IndustrialDocument
    ) -> StoredObject:
        del job
        try:
            if not self._storage.exists(document.storage_key):
                raise ProcessingError(
                    "stored_file_missing",
                    "The stored original document could not be found.",
                    stage="VERIFY_STORAGE",
                    retryable=False,
                )
            metadata = self._storage.get_metadata(document.storage_key)
        except StorageObjectNotFound as exc:
            raise ProcessingError(
                "stored_file_missing",
                "The stored original document could not be found.",
                stage="VERIFY_STORAGE",
                retryable=False,
            ) from exc
        except OSError as exc:
            raise ProcessingError(
                "storage_io_error",
                "The stored original document could not be read.",
                stage="VERIFY_STORAGE",
                retryable=True,
            ) from exc
        except StorageError as exc:
            raise ProcessingError(
                "storage_error",
                "The stored original document could not be verified.",
                stage="VERIFY_STORAGE",
                retryable=False,
            ) from exc

        if metadata.size_bytes != document.file_size_bytes:
            raise ProcessingError(
                "stored_size_mismatch",
                "The stored document size does not match the registered metadata.",
                stage="VERIFY_STORAGE",
                retryable=False,
            )
        if metadata.sha256_checksum != document.sha256_checksum:
            raise ProcessingError(
                "checksum_mismatch",
                "The stored document checksum does not match the registered checksum.",
                stage="VERIFY_STORAGE",
                retryable=False,
            )
        return metadata

    def verify_metadata(
        self, job: IngestionJob, document: IndustrialDocument, metadata: StoredObject
    ) -> None:
        del job, metadata
        expected_mime = FORMAT_MIME_TYPES.get(document.detected_format)
        expected_extension = EXPECTED_EXTENSIONS.get(document.detected_format.value)
        if (
            expected_mime is None
            or expected_extension is None
            or document.mime_type != expected_mime
            or document.file_extension != expected_extension
        ):
            raise ProcessingError(
                "metadata_inconsistent",
                "The document format metadata is inconsistent.",
                stage="VERIFY_METADATA",
                retryable=False,
            )
        if document.file_size_bytes <= 0 or len(document.sha256_checksum) != 64:
            raise ProcessingError(
                "metadata_inconsistent",
                "The document metadata is invalid.",
                stage="VERIFY_METADATA",
                retryable=False,
            )

    def register_success(self, job: IngestionJob, document: IndustrialDocument) -> None:
        del job
        from app.modules.ingestion.models.document import ProcessingStatus

        document.processing_status = ProcessingStatus.COMPLETED
