"""Service layer for policy clause extraction and the review workspace.

AI-extracted clauses are candidates only.  An extraction becomes authoritative
only when a reviewer records an ``approved`` decision in
``extraction_reviews``; the original extraction output and reviewer
corrections are both preserved.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.user import User, UserRole
from app.modules.policy.models.extraction_review import ExtractionReview
from app.modules.policy.models.policy_clause import PolicyClause
from app.modules.policy.models.policy_extraction import PolicyExtraction
from app.modules.policy.repositories import PolicyExtractionRepository
from app.services.audit_service import record_audit_event

_REVIEW_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST})


class PolicyExtractionService:
    """Extraction candidates and the human review workflow."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._extractions = PolicyExtractionRepository(session)

    # ---- authorisation helpers ----

    @staticmethod
    def _require_review(user: User) -> None:
        if user.role not in _REVIEW_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only administrators and analysts may review extractions.",
            )

    # ---- Extractions ----

    def list_extractions(
        self,
        *,
        organisation_id: UUID,
        document_id: UUID | None = None,
        review_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PolicyExtraction]:
        return self._extractions.list(
            organisation_id=organisation_id,
            document_id=document_id,
            review_status=review_status,
            limit=limit,
            offset=offset,
        )

    def count_extractions(
        self,
        *,
        organisation_id: UUID,
        document_id: UUID | None = None,
        review_status: str | None = None,
    ) -> int:
        return self._extractions.count(
            organisation_id=organisation_id,
            document_id=document_id,
            review_status=review_status,
        )

    def list_pending_review(
        self,
        *,
        organisation_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PolicyExtraction]:
        """Extractions awaiting human review."""
        return self._extractions.list_pending_review(
            organisation_id=organisation_id, limit=limit, offset=offset
        )

    def get_extraction(
        self,
        *,
        organisation_id: UUID,
        extraction_id: UUID,
    ) -> PolicyExtraction | None:
        return self._extractions.get_by_id(
            extraction_id=extraction_id, organisation_id=organisation_id
        )

    def create_extraction(
        self,
        *,
        current_user: User,
        document_id: UUID,
        extractor_version: str,
        extraction_version: str,
        candidate_data: dict[str, Any],
        confidence_score: float | None = None,
        provenance: dict[str, Any] | None = None,
    ) -> PolicyExtraction:
        """Create a candidate extraction (AI or system-generated)."""
        extraction = PolicyExtraction(
            organisation_id=current_user.organisation_id,
            document_id=document_id,
            extractor_version=extractor_version,
            extraction_version=extraction_version,
            review_status="pending",
            candidate_data=candidate_data,
            confidence_score=confidence_score,
            provenance=provenance or {},
        )
        self._extractions.add(extraction)
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.extraction_created",
            entity_type="policy_extraction",
            entity_id=extraction.id,
            metadata={
                "document_id": str(document_id),
                "review_status": extraction.review_status,
                "confidence_score": confidence_score,
            },
        )
        self._session.commit()
        self._session.refresh(extraction)
        return extraction

    # ---- Reviews ----

    def review_extraction(
        self,
        *,
        current_user: User,
        extraction_id: UUID,
        decision: str,
        decision_reason: str | None = None,
        corrected_data: dict[str, Any] | None = None,
    ) -> PolicyExtraction:
        """Record a reviewer decision on a candidate extraction.

        The original candidate_data is preserved; corrected_data (if any) and
        the reviewer decision are recorded in an audit row.
        """
        self._require_review(current_user)
        extraction = self._extractions.get_by_id(
            extraction_id=extraction_id,
            organisation_id=current_user.organisation_id,
        )
        if extraction is None:
            raise NotFoundError("extraction_not_found", "Policy extraction not found.")
        if extraction.review_status in ("approved", "rejected"):
            raise ConflictError(
                "extraction_already_reviewed",
                "This extraction has already been reviewed.",
                details={"review_status": extraction.review_status},
            )

        # Preserve the original extraction output before any correction.
        original_snapshot = dict(extraction.candidate_data or {})

        review = ExtractionReview(
            extraction_id=extraction.id,
            reviewer_user_id=current_user.id,
            decision=decision,
            decision_reason=decision_reason,
            original_data_snapshot=original_snapshot,
            corrected_data=corrected_data,
        )
        self._session.add(review)

        # Apply the decision to the extraction.
        extraction.review_status = decision
        extraction.reviewer_user_id = current_user.id
        extraction.review_decision_at = datetime.now(UTC)
        extraction.correction_reason = decision_reason
        if corrected_data is not None:
            extraction.corrected_data = corrected_data

        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action=f"policy.extraction_{decision}",
            entity_type="policy_extraction",
            entity_id=extraction.id,
            metadata={
                "document_id": str(extraction.document_id),
                "decision": decision,
                "decision_reason": decision_reason,
                "has_corrections": corrected_data is not None,
            },
        )
        self._session.commit()
        self._session.refresh(extraction)
        return extraction

    def promote_to_clause(
        self,
        *,
        current_user: User,
        extraction_id: UUID,
        clause_reference: str,
        clause_type: str,
        clause_text: str,
        clause_title: str | None = None,
        page_number: int | None = None,
        section_heading: str | None = None,
        bounding_box: dict[str, Any] | None = None,
        supersedes_clause_id: UUID | None = None,
    ) -> PolicyClause:
        """Promote an approved extraction to a verified policy clause.

        Only an approved extraction can be promoted.  The clause is created
        with review_status ``completed`` and verification_status ``unverified``
        pending any further review; the source extraction is preserved.
        """
        self._require_review(current_user)
        extraction = self._extractions.get_by_id(
            extraction_id=extraction_id,
            organisation_id=current_user.organisation_id,
        )
        if extraction is None:
            raise NotFoundError("extraction_not_found", "Policy extraction not found.")
        if extraction.review_status != "approved":
            raise ConflictError(
                "extraction_not_approved",
                "Only an approved extraction can be promoted to a clause.",
                details={"review_status": extraction.review_status},
            )

        clause = PolicyClause(
            organisation_id=current_user.organisation_id,
            document_id=extraction.document_id,
            clause_reference=clause_reference.strip(),
            clause_title=clause_title,
            clause_type=clause_type,
            clause_text=clause_text,
            page_number=page_number,
            section_heading=section_heading,
            bounding_box=bounding_box,
            extraction_confidence=extraction.confidence_score,
            verification_status="unverified",
            review_status="completed",
            supersedes_clause_id=supersedes_clause_id,
        )
        self._session.add(clause)
        record_audit_event(
            self._session,
            organisation_id=current_user.organisation_id,
            actor_user_id=current_user.id,
            action="policy.clause_created_from_extraction",
            entity_type="policy_clause",
            entity_id=clause.id,
            metadata={
                "document_id": str(extraction.document_id),
                "extraction_id": str(extraction.id),
                "clause_reference": clause.clause_reference,
            },
        )
        self._session.commit()
        self._session.refresh(clause)
        return clause
