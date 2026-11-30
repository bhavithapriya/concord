import type {
  AuditEvent,
  AuditVerificationResponse,
  CaseStatus,
  FeedbackListResponse,
  FeedbackRequest,
  FeedbackResponse,
  FhirConversionResponse,
  MatchingRequest,
  MatchingResponse,
  MatchResultId,
  Patient,
  PatientResponse,
  PendingReviewQueue,
  ResolutionCase,
  RevealRequest,
  RevealResponse,
  RevealStatusResponse,
  ReviewId,
  ReviewRequest,
  ReviewResponse,
  SessionInfo,
  SystemStatus,
  Thresholds,
} from "./types";

import { CASES, PATIENTS, SESSIONS, SYSTEM } from "./mock";

// =====================================================
// INGESTION TYPES
// =====================================================

export interface IngestionIssue {
  record_number: number;
  source_patient_id?: string | null;
  field: string;
  message: string;
}

export interface IngestedSourceRecord {
  record_number: number;
  concord_patient_id: string;
  source_record_id: string;
  source_patient_id: string;
}

export interface IngestionResponse {
  dataset_name: string;
  source_system: string;
  total_records_received: number;
  source_rows_received: number;
  processed_records: number;
  rejected_records: number;
  validation_warnings: IngestionIssue[];
  errors: IngestionIssue[];
  records: IngestedSourceRecord[];
  clinical_records_saved: Record<string, number>;
   skipped_records: number;
}

export interface PatientSourceRecord {
  source_record_id: string;
  concord_patient_id: string;
  source_system: string;
  source_patient_id: string;
}

// =====================================================
// FHIR DASHBOARD INTERFACE
// =====================================================

export interface FhirDashboardSummary {
  server: string;

  status: "connected" | "partial" | "unavailable";

  total_resources: number;

  resource_counts: Record<string, number | null>;

  errors: Record<string, string>;
}

// =====================================================
// SYSTEM HEALTH INTERFACE
// =====================================================

export interface SystemHealth {
  overall_status: "healthy" | "degraded" | "unavailable";

  services: {
    backend: "healthy" | "unavailable";
    database: "connected" | "unavailable";
    hapi_fhir: "connected" | "unavailable";
  };

  last_checked: string;
}

// =====================================================
// DASHBOARD TYPES
// =====================================================

export interface DashboardSummary {
  patients: {
    total: number;
  };

  sources: {
    total: number;
    by_hospital: Record<string, number>;
  };

  matching: {
    total: number;
    by_decision: Record<string, number>;
  };

  reviews: {
    pending: number;
    completed: number;
    human_match: number;
    human_no_match: number;
  };

  feedback: {
    total: number;
  };

  clinical_records: {
    encounters: number;
    conditions: number;
    medications: number;
    observations: number;
    procedures: number;
    allergies: number;
    total: number;
  };

  // HAPI FHIR statistics
  fhir: FhirDashboardSummary;
}

// =====================================================
// API ERROR
// =====================================================

export class ApiError extends Error {
  constructor(
    public status: number,
    public path: string,
    message?: string,
    public details?: unknown
  ) {
    super(message ?? `API ${status} on ${path}`);
    this.name = "ApiError";
  }
}

// =====================================================
// API INTERFACE
// =====================================================

/** Everything the UI needs from the backend. The browser talks ONLY to FastAPI. */

export interface Api {
  listCases(): Promise<ResolutionCase[]>;

  listPatients(limit?: number, offset?: number): Promise<Patient[]>;

  listPatientSources(sourceSystem?: string, limit?: number, offset?: number): Promise<PatientSourceRecord[]>;

  getPatient(id: string): Promise<PatientResponse>;

  listSessions(): Promise<SessionInfo[]>;

  systemStatus(): Promise<SystemStatus[]>;

  // Dashboard
  getDashboardSummary(): Promise<DashboardSummary>;
  getSystemHealth(): Promise<SystemHealth>;

  decide(
    id: string,
    status: CaseStatus,
    note: string
  ): Promise<void>;

  correctField(
    id: string,
    field: string,
    side: "a" | "b",
    value: string,
    note: string
  ): Promise<void>;

  saveThresholds(
    t: Thresholds,
    note: string
  ): Promise<void>;

  revokeSession(id: string): Promise<void>;

  ingestDataset(
    file: File,
    sourceSystem: string
  ): Promise<IngestionResponse>;

  runMatching(
    request: MatchingRequest
  ): Promise<MatchingResponse>;

  convertPatientToFhir(
    patientId: string
  ): Promise<FhirConversionResponse>;

  getPendingReviews(
    limit?: number,
    offset?: number
  ): Promise<PendingReviewQueue>;

  submitHumanDecision(
    matchResultId: MatchResultId,
    request: ReviewRequest
  ): Promise<ReviewResponse>;

  submitFeedback(
    reviewId: ReviewId,
    request: FeedbackRequest
  ): Promise<FeedbackResponse>;

  getFeedback(
    reviewId: ReviewId
  ): Promise<FeedbackListResponse>;

  revealPatientData(
    reason: string,
    durationSeconds?: number,
    patientId?: string
  ): Promise<RevealResponse>;

  hidePatientData(patientId?: string): Promise<RevealStatusResponse>;

  getPatientRevealStatus(patientId?: string): Promise<RevealStatusResponse>;

  listAuditEvents(
    category?: string,
    user?: string,
    limit?: number
  ): Promise<AuditEvent[]>;

  verifyAuditIntegrity(): Promise<AuditVerificationResponse>;

  getThresholds(): Promise<Thresholds>;
}

// =====================================================
// AUTHENTICATION API
// =====================================================

export interface AuthUser {
  id: string;
  email: string;
  is_active: boolean;
  is_admin: boolean;
  role?: "Administrator" | "Clinical Reviewer" | "Interoperability Operator" | "Auditor";
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
}

export async function login(
  email: string,
  password: string
): Promise<AuthUser> {
  const form = new URLSearchParams();
  form.set("username", email);
  form.set("password", password);

  clearAuthToken();
  const response = await req<AuthTokenResponse>("/auth/login", {
    method: "POST",
    headers: {
      "Content-Type": "application/x-www-form-urlencoded",
    },
    body: form,
  });

  setAuthToken(response.access_token);
  try {
    return await getCurrentUser();
  } catch (error) {
    clearAuthToken();
    throw error;
  }
}

export async function getCurrentUser(): Promise<AuthUser> {
  return req<AuthUser>("/auth/me");
}

export function logout(): void {
  clearAuthToken();
}

// =====================================================
// API BASE CONFIGURATION
// =====================================================

const configuredBase = process.env.NEXT_PUBLIC_API_BASE_URL
  ?.trim()
  .replace(/\/+$/, "");

const BASE = configuredBase
  ? configuredBase.endsWith("/api/v1")
    ? configuredBase
    : configuredBase.endsWith("/api")
      ? `${configuredBase}/v1`
      : `${configuredBase}/api/v1`
  : undefined;

export const isMock = !BASE;

// =====================================================
// AUTHENTICATION TOKEN MANAGEMENT
// =====================================================

const AUTH_TOKEN_KEY = "concord_access_token";

export function getAuthToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(AUTH_TOKEN_KEY);
}

export function setAuthToken(token: string): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(AUTH_TOKEN_KEY, token);
}

export function clearAuthToken(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(AUTH_TOKEN_KEY);
}

// =====================================================
// COMMON HTTP REQUEST FUNCTION
// =====================================================

async function req<T>(
  path: string,
  init?: RequestInit
): Promise<T> {
  if (!BASE) {
    throw new ApiError(
      0,
      path,
      "Configure NEXT_PUBLIC_API_BASE_URL to use the Concord API."
    );
  }

  const headers = new Headers(init?.headers);
  const token = getAuthToken();

  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const multipart =
    typeof FormData !== "undefined" &&
    init?.body instanceof FormData;

  if (multipart) {
    headers.delete("Content-Type");
  } else if (init?.body instanceof URLSearchParams) {
    headers.set("Content-Type", "application/x-www-form-urlencoded");
  } else if (!headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${BASE}${path}`, {
    credentials: "include",
    cache: "no-store",
    ...init,
    headers,
  });

  if (!res.ok) {
    if (res.status === 401) {
      clearAuthToken();
      if (typeof window !== "undefined") {
        window.dispatchEvent(new Event("concord:unauthorized"));
      }
    }

    const body = await res
      .json()
      .catch(() => undefined) as
      | { detail?: unknown }
      | undefined;

    const detail = body?.detail;

    const detailMessage =
      typeof detail === "string"
        ? detail
        : detail &&
            typeof detail === "object" &&
            "message" in detail &&
            typeof detail.message === "string"
          ? detail.message
          : undefined;

    throw new ApiError(
      res.status,
      path,
      detailMessage ?? `API ${res.status} on ${path}`,
      detail
    );
  }

  return res.status === 204
    ? (undefined as T)
    : ((await res.json()) as T);
}

// =====================================================
// PATIENT MAPPING
// =====================================================

function mapPatient(
  patient: PatientResponse
): Patient {
  return {
    concordId: patient.concord_patient_id,
    name: [
      patient.first_name,
      patient.middle_name,
      patient.last_name,
    ]
      .filter(Boolean)
      .join(" "),
    dob: patient.date_of_birth,
    gender: patient.gender,
  };
}

// =====================================================
// UNAVAILABLE API HANDLER
// =====================================================

const unavailable = (path: string) =>
  Promise.reject(
    new ApiError(
      0,
      path,
      "This operation has no confirmed backend endpoint."
    )
  );

// =====================================================
// LIVE HTTP API
// =====================================================

const http: Api = {
  listCases: () => unavailable("/cases"),

  listPatients: (limit = 50, offset = 0) =>
    req<PatientResponse[]>(`/patients/?limit=${limit}&offset=${offset}`).then(
      (patients) => patients.map(mapPatient)
    ),

  listPatientSources: (sourceSystem, limit = 50, offset = 0) => {
    const params = new URLSearchParams();
    if (sourceSystem) params.set("source_system", sourceSystem);
    params.set("limit", String(limit));
    params.set("offset", String(offset));
    return req<PatientSourceRecord[]>(`/patients/sources/list?${params.toString()}`);
  },

  getPatient: (id) =>
    req<PatientResponse>(
      `/patients/${encodeURIComponent(id)}`
    ),

  listSessions: () => unavailable("/sessions"),

  systemStatus: () => unavailable("/system/status"),

  // Dashboard summary from PostgreSQL and HAPI FHIR
  getDashboardSummary: () =>
    req<DashboardSummary>("/dashboard/summary"),

  getSystemHealth: () =>
    req<SystemHealth>("/health/system"),

  decide: () => unavailable("/cases/{id}/decision"),

  correctField: () =>
    unavailable("/cases/{id}/corrections"),

  saveThresholds: (t, note) =>
    req<Thresholds>("/settings/thresholds", {
      method: "PUT",
      body: JSON.stringify({ match: t.match, reject: t.reject, term: t.term, note }),
    }).then(() => undefined),

  revokeSession: () =>
    unavailable("/sessions/{id}"),

  // Dataset ingestion
  ingestDataset: (file, sourceSystem) => {
    const form = new FormData();

    form.append("file", file);
    form.append("source_system", sourceSystem);

    return req<IngestionResponse>(
      "/ingestion/",
      {
        method: "POST",
        body: form,
      }
    );
  },

  // Matching
  runMatching: (request) =>
    req("/matching/run", {
      method: "POST",
      body: JSON.stringify(request),
    }),

  // FHIR conversion
  convertPatientToFhir: (patientId) =>
    req<FhirConversionResponse>(
      `/fhir/convert/${encodeURIComponent(patientId)}`,
      {
        method: "POST",
      }
    ),

  // Pending reviews
  getPendingReviews: (
    limit = 50,
    offset = 0
  ) =>
    req(
      `/reviews/pending?limit=${limit}&offset=${offset}`
    ),

  // Human decision
  submitHumanDecision: (
    matchResultId,
    request
  ) =>
    req(
      `/reviews/${encodeURIComponent(matchResultId)}/decision`,
      {
        method: "POST",
        body: JSON.stringify(request),
      }
    ),

  // Feedback submission
  submitFeedback: (
    reviewId,
    request
  ) =>
    req(
      `/reviews/${encodeURIComponent(reviewId)}/feedback`,
      {
        method: "POST",
        body: JSON.stringify(request),
      }
    ),

  // Feedback retrieval
  getFeedback: (reviewId) =>
    req(
      `/reviews/${encodeURIComponent(reviewId)}/feedback`
    ),

  revealPatientData: (reason, durationSeconds, patientId) =>
    req<RevealResponse>("/patients/reveal", {
      method: "POST",
      body: JSON.stringify({
        reason,
        duration_seconds: durationSeconds,
        patient_id: patientId,
      }),
    }),

  hidePatientData: (patientId) => {
    const query = patientId ? `?patient_id=${encodeURIComponent(patientId)}` : "";
    return req<RevealStatusResponse>(`/patients/reveal/hide${query}`, {
      method: "POST",
      body: JSON.stringify({ patient_id: patientId }),
    });
  },

  getPatientRevealStatus: (patientId) => {
    const query = patientId ? `?patient_id=${encodeURIComponent(patientId)}` : "";
    return req<RevealStatusResponse>(`/patients/reveal/status${query}`);
  },

  listAuditEvents: (category, user, limit = 100) => {
    const params = new URLSearchParams();
    if (category) params.set("category", category);
    if (user) params.set("user", user);
    params.set("limit", String(limit));
    return req<AuditEvent[]>(`/audit/?${params.toString()}`);
  },

  verifyAuditIntegrity: () =>
    req<AuditVerificationResponse>("/audit/verify"),

  getThresholds: () =>
    req<Thresholds>("/settings/thresholds"),
};

// =====================================================
// MOCK API
// =====================================================

const delay = <T,>(
  value: T,
  ms = 350
) =>
  new Promise<T>((resolve) =>
    setTimeout(
      () => resolve(structuredClone(value)),
      ms
    )
  );

const mock: Api = {
  listCases: () => delay(CASES),

  listPatients: () => delay(PATIENTS),

  listSessions: () => delay(SESSIONS, 150),

  systemStatus: () => delay(SYSTEM, 250),

  // No fabricated dashboard statistics
  getDashboardSummary: () =>
    unavailable("/dashboard/summary"),

  getSystemHealth: () =>
    unavailable("/health/system"),

  getPatient: () =>
    unavailable("/patients/{patient_id}"),

  decide: () => delay(undefined, 80),

  correctField: () => delay(undefined, 80),

  saveThresholds: () => delay(undefined, 80),

  revokeSession: () => delay(undefined, 80),

  ingestDataset: () =>
    unavailable("/ingestion/"),

  runMatching: () =>
    unavailable("/matching/run"),

  convertPatientToFhir: () =>
    unavailable("/fhir/convert/{patient_id}"),

  getPendingReviews: () =>
    unavailable("/reviews/pending"),

  submitHumanDecision: () =>
    unavailable("/reviews/{match_result_id}/decision"),

  submitFeedback: () =>
    unavailable("/reviews/{review_id}/feedback"),

  getFeedback: () =>
    unavailable("/reviews/{review_id}/feedback"),

  revealPatientData: (reason, durationSeconds = 300, patientId) =>
    delay({
      active: true,
      revealed: true,
      patient_id: patientId,
      status: "active",
      user: "mock.user@concord.local",
      expires_at: new Date(Date.now() + durationSeconds * 1000).toISOString(),
      expires_in_seconds: durationSeconds,
      duration_minutes: Math.ceil(durationSeconds / 60),
      reason,
    }),

  hidePatientData: (patientId) =>
    delay({
      active: false,
      revealed: false,
      patient_id: patientId || null,
      expires_at: null,
      expires_in_seconds: 0,
      remaining_seconds: 0,
      user: null,
      reason: null,
    }),

  getPatientRevealStatus: (patientId) =>
    delay({
      active: false,
      revealed: false,
      patient_id: patientId || null,
      expires_at: null,
      expires_in_seconds: 0,
      remaining_seconds: 0,
      user: null,
      reason: null,
    }),

  listAuditEvents: () => delay([]),

  verifyAuditIntegrity: () =>
    delay({
      verified: true,
      total_events: 0,
      error: null,
    }),

  listPatientSources: () => delay([]),

  getThresholds: () => delay({ match: 0.85, reject: 0.5, term: 0.9 }),
};

// =====================================================
// EXPORT API
// =====================================================

export const api: Api = isMock ? mock : http;