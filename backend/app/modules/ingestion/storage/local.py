"""Local filesystem document storage implementation.

Documents are stored outside the frontend public tree, addressed only by
organisation-scoped UUID keys. Writes are atomic (temp file + rename) and
every stored byte stream is checksummed with SHA-256.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path
from typing import BinaryIO

from app.core.config import get_settings
from app.modules.ingestion.storage.base import (
    StorageObjectNotFound,
    StoredObject,
)


class StorageLimitExceeded(Exception):
    """Raised when a streamed upload exceeds the configured size limit."""


class StoragePurgeNotAllowed(Exception):
    """Raised when ``delete`` is called without an explicit ``purge=True``."""


class LocalDocumentStorage:
    """Local filesystem storage for ingestion documents.

    Storage root is taken from ``DOCUMENT_STORAGE_PATH`` (default
    ``<project_root>/storage/documents``). Objects are addressed by
    organisation-scoped keys of the form
    ``{organisation_id}/{document_id}/original`` and are never reachable
    through a static route.
    """

    def __init__(self, path: str | Path | None = None) -> None:
        settings = get_settings()
        if path is None:
            path = settings.document_storage_path
        self.root_path = Path(path).resolve()
        self.root_path.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ helpers
    def _resolve_key(self, key: str) -> Path:
        """Resolve a storage key to a filesystem path, rejecting traversal."""
        # Reject null bytes and absolute or escaping keys outright.
        if "\x00" in key:
            raise ValueError("Storage key must not contain null bytes.")
        candidate = (self.root_path / key).resolve()
        try:
            candidate.relative_to(self.root_path)
        except ValueError as exc:
            raise ValueError("Storage key escapes the storage root.") from exc
        return candidate

    def _key_for(self, organisation_id, document_id) -> str:
        return f"{organisation_id}/{document_id}/original"

    def build_storage_key(self, organisation_id, document_id) -> str:
        """Return the organisation-scoped storage key for a document."""
        return self._key_for(organisation_id, document_id)

    # ------------------------------------------------------------------ write
    def save(
        self,
        stream: BinaryIO,
        *,
        organisation_id,
        document_id,
        max_bytes: int,
        chunk_size: int = 1024 * 1024,
    ) -> StoredObject:
        """Stream ``stream`` into an atomic, checksummed stored object.

        The content is written to a temporary file inside the target
        directory and renamed into place only once the full stream has been
        read and verified against ``max_bytes``.
        """
        key = self._key_for(organisation_id, document_id)
        target = self._resolve_key(key)
        target.parent.mkdir(parents=True, exist_ok=True)

        digest = hashlib.sha256()
        size = 0
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                dir=target.parent,
                prefix=f".{document_id}-",
                suffix=".tmp",
                delete=False,
            ) as temp:
                temp_path = Path(temp.name)
                while True:
                    chunk = stream.read(chunk_size)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > max_bytes:
                        raise StorageLimitExceeded(
                            "The uploaded file exceeds the maximum allowed size."
                        )
                    digest.update(chunk)
                    temp.write(chunk)
                temp.flush()
                os.fsync(temp.fileno())
        except BaseException:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
            raise

        try:
            os.replace(temp_path, target)
            temp_path = None  # ownership transferred
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

        return StoredObject(
            id=str(document_id),
            filename=key,
            size=size,
            size_bytes=size,
            storage_key=key,
            sha256_checksum=digest.hexdigest(),
        )

    # ------------------------------------------------------------------ read
    def get_metadata(self, key: str) -> StoredObject:
        """Recompute metadata from the stored bytes without returning content."""
        path = self._resolve_key(key)
        if not path.is_file():
            raise StorageObjectNotFound(f"Stored object not found: {key}")
        content = path.read_bytes()
        return StoredObject(
            id=path.parent.name,
            filename=key,
            size=len(content),
            size_bytes=len(content),
            storage_key=key,
            sha256_checksum=hashlib.sha256(content).hexdigest(),
        )

    def exists(self, key: str) -> bool:
        try:
            path = self._resolve_key(key)
        except ValueError:
            return False
        return path.is_file()

    def open(self, key: str) -> BinaryIO:
        """Open ``key`` for reading and return a file-like binary stream.

        Missing or out-of-root keys raise ``StorageObjectNotFound`` eagerly so
        callers can assert on the error whether or not they use ``with``.
        The returned object supports ``read``, ``close`` and the context
        manager protocol.
        """
        path = self._resolve_key(key)
        if not path.is_file():
            raise StorageObjectNotFound(f"Stored object not found: {key}")
        return path.open("rb")

    # ------------------------------------------------------------------ delete
    def delete(self, key: str, *, purge: bool = False) -> None:
        if not purge:
            raise StoragePurgeNotAllowed(
                "Physical deletion requires purge=True; soft deletes are not supported."
            )
        path = self._resolve_key(key)
        if path.is_file():
            path.unlink()

    def purge_document(self, organisation_id, document_id) -> bool:
        """Remove the entire document directory. Returns True if anything removed."""
        key = self._key_for(organisation_id, document_id)
        path = self._resolve_key(key)
        if not path.exists():
            return False
        # Remove the document directory and any temporary files within it.
        for child in sorted(
            path.parent.rglob("*"), key=lambda p: len(p.parts), reverse=True
        ):
            if child.is_file() or child.is_symlink():
                child.unlink()
            elif child.is_dir():
                try:
                    child.rmdir()
                except OSError:
                    pass
        try:
            path.parent.rmdir()
        except OSError:
            pass
        return not path.exists()
