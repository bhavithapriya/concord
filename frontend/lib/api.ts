import type {
  CaseStatus,
  FeedbackListResponse,
  FeedbackRequest,
  FeedbackResponse,
  MatchingRequest,
  MatchingResponse,
  MatchResultId,
  Patient,
  PatientResponse,
  PendingReviewQueue,
  ResolutionCase,
  ReviewId,
  ReviewRequest,
  ReviewResponse,
  SessionInfo,
  SystemStatus,
  Thresholds,
} from "./types";
import { CASES, PATIENTS, SESSIONS, SYSTEM } from "./mock";

export class ApiError extends Error {
  constructor(public status: number, public path: string, message?: string) {
    super(message ?? `API ${status} on ${path}`);
    this.name = "ApiError";
  }
}
/** Everything the UI needs from the backend. The browser talks ONLY to FastAPI. */
export interface Api {
  listCases(): Promise<ResolutionCase[]>;
  listPatients(): Promise<Patient[]>;
  listSessions(): Promise<SessionInfo[]>;
  systemStatus(): Promise<SystemStatus[]>;
  decide(id: string, status: CaseStatus, note: string): Promise<void>;
  correctField(id: string, field: string, side: "a" | "b", value: string, note: string): Promise<void>;
  saveThresholds(t: Thresholds, note: string): Promise<void>;
  revokeSession(id: string): Promise<void>;
  runMatching(request: MatchingRequest): Promise<MatchingResponse>;
  getPendingReviews(limit?: number, offset?: number): Promise<PendingReviewQueue>;
  submitHumanDecision(matchResultId: MatchResultId, request: ReviewRequest): Promise<ReviewResponse>;
  submitFeedback(reviewId: ReviewId, request: FeedbackRequest): Promise<FeedbackResponse>;
  getFeedback(reviewId: ReviewId): Promise<FeedbackListResponse>;
}
const configuredBase = process.env.NEXT_PUBLIC_API_BASE_URL?.trim().replace(/\/+$/, "");
const BASE = configuredBase
  ? configuredBase.endsWith("/api/v1") ? configuredBase : configuredBase.endsWith("/api") ? `${configuredBase}/v1` : `${configuredBase}/api/v1`
  : undefined;
export const isMock = !BASE;

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  if (!BASE) throw new ApiError(0, path, "Configure NEXT_PUBLIC_API_BASE_URL to use the Concord API.");
  const res = await fetch(`${BASE}${path}`, { credentials: "include", cache: "no-store", headers: { "Content-Type": "application/json" }, ...init });
  if (!res.ok) {
    const body = await res.json().catch(() => undefined) as { detail?: unknown } | undefined;
    throw new ApiError(res.status, path, typeof body?.detail === "string" ? body.detail : `API ${res.status} on ${path}`);
  }
  return res.status === 204 ? (undefined as T) : ((await res.json()) as T);
}

function mapPatient(patient: PatientResponse): Patient {
  return {
    concordId: patient.concord_patient_id,
    name: [patient.first_name, patient.middle_name, patient.last_name].filter(Boolean).join(" "),
    dob: patient.date_of_birth,
    gender: patient.gender,
  };
}

const unavailable = (path: string) => Promise.reject(new ApiError(0, path, "This operation has no confirmed backend endpoint."));
const http: Api = {
  listCases: () => unavailable("/cases"),
  listPatients: () => req<PatientResponse[]>("/patients/").then((patients) => patients.map(mapPatient)),
  listSessions: () => unavailable("/sessions"),
  systemStatus: () => unavailable("/system/status"),
  decide: () => unavailable("/cases/{id}/decision"),
  correctField: () => unavailable("/cases/{id}/corrections"),
  saveThresholds: () => unavailable("/settings/thresholds"),
  revokeSession: () => unavailable("/sessions/{id}"),
  runMatching: (request) => req("/matching/run", { method: "POST", body: JSON.stringify(request) }),
  getPendingReviews: (limit = 50, offset = 0) => req(`/reviews/pending?limit=${limit}&offset=${offset}`),
  submitHumanDecision: (matchResultId, request) => req(`/reviews/${encodeURIComponent(matchResultId)}/decision`, { method: "POST", body: JSON.stringify(request) }),
  submitFeedback: (reviewId, request) => req(`/reviews/${encodeURIComponent(reviewId)}/feedback`, { method: "POST", body: JSON.stringify(request) }),
  getFeedback: (reviewId) => req(`/reviews/${encodeURIComponent(reviewId)}/feedback`),
};
const delay = <T,>(v: T, ms = 350) => new Promise<T>((r) => setTimeout(() => r(structuredClone(v)), ms));
const mock: Api = {
  listCases: () => delay(CASES), listPatients: () => delay(PATIENTS), listSessions: () => delay(SESSIONS, 150), systemStatus: () => delay(SYSTEM, 250),
  decide: () => delay(undefined, 80), correctField: () => delay(undefined, 80), saveThresholds: () => delay(undefined, 80), revokeSession: () => delay(undefined, 80),
  runMatching: () => unavailable("/matching/run"),
  getPendingReviews: () => unavailable("/reviews/pending"),
  submitHumanDecision: () => unavailable("/reviews/{match_result_id}/decision"),
  submitFeedback: () => unavailable("/reviews/{review_id}/feedback"),
  getFeedback: () => unavailable("/reviews/{review_id}/feedback"),
};
export const api: Api = isMock ? mock : http;
