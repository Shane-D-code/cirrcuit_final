"""Report generation service.

Generates professional assessment PDF reports from real suitability assessment
records. Every report preserves the exact inputs and rule versions used
(input_snapshot) so historical reports remain reproducible (Phase 6,
Requirement 9.4).

No report is ever generated from hardcoded or demonstration values.
"""

from __future__ import annotations

import io
import uuid
from datetime import UTC, datetime
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, Spacer, Table, TableStyle
from reportlab.platypus.doctemplate import SimpleDocTemplate
from sqlalchemy import desc, select

from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.industrial_application import (
    ApplicationRequirement,
    ApplicationRequirementAssessment,
    IndustrialApplication,
    MaterialApplicationSuitability,
)
from app.models.material_profile import MaterialProfile
from app.models.material_property_observation import MaterialPropertyObservation
from app.models.report import AssessmentReport
from app.models.standard import Standard, StandardClause, StandardEdition
from app.models.user import User
from app.modules.ingestion.storage.local import LocalDocumentStorage
from app.modules.reporting.repositories.report_repository import ReportRepository


def _fmt(value: Any) -> str:
    if value is None:
        return "\u2014"
    return str(value)


def _fmt_number(value: Any) -> str:
    if value is None:
        return "\u2014"
    try:
        return f"{float(value):g}"
    except (TypeError, ValueError):
        return str(value)


class ReportService:
    def __init__(self, session) -> None:
        self._session = session
        self._repo = ReportRepository(session)
        self._storage = LocalDocumentStorage()

    def generate_report(
        self,
        *,
        material_profile_id: uuid.UUID,
        application_id: uuid.UUID,
        current_user: User,
        title: str | None = None,
    ) -> AssessmentReport:
        organisation_id = current_user.organisation_id

        profile = self._session.get(MaterialProfile, material_profile_id)
        if profile is None:
            raise NotFoundError(
                "material_profile_not_found", "Material profile not found."
            )
        if not profile.is_global_reference and (
            profile.organisation_id != organisation_id
        ):
            raise ForbiddenError(
                "cross_tenant_access", "You do not have access to this profile."
            )

        application = self._session.get(IndustrialApplication, application_id)
        if application is None:
            raise NotFoundError("application_not_found", "Application not found.")
        if application.scope == "ORGANISATION" and (
            application.organisation_id != organisation_id
        ):
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot report on an application from another organisation.",
            )

        assessment = self._latest_assessment(
            material_profile_id, application_id, organisation_id
        )
        if assessment is None:
            raise NotFoundError(
                "suitability_assessment_not_found",
                "No suitability assessment exists for this material and application. "
                "Run a suitability assessment first.",
            )

        requirement_assessments = self._session.scalars(
            select(ApplicationRequirementAssessment)
            .where(ApplicationRequirementAssessment.suitability_id == assessment.id)
            .order_by(ApplicationRequirementAssessment.created_at.asc())
        ).all()

        snapshot = self._build_input_snapshot(
            profile, application, assessment, requirement_assessments
        )

        pdf_bytes = self._build_pdf(
            profile=profile,
            application=application,
            assessment=assessment,
            requirement_assessments=requirement_assessments,
        )

        stored = self._storage.save(
            io.BytesIO(pdf_bytes),
            organisation_id=organisation_id,
            document_id=str(uuid.uuid4()),
            max_bytes=50 * 1024 * 1024,
        )

        title = (
            title
            or snapshot.get("title")
            or f"{profile.profile_name} \u2192 {application.preferred_name}"
        )
        report = AssessmentReport(
            material_profile_id=material_profile_id,
            application_id=application_id,
            suitability_assessment_id=assessment.id,
            organisation_id=organisation_id,
            title=title,
            status="GENERATED",
            storage_key=stored.storage_key,
            sha256_checksum=stored.sha256_checksum,
            input_snapshot=snapshot,
            generated_at=datetime.now(UTC),
            generated_by_user_id=current_user.id,
        )
        return self._repo.create(report)

    def list_reports(
        self,
        *,
        organisation_id: uuid.UUID,
        material_profile_id: uuid.UUID | None = None,
        application_id: uuid.UUID | None = None,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ):
        return self._repo.list(
            organisation_id=organisation_id,
            material_profile_id=material_profile_id,
            application_id=application_id,
            status=status,
            limit=limit,
            offset=offset,
        )

    def count_reports(
        self,
        *,
        organisation_id: uuid.UUID,
        material_profile_id: uuid.UUID | None = None,
        application_id: uuid.UUID | None = None,
        status: str | None = None,
    ) -> int:
        return self._repo.count(
            organisation_id=organisation_id,
            material_profile_id=material_profile_id,
            application_id=application_id,
            status=status,
        )

    def get_report(
        self, report_id: uuid.UUID, organisation_id: uuid.UUID
    ) -> AssessmentReport:
        report = self._repo.get_by_id(report_id, organisation_id)
        if report is None:
            raise NotFoundError("report_not_found", "Report not found.")
        return report

    def get_report_pdf(
        self, report_id: uuid.UUID, organisation_id: uuid.UUID
    ) -> tuple[bytes, str]:
        """Return (pdf_bytes, filename) for a generated report."""
        report = self.get_report(report_id, organisation_id)
        if report.status != "GENERATED" or not report.storage_key:
            raise NotFoundError("report_not_generated", "Report PDF is not available.")
        stream = self._storage.open(report.storage_key)
        try:
            content = stream.read()
        finally:
            stream.close()
        filename = report.storage_key.split("/")[-1]
        return content, filename

    # ------------------------------------------------------------------ snapshots

    def create_snapshot(
        self,
        *,
        suitability_assessment_id: uuid.UUID,
        snapshot_name: str,
        current_user,
    ) -> Any:
        """Create an immutable point-in-time snapshot of a suitability
        assessment. The snapshot captures the full assessment state including
        per-requirement assessments, observation values, standards clauses, and
        comparability results so historical results remain reproducible.
        """
        from app.models.industrial_application import (
            ApplicationRequirement,
            ApplicationRequirementAssessment,
        )
        from app.models.report import AssessmentSnapshot
        from app.models.standard import Standard, StandardClause, StandardEdition

        assessment = self._session.get(
            MaterialApplicationSuitability, suitability_assessment_id
        )
        if assessment is None:
            from app.core.exceptions import NotFoundError

            raise NotFoundError(
                "suitability_assessment_not_found", "Suitability assessment not found."
            )
        if assessment.organisation_id != current_user.organisation_id:
            from app.core.exceptions import ForbiddenError

            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot snapshot an assessment from another organisation.",
            )

        # Determine next snapshot version for this assessment.
        existing = self._session.scalars(
            select(AssessmentSnapshot).where(
                AssessmentSnapshot.suitability_assessment_id
                == suitability_assessment_id
            )
        ).all()
        next_version = len(existing) + 1

        # Build the full point-in-time snapshot data.
        requirement_assessments = self._session.scalars(
            select(ApplicationRequirementAssessment)
            .where(
                ApplicationRequirementAssessment.suitability_id
                == suitability_assessment_id
            )
            .order_by(ApplicationRequirementAssessment.created_at.asc())
        ).all()

        requirements = []
        for ra in requirement_assessments:
            req = self._session.get(ApplicationRequirement, ra.requirement_id)
            standard_detail = None
            if req is not None and req.standard_clause_id is not None:
                clause = self._session.get(StandardClause, req.standard_clause_id)
                if clause is not None:
                    edition = self._session.get(StandardEdition, clause.edition_id)
                    standard = None
                    if edition is not None:
                        standard = self._session.get(Standard, edition.standard_id)
                    standard_detail = {
                        "standard_id": standard.standard_id if standard else None,
                        "standard_title": standard.title if standard else None,
                        "edition": edition.edition if edition else None,
                        "clause_number": clause.clause_number,
                        "subclause_number": clause.subclause_number,
                        "clause_title": clause.clause_title,
                        "unit": clause.unit,
                        "min_value": clause.min_value,
                        "max_value": clause.max_value,
                        "test_method": clause.test_method,
                        "verification_status": clause.verification_status,
                    }
            observation = None
            if ra.observation_id is not None:
                obs = self._session.get(MaterialPropertyObservation, ra.observation_id)
                if obs is not None:
                    observation = {
                        "property_name": obs.property_name,
                        "canonical_property": obs.canonical_property,
                        "raw_value": obs.raw_value,
                        "numeric_value": obs.numeric_value,
                        "canonical_unit": obs.canonical_unit,
                        "normalised_value": obs.normalised_value,
                        "measurement_basis": obs.measurement_basis,
                        "test_method": obs.measurement_method,
                        "test_standard": obs.test_standard,
                        "observation_status": obs.observation_status,
                        "evidence_record_id": str(obs.evidence_record_id)
                        if obs.evidence_record_id
                        else None,
                    }
            requirements.append(
                {
                    "requirement_code": req.requirement_code if req else None,
                    "preferred_name": req.preferred_name if req else None,
                    "requirement_type": req.requirement_type if req else None,
                    "min_value": req.min_value if req else None,
                    "max_value": req.max_value if req else None,
                    "required_unit": req.required_unit if req else None,
                    "test_method": req.test_method if req else None,
                    "test_standard": req.test_standard if req else None,
                    "standard_detail": standard_detail,
                    "outcome": ra.outcome,
                    "comparability_grade": ra.comparability_grade,
                    "observation": observation,
                    "measured_value": ra.measured_value,
                    "measured_unit": ra.measured_unit,
                    "conditions_match": ra.conditions_match,
                    "rationale": ra.rationale,
                    "uncertainty_notes": ra.uncertainty_notes,
                    "further_testing_required": ra.further_testing_required,
                }
            )

        snapshot_data = {
            "assessment": {
                "id": str(assessment.id),
                "material_profile_id": str(assessment.material_profile_id),
                "application_id": str(assessment.application_id),
                "assessment_status": assessment.assessment_status,
                "overall_outcome": assessment.overall_outcome,
                "overall_score": assessment.overall_score,
                "summary": assessment.summary,
                "recommendation": assessment.recommendation,
                "further_testing_required": assessment.further_testing_required,
                "assessed_at": assessment.assessed_at.isoformat()
                if assessment.assessed_at
                else None,
                "assessed_by_user_id": str(assessment.assessed_by_user_id)
                if assessment.assessed_by_user_id
                else None,
            },
            "requirements": requirements,
            "snapshot_at": datetime.now(UTC).isoformat(),
        }

        snapshot = AssessmentSnapshot(
            suitability_assessment_id=suitability_assessment_id,
            organisation_id=current_user.organisation_id,
            snapshot_name=snapshot_name,
            snapshot_version=next_version,
            snapshot_data=snapshot_data,
            created_by_user_id=current_user.id,
        )
        self._session.add(snapshot)
        self._session.commit()
        self._session.refresh(snapshot)
        return snapshot

    def list_snapshots(
        self,
        *,
        organisation_id: uuid.UUID,
        suitability_assessment_id: uuid.UUID | None = None,
        limit: int = 100,
    ) -> list[Any]:
        from app.models.report import AssessmentSnapshot

        stmt = select(AssessmentSnapshot).where(
            AssessmentSnapshot.organisation_id == organisation_id
        )
        if suitability_assessment_id is not None:
            stmt = stmt.where(
                AssessmentSnapshot.suitability_assessment_id
                == suitability_assessment_id
            )
        stmt = stmt.order_by(AssessmentSnapshot.created_at.desc()).limit(
            max(1, min(limit, 500))
        )
        return list(self._session.scalars(stmt).all())

    def get_snapshot(
        self,
        snapshot_id: uuid.UUID,
        organisation_id: uuid.UUID,
    ) -> Any:
        from app.core.exceptions import NotFoundError
        from app.models.report import AssessmentSnapshot

        snapshot = self._session.get(AssessmentSnapshot, snapshot_id)
        if snapshot is None:
            raise NotFoundError("snapshot_not_found", "Snapshot not found.")
        if snapshot.organisation_id != organisation_id:
            raise NotFoundError("snapshot_not_found", "Snapshot not found.")
        return snapshot

    def _latest_assessment(
        self,
        material_profile_id: uuid.UUID,
        application_id: uuid.UUID,
        organisation_id: uuid.UUID,
    ) -> MaterialApplicationSuitability | None:
        stmt = (
            select(MaterialApplicationSuitability)
            .where(
                MaterialApplicationSuitability.material_profile_id
                == material_profile_id,
                MaterialApplicationSuitability.application_id == application_id,
                MaterialApplicationSuitability.organisation_id == organisation_id,
            )
            .order_by(desc(MaterialApplicationSuitability.assessed_at))
        )
        return self._session.scalars(stmt).first()

    def _build_input_snapshot(
        self,
        profile: MaterialProfile,
        application: IndustrialApplication,
        assessment: MaterialApplicationSuitability,
        requirement_assessments: list[ApplicationRequirementAssessment],
    ) -> dict[str, Any]:
        requirements = []
        for ra in requirement_assessments:
            req = self._session.get(ApplicationRequirement, ra.requirement_id)
            standard_detail = None
            if req is not None and req.standard_clause_id is not None:
                clause = self._session.get(StandardClause, req.standard_clause_id)
                if clause is not None:
                    edition = self._session.get(StandardEdition, clause.edition_id)
                    standard = None
                    if edition is not None:
                        standard = self._session.get(Standard, edition.standard_id)
                    standard_detail = {
                        "standard_id": standard.standard_id if standard else None,
                        "standard_title": standard.title if standard else None,
                        "edition": edition.edition if edition else None,
                        "clause_number": clause.clause_number,
                        "subclause_number": clause.subclause_number,
                        "clause_title": clause.clause_title,
                        "unit": clause.unit,
                        "min_value": clause.min_value,
                        "max_value": clause.max_value,
                        "test_method": clause.test_method,
                        "verification_status": clause.verification_status,
                    }
            observation = None
            if ra.observation_id is not None:
                obs = self._session.get(MaterialPropertyObservation, ra.observation_id)
                if obs is not None:
                    observation = {
                        "property_name": obs.property_name,
                        "canonical_property": obs.canonical_property,
                        "raw_value": obs.raw_value,
                        "numeric_value": obs.numeric_value,
                        "canonical_unit": obs.canonical_unit,
                        "normalised_value": obs.normalised_value,
                        "measurement_basis": obs.measurement_basis,
                        "test_method": obs.measurement_method,
                        "test_standard": obs.test_standard,
                        "observation_status": obs.observation_status,
                        "evidence_record_id": (
                            str(obs.evidence_record_id)
                            if obs.evidence_record_id
                            else None
                        ),
                    }
            requirements.append(
                {
                    "requirement_code": req.requirement_code if req else None,
                    "preferred_name": req.preferred_name if req else None,
                    "requirement_type": req.requirement_type if req else None,
                    "min_value": req.min_value if req else None,
                    "max_value": req.max_value if req else None,
                    "required_unit": req.required_unit if req else None,
                    "test_method": req.test_method if req else None,
                    "test_standard": req.test_standard if req else None,
                    "standard_detail": standard_detail,
                    "outcome": ra.outcome,
                    "comparability_grade": ra.comparability_grade,
                    "observation": observation,
                    "evidence_record_id": (
                        str(ra.evidence_record_id) if ra.evidence_record_id else None
                    ),
                    "measured_value": ra.measured_value,
                    "measured_unit": ra.measured_unit,
                    "conditions_match": ra.conditions_match,
                    "rationale": ra.rationale,
                    "uncertainty_notes": ra.uncertainty_notes,
                    "further_testing_required": ra.further_testing_required,
                }
            )

        return {
            "title": f"{profile.profile_name} \u2192 {application.preferred_name}",
            "material_profile": {
                "id": str(profile.id),
                "profile_name": profile.profile_name,
                "profile_type": profile.profile_type,
                "material_concept_id": str(profile.material_concept_id),
                "organisation_id": (
                    str(profile.organisation_id) if profile.organisation_id else None
                ),
            },
            "application": {
                "id": str(application.id),
                "application_code": application.application_code,
                "preferred_name": application.preferred_name,
                "industrial_sector": application.industrial_sector,
                "scope": application.scope,
            },
            "assessment": {
                "id": str(assessment.id),
                "assessment_status": assessment.assessment_status,
                "overall_outcome": assessment.overall_outcome,
                "overall_score": assessment.overall_score,
                "summary": assessment.summary,
                "recommendation": assessment.recommendation,
                "further_testing_required": assessment.further_testing_required,
                "assessed_at": (
                    assessment.assessed_at.isoformat()
                    if assessment.assessed_at
                    else None
                ),
            },
            "requirements": requirements,
            "generated_at": datetime.now(UTC).isoformat(),
        }

    def _build_pdf(
        self,
        profile: MaterialProfile,
        application: IndustrialApplication,
        assessment: MaterialApplicationSuitability,
        requirement_assessments: list[ApplicationRequirementAssessment],
    ) -> bytes:
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Heading1"],
            fontSize=17,
            spaceAfter=2,
            textColor=colors.HexColor("#0a2017"),
        )
        heading_style = ParagraphStyle(
            "ReportHeading",
            parent=styles["Heading2"],
            fontSize=11.5,
            spaceBefore=12,
            spaceAfter=4,
            textColor=colors.HexColor("#0a2017"),
        )
        body_style = ParagraphStyle(
            "ReportBody",
            parent=styles["Normal"],
            fontSize=9,
            leading=12.5,
            spaceAfter=5,
        )
        cell_style = ParagraphStyle(
            "ReportCell",
            parent=styles["Normal"],
            fontSize=7.8,
            leading=9.5,
        )
        cell_bold = ParagraphStyle(
            "ReportCellBold",
            parent=cell_style,
            fontName="Helvetica-Bold",
        )

        story = []
        story.append(Paragraph("CIRCUIT", title_style))
        story.append(
            Paragraph(
                "Material \u2192 Application Suitability Assessment Report",
                ParagraphStyle(
                    "Sub",
                    parent=styles["Normal"],
                    fontName="Helvetica-Bold",
                    fontSize=9.5,
                    textColor=colors.HexColor("#334155"),
                    spaceAfter=10,
                ),
            )
        )
        story.append(
            HRFlowable(
                width="100%",
                thickness=1,
                color=colors.HexColor("#0a2017"),
                spaceAfter=8,
            )
        )

        story.append(Paragraph("Assessment summary", heading_style))
        summary_rows = [
            ["Material profile", profile.profile_name],
            ["Profile type", profile.profile_type],
            [
                "Application",
                f"{application.application_code} \u2014 {application.preferred_name}",
            ],
            ["Industrial sector", application.industrial_sector or "\u2014"],
            ["Overall outcome", assessment.overall_outcome or "\u2014"],
            [
                "Overall score",
                f"{assessment.overall_score}%"
                if assessment.overall_score is not None
                else "\u2014",
            ],
            ["Assessment status", assessment.assessment_status],
            [
                "Assessed at",
                assessment.assessed_at.isoformat()
                if assessment.assessed_at
                else "\u2014",
            ],
        ]
        story.append(self._table(summary_rows, cell_style, cell_bold))
        story.append(Spacer(1, 6))

        if assessment.summary:
            story.append(Paragraph("Summary", heading_style))
            story.append(Paragraph(assessment.summary, body_style))
            story.append(Spacer(1, 6))
        if assessment.recommendation:
            story.append(Paragraph("Recommendation", heading_style))
            story.append(Paragraph(assessment.recommendation, body_style))
            story.append(Spacer(1, 6))
        if assessment.further_testing_required:
            story.append(Paragraph("Further testing required", heading_style))
            story.append(Paragraph(assessment.further_testing_required, body_style))
            story.append(Spacer(1, 6))

        story.append(Paragraph("Requirement-level results", heading_style))
        header = [
            Paragraph("Requirement", cell_bold),
            Paragraph("Standard / clause", cell_bold),
            Paragraph("Outcome", cell_bold),
            Paragraph("Comparability", cell_bold),
            Paragraph("Observed value", cell_bold),
            Paragraph("Evidence", cell_bold),
        ]
        data = [header]
        for ra in requirement_assessments:
            req = self._session.get(ApplicationRequirement, ra.requirement_id)
            standard_text = "\u2014"
            if req is not None and req.standard_clause_id is not None:
                clause = self._session.get(StandardClause, req.standard_clause_id)
                if clause is not None:
                    edition = self._session.get(StandardEdition, clause.edition_id)
                    standard = None
                    if edition is not None:
                        standard = self._session.get(Standard, edition.standard_id)
                    sid = standard.standard_id if standard else "\u2014"
                    clause_code = clause.clause_number + (
                        f".{clause.subclause_number}" if clause.subclause_number else ""
                    )
                    standard_text = f"{sid} \u00b7 {clause_code}"
            obs_value = "\u2014"
            evidence = "\u2014"
            if ra.observation_id is not None:
                obs = self._session.get(MaterialPropertyObservation, ra.observation_id)
                if obs is not None:
                    obs_value = (
                        f"{_fmt_number(obs.numeric_value)} {obs.canonical_unit or ''}"
                    ).strip()
                    evidence = (
                        str(obs.evidence_record_id)
                        if obs.evidence_record_id
                        else "\u2014"
                    )
            data.append(
                [
                    Paragraph(_fmt(req.preferred_name if req else None), cell_style),
                    Paragraph(standard_text, cell_style),
                    Paragraph(ra.outcome, cell_style),
                    Paragraph(_fmt(ra.comparability_grade), cell_style),
                    Paragraph(obs_value, cell_style),
                    Paragraph(evidence, cell_style),
                ]
            )
        story.append(self._table(data, cell_style, cell_bold, repeat_rows=1))
        story.append(Spacer(1, 6))

        story.append(Paragraph("Evidence and limitations", heading_style))
        story.append(
            Paragraph(
                "Every result above is traceable to a material observation, a measurement "
                "record, and where applicable a source standard and clause. Observations "
                "are distinguished as verified, pending review, rejected or superseded; "
                "unverified values are not presented as verified. Where a requirement has "
                "no matching observation, the outcome is reported as evidence missing and "
                "no scientific threshold is invented. This report does not constitute a "
                "formal regulatory or certification decision.",
                body_style,
            )
        )
        story.append(Spacer(1, 10))
        story.append(
            HRFlowable(
                width="100%",
                thickness=0.75,
                color=colors.HexColor("#9ca3af"),
                spaceAfter=6,
            )
        )
        story.append(
            Paragraph(
                f"Generated by CIRCUIT \u00b7 {datetime.now(UTC).strftime('%Y-%m-%d %H:%M UTC')} \u00b7 "
                "Organisation-scoped \u00b7 Evidence-based \u00b7 No automatic certification",
                ParagraphStyle(
                    "Footer",
                    parent=styles["Normal"],
                    fontSize=7.5,
                    textColor=colors.HexColor("#6b7280"),
                ),
            )
        )

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=16 * mm,
            rightMargin=16 * mm,
            topMargin=16 * mm,
            bottomMargin=16 * mm,
            title=f"CIRCUIT Suitability Report \u2014 {profile.profile_name} \u2192 {application.preferred_name}",
            author="CIRCUIT",
        )
        doc.build(story)
        return buffer.getvalue()

    def _table(
        self,
        rows: list[list],
        cell_style,
        cell_bold,
        repeat_rows: int = 0,
    ) -> Table:
        table = Table(rows, repeatRows=repeat_rows, hAlign="LEFT")
        style = [
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0a2017")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7.8),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 3.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [colors.white, colors.HexColor("#f8fafc")],
            ),
        ]
        table.setStyle(TableStyle(style))
        return table
