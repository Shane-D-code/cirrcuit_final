import io
from uuid import uuid4

import fitz  # type: ignore[import-not-found]

from app.modules.ingestion.extraction.pipeline import ExtractionPipeline
from app.modules.ingestion.extractors.router import ExtractorRouter
from app.modules.ingestion.models.document import DocumentFormat


class _FakeStorage:
    def __init__(self) -> None:
        self._objects: dict[str, bytes] = {}

    def open(self, storage_key: str):
        if storage_key not in self._objects:
            raise FileNotFoundError(storage_key)
        return io.BytesIO(self._objects[storage_key])


def _store(storage: _FakeStorage, content: bytes) -> str:
    key = f"{uuid4()}/{uuid4()}/original"
    storage._objects[key] = content
    return key


def _make_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Laboratory Analysis Report")
    page.insert_text((72, 110), "Material: Fly ash")
    page.insert_text((72, 130), "SiO2: 55.8%")
    output = io.BytesIO()
    doc.save(output)
    doc.close()
    return output.getvalue()


def test_pipeline_pdf_extraction() -> None:
    storage = _FakeStorage()
    storage_key = _store(storage, _make_pdf())
    pipeline = ExtractionPipeline(ExtractorRouter())
    package = pipeline.run(
        document_id=uuid4(),
        document_format=DocumentFormat.PDF,
        storage_key=storage_key,
        storage=storage,
    )
    assert package.status == "COMPLETED"
    assert package.document_format is DocumentFormat.PDF
    assert len(package.pages) == 1
    assert "Fly ash" in package.full_text
    assert "55.8" in package.full_text
    assert not package.has_scanned_pages
    assert package.ocr_available is True


def test_pipeline_missing_document_errors() -> None:
    storage = _FakeStorage()
    pipeline = ExtractionPipeline(ExtractorRouter())
    package = pipeline.run(
        document_id=uuid4(),
        document_format=DocumentFormat.PDF,
        storage_key="nonexistent/key/original",
        storage=storage,
    )
    assert package.status == "FAILED"
    assert len(package.errors) == 1


def test_pipeline_package_to_dict() -> None:
    storage = _FakeStorage()
    storage_key = _store(storage, _make_pdf())
    pipeline = ExtractionPipeline(ExtractorRouter())
    package = pipeline.run(
        document_id=uuid4(),
        document_format=DocumentFormat.PDF,
        storage_key=storage_key,
        storage=storage,
    )
    data = pipeline.package_to_dict(package)
    assert data["status"] == "COMPLETED"
    assert data["document_format"] == "PDF"
    assert len(data["pages"]) == 1
    assert "warnings" in data
    assert "errors" in data
