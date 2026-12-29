"""Policy Intelligence module (Phase 8, Milestone 8A).

Regulatory source registry, policy document versioning, clause extraction
candidates and the human extraction review workspace.

All tenant-owned tables carry ``organisation_id``. Global reference records
(authorities, reference categories with NULL organisation_id) are visible to
every organisation, mirroring the existing ``Standard.is_global_reference``
pattern. AI-extracted clauses are candidates only; only an approved extraction
can be treated as a verified policy clause.
"""

from app.modules.policy.models.extraction_review import (
    ExtractionReview,
)
from app.modules.policy.models.industrial_activity import (
    IndustrialActivity,
)
from app.modules.policy.models.jurisdiction import (
    Jurisdiction,
)
from app.modules.policy.models.material_category import (
    MaterialCategory,
)
from app.modules.policy.models.policy_amendment import (
    PolicyAmendment,
)
from app.modules.policy.models.policy_clause import (
    PolicyClause,
)
from app.modules.policy.models.policy_clause_version import (
    PolicyClauseVersion,
)
from app.modules.policy.models.policy_document import (
    PolicyDocument,
)
from app.modules.policy.models.policy_document_version import (
    PolicyDocumentVersion,
)
from app.modules.policy.models.policy_extraction import (
    PolicyExtraction,
)
from app.modules.policy.models.policy_ingestion_history import (
    PolicyIngestionHistory,
)
from app.modules.policy.models.regulatory_authority import (
    RegulatoryAuthority,
)
from app.modules.policy.models.regulatory_entity_type import (
    RegulatoryEntityType,
)
from app.modules.policy.models.regulatory_source import (
    RegulatorySource,
)
from app.modules.policy.models.required_evidence_type import (
    RequiredEvidenceType,
)

__all__ = [
    "ExtractionReview",
    "IndustrialActivity",
    "Jurisdiction",
    "MaterialCategory",
    "PolicyAmendment",
    "PolicyClause",
    "PolicyClauseVersion",
    "PolicyDocument",
    "PolicyDocumentVersion",
    "PolicyExtraction",
    "PolicyIngestionHistory",
    "RegulatoryAuthority",
    "RegulatoryEntityType",
    "RegulatorySource",
    "RequiredEvidenceType",
]
