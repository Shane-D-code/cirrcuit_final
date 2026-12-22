from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from app.modules.ingestion.models.document import DocumentFormat

logger = logging.getLogger("circuit.ingestion.extractors")


@dataclass
class ExtractedPage:
    """A single page/region of extracted document content."""

    page_number: int
    text: str = ""
    blocks: list[dict[str, Any]] = field(default_factory=list)
    tables: list[dict[str, Any]] = field(default_factory=list)
    is_scanned: bool = False
    ocr_confidence: float | None = None
    source: str = "native"


@dataclass
class ExtractedTable:
    """A reconstructed table with provenance."""

    table_id: str
    page_number: int | None
    headers: list[str]
    rows: list[dict[str, str]]
    caption: str | None = None
    bounding_box: dict[str, Any] | None = None
    source: str = "native"


@dataclass
class ExtractedDocument:
    """Standard intermediate representation produced by every extractor."""

    document_id: UUID
    document_format: DocumentFormat
    pages: list[ExtractedPage] = field(default_factory=list)
    tables: list[ExtractedTable] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    total_pages: int = 0
    has_scanned_pages: bool = False

    @property
    def full_text(self) -> str:
        return "\n\n".join(page.text for page in self.pages if page.text)

    @property
    def extractable_pages(self) -> int:
        return sum(1 for page in self.pages if page.text.strip())


class DocumentExtractor(ABC):
    """Common interface for all document format extractors."""

    @property
    @abstractmethod
    def supported_format(self) -> DocumentFormat:
        """The document format this extractor handles."""

    def supports(self, document_format: DocumentFormat) -> bool:
        return document_format is self.supported_format

    @abstractmethod
    def extract(
        self,
        document_id: UUID,
        storage_key: str,
        storage,
    ) -> ExtractedDocument:
        """Extract content from a stored document into the intermediate representation."""


class ExtractionDependencyError(RuntimeError):
    """Raised when an optional extraction dependency is not available."""


class ExtractionError(RuntimeError):
    """Raised when document content cannot be extracted."""
