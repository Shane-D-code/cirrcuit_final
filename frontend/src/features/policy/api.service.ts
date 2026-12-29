import { apiClient } from '@/services/api';
import type {
  ApplicabilityConditionCreateInput,
  ApplicabilityEvaluationContext,
  ApplicabilityEvaluationResponse,
  ApplicabilityRule,
  ApplicabilityRuleCreateInput,
  ApplicabilityRuleUpdateInput,
  ComplianceAssessment,
  ComplianceAssessmentCreateInput,
  ComplianceEvidence,
  ComplianceEvidenceCreateInput,
  ComplianceEvidenceUpdateInput,
  ComplianceFinding,
  ComplianceReview,
  ComplianceReviewRequest,
  ExtractionReview,
  ExtractionReviewCreateInput,
  FacilityComplianceProfile,
  FacilityComplianceProfileCreateInput,
  FacilityComplianceProfileUpdateInput,
  ObligationReview,
  ObligationReviewRequest,
  ObligationTransitionRequest,
  OrganisationComplianceProfile,
  OrganisationComplianceProfileCreateInput,
  OrganisationComplianceProfileUpdateInput,
  PolicyAmendment,
  PolicyAmendmentInput,
  PolicyChangeEvent,
  PolicyChangeEventCreateInput,
  ChangeEventReviewRequest,
  ImpactClassificationRequest,
  ImpactClassificationResponse,
  ReassessmentTriggerResponse,
  PolicyClause,
  PolicyClauseCreateInput,
  PolicyClauseUpdateInput,
  PolicyDocument,
  PolicyDocumentCreateInput,
  PolicyDocumentUpdateInput,
  PolicyDocumentVersion,
  PolicyDocumentVersionInput,
  PolicyExtraction,
  PolicyExtractionCreateInput,
  PolicyExtractionUpdateInput,
  PolicyListParams,
  PolicyObligation,
  PolicyObligationCreateInput,
  PolicyObligationUpdateInput,
  RegulatoryAuthority,
  RegulatoryAuthorityCreateInput,
  RegulatoryAuthorityUpdateInput,
  RegulatorySource,
  RegulatorySourceCreateInput,
  RegulatorySourceUpdateInput,
  RuleReview,
  RuleReviewRequest,
} from '@/types/policy';

const BASE = '/policy';

export const policyService = {
  // ── Regulatory authorities ─────────────────────────────────────────────

  async listAuthorities(
    params?: {
      search?: string | null;
      jurisdiction?: string | null;
      verification_status?: string | null;
      limit?: number;
      offset?: number;
    },
  ): Promise<RegulatoryAuthority[]> {
    const response = await apiClient.get<RegulatoryAuthority[]>(
      `${BASE}/authorities`,
      { params },
    );
    return response.data;
  },

  async createAuthority(
    payload: RegulatoryAuthorityCreateInput,
  ): Promise<RegulatoryAuthority> {
    const response = await apiClient.post<RegulatoryAuthority>(
      `${BASE}/authorities`,
      payload,
    );
    return response.data;
  },

  async getAuthority(authorityId: string): Promise<RegulatoryAuthority> {
    const response = await apiClient.get<RegulatoryAuthority>(
      `${BASE}/authorities/${authorityId}`,
    );
    return response.data;
  },

  async updateAuthority(
    authorityId: string,
    payload: RegulatoryAuthorityUpdateInput,
  ): Promise<RegulatoryAuthority> {
    const response = await apiClient.patch<RegulatoryAuthority>(
      `${BASE}/authorities/${authorityId}`,
      payload,
    );
    return response.data;
  },

  // ── Regulatory sources ─────────────────────────────────────────────────

  async listSources(
    params?: {
      authority_id?: string | null;
      limit?: number;
      offset?: number;
    },
  ): Promise<RegulatorySource[]> {
    const response = await apiClient.get<RegulatorySource[]>(
      `${BASE}/sources`,
      { params },
    );
    return response.data;
  },

  async createSource(
    payload: RegulatorySourceCreateInput,
  ): Promise<RegulatorySource> {
    const response = await apiClient.post<RegulatorySource>(
      `${BASE}/sources`,
      payload,
    );
    return response.data;
  },

  async getSource(sourceId: string): Promise<RegulatorySource> {
    const response = await apiClient.get<RegulatorySource>(
      `${BASE}/sources/${sourceId}`,
    );
    return response.data;
  },

  async updateSource(
    sourceId: string,
    payload: RegulatorySourceUpdateInput,
  ): Promise<RegulatorySource> {
    const response = await apiClient.patch<RegulatorySource>(
      `${BASE}/sources/${sourceId}`,
      payload,
    );
    return response.data;
  },

  // ── Policy documents ───────────────────────────────────────────────────

  async listDocuments(params?: PolicyListParams): Promise<PolicyDocument[]> {
    const response = await apiClient.get<PolicyDocument[]>(
      `${BASE}/documents`,
      { params },
    );
    return response.data;
  },

  async createDocument(
    payload: PolicyDocumentCreateInput,
  ): Promise<PolicyDocument> {
    const response = await apiClient.post<PolicyDocument>(
      `${BASE}/documents`,
      payload,
    );
    return response.data;
  },

  async getDocument(documentId: string): Promise<PolicyDocument> {
    const response = await apiClient.get<PolicyDocument>(
      `${BASE}/documents/${documentId}`,
    );
    return response.data;
  },

  async updateDocument(
    documentId: string,
    payload: PolicyDocumentUpdateInput,
  ): Promise<PolicyDocument> {
    const response = await apiClient.patch<PolicyDocument>(
      `${BASE}/documents/${documentId}`,
      payload,
    );
    return response.data;
  },

  async recordDocumentVersion(
    documentId: string,
    payload: PolicyDocumentVersionInput,
  ): Promise<PolicyDocumentVersion> {
    const response = await apiClient.post<PolicyDocumentVersion>(
      `${BASE}/documents/${documentId}/versions`,
      payload,
    );
    return response.data;
  },

  async linkAmendment(
    documentId: string,
    payload: PolicyAmendmentInput,
  ): Promise<PolicyAmendment> {
    const response = await apiClient.post<PolicyAmendment>(
      `${BASE}/documents/${documentId}/amendments`,
      payload,
    );
    return response.data;
  },

  // ── Policy clauses ─────────────────────────────────────────────────────

  async listClauses(
    params?: {
      document_id?: string | null;
      clause_type?: string | null;
      review_status?: string | null;
      verification_status?: string | null;
      limit?: number;
      offset?: number;
    },
  ): Promise<PolicyClause[]> {
    const response = await apiClient.get<PolicyClause[]>(`${BASE}/clauses`, {
      params,
    });
    return response.data;
  },

  async createClause(
    payload: PolicyClauseCreateInput,
  ): Promise<PolicyClause> {
    const response = await apiClient.post<PolicyClause>(
      `${BASE}/clauses`,
      payload,
    );
    return response.data;
  },

  async getClause(clauseId: string): Promise<PolicyClause> {
    const response = await apiClient.get<PolicyClause>(
      `${BASE}/clauses/${clauseId}`,
    );
    return response.data;
  },

  async updateClause(
    clauseId: string,
    payload: PolicyClauseUpdateInput,
  ): Promise<PolicyClause> {
    const response = await apiClient.patch<PolicyClause>(
      `${BASE}/clauses/${clauseId}`,
      payload,
    );
    return response.data;
  },

  // ── Policy extractions (review workspace) ──────────────────────────────

  async listExtractions(
    params?: {
      document_id?: string | null;
      review_status?: string | null;
      limit?: number;
      offset?: number;
    },
  ): Promise<PolicyExtraction[]> {
    const response = await apiClient.get<PolicyExtraction[]>(
      `${BASE}/extractions`,
      { params },
    );
    return response.data;
  },

  async listPendingReview(
    params?: { limit?: number; offset?: number },
  ): Promise<PolicyExtraction[]> {
    const response = await apiClient.get<PolicyExtraction[]>(
      `${BASE}/extractions/pending-review`,
      { params },
    );
    return response.data;
  },

  async createExtraction(
    payload: PolicyExtractionCreateInput,
  ): Promise<PolicyExtraction> {
    const response = await apiClient.post<PolicyExtraction>(
      `${BASE}/extractions`,
      payload,
    );
    return response.data;
  },

  async getExtraction(extractionId: string): Promise<PolicyExtraction> {
    const response = await apiClient.get<PolicyExtraction>(
      `${BASE}/extractions/${extractionId}`,
    );
    return response.data;
  },

  async updateExtraction(
    extractionId: string,
    payload: PolicyExtractionUpdateInput,
  ): Promise<PolicyExtraction> {
    const response = await apiClient.patch<PolicyExtraction>(
      `${BASE}/extractions/${extractionId}`,
      payload,
    );
    return response.data;
  },

  async reviewExtraction(
    extractionId: string,
    payload: ExtractionReviewCreateInput,
  ): Promise<PolicyExtraction> {
    const response = await apiClient.post<PolicyExtraction>(
      `${BASE}/extractions/${extractionId}/review`,
      payload,
    );
    return response.data;
  },

  async listReviews(extractionId: string): Promise<ExtractionReview[]> {
    const response = await apiClient.get<ExtractionReview[]>(
      `${BASE}/extractions/${extractionId}/reviews`,
    );
    return response.data;
  },

  async promoteToClause(
    extractionId: string,
    payload: {
      clause_reference: string;
      clause_type: string;
      clause_text: string;
      clause_title?: string | null;
      page_number?: number | null;
      section_heading?: string | null;
    },
  ): Promise<{ clause: PolicyClause }> {
    const response = await apiClient.post<{ clause: PolicyClause }>(
      `${BASE}/extractions/${extractionId}/promote`,
      payload,
    );
    return response.data;
  },

  // ── Policy obligations ──────────────────────────────────────────────

  async listObligations(params?: {
    document_id?: string | null;
    clause_id?: string | null;
    obligation_category?: string | null;
    approval_state?: string | null;
    verification_state?: string | null;
    material_category_id?: string | null;
    industrial_activity_id?: string | null;
    jurisdiction_id?: string | null;
    limit?: number;
    offset?: number;
  }): Promise<PolicyObligation[]> {
    const response = await apiClient.get<PolicyObligation[]>(
      `${BASE}/obligations`,
      { params },
    );
    return response.data;
  },

  async createObligation(
    payload: PolicyObligationCreateInput,
  ): Promise<PolicyObligation> {
    const response = await apiClient.post<PolicyObligation>(
      `${BASE}/obligations`,
      payload,
    );
    return response.data;
  },

  async getObligation(obligationId: string): Promise<PolicyObligation> {
    const response = await apiClient.get<PolicyObligation>(
      `${BASE}/obligations/${obligationId}`,
    );
    return response.data;
  },

  async updateObligation(
    obligationId: string,
    payload: PolicyObligationUpdateInput,
  ): Promise<PolicyObligation> {
    const response = await apiClient.patch<PolicyObligation>(
      `${BASE}/obligations/${obligationId}`,
      payload,
    );
    return response.data;
  },

  async transitionObligation(
    obligationId: string,
    payload: ObligationTransitionRequest,
  ): Promise<PolicyObligation> {
    const response = await apiClient.post<PolicyObligation>(
      `${BASE}/obligations/${obligationId}/transition`,
      payload,
    );
    return response.data;
  },

  async reviewObligation(
    obligationId: string,
    payload: ObligationReviewRequest,
  ): Promise<PolicyObligation> {
    const response = await apiClient.post<PolicyObligation>(
      `${BASE}/obligations/${obligationId}/review`,
      payload,
    );
    return response.data;
  },

  async listObligationReviews(obligationId: string): Promise<ObligationReview[]> {
    const response = await apiClient.get<ObligationReview[]>(
      `${BASE}/obligations/${obligationId}/reviews`,
    );
    return response.data;
  },

  async listPendingObligationReview(params?: {
    limit?: number;
    offset?: number;
  }): Promise<PolicyObligation[]> {
    const response = await apiClient.get<PolicyObligation[]>(
      `${BASE}/obligations/pending-review`,
      { params },
    );
    return response.data;
  },

  // ── Applicability rules ─────────────────────────────────────────────

  async listApplicabilityRules(params?: {
    obligation_id?: string | null;
    is_active?: boolean | null;
    review_status?: string | null;
    approval_state?: string | null;
    limit?: number;
    offset?: number;
  }): Promise<ApplicabilityRule[]> {
    const response = await apiClient.get<ApplicabilityRule[]>(
      `${BASE}/applicability-rules`,
      { params },
    );
    return response.data;
  },

  async createApplicabilityRule(
    payload: ApplicabilityRuleCreateInput,
  ): Promise<ApplicabilityRule> {
    const response = await apiClient.post<ApplicabilityRule>(
      `${BASE}/applicability-rules`,
      payload,
    );
    return response.data;
  },

  async getApplicabilityRule(ruleId: string): Promise<ApplicabilityRule> {
    const response = await apiClient.get<ApplicabilityRule>(
      `${BASE}/applicability-rules/${ruleId}`,
    );
    return response.data;
  },

  async updateApplicabilityRule(
    ruleId: string,
    payload: ApplicabilityRuleUpdateInput,
  ): Promise<ApplicabilityRule> {
    const response = await apiClient.patch<ApplicabilityRule>(
      `${BASE}/applicability-rules/${ruleId}`,
      payload,
    );
    return response.data;
  },

  async replaceRuleConditions(
    ruleId: string,
    conditions: ApplicabilityConditionCreateInput[],
  ): Promise<ApplicabilityRule> {
    const response = await apiClient.post<ApplicabilityRule>(
      `${BASE}/applicability-rules/${ruleId}/conditions`,
      conditions,
    );
    return response.data;
  },

  async listRuleConditions(ruleId: string): Promise<ApplicabilityConditionCreateInput[]> {
    const response = await apiClient.get<ApplicabilityConditionCreateInput[]>(
      `${BASE}/applicability-rules/${ruleId}/conditions`,
    );
    return response.data;
  },

  async evaluateRule(
    ruleId: string,
    context: ApplicabilityEvaluationContext,
  ): Promise<ApplicabilityEvaluationResponse> {
    const response = await apiClient.post<ApplicabilityEvaluationResponse>(
      `${BASE}/applicability-rules/${ruleId}/evaluate`,
      context,
    );
    return response.data;
  },

  async evaluateObligations(
    obligations: { obligation_id: string; rule_ids: string[] }[],
    context: ApplicabilityEvaluationContext,
  ): Promise<ApplicabilityEvaluationResponse> {
    const response = await apiClient.post<ApplicabilityEvaluationResponse>(
      `${BASE}/applicability-rules/evaluate-obligations`,
      { obligations, context },
    );
    return response.data;
  },

  async transitionRule(
    ruleId: string,
    payload: RuleReviewRequest,
  ): Promise<ApplicabilityRule> {
    const response = await apiClient.post<ApplicabilityRule>(
      `${BASE}/applicability-rules/${ruleId}/transition`,
      payload,
    );
    return response.data;
  },

  async reviewRule(
    ruleId: string,
    payload: RuleReviewRequest,
  ): Promise<ApplicabilityRule> {
    const response = await apiClient.post<ApplicabilityRule>(
      `${BASE}/applicability-rules/${ruleId}/review`,
      payload,
    );
    return response.data;
  },

  async listRuleReviews(ruleId: string): Promise<RuleReview[]> {
    const response = await apiClient.get<RuleReview[]>(
      `${BASE}/applicability-rules/${ruleId}/reviews`,
    );
    return response.data;
  },

  async listPendingRuleReview(params?: {
    limit?: number;
    offset?: number;
  }): Promise<ApplicabilityRule[]> {
    const response = await apiClient.get<ApplicabilityRule[]>(
      `${BASE}/applicability-rules/pending-review`,
      { params },
    );
    return response.data;
  },

  // ── Organisation compliance profiles ────────────────────────────────

  async listOrgProfiles(params?: {
    jurisdiction_id?: string | null;
    limit?: number;
    offset?: number;
  }): Promise<OrganisationComplianceProfile[]> {
    const response = await apiClient.get<OrganisationComplianceProfile[]>(
      `${BASE}/compliance-profiles/organisation`,
      { params },
    );
    return response.data;
  },

  async createOrgProfile(
    payload: OrganisationComplianceProfileCreateInput,
  ): Promise<OrganisationComplianceProfile> {
    const response = await apiClient.post<OrganisationComplianceProfile>(
      `${BASE}/compliance-profiles/organisation`,
      payload,
    );
    return response.data;
  },

  async getOrgProfile(profileId: string): Promise<OrganisationComplianceProfile> {
    const response = await apiClient.get<OrganisationComplianceProfile>(
      `${BASE}/compliance-profiles/organisation/${profileId}`,
    );
    return response.data;
  },

  async updateOrgProfile(
    profileId: string,
    payload: OrganisationComplianceProfileUpdateInput,
  ): Promise<OrganisationComplianceProfile> {
    const response = await apiClient.patch<OrganisationComplianceProfile>(
      `${BASE}/compliance-profiles/organisation/${profileId}`,
      payload,
    );
    return response.data;
  },

  async deleteOrgProfile(profileId: string): Promise<void> {
    await apiClient.delete(
      `${BASE}/compliance-profiles/organisation/${profileId}`,
    );
  },

  async linkOrgObligations(
    profileId: string,
    obligationIds: string[],
  ): Promise<OrganisationComplianceProfile> {
    const response = await apiClient.post<OrganisationComplianceProfile>(
      `${BASE}/compliance-profiles/organisation/${profileId}/obligations`,
      { obligation_ids: obligationIds },
    );
    return response.data;
  },

  // ── Facility compliance profiles ────────────────────────────────────

  async listFacilityProfiles(params?: {
    facility_id?: string | null;
    limit?: number;
    offset?: number;
  }): Promise<FacilityComplianceProfile[]> {
    const response = await apiClient.get<FacilityComplianceProfile[]>(
      `${BASE}/compliance-profiles/facility`,
      { params },
    );
    return response.data;
  },

  async createFacilityProfile(
    payload: FacilityComplianceProfileCreateInput,
  ): Promise<FacilityComplianceProfile> {
    const response = await apiClient.post<FacilityComplianceProfile>(
      `${BASE}/compliance-profiles/facility`,
      payload,
    );
    return response.data;
  },

  async getFacilityProfile(profileId: string): Promise<FacilityComplianceProfile> {
    const response = await apiClient.get<FacilityComplianceProfile>(
      `${BASE}/compliance-profiles/facility/${profileId}`,
    );
    return response.data;
  },

  async getFacilityProfileByFacility(facilityId: string): Promise<FacilityComplianceProfile> {
    const response = await apiClient.get<FacilityComplianceProfile>(
      `${BASE}/compliance-profiles/facility/by-facility/${facilityId}`,
    );
    return response.data;
  },

  async updateFacilityProfile(
    profileId: string,
    payload: FacilityComplianceProfileUpdateInput,
  ): Promise<FacilityComplianceProfile> {
    const response = await apiClient.patch<FacilityComplianceProfile>(
      `${BASE}/compliance-profiles/facility/${profileId}`,
      payload,
    );
    return response.data;
  },

  async deleteFacilityProfile(profileId: string): Promise<void> {
    await apiClient.delete(
      `${BASE}/compliance-profiles/facility/${profileId}`,
    );
  },

  async linkFacilityObligations(
    profileId: string,
    obligationIds: string[],
  ): Promise<FacilityComplianceProfile> {
    const response = await apiClient.post<FacilityComplianceProfile>(
      `${BASE}/compliance-profiles/facility/${profileId}/obligations`,
      { obligation_ids: obligationIds },
    );
    return response.data;
  },

  // ── Compliance assessments ──────────────────────────────────────────

  async listAssessments(params?: {
    facility_id?: string | null;
    material_category_id?: string | null;
    status?: string | null;
    jurisdiction_id?: string | null;
    limit?: number;
    offset?: number;
  }): Promise<ComplianceAssessment[]> {
    const response = await apiClient.get<ComplianceAssessment[]>(
      `${BASE}/compliance-assessments`,
      { params },
    );
    return response.data;
  },

  async createAssessment(
    payload: ComplianceAssessmentCreateInput,
  ): Promise<ComplianceAssessment> {
    const response = await apiClient.post<ComplianceAssessment>(
      `${BASE}/compliance-assessments`,
      payload,
    );
    return response.data;
  },

  async getAssessment(assessmentId: string): Promise<ComplianceAssessment> {
    const response = await apiClient.get<ComplianceAssessment>(
      `${BASE}/compliance-assessments/${assessmentId}`,
    );
    return response.data;
  },

  async runAssessment(
    assessmentId: string,
    context: Record<string, unknown>,
  ): Promise<ComplianceAssessment> {
    const response = await apiClient.post<ComplianceAssessment>(
      `${BASE}/compliance-assessments/${assessmentId}/run`,
      { context },
    );
    return response.data;
  },

  async reassessAssessment(
    assessmentId: string,
    context: Record<string, unknown>,
  ): Promise<ComplianceAssessment> {
    const response = await apiClient.post<ComplianceAssessment>(
      `${BASE}/compliance-assessments/${assessmentId}/reassess`,
      { context },
    );
    return response.data;
  },

  async shouldReassess(assessmentId: string): Promise<Record<string, unknown>> {
    const response = await apiClient.get<Record<string, unknown>>(
      `${BASE}/compliance-assessments/${assessmentId}/should-reassess`,
    );
    return response.data;
  },

  async listFindings(
    assessmentId: string,
    params?: {
      applicability_result?: string | null;
      status?: string | null;
      limit?: number;
      offset?: number;
    },
  ): Promise<ComplianceFinding[]> {
    const response = await apiClient.get<ComplianceFinding[]>(
      `${BASE}/compliance-assessments/${assessmentId}/findings`,
      { params },
    );
    return response.data;
  },

  async addEvidence(
    findingId: string,
    payload: ComplianceEvidenceCreateInput,
  ): Promise<ComplianceEvidence> {
    const response = await apiClient.post<ComplianceEvidence>(
      `${BASE}/compliance-assessments/findings/${findingId}/evidence`,
      payload,
    );
    return response.data;
  },

  async listEvidence(
    findingId: string,
    params?: {
      verification_state?: string | null;
      limit?: number;
      offset?: number;
    },
  ): Promise<ComplianceEvidence[]> {
    const response = await apiClient.get<ComplianceEvidence[]>(
      `${BASE}/compliance-assessments/findings/${findingId}/evidence`,
      { params },
    );
    return response.data;
  },

  async verifyEvidence(
    evidenceId: string,
    payload: ComplianceEvidenceUpdateInput,
  ): Promise<ComplianceEvidence> {
    const response = await apiClient.patch<ComplianceEvidence>(
      `${BASE}/compliance-assessments/evidence/${evidenceId}`,
      payload,
    );
    return response.data;
  },

  async reviewAssessment(
    assessmentId: string,
    payload: ComplianceReviewRequest,
  ): Promise<ComplianceAssessment> {
    const response = await apiClient.post<ComplianceAssessment>(
      `${BASE}/compliance-assessments/${assessmentId}/review`,
      payload,
    );
    return response.data;
  },

  async listAssessmentReviews(assessmentId: string): Promise<ComplianceReview[]> {
    const response = await apiClient.get<ComplianceReview[]>(
      `${BASE}/compliance-assessments/${assessmentId}/reviews`,
    );
    return response.data;
  },

  // ── ML / Retrieval / RAG ──────────────────────────────────────────────
   

  async retrieve(
    payload: {
      query: string;
      search_type?: string;
      limit?: number;
      offset?: number;
      jurisdiction?: string | null;
      document_type?: string | null;
      query_embedding?: number[] | null;
    },
  ): Promise<Record<string, unknown>[]> {
     
    const response = await apiClient.post<Record<string, unknown>[]>(
      `${BASE}/ml/retrieve`,
      payload,
    );
    return response.data;
  },

  async ragQuestion(
    payload: {
      question: string;
      search_type?: string;
      limit?: number;
      jurisdiction?: string | null;
      document_type?: string | null;
    },
  ): Promise<{
    question: string;
    answer: string;
    citations: Record<string, unknown>[];
    missing_information: string[];
    is_authoritative: boolean;
    search_type: string;
  }> {
     
    const response = await apiClient.post(`${BASE}/ml/rag`, payload);
    return response.data;
  },

  async listRetrievalQueries(params?: {
    limit?: number;
    offset?: number;
  }): Promise<Record<string, unknown>[]> {
     
    const response = await apiClient.get<Record<string, unknown>[]>(
      `${BASE}/ml/retrieval-queries`,
      { params },
    );
    return response.data;
  },

  async listModels(params?: {
    model_type?: string | null;
    deployment_status?: string | null;
    approval_status?: string | null;
    limit?: number;
    offset?: number;
  }): Promise<Record<string, unknown>[]> {
     
    const response = await apiClient.get<Record<string, unknown>[]>(
      `${BASE}/ml/models`,
      {
        params,
      },
    );
    return response.data;
  },

  async createModel(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
     
    const response = await apiClient.post<Record<string, unknown>>(
      `${BASE}/ml/models`,
      payload,
    );
    return response.data;
  },

  async listDatasets(params?: {
    limit?: number;
    offset?: number;
  }): Promise<Record<string, unknown>[]> {
     
    const response = await apiClient.get<Record<string, unknown>[]>(
      `${BASE}/ml/datasets`,
      {
        params,
      },
    );
    return response.data;
  },

  async createDataset(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
     
    const response = await apiClient.post<Record<string, unknown>>(
      `${BASE}/ml/datasets`,
      payload,
    );
    return response.data;
  },

  async listEvaluations(params?: {
    model_id?: string | null;
    dataset_version_id?: string | null;
    approval_status?: string | null;
    limit?: number;
    offset?: number;
  }): Promise<Record<string, unknown>[]> {
     
    const response = await apiClient.get<Record<string, unknown>[]>(
      `${BASE}/ml/evaluations`,
      { params },
    );
    return response.data;
  },

  async createEvaluation(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    const response = await apiClient.post<Record<string, unknown>>(
      `${BASE}/ml/evaluations`,
      payload,
    );
    return response.data;
  },

  // ── Change Intelligence ───────────────────────────────────────────────

  async listChangeEvents(params?: {
    change_type?: string | null;
    impact_classification?: string | null;
    review_status?: string | null;
    ai_suggested?: boolean | null;
    limit?: number;
    offset?: number;
  }): Promise<PolicyChangeEvent[]> {
    const response = await apiClient.get<PolicyChangeEvent[]>(
      `${BASE}/change-intelligence`,
      { params },
    );
    return response.data;
  },

  async createChangeEvent(payload: PolicyChangeEventCreateInput): Promise<PolicyChangeEvent> {
    const response = await apiClient.post<PolicyChangeEvent>(
      `${BASE}/change-intelligence`,
      payload,
    );
    return response.data;
  },

  async getChangeEvent(eventId: string): Promise<PolicyChangeEvent> {
    const response = await apiClient.get<PolicyChangeEvent>(
      `${BASE}/change-intelligence/${eventId}`,
    );
    return response.data;
  },

  async reviewChangeEvent(
    eventId: string,
    payload: ChangeEventReviewRequest,
  ): Promise<PolicyChangeEvent> {
    const response = await apiClient.post<PolicyChangeEvent>(
      `${BASE}/change-intelligence/${eventId}/review`,
      payload,
    );
    return response.data;
  },

  async classifyImpact(payload: ImpactClassificationRequest): Promise<ImpactClassificationResponse> {
    const response = await apiClient.post<ImpactClassificationResponse>(
      `${BASE}/change-intelligence/classify-impact`,
      payload,
    );
    return response.data;
  },

  async shouldReassessChangeEvent(eventId: string): Promise<ReassessmentTriggerResponse> {
    const response = await apiClient.post<ReassessmentTriggerResponse>(
      `${BASE}/change-intelligence/${eventId}/should-reassess`,
      {},
    );
    return response.data;
  },
};


