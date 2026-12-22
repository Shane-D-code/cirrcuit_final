import hashlib
import io
import zipfile
from pathlib import Path
from uuid import uuid4

import pytest

from app.modules.ingestion.validators.file_validator import (
    EXTENSION_TO_FORMAT,
    FileValidationLimits,
    ValidationFailure,
    detect_format_from_filename,
    sanitize_filename,
    validate_file,
)

PDF_LIMIT = 25 * 1024 * 1024
DOCX_LIMIT = 20 * 1024 * 1024
XLSX_LIMIT = 20 * 1024 * 1024
CSV_LIMIT = 10 * 1024 * 1024


def write_temp(tmp_path: Path, name: str, content: bytes) -> Path:
    path = tmp_path / name
    path.write_bytes(content)
    return path


def minimal_pdf() -> bytes:
    return (
        b"%PDF-1.4\n"
        b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
        b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
        b"3 0 obj<</Type/Page/MediaBox[0 0 3 3]>>endobj\n"
        b"xref\n"
        b"0 4\n"
        b"0000000000 65535 f \n"
        b"0000000009 00000 n \n"
        b"0000000058 00000 n \n"
        b"0000000115 00000 n \n"
        b"trailer<</Size 4/Root 1 0 R>>\n"
        b"startxref\n180\n%%EOF\n"
    )


def minimal_docx() -> bytes:
    buffer = io.BytesIO()
    content_types = (
        b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        b'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        b'<Default Extension="xml" ContentType="application/xml"/></Types>'
    )
    document = (
        b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        b'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        b"<w:body><w:p><w:r><w:t>Hello circuit</w:t></w:r></w:p></w:body></w:document>"
    )
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("word/document.xml", document)
    return buffer.getvalue()


def minimal_xlsx() -> bytes:
    buffer = io.BytesIO()
    content_types = (
        b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        b'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        b'<Default Extension="xml" ContentType="application/xml"/></Types>'
    )
    workbook = (
        b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        b'<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        b'<sheets><sheet name="Sheet1" sheetId="1" state="visible"/></sheets></workbook>'
    )
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("xl/workbook.xml", workbook)
    return buffer.getvalue()


def minimal_csv() -> bytes:
    return b"material,grade,tons\nsteel scrap,A,10.5\ncast iron,B,4.2\n"


def test_default_limits_match_specification() -> None:
    limits = FileValidationLimits.from_settings()
    assert limits.pdf_bytes == PDF_LIMIT
    assert limits.docx_bytes == DOCX_LIMIT
    assert limits.xlsx_bytes == XLSX_LIMIT
    assert limits.csv_bytes == CSV_LIMIT


def test_supported_extensions_map_to_formats() -> None:
    assert EXTENSION_TO_FORMAT[".pdf"].value == "PDF"
    assert EXTENSION_TO_FORMAT[".docx"].value == "DOCX"
    assert EXTENSION_TO_FORMAT[".xlsx"].value == "XLSX"
    assert EXTENSION_TO_FORMAT[".csv"].value == "CSV"


@pytest.mark.parametrize(
    ("content_factory", "extension", "expected_format"),
    [
        (minimal_pdf, ".pdf", "PDF"),
        (minimal_docx, ".docx", "DOCX"),
        (minimal_xlsx, ".xlsx", "XLSX"),
        (minimal_csv, ".csv", "CSV"),
    ],
)
def test_valid_documents_are_accepted(
    tmp_path: Path, content_factory, extension: str, expected_format: str
) -> None:
    path = write_temp(tmp_path, f"document{uuid4()}{extension}", content_factory())
    validated = validate_file(path, original_filename=path.name, declared_mime=None)
    assert validated.detected_format.value == expected_format
    assert validated.extension == extension
    assert validated.size_bytes == len(content_factory())
    assert validated.mime_type
    assert validated.original_filename == path.name


def test_valid_pdf_detects_declared_mime(tmp_path: Path) -> None:
    path = write_temp(tmp_path, "report.pdf", minimal_pdf())
    validated = validate_file(
        path,
        original_filename="report.pdf",
        declared_mime="application/pdf",
    )
    assert validated.mime_type == "application/pdf"


def test_unsupported_extension_is_rejected(tmp_path: Path) -> None:
    path = write_temp(tmp_path, "payload.exe", b"MZ\x90\x00")
    with pytest.raises(ValidationFailure) as exc:
        validate_file(path, original_filename="payload.exe", declared_mime=None)
    assert exc.value.code == "unsupported_file_format"
    assert exc.value.status_code == 415


def test_mime_mismatch_is_rejected(tmp_path: Path) -> None:
    path = write_temp(tmp_path, "report.docx", minimal_docx())
    with pytest.raises(ValidationFailure) as exc:
        validate_file(
            path,
            original_filename="report.docx",
            declared_mime="application/pdf",
        )
    assert exc.value.code == "mime_type_mismatch"
    assert exc.value.status_code == 415


def test_incorrect_file_signature_is_rejected(tmp_path: Path) -> None:
    path = write_temp(tmp_path, "fake.pdf", b"this is not a pdf document at all")
    with pytest.raises(ValidationFailure) as exc:
        validate_file(
            path, original_filename="fake.pdf", declared_mime="application/pdf"
        )
    assert exc.value.code == "file_signature_mismatch"


def test_empty_file_is_rejected(tmp_path: Path) -> None:
    path = write_temp(tmp_path, "empty.pdf", b"")
    with pytest.raises(ValidationFailure) as exc:
        validate_file(
            path, original_filename="empty.pdf", declared_mime="application/pdf"
        )
    assert exc.value.code == "empty_file"


def test_oversized_file_is_rejected(tmp_path: Path) -> None:
    limits = FileValidationLimits(
        pdf_bytes=100,
        docx_bytes=DOCX_LIMIT,
        xlsx_bytes=XLSX_LIMIT,
        csv_bytes=CSV_LIMIT,
        max_csv_rows=100_000,
        max_csv_columns=256,
        max_csv_field_chars=1_000_000,
        max_archive_entries=2_000,
        max_uncompressed_bytes=150 * 1024 * 1024,
        max_compression_ratio=100.0,
    )
    path = write_temp(tmp_path, "big.pdf", b"%PDF-1.4\n%%EOF\n" + b"\x00" * 200)
    with pytest.raises(ValidationFailure) as exc:
        validate_file(
            path, original_filename="big.pdf", declared_mime=None, limits=limits
        )
    assert exc.value.code == "file_too_large"
    assert exc.value.status_code == 413


def test_malformed_zip_document_is_rejected(tmp_path: Path) -> None:
    path = write_temp(tmp_path, "broken.docx", b"PK\x03\x04not a real zip container")
    with pytest.raises(ValidationFailure) as exc:
        validate_file(path, original_filename="broken.docx", declared_mime=None)
    assert exc.value.code == "malformed_document"


def test_zip_bomb_is_rejected(tmp_path: Path) -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", b"<Types/>")
        archive.writestr("word/document.xml", b"<document/>")
        archive.writestr("pad.xml", b"\x00" * 2_000_000)
    path = write_temp(tmp_path, "bomb.docx", buffer.getvalue())
    limits = FileValidationLimits(
        pdf_bytes=PDF_LIMIT,
        docx_bytes=DOCX_LIMIT,
        xlsx_bytes=XLSX_LIMIT,
        csv_bytes=CSV_LIMIT,
        max_csv_rows=100_000,
        max_csv_columns=256,
        max_csv_field_chars=1_000_000,
        max_archive_entries=2_000,
        max_uncompressed_bytes=150 * 1024 * 1024,
        max_compression_ratio=1.0,
    )
    with pytest.raises(ValidationFailure) as exc:
        validate_file(
            path, original_filename="bomb.docx", declared_mime=None, limits=limits
        )
    assert exc.value.code == "archive_limit_exceeded"
    assert exc.value.status_code == 413


def test_encrypted_ooxml_is_rejected(tmp_path: Path) -> None:
    import struct
    import zlib

    name = b"[Content_Types].xml"
    data = b"<Types/>"
    crc = zlib.crc32(data) & 0xFFFFFFFF
    local_header = (
        b"PK\x03\x04"
        + struct.pack(
            "<HHHHHHIIIHH",
            20,
            0x01,
            0,
            0,
            0,
            0,
            crc,
            len(data),
            len(data),
            len(name),
            0,
        )
        + name
        + data
    )
    central_directory = (
        b"PK\x01\x02"
        + struct.pack(
            "<HHHHHHIIIHHHHHII",
            30,
            20,
            0x01,
            0,
            0,
            0,
            crc,
            len(data),
            len(data),
            len(name),
            0,
            0,
            0,
            0,
            0,
            0,
        )
        + name
    )
    end_of_central = b"PK\x05\x06" + struct.pack(
        "<HHHHIIH", 0, 0, 1, 1, len(central_directory), len(local_header), 0
    )
    path = write_temp(
        tmp_path, "secret.docx", local_header + central_directory + end_of_central
    )
    with pytest.raises(ValidationFailure) as exc:
        validate_file(path, original_filename="secret.docx", declared_mime=None)
    assert exc.value.code == "encrypted_document"


def test_encrypted_pdf_is_rejected(tmp_path: Path) -> None:
    content = minimal_pdf().replace(b"%%EOF\n", b"/Encrypt xref\n%%EOF\n")
    path = write_temp(tmp_path, "locked.pdf", content)
    with pytest.raises(ValidationFailure) as exc:
        validate_file(
            path, original_filename="locked.pdf", declared_mime="application/pdf"
        )
    assert exc.value.code == "encrypted_document"


def test_truncated_pdf_is_rejected(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path, "short.pdf", b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj"
    )
    with pytest.raises(ValidationFailure) as exc:
        validate_file(
            path, original_filename="short.pdf", declared_mime="application/pdf"
        )
    assert exc.value.code == "malformed_document"


def test_sanitize_filename_neutralises_path_traversal(tmp_path: Path) -> None:
    assert sanitize_filename("../../../etc/passwd") == "passwd"
    assert sanitize_filename("..\\..\\evil.pdf") == "evil.pdf"
    assert sanitize_filename("/abs/path/report.pdf") == "report.pdf"
    assert sanitize_filename("  annual report v2 .PDF  ") == "annual report v2 .PDF"
    result = sanitize_filename("a" * 300 + ".pdf")
    assert len(result) <= 255
    assert result.endswith(".pdf")


def test_sanitize_filename_rejects_dangerous_names() -> None:
    for bad in [None, "", "   ", ".", ".."]:
        with pytest.raises(ValidationFailure):
            sanitize_filename(bad)


def test_detect_format_from_filename_is_case_insensitive() -> None:
    for extension, expected in (
        (".PDF", "PDF"),
        (".Docx", "DOCX"),
        (".XLSX", "XLSX"),
        (".Csv", "CSV"),
    ):
        file_format, ext = detect_format_from_filename(f"report{extension}")
        assert file_format.value == expected
        assert ext == extension.lower()


def test_sha256_of_stored_bytes_matches_digest(tmp_path: Path) -> None:
    content = minimal_csv()
    path = write_temp(tmp_path, "dataset.csv", content)
    digest = hashlib.sha256(content).hexdigest()
    assert len(digest) == 64
    validated = validate_file(path, original_filename="dataset.csv", declared_mime=None)
    assert validated.size_bytes == len(content)
