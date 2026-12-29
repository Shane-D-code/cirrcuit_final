import { useCallback, useEffect, useState } from 'react';
import { ingestionService } from '@/services/ingestion.service';
import { knowledgeGraphService } from '@/features/knowledge-graph/api.service';
import { materialIntelligenceService } from '@/features/material-intelligence/api.service';
import { applicationSuitabilityService } from '@/features/application-suitability/api.service';
import { standardsService } from '@/features/standards/api.service';
import { reportsService } from '@/features/reports/api.service';

export interface OverviewMetric {
  label: string;
  value: number | null;
  to: string;
  error: string | null;
}

export interface OverviewMetrics {
  totalResources: OverviewMetric;
  registeredFacilities: OverviewMetric;
  materialProfiles: OverviewMetric;
  assessments: OverviewMetric;
  publishedStandards: OverviewMetric;
  reportsGenerated: OverviewMetric;
  pendingEvidenceReviews: OverviewMetric;
}

export interface ActionItem {
  id: string;
  title: string;
  category: string;
  status: string;
  to: string;
}

async function safeCount(fn: () => Promise<unknown>): Promise<number | null> {
  try {
    const result = await fn();
    if (result != null && typeof result === 'object' && 'total' in result) {
      return (result as { total?: number }).total ?? null;
    }
    if (Array.isArray(result)) return result.length;
    return null;
  } catch {
    return null;
  }
}

export function useOverviewMetrics() {
  const [metrics, setMetrics] = useState<OverviewMetrics>({
    totalResources: { label: 'Resources', value: 0, to: '/resources/documents', error: null },
    registeredFacilities: { label: 'Facilities', value: 0, to: '/network/facilities', error: null },
    materialProfiles: { label: 'Material profiles', value: 0, to: '/resources/materials', error: null },
    assessments: { label: 'Assessments', value: 0, to: '/assessments/history', error: null },
    publishedStandards: { label: 'Published standards', value: 0, to: '/standards/library', error: null },
    reportsGenerated: { label: 'Reports', value: 0, to: '/assessments/reports', error: null },
    pendingEvidenceReviews: { label: 'Pending evidence reviews', value: 0, to: '/resources/materials/aliases', error: null },
  });
  const [actionItems, setActionItems] = useState<ActionItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  const fetchMetrics = useCallback(async () => {
    setIsLoading(true);
    try {
      const [
        docsCount,
        facilitiesCount,
        profilesCount,
        assessmentsResult,
        publishedStandardsResult,
        reportsCount,
        failedJobsResult,
        unverifiedStandardsResult,
        pendingReviewsResult,
      ] = await Promise.allSettled([
        safeCount(() => ingestionService.listDocuments({ page_size: 1 })),
        safeCount(() => knowledgeGraphService.listFacilities()),
        safeCount(() => materialIntelligenceService.listProfiles({ page_size: 1 })),
        applicationSuitabilityService.listSuitabilityAssessments(),
        standardsService.listStandards({ status: 'PUBLISHED' }),
        safeCount(() => reportsService.listReports({ page_size: 1 })),
        ingestionService.listJobs
          ? ingestionService.listJobs({ status: 'FAILED', page_size: 5 })
          : Promise.resolve({ items: [], total: 0, page: 1, page_size: 5, total_pages: 0 }),
        standardsService.listStandards({ verification_status: 'unverified', limit: 5 }),
        materialIntelligenceService.pendingReviewCount(),
      ]);

      setMetrics((prev) => ({
        totalResources: {
          ...prev.totalResources,
          value: docsCount.status === 'fulfilled' ? docsCount.value : null,
        },
        registeredFacilities: {
          ...prev.registeredFacilities,
          value: facilitiesCount.status === 'fulfilled' ? facilitiesCount.value : null,
        },
        materialProfiles: {
          ...prev.materialProfiles,
          value: profilesCount.status === 'fulfilled' ? profilesCount.value : null,
        },
        assessments: {
          ...prev.assessments,
          value:
            assessmentsResult.status === 'fulfilled'
              ? assessmentsResult.value.length
              : null,
        },
        publishedStandards: {
          ...prev.publishedStandards,
          value:
            publishedStandardsResult.status === 'fulfilled'
              ? publishedStandardsResult.value.length
              : null,
        },
        reportsGenerated: {
          ...prev.reportsGenerated,
          value: reportsCount.status === 'fulfilled' ? reportsCount.value : null,
        },
        pendingEvidenceReviews: {
          ...prev.pendingEvidenceReviews,
          value:
            pendingReviewsResult.status === 'fulfilled'
              ? pendingReviewsResult.value.pending_review_count
              : null,
        },
      }));

      const items: ActionItem[] = [];

      if (failedJobsResult.status === 'fulfilled') {
        for (const job of failedJobsResult.value.items ?? []) {
          items.push({
            id: `job-${job.id}`,
            title: `Ingestion job ${job.job_type.toLowerCase()} requires retry`,
            category: 'Document ingestion',
            status: job.status,
            to: '/resources/documents',
          });
        }
      }

      if (assessmentsResult.status === 'fulfilled') {
        for (const assessment of assessmentsResult.value) {
          if (
            assessment.overall_outcome === 'REQUIRES_TECHNICAL_REVIEW' ||
            assessment.assessment_status === 'REQUIRES_REVIEW'
          ) {
            items.push({
              id: `assessment-${assessment.id}`,
              title: 'Suitability assessment requires technical review',
              category: 'Assessment',
              status: assessment.overall_outcome ?? assessment.assessment_status,
              to: '/assessments/history',
            });
          }
        }
      }

      if (unverifiedStandardsResult.status === 'fulfilled') {
        for (const standard of unverifiedStandardsResult.value) {
          items.push({
            id: `standard-${standard.id}`,
            title: `${standard.standard_id} — ${standard.title}`,
            category: 'Standards review',
            status: standard.verification_status ?? 'UNVERIFIED',
            to: `/standards/${standard.id}`,
          });
        }
      }

      setActionItems(items.slice(0, 6));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchMetrics();
  }, [fetchMetrics]);

  return { metrics, actionItems, isLoading, refetch: fetchMetrics };
}
