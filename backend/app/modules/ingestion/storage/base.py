"""Base storage module for ingestion documents.

Defines the base storage interfaces and error types used by ingestion processors.
"""

from __future__ import annotations

from enum import Enum
from typing import Any


class StorageError(Enum):
    """Errors that can occur during storage operations."""

    NOT_FOUND = "storage_object_not_found"
    ACCESS_DENIED = "storage_access_denied"
    WRITE_ERROR = "storage_write_error"
    READ_ERROR = "storage_read_error"


class StorageObjectNotFound(Exception):
    """Raised when a stored object is not found."""


class StoredObject:
    """Represents a stored object with metadata.

    ``storage_key`` is the organisation-scoped key used to address the object,
    ``size_bytes`` is the byte length of the stored content, and
    ``sha256_checksum`` is the streaming SHA-256 digest of the content.
    """

    def __init__(
        self,
        id: str,
        filename: str,
        size: int,
        content_type: str | None = None,
        metadata: dict[str, Any] | None = None,
        storage_key: str | None = None,
        size_bytes: int | None = None,
        sha256_checksum: str | None = None,
    ) -> None:
        self.id = id
        self.filename = filename
        self.size = size
        self.size_bytes = size_bytes if size_bytes is not None else size
        self.storage_key = storage_key
        self.sha256_checksum = sha256_checksum
        self.content_type = content_type
        self.metadata = metadata or {}


class DocumentStorage:
    """Base interface for document storage implementations."""

    def save(self, object: StoredObject) -> str:
        """Save a document and return its storage path.

        Args:
            object: The stored object to persist.

        Returns:
            The storage path where the object was saved.
        """
        raise NotImplementedError

    def read(self, object_id: str) -> bytes:
        """Read a document by its storage ID.

        Args:
            object_id: The identifier of the stored object.

        Returns:
            The document content as bytes.
        """
        raise NotImplementedError

    def delete(self, object_id: str) -> None:
        """Delete a document by its storage ID.

        Args:
            object_id: The identifier of the stored object to delete.
        """
        raise NotImplementedError

    def exists(self, object_id: str) -> bool:
        """Check if a document exists in storage.

        Args:
            object_id: The identifier of the stored object.

        Returns:
            True if the object exists, False otherwise.
        """
        raise NotImplementedError

    def list(self, prefix: str | None = None) -> list[StoredObject]:
        """List stored objects, optionally filtered by prefix.

        Args:
            prefix: Optional prefix to filter filenames.

        Returns:
            A list of StoredObject instances.
        """
        raise NotImplementedError
