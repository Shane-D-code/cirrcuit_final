import axios from 'axios';
import type { ApiErrorDetail, ApiErrorPayload } from '@/types';

interface ApiRequestErrorOptions {
  status: number | null;
  code: string;
  details?: ApiErrorDetail[] | null;
  requestId?: string | null;
}

export class ApiRequestError extends Error {
  readonly status: number | null;
  readonly code: string;
  readonly details: ApiErrorDetail[] | null;
  readonly requestId: string | null;

  constructor(message: string, options: ApiRequestErrorOptions) {
    super(message);
    this.name = 'ApiRequestError';
    this.status = options.status;
    this.code = options.code;
    this.details = options.details ?? null;
    this.requestId = options.requestId ?? null;
  }
}

function isApiErrorPayload(value: unknown): value is ApiErrorPayload {
  if (!value || typeof value !== 'object' || !('error' in value)) {
    return false;
  }
  const error = (value as { error?: unknown }).error;
  if (!error || typeof error !== 'object') {
    return false;
  }
  const candidate = error as { code?: unknown; message?: unknown };
  return typeof candidate.code === 'string' && typeof candidate.message === 'string';
}

function isApiErrorDetail(value: unknown): value is ApiErrorDetail {
  if (!value || typeof value !== 'object') {
    return false;
  }
  const detail = value as { loc?: unknown; message?: unknown; type?: unknown };
  return (
    Array.isArray(detail.loc) &&
    detail.loc.every((part) => typeof part === 'string') &&
    typeof detail.message === 'string' &&
    typeof detail.type === 'string'
  );
}

export function getApiError(error: unknown): ApiRequestError {
  if (error instanceof ApiRequestError) {
    return error;
  }

  if (axios.isAxiosError(error)) {
    if (!error.response) {
      return new ApiRequestError(
        'Unable to reach the CIRCUIT API. Check your connection and that the backend service is running.',
        { status: null, code: 'network_error' },
      );
    }

    const { status, data } = error.response;
    if (isApiErrorPayload(data)) {
      const details = Array.isArray(data.error.details)
        ? data.error.details.filter(isApiErrorDetail)
        : null;
      return new ApiRequestError(data.error.message, {
        status,
        code: data.error.code,
        details,
        requestId: data.error.request_id,
      });
    }

    return new ApiRequestError(
      'The request could not be completed. Please try again in a moment.',
      { status, code: 'request_failed' },
    );
  }

  if (error instanceof Error) {
    return new ApiRequestError(error.message, { status: null, code: 'unexpected_error' });
  }

  return new ApiRequestError('An unexpected error occurred. Please try again.', {
    status: null,
    code: 'unexpected_error',
  });
}

export function extractFieldErrors(error: ApiRequestError): Record<string, string> {
  const fieldErrors: Record<string, string> = {};
  if (!error.details) {
    return fieldErrors;
  }
  for (const detail of error.details) {
    const field = detail.loc[detail.loc.length - 1];
    if (!field || field === 'body') {
      continue;
    }
    const message = detail.message.replace(/^Value error,\s*/i, '');
    if (!(field in fieldErrors)) {
      fieldErrors[field] = message;
    }
  }
  return fieldErrors;
}
