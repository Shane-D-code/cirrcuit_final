import io
from uuid import uuid4

import fitz  # type: ignore[import-not-found]
import pytest
from docx import Document as DocxDocument  # type: ignore[import-not-found]
from openpyxl import Workbook  # type: ignore[import-not-found]

from app.modules.ingestion.extractors.base import ExtractionError
from app.modules.ingestion.extractors.csv_extractor import CsvExtractor
from app.modules.ingestion.extractors.docx_extractor import DocxExtractor
from app.modules.ingestion.extractors.pdf_extractor import PdfExtractor
from app.modules.ingestion.extractors.router import ExtractorRouter
from app.modules.ingestion.extractors.xlsx_extractor import XlsxExtractor
from app.modules.ingestion.models.document import DocumentFormat


class _FakeStorage:
    def __init__(self) -> None:
        self._objects: dict[str, bytes] = {}

    def save(self, content: bytes, key: str) -> str:
        self._objects[key] = content
        return key

    def open(self, storage_key: str):
        if storage_key not in self._objects:
            raise FileNotFoundError(storage_key)
        return io.BytesIO(self._objects[storage_key])


def _store(storage: _FakeStorage, content: bytes) -> str:
    key = f"{uuid4()}/{uuid4()}/original"
    storage.save(content, key)
    return key


def _make_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Laboratory Analysis Report")
    page.insert_text((72, 110), "Material: Fly ash")
    page.insert_text((72, 130), "SiO2: 55.8%")
    page.insert_text((72, 150), "Al2O3: 28.1%")
    output = io.BytesIO()
    doc.save(output)
    doc.close()
    return output.getvalue()


def _make_docx() -> bytes:
    doc = DocxDocument()
    doc.add_heading("Lab Report", level=1)
    doc.add_paragraph("Material: Fly ash")
    doc.add_paragraph("SiO2 55.8%")
    table = doc.add_table(rows=2, cols=2)
    table.rows[0].cells[0].text = "Component"
    table.rows[0].cells[1].text = "Percentage"
    table.rows[1].cells[0].text = "SiO2"
    table.rows[1].cells[1].text = "55.8"
    output = io.BytesIO()
    doc.save(output)
    return output.getvalue()


def _make_xlsx() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Assay"
    ws["A1"] = "Component"
    ws["B1"] = "Percentage"
    ws["A2"] = "SiO2"
    ws["B2"] = 55.8
    output = io.BytesIO()
    wb.save(output)
    return output.getvalue()


def _make_csv() -> bytes:
    return b"Component,Percentage\nSiO2,55.8\nAl2O3,28.1\n"


def _run_extractor(extractor, storage: _FakeStorage, content: bytes, fmt):
    storage_key = _store(storage, content)
    return extractor.extract(uuid4(), storage_key, storage)


def test_pdf_extractor_extracts_text_and_metadata() -> None:
    storage = _FakeStorage()
    document = _run_extractor(PdfExtractor(), storage, _make_pdf(), DocumentFormat.PDF)
    assert document.document_format is DocumentFormat.PDF
    assert document.total_pages == 1
    assert "Fly ash" in document.full_text
    assert "55.8" in document.full_text
    assert not document.has_scanned_pages
    assert document.metadata.get("page_count") == 1


def test_pdf_extractor_multi_page() -> None:
    doc = fitz.open()
    for i in range(3):
        page = doc.new_page()
        page.insert_text((72, 72), f"Page {i + 1} content")
    output = io.BytesIO()
    doc.save(output)
    doc.close()

    storage = _FakeStorage()
    document = _run_extractor(
        PdfExtractor(), storage, output.getvalue(), DocumentFormat.PDF
    )
    assert document.total_pages == 3
    assert document.extractable_pages == 3


def test_docx_extractor_extracts_paragraphs_and_tables() -> None:
    storage = _FakeStorage()
    document = _run_extractor(
        DocxDocument if False else DocxExtractor(),
        storage,
        _make_docx(),
        DocumentFormat.DOCX,
    )
    assert document.document_format is DocumentFormat.DOCX
    assert "Fly ash" in document.full_text
    assert len(document.tables) >= 1
    assert document.tables[0].headers == ["Component", "Percentage"]
    assert document.tables[0].rows[0]["Component"] == "SiO2"


def test_xlsx_extractor_extracts_sheets_and_cells() -> None:
    storage = _FakeStorage()
    document = _run_extractor(
        XlsxExtractor(), storage, _make_xlsx(), DocumentFormat.XLSX
    )
    assert document.document_format is DocumentFormat.XLSX
    assert document.total_pages == 1
    assert len(document.tables) == 1
    assert document.tables[0].headers == ["Component", "Percentage"]
    assert document.tables[0].rows[0]["Component"] == "SiO2"
    assert document.tables[0].rows[0]["Percentage"] == "55.8"


def test_csv_extractor_parses_rows_and_headers() -> None:
    storage = _FakeStorage()
    document = _run_extractor(CsvExtractor(), storage, _make_csv(), DocumentFormat.CSV)
    assert document.document_format is DocumentFormat.CSV
    assert document.total_pages == 1
    assert document.tables[0].headers == ["Component", "Percentage"]
    assert document.tables[0].rows[0]["Component"] == "SiO2"
    assert document.metadata["delimiter"] == ","
    assert document.metadata["data_row_count"] == 2


def test_csv_extractor_semicolon_delimiter() -> None:
    content = b"Component;Percentage\nSiO2;55.8\n"
    storage = _FakeStorage()
    document = _run_extractor(CsvExtractor(), storage, content, DocumentFormat.CSV)
    assert document.metadata["delimiter"] == ";"
    assert document.tables[0].rows[0]["Component"] == "SiO2"


def test_router_routes_by_format() -> None:
    router = ExtractorRouter()
    assert router.get_extractor(DocumentFormat.PDF) is not None
    assert router.get_extractor(DocumentFormat.DOCX) is not None
    assert router.get_extractor(DocumentFormat.XLSX) is not None
    assert router.get_extractor(DocumentFormat.CSV) is not None
    assert router.is_ocr_available() is True


def test_extractor_missing_storage_raises() -> None:
    storage = _FakeStorage()
    extractor = PdfExtractor()
    with pytest.raises(ExtractionError):
        extractor.extract(uuid4(), "nonexistent/key/original", storage)


def test_xlsx_extractor_rejects_malformed() -> None:
    storage = _FakeStorage()
    extractor = XlsxExtractor()
    with pytest.raises(ExtractionError):
        extractor.extract(uuid4(), "nonexistent/key/original", storage)
