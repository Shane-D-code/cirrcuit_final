from app.modules.ingestion.repositories.document_repository import (
    IndustrialDocumentRepository,
)
from app.modules.ingestion.repositories.event_repository import (
    DocumentProcessingEventRepository,
)
from app.modules.ingestion.repositories.extraction_repository import (
    ExtractionResultRepository,
)
from app.modules.ingestion.repositories.job_repository import IngestionJobRepository

__all__ = [
    "DocumentProcessingEventRepository",
    "ExtractionResultRepository",
    "IndustrialDocumentRepository",
    "IngestionJobRepository",
]
