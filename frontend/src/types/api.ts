export interface ApiErrorDetail {
  loc: string[];
  message: string;
  type: string;
}

export interface ApiErrorPayload {
  error: {
    code: string;
    message: string;
    details: ApiErrorDetail[] | unknown | null;
    request_id: string | null;
  };
}

export interface HealthResponse {
  status: 'ok';
  service: string;
  version: string;
  environment: string;
  timestamp: string;
}

export interface ReadinessResponse {
  status: 'ok' | 'not_ready';
  service: string;
  version: string;
  checks: {
    database: 'ok' | 'unavailable';
    postgis: 'enabled' | 'missing' | 'unknown';
    postgis_version: string | null;
  };
  timestamp: string;
}
