import hashlib
import io
from uuid import uuid4

import pytest

from app.modules.ingestion.storage import (
    StorageLimitExceeded,
    StorageObjectNotFound,
    StoragePurgeNotAllowed,
    get_document_storage,
)
from app.modules.ingestion.storage.base import StoredObject
from app.modules.ingestion.storage.local import LocalDocumentStorage


def _expected_key(organisation_id, document_id) -> str:
    return f"{organisation_id}/{document_id}/original"


def test_storage_adapter_is_local_filesystem() -> None:
    storage = get_document_storage()
    assert isinstance(storage, LocalDocumentStorage)
    assert storage.root_path.is_absolute()


def test_save_generates_uuid_based_key_and_hashes_while_streaming() -> None:
    storage = get_document_storage()
    organisation_id = uuid4()
    document_id = uuid4()
    content = b"industrial material assay report contents"

    stream = io.BytesIO(content)
    stored = storage.save(
        stream,
        organisation_id=organisation_id,
        document_id=document_id,
        max_bytes=1024 * 1024,
        chunk_size=256,
    )

    expected_digest = hashlib.sha256(content).hexdigest()
    assert isinstance(stored, StoredObject)
    assert stored.storage_key == _expected_key(organisation_id, document_id)
    assert stored.size_bytes == len(content)
    assert stored.sha256_checksum == expected_digest


def test_original_bytes_are_preserved() -> None:
    storage = get_document_storage()
    organisation_id = uuid4()
    document_id = uuid4()
    content = bytes(range(256)) * 40

    storage.save(
        io.BytesIO(content),
        organisation_id=organisation_id,
        document_id=document_id,
        max_bytes=1024 * 1024,
    )

    key = _expected_key(organisation_id, document_id)
    target = storage.root_path / key
    assert target.is_file()
    assert target.read_bytes() == content


def test_get_metadata_recomputes_checksum_from_stored_bytes() -> None:
    storage = get_document_storage()
    organisation_id = uuid4()
    document_id = uuid4()
    content = b"metadata verification payload"

    storage.save(
        io.BytesIO(content),
        organisation_id=organisation_id,
        document_id=document_id,
        max_bytes=1024 * 1024,
    )

    key = _expected_key(organisation_id, document_id)
    metadata = storage.get_metadata(key)
    assert metadata.size_bytes == len(content)
    assert metadata.sha256_checksum == hashlib.sha256(content).hexdigest()


def test_exists_returns_true_for_saved_and_false_for_missing() -> None:
    storage = get_document_storage()
    organisation_id = uuid4()
    document_id = uuid4()
    key = _expected_key(organisation_id, document_id)

    assert storage.exists(key) is False

    storage.save(
        io.BytesIO(b"x"),
        organisation_id=organisation_id,
        document_id=document_id,
        max_bytes=1024 * 1024,
    )
    assert storage.exists(key) is True


def test_delete_requires_explicit_purge() -> None:
    storage = get_document_storage()
    organisation_id = uuid4()
    document_id = uuid4()
    storage.save(
        io.BytesIO(b"retain me"),
        organisation_id=organisation_id,
        document_id=document_id,
        max_bytes=1024 * 1024,
    )
    key = _expected_key(organisation_id, document_id)

    with pytest.raises(StoragePurgeNotAllowed):
        storage.delete(key)

    assert storage.exists(key) is True


def test_physical_purge_removes_stored_bytes() -> None:
    storage = get_document_storage()
    organisation_id = uuid4()
    document_id = uuid4()
    storage.save(
        io.BytesIO(b"to be purged"),
        organisation_id=organisation_id,
        document_id=document_id,
        max_bytes=1024 * 1024,
    )
    key = _expected_key(organisation_id, document_id)

    storage.delete(key, purge=True)
    assert storage.exists(key) is False

    with pytest.raises(StorageObjectNotFound):
        storage.open(key)

    with pytest.raises(StorageObjectNotFound):
        storage.get_metadata(key)


def test_purge_document_removes_document_directory() -> None:
    storage = get_document_storage()
    organisation_id = uuid4()
    document_id = uuid4()
    storage.save(
        io.BytesIO(b"purge target"),
        organisation_id=organisation_id,
        document_id=document_id,
        max_bytes=1024 * 1024,
    )

    assert storage.purge_document(organisation_id, document_id) is True
    assert not storage.exists(_expected_key(organisation_id, document_id))
    assert storage.purge_document(organisation_id, document_id) is False


def test_atomic_write_leaves_no_temporary_files() -> None:
    storage = get_document_storage()
    organisation_id = uuid4()
    document_id = uuid4()
    storage.save(
        io.BytesIO(b"atomic write"),
        organisation_id=organisation_id,
        document_id=document_id,
        max_bytes=1024 * 1024,
        chunk_size=4,
    )

    temporary_files = [
        path
        for path in storage.root_path.rglob("*")
        if path.suffix == ".tmp" and path.parent.name == str(document_id)
    ]
    assert temporary_files == []


def test_save_enforces_streaming_size_limit() -> None:
    storage = get_document_storage()
    organisation_id = uuid4()
    document_id = uuid4()
    oversized = b"\x00" * (1024 * 1024 + 1)

    with pytest.raises(StorageLimitExceeded):
        storage.save(
            io.BytesIO(oversized),
            organisation_id=organisation_id,
            document_id=document_id,
            max_bytes=1024 * 1024,
        )


def test_open_returns_readable_stream() -> None:
    storage = get_document_storage()
    organisation_id = uuid4()
    document_id = uuid4()
    content = b"streamable original document bytes"
    storage.save(
        io.BytesIO(content),
        organisation_id=organisation_id,
        document_id=document_id,
        max_bytes=1024 * 1024,
    )

    key = _expected_key(organisation_id, document_id)
    with storage.open(key) as stream:
        assert stream.read() == content


def test_storage_keys_cannot_escape_root() -> None:
    storage = get_document_storage()
    bad_keys = [
        "../../../etc/passwd",
        f"{uuid4()}/{uuid4()}/../original",
        f"{uuid4()}/{uuid4()}/original/..",
        "original",
    ]
    for bad_key in bad_keys:
        assert storage.exists(bad_key) is False
        with pytest.raises((ValueError, StorageObjectNotFound)):
            storage.open(bad_key)
