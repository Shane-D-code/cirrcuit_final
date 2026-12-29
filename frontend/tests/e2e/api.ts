// RC4.2 E2E test helper: real backend API client over Playwright's
// APIRequestContext.  No frontend mocks are used; every call hits the running
// uvicorn server on http://localhost:8000/api/v1.

import type { APIRequestContext, APIResponse } from "@playwright/test";

const API_BASE = "http://localhost:8000/api/v1";

export type TestUser = {
  email: string;
  password: string;
  fullName: string;
  organisationName: string;
};

export class ApiClient {
  constructor(private readonly request: APIRequestContext) {}

  async post(path: string, body?: unknown, token?: string): Promise<APIResponse> {
    return this.request.post(`${API_BASE}${path}`, {
      data: body,
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
  }

  async get(path: string, token?: string): Promise<APIResponse> {
    return this.request.get(`${API_BASE}${path}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
  }

  async patch(path: string, body?: unknown, token?: string): Promise<APIResponse> {
    return this.request.patch(`${API_BASE}${path}`, {
      data: body,
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
  }

  async delete(path: string, token?: string): Promise<APIResponse> {
    return this.request.delete(`${API_BASE}${path}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
  }

  /** Register a fresh organisation + administrator user. */
  async register(user: TestUser): Promise<APIResponse> {
    return this.post("/auth/register", {
      email: user.email,
      password: user.password,
      full_name: user.fullName,
      organisation_name: user.organisationName,
    });
  }

  /** Login and return the access token (refresh cookie is stored in context). */
  async login(user: TestUser): Promise<string> {
    let last: APIResponse | undefined;
    for (let attempt = 0; attempt < 8; attempt++) {
      const res = await this.post("/auth/login", {
        email: user.email,
        password: user.password,
      });
      if (res.ok()) {
        const json = await res.json();
        return json.access_token as string;
      }
      last = res;
      if (res.status() === 429) {
        await new Promise((r) => setTimeout(r, 3000 * (attempt + 1)));
        continue;
      }
      throw new Error(
        `Login failed for ${user.email}: ${res.status()} ${await res.text()}`
      );
    }
    throw new Error(
      `Login failed for ${user.email}: ${last?.status()} ${await last?.text()}`
    );
  }

  async me(token: string): Promise<APIResponse> {
    return this.get("/auth/me", token);
  }

  async refresh(): Promise<APIResponse> {
    return this.post("/auth/refresh");
  }

  async logout(): Promise<APIResponse> {
    return this.post("/auth/logout");
  }

  /** Upload a document (multipart/form-data built manually for reliability). */
  async uploadDocument(
    token: string,
    file: { name: string; mimeType: string; buffer: Buffer },
    opts?: {
      documentCategory?: string;
      description?: string;
      sourceReference?: string;
    }
  ): Promise<APIResponse> {
    const boundary = "----CIRCUITE2EBOUNDARY" + Date.now();
    const parts: Buffer[] = [];

    const field = (name: string, value: string) => {
      parts.push(
        Buffer.from(
          `--${boundary}\r\nContent-Disposition: form-data; name="${name}"\r\n\r\n${value}\r\n`
        )
      );
    };

    field("document_category", opts?.documentCategory ?? "");
    field("description", opts?.description ?? "");
    field("source_reference", opts?.sourceReference ?? "");

    parts.push(
      Buffer.from(
        `--${boundary}\r\nContent-Disposition: form-data; name="file"; filename="${file.name}"\r\nContent-Type: ${file.mimeType}\r\n\r\n`
      )
    );
    parts.push(file.buffer);
    parts.push(Buffer.from(`\r\n--${boundary}--\r\n`));

    return this.request.post(`${API_BASE}/ingestion/documents`, {
      data: Buffer.concat(parts),
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": `multipart/form-data; boundary=${boundary}`,
      },
    });
  }

  async getDocument(documentId: string, token: string): Promise<APIResponse> {
    return this.get(`/ingestion/documents/${documentId}`, token);
  }

  async getDocumentJobs(documentId: string, token: string): Promise<APIResponse> {
    return this.get(`/ingestion/documents/${documentId}/jobs`, token);
  }

  async getExtraction(documentId: string, token: string): Promise<APIResponse> {
    return this.get(`/ingestion/documents/${idOrUuid(documentId)}/extraction`, token);
  }

  async materialize(
    documentId: string,
    token: string,
    body?: { promoteAll?: boolean; profileName?: string; profileType?: string }
  ): Promise<APIResponse> {
    const qs = new URLSearchParams();
    if (body?.promoteAll) qs.set("promote_all", "true");
    if (body?.profileName) qs.set("profile_name", body.profileName);
    if (body?.profileType) qs.set("profile_type", body.profileType);
    const path = `/ingestion/documents/${idOrUuid(documentId)}/materialize${
      qs.toString() ? "?" + qs.toString() : ""
    }`;
    return this.post(path, undefined, token);
  }

  async getDocumentProperties(documentId: string, token: string): Promise<APIResponse> {
    return this.get(
      `/ingestion/documents/${idOrUuid(documentId)}/properties`,
      token
    );
  }

  async getDocumentMaterials(documentId: string, token: string): Promise<APIResponse> {
    return this.get(
      `/ingestion/documents/${idOrUuid(documentId)}/materials`,
      token
    );
  }

  async getDocumentEvents(documentId: string, token: string): Promise<APIResponse> {
    return this.get(`/ingestion/documents/${idOrUuid(documentId)}/events`, token);
  }

  // ---- Material intelligence ----

  async getProfiles(token: string): Promise<APIResponse> {
    return this.get("/material-intelligence/profiles", token);
  }

  async getProfileObservations(profileId: string, token: string): Promise<APIResponse> {
    return this.get(`/material-intelligence/profiles/${profileId}/observations`, token);
  }

  async reviewObservation(
    observationId: string,
    token: string,
    confirmed: boolean,
    reviewNotes?: string
  ): Promise<APIResponse> {
    return this.post(
      `/material-intelligence/observations/${observationId}/review`,
      { confirmed, review_notes: reviewNotes },
      token
    );
  }

  // ---- Standards ----

  async createStandard(token: string, body: unknown): Promise<APIResponse> {
    return this.post("/standards", body, token);
  }

  async createEdition(
    standardId: string,
    token: string,
    body: unknown
  ): Promise<APIResponse> {
    return this.post(
      `/standards/${idOrUuid(standardId)}/editions`,
      body,
      token
    );
  }

  async createClause(
    standardId: string,
    editionId: string,
    token: string,
    body: unknown
  ): Promise<APIResponse> {
    return this.post(
      `/standards/${idOrUuid(standardId)}/editions/${idOrUuid(editionId)}/clauses`,
      body,
      token
    );
  }

  async reviewStandard(
    standardId: string,
    token: string,
    status: string,
    notes?: string
  ): Promise<APIResponse> {
    return this.post(
      `/standards/${idOrUuid(standardId)}/review`,
      { status, review_notes: notes },
      token
    );
  }

  // ---- Compliance ----

  async createComplianceAssessment(token: string, body: unknown): Promise<APIResponse> {
    return this.post("/policy/compliance-assessments", body, token);
  }

  async listComplianceAssessments(token: string): Promise<APIResponse> {
    return this.get("/policy/compliance-assessments", token);
  }

  // ---- Listings / commercial (existing workflows) ----

  async createSupplyListing(token: string, body: unknown): Promise<APIResponse> {
    return this.post("/listings/supply", body, token);
  }

  async createDemandListing(token: string, body: unknown): Promise<APIResponse> {
    return this.post("/listings/demand", body, token);
  }
}

function idOrUuid(value: string): string {
  // Accept either a raw UUID or an id that already includes type prefix.
  return value;
}

export function makeTestUser(suffix: string): TestUser {
  const email = `e2e-${suffix}@example.com`;
  return {
    email,
    password: "TestPass12345",
    fullName: `E2E Tester ${suffix}`,
    organisationName: `E2E Test Org ${suffix}`,
  };
}
