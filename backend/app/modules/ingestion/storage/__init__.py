"""Storage module for ingestion documents.

Documents are stored on the local filesystem outside the frontend public tree,
addressed only by organisation-scoped UUID keys. Writes are atomic
(temp file + rename) and every stored stream is checksummed with SHA-256.
"""

from app.modules.ingestion.storage.base import (
    DocumentStorage,
    StorageObjectNotFound,
    StoredObject,
)
from app.modules.ingestion.storage.local import (
    LocalDocumentStorage,
    StorageLimitExceeded,
    StoragePurgeNotAllowed,
)

__all__ = [
    "DocumentStorage",
    "LocalDocumentStorage",
    "StorageLimitExceeded",
    "StorageObjectNotFound",
    "StoragePurgeNotAllowed",
    "StoredObject",
    "get_document_storage",
]


def get_document_storage(path: str | None = None) -> LocalDocumentStorage:
    """Get or create a ``LocalDocumentStorage`` instance."""
    return LocalDocumentStorage(path=path)
