from __future__ import annotations

import csv
import re
import unicodedata
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

from app.core.config import get_settings
from app.modules.ingestion.models.document import DocumentFormat

EXTENSION_TO_FORMAT: dict[str, DocumentFormat] = {
    ".pdf": DocumentFormat.PDF,
    ".docx": DocumentFormat.DOCX,
    ".xlsx": DocumentFormat.XLSX,
    ".csv": DocumentFormat.CSV,
}

FORMAT_MIME_TYPES: dict[DocumentFormat, str] = {
    DocumentFormat.PDF: "application/pdf",
    DocumentFormat.DOCX: (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ),
    DocumentFormat.XLSX: (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    ),
    DocumentFormat.CSV: "text/csv",
}

ALLOWED_DECLARED_MIME_TYPES: dict[DocumentFormat, frozenset[str]] = {
    DocumentFormat.PDF: frozenset({"application/pdf"}),
    DocumentFormat.DOCX: frozenset(
        {"application/vnd.openxmlformats-officedocument.wordprocessingml.document"}
    ),
    DocumentFormat.XLSX: frozenset(
        {"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}
    ),
    DocumentFormat.CSV: frozenset(
        {"text/csv", "application/csv", "text/plain", "application/vnd.ms-excel"}
    ),
}

GENERIC_MIME_TYPES = frozenset({"", "application/octet-stream", "binary/octet-stream"})

BINARY_MAGIC_PREFIXES: tuple[bytes, ...] = (
    b"%PDF-",
    b"PK\x03\x04",
    b"PK\x05\x06",
    b"PK\x07\x08",
    b"\x89PNG\r\n\x1a\n",
    b"\xff\xd8\xff",
    b"\x7fELF",
    b"MZ",
    b"\x1f\x8b",
    b"GIF87a",
    b"GIF89a",
)

_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")
_MULTIPLE_SPACES = re.compile(r"\s+")
_PDF_ENCRYPT_PATTERN = re.compile(rb"/Encrypt\b")
_PDF_EOF_PATTERN = re.compile(rb"%%EOF\s*$")
_XML_MAX_VALIDATION_BYTES = 25 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class FileValidationLimits:
    pdf_bytes: int
    docx_bytes: int
    xlsx_bytes: int
    csv_bytes: int
    max_csv_rows: int
    max_csv_columns: int
    max_csv_field_chars: int
    max_archive_entries: int
    max_uncompressed_bytes: int
    max_compression_ratio: float

    @classmethod
    def from_settings(cls) -> FileValidationLimits:
        settings = get_settings()
        return cls(
            pdf_bytes=settings.max_upload_pdf_bytes,
            docx_bytes=settings.max_upload_docx_bytes,
            xlsx_bytes=settings.max_upload_xlsx_bytes,
            csv_bytes=settings.max_upload_csv_bytes,
            max_csv_rows=settings.ingestion_max_csv_rows,
            max_csv_columns=settings.ingestion_max_csv_columns,
            max_csv_field_chars=settings.ingestion_max_csv_field_chars,
            max_archive_entries=settings.ingestion_max_archive_entries,
            max_uncompressed_bytes=settings.ingestion_max_uncompressed_bytes,
            max_compression_ratio=settings.ingestion_max_compression_ratio,
        )

    def max_bytes_for(self, file_format: DocumentFormat) -> int:
        return {
            DocumentFormat.PDF: self.pdf_bytes,
            DocumentFormat.DOCX: self.docx_bytes,
            DocumentFormat.XLSX: self.xlsx_bytes,
            DocumentFormat.CSV: self.csv_bytes,
        }[file_format]


class ValidationFailure(Exception):
    """Raised when an uploaded file violates format or security validation."""

    def __init__(self, code: str, message: str, status_code: int = 422) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


@dataclass(frozen=True, slots=True)
class ValidatedFile:
    original_filename: str
    extension: str
    detected_format: DocumentFormat
    mime_type: str
    size_bytes: int


def sanitize_filename(raw_filename: str | None) -> str:
    """Reduce any client filename to a safe display-only basename.

    Path components from POSIX and Windows paths are discarded. Control characters are
    removed. The result is never used as a filesystem path.
    """

    if not raw_filename or not isinstance(raw_filename, str):
        raise ValidationFailure("invalid_filename", "A filename is required.")

    normalised = unicodedata.normalize("NFKC", raw_filename).strip()
    normalised = normalised.replace("\\", "/")
    basename = normalised.rsplit("/", 1)[-1]
    basename = _CONTROL_CHARACTERS.sub("", basename)
    basename = _MULTIPLE_SPACES.sub(" ", basename).strip().strip(".")
    if not basename or basename in {".", ".."}:
        raise ValidationFailure(
            "invalid_filename", "The uploaded filename is not valid."
        )

    if len(basename) > 255:
        suffix = Path(basename).suffix[:16]
        basename = f"{basename[: 255 - len(suffix)]}{suffix}"
    return basename


def detect_format_from_filename(filename: str) -> tuple[DocumentFormat, str]:
    extension = Path(filename).suffix.lower()
    file_format = EXTENSION_TO_FORMAT.get(extension)
    if file_format is None:
        raise ValidationFailure(
            "unsupported_file_format",
            "Unsupported file format. Upload a PDF, DOCX, XLSX or CSV file.",
            status_code=415,
        )
    return file_format, extension


def _validate_declared_mime(
    declared_mime: str | None, expected: DocumentFormat
) -> None:
    if declared_mime is None:
        return
    mime = declared_mime.split(";", 1)[0].strip().lower()
    if mime in GENERIC_MIME_TYPES:
        return
    if mime not in ALLOWED_DECLARED_MIME_TYPES[expected]:
        raise ValidationFailure(
            "mime_type_mismatch",
            "The submitted MIME type does not match the file extension.",
            status_code=415,
        )


def _validate_pdf(path: Path, limits: FileValidationLimits) -> None:
    size = path.stat().st_size
    if size <= 0:
        raise ValidationFailure("empty_file", "The uploaded file is empty.")
    if size > limits.pdf_bytes:
        raise ValidationFailure(
            "file_too_large",
            f"PDF files must be {limits.pdf_bytes // (1024 * 1024)} MB or smaller.",
            status_code=413,
        )

    with open(path, "rb") as file:
        header = file.read(8)
        if not header.startswith(b"%PDF-"):
            raise ValidationFailure(
                "file_signature_mismatch",
                "The file signature does not match a valid PDF document.",
            )
        trailer_size = min(size, 128 * 1024)
        file.seek(size - trailer_size)
        trailer = file.read(trailer_size)

    if b"%%EOF" not in trailer or not _PDF_EOF_PATTERN.search(trailer):
        raise ValidationFailure(
            "malformed_document",
            "The PDF document is truncated or missing its end-of-file marker.",
        )
    if _PDF_ENCRYPT_PATTERN.search(trailer):
        raise ValidationFailure(
            "encrypted_document",
            "Password-protected or encrypted PDF documents are not supported.",
        )


def _validate_ooxml(
    path: Path,
    expected: DocumentFormat,
    limits: FileValidationLimits,
) -> None:
    size = path.stat().st_size
    max_bytes = limits.max_bytes_for(expected)
    if size <= 0:
        raise ValidationFailure("empty_file", "The uploaded file is empty.")
    if size > max_bytes:
        raise ValidationFailure(
            "file_too_large",
            f"{expected.value} files must be {max_bytes // (1024 * 1024)} MB or smaller.",
            status_code=413,
        )

    with open(path, "rb") as file:
        magic = file.read(4)
    if not magic.startswith(b"PK"):
        raise ValidationFailure(
            "file_signature_mismatch",
            "The file signature does not match an OOXML document.",
        )

    required_main = (
        "word/document.xml" if expected is DocumentFormat.DOCX else "xl/workbook.xml"
    )
    required_entries = {"[Content_Types].xml", required_main}
    try:
        with zipfile.ZipFile(path) as archive:
            entries = archive.infolist()
            if not entries:
                raise ValidationFailure(
                    "malformed_document", "The OOXML archive contains no entries."
                )
            if len(entries) > limits.max_archive_entries:
                raise ValidationFailure(
                    "archive_limit_exceeded",
                    "The document archive contains too many entries.",
                    status_code=413,
                )

            total_uncompressed = 0
            entry_names: set[str] = set()
            for entry in entries:
                if entry.flag_bits & 0x1:
                    raise ValidationFailure(
                        "encrypted_document",
                        "Password-protected or encrypted documents are not supported.",
                    )
                name = entry.filename
                if (
                    name.startswith("/")
                    or "\\" in name
                    or any(part == ".." for part in name.split("/"))
                ):
                    raise ValidationFailure(
                        "malformed_document",
                        "The document archive contains an unsafe entry path.",
                    )
                entry_names.add(name)
                if entry.file_size > limits.max_uncompressed_bytes:
                    raise ValidationFailure(
                        "archive_limit_exceeded",
                        "The document archive expands beyond the allowed size.",
                        status_code=413,
                    )
                total_uncompressed += entry.file_size
                if total_uncompressed > limits.max_uncompressed_bytes:
                    raise ValidationFailure(
                        "archive_limit_exceeded",
                        "The document archive expands beyond the allowed size.",
                        status_code=413,
                    )
                if entry.file_size > 1024 * 1024:
                    if entry.compress_size <= 0:
                        raise ValidationFailure(
                            "archive_limit_exceeded",
                            "The document archive has an invalid compression ratio.",
                            status_code=413,
                        )
                    ratio = entry.file_size / entry.compress_size
                    if ratio > limits.max_compression_ratio:
                        raise ValidationFailure(
                            "archive_limit_exceeded",
                            "The document archive exceeds the allowed compression ratio.",
                            status_code=413,
                        )

            missing = required_entries - entry_names
            if missing:
                other_main = (
                    "xl/workbook.xml"
                    if expected is DocumentFormat.DOCX
                    else "word/document.xml"
                )
                if other_main in entry_names:
                    raise ValidationFailure(
                        "file_signature_mismatch",
                        "The OOXML document type does not match its file extension.",
                    )
                raise ValidationFailure(
                    "malformed_document",
                    "The OOXML document is missing required internal entries.",
                )

            for name in required_entries:
                info = archive.getinfo(name)
                if info.file_size > _XML_MAX_VALIDATION_BYTES:
                    raise ValidationFailure(
                        "malformed_document",
                        "The OOXML document contains an oversized XML part.",
                    )
                try:
                    with archive.open(name) as entry_file:
                        payload = entry_file.read()
                except (RuntimeError, zipfile.BadZipFile) as exc:
                    raise ValidationFailure(
                        "encrypted_document"
                        if "password" in str(exc).lower()
                        else "malformed_document",
                        "The OOXML document could not be read safely.",
                    ) from exc
                try:
                    root = ElementTree.fromstring(payload)
                except ElementTree.ParseError as exc:
                    raise ValidationFailure(
                        "malformed_document",
                        "The OOXML document contains malformed XML.",
                    ) from exc
                local_name = root.tag.rsplit("}", 1)[-1]
                expected_root = {
                    "[Content_Types].xml": "Types",
                    "word/document.xml": "document",
                    "xl/workbook.xml": "workbook",
                }[name]
                if local_name != expected_root:
                    raise ValidationFailure(
                        "malformed_document",
                        "The OOXML document structure is not valid.",
                    )
    except zipfile.BadZipFile as exc:
        raise ValidationFailure(
            "malformed_document", "The document is not a valid ZIP container."
        ) from exc
    except ValidationFailure:
        raise
    except Exception as exc:
        raise ValidationFailure(
            "malformed_document", "The document could not be validated."
        ) from exc


def _validate_csv(path: Path, limits: FileValidationLimits) -> None:
    size = path.stat().st_size
    if size <= 0:
        raise ValidationFailure("empty_file", "The uploaded file is empty.")
    if size > limits.csv_bytes:
        raise ValidationFailure(
            "file_too_large",
            f"CSV files must be {limits.csv_bytes // (1024 * 1024)} MB or smaller.",
            status_code=413,
        )

    with open(path, "rb") as raw:
        prefix = raw.read(16)
        if prefix.startswith(BINARY_MAGIC_PREFIXES):
            raise ValidationFailure(
                "file_signature_mismatch",
                "The file content is not a text CSV dataset.",
            )
        while True:
            chunk = raw.read(64 * 1024)
            if not chunk:
                break
            if b"\x00" in chunk:
                raise ValidationFailure(
                    "malformed_document",
                    "The CSV file contains binary data.",
                )

    csv.field_size_limit(limits.max_csv_field_chars)
    row_count = 0
    has_content = False
    try:
        with open(path, "r", encoding="utf-8-sig", newline="") as text_file:
            reader = csv.reader(text_file)
            for row in reader:
                row_count += 1
                if row_count > limits.max_csv_rows:
                    raise ValidationFailure(
                        "csv_limit_exceeded",
                        f"CSV datasets may contain at most {limits.max_csv_rows} rows.",
                    )
                if len(row) > limits.max_csv_columns:
                    raise ValidationFailure(
                        "csv_limit_exceeded",
                        f"CSV datasets may contain at most {limits.max_csv_columns} columns.",
                    )
                if any(cell.strip() for cell in row):
                    has_content = True
    except UnicodeDecodeError as exc:
        raise ValidationFailure(
            "invalid_encoding", "The CSV file must use UTF-8 text encoding."
        ) from exc
    except csv.Error as exc:
        raise ValidationFailure(
            "malformed_document", "The CSV file could not be parsed."
        ) from exc

    if not has_content:
        raise ValidationFailure("empty_file", "The CSV file contains no data.")


def validate_file(
    path: Path,
    *,
    original_filename: str,
    declared_mime: str | None,
    expected_format: DocumentFormat | None = None,
    limits: FileValidationLimits | None = None,
) -> ValidatedFile:
    effective_limits = limits or FileValidationLimits.from_settings()
    safe_filename = sanitize_filename(original_filename)
    detected_format, extension = detect_format_from_filename(safe_filename)
    if expected_format is not None and detected_format is not expected_format:
        raise ValidationFailure(
            "file_signature_mismatch",
            "The validated file format does not match the declared extension.",
        )
    _validate_declared_mime(declared_mime, detected_format)

    size = path.stat().st_size
    if size <= 0:
        raise ValidationFailure("empty_file", "The uploaded file is empty.")
    if size > effective_limits.max_bytes_for(detected_format):
        raise ValidationFailure(
            "file_too_large",
            f"{detected_format.value} files must be "
            f"{effective_limits.max_bytes_for(detected_format) // (1024 * 1024)} MB or smaller.",
            status_code=413,
        )

    if detected_format is DocumentFormat.PDF:
        _validate_pdf(path, effective_limits)
    elif detected_format is DocumentFormat.DOCX:
        _validate_ooxml(path, DocumentFormat.DOCX, effective_limits)
    elif detected_format is DocumentFormat.XLSX:
        _validate_ooxml(path, DocumentFormat.XLSX, effective_limits)
    else:
        _validate_csv(path, effective_limits)

    return ValidatedFile(
        original_filename=safe_filename,
        extension=extension,
        detected_format=detected_format,
        mime_type=FORMAT_MIME_TYPES[detected_format],
        size_bytes=size,
    )
