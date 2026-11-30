export type Role = "Administrator" | "Clinical Reviewer" | "Interoperability Operator" | "Auditor";
export interface User { name: string; email: string; role: Role }
export type FieldLabel = "Name" | "Date of birth" | "Gender" | "Phone" | "Address";
export type FieldState = "match" | "partial" | "conflict" | "missing";
export interface FieldComparison { label: FieldLabel; a: string; b: string; state: FieldState }
export type Outcome = "MATCH" | "NO_MATCH" | "REVIEW";
type Identifier<Kind extends string> = string & { readonly __identifier: Kind };
export type ConcordPatientId = Identifier<"ConcordPatientId">;
export type SourceRecordId = Identifier<"SourceRecordId">;
export type MatchResultId = Identifier<"MatchResultId">;
export type ReviewId = Identifier<"ReviewId">;
export type FeedbackId = Identifier<"FeedbackId">;

export interface PatientResponse {
  concord_patient_id: ConcordPatientId;
  first_name: string;
  last_name: string;
  middle_name: string | null;
  date_of_birth: string;
  gender: string;
  phone: string | null;
  email: string | null;
  address: string | null;
  postal_code: string | null;
  marital_status: string | null;
  is_masked?: boolean;
}
export interface FhirResource extends Record<string, unknown> {
  resourceType: string;
}
export interface FhirExchangeResource {
  resourceType: string;
  concord_resource_id: string | null;
  hapi_resource_id: string | null;
  response: FhirResource;
}
export interface FhirConversionResponse {
  concord_patient_id: string;
  hapi_patient_id: string;
  resource_count: number;
  resources: FhirResource[];
  hapi: {
    resource_count: number;
    resources: FhirExchangeResource[];
  };
}
export interface MatchingRequest { patient_a_id: SourceRecordId; patient_b_id: SourceRecordId }
export interface MatchingResponse {
  match_result_id: MatchResultId;
  patient_a_id: SourceRecordId;
  patient_b_id: SourceRecordId;
  decision: string;
  confidence: number;
  matched_fields: string[];
  conflicting_fields: string[];
  terminology_mappings: Record<string, unknown>[];
  reason: string | null;
}
export interface PendingReview {
  match_result_id: MatchResultId;
  concord_patient_id_a: ConcordPatientId;
  concord_patient_id_b: ConcordPatientId;
  ai_decision: string;
  confidence: number;
  matched_fields: string[];
  conflicting_fields: string[];
  reason: string | null;
  created_at: string;
}
export interface PendingReviewQueue { items: PendingReview[]; limit: number; offset: number }
export type HumanDecision = "MATCH" | "NO_MATCH";
export interface ReviewRequest { human_decision: HumanDecision; correction?: string; reviewer?: string }
export interface ReviewResponse {
  review_id: ReviewId;
  match_result_id: MatchResultId;
  ai_decision: string;
  human_decision: HumanDecision;
  correction: string | null;
  final_decision: string;
  reviewer: string | null;
  linked_concord_patient_id?: ConcordPatientId | null;
  reviewed_at: string | null;
}
export interface FeedbackRequest { feedback_type: string; feedback_text?: string }
export interface FeedbackResponse {
  feedback_id: FeedbackId;
  review_id: ReviewId;
  feedback_type: string;
  feedback_text: string | null;
  created_at: string;
}
export interface FeedbackListResponse { items: FeedbackResponse[] }
export type CaseStatus = "Open" | "Pending" | "Escalated" | "Confirmed" | "Rejected" | "Unlinked" | "Auto-matched" | "Auto-rejected";
export interface LogEntry { at: string; text: string }
export interface RunStep { name: string; status: "Completed" | "Failed" | "Skipped"; summary: string }
export interface AgentRun { id: string; model: string; orchestrator: string; promptVersion: string; completedAt: string; steps: RunStep[] }
export interface ResolutionCase {
  id: string; patientAId: string; patientBId: string; confidence: number; reason: string;
  priority: "High" | "Medium" | "Low"; age: string; reviewer: string; status: CaseStatus;
  auto?: Outcome; stale?: boolean; fields: FieldComparison[]; log: LogEntry[]; run: AgentRun;
}
export type AuditCategory = "Match approval" | "Review decision" | "Terminology mapping" | "Configuration" | "Record change" | "Access" | "Exchange" | "Transformation";
export interface AuditEvent { id: string; timestamp: string; user: string; action: string; resource: string; result: "Success" | "Failed" | "Denied"; category: AuditCategory; session: string }
export interface Thresholds { match: number; reject: number; term: number }
export interface Patient {
  concordId: string;
  sourceId?: string;
  name: string;
  dob: string;
  gender: string;
  hospital?: string;
  resolution?: "Resolved" | "Needs review" | "Conflict" | "Pending";
  updatedAt?: string;
}
export interface SessionInfo { id: string; device: string; network: string; started: string; current: boolean }
export type ServiceState = "Connected" | "Processing" | "Needs attention" | "Degraded" | "Failed";
export interface SystemStatus { name: string; state: ServiceState; detail: string }
export type Decision = Exclude<CaseStatus, "Auto-matched" | "Auto-rejected">;

export interface RevealRequest {
  patient_id?: string;
  reason: string;
  duration_seconds?: number;
  duration_minutes?: number;
}

export interface RevealResponse {
  active?: boolean;
  status?: string;
  revealed?: boolean;
  patient_id?: string;
  user?: string;
  expires_at: string;
  expires_in_seconds?: number;
  duration_minutes?: number;
  reason: string;
}

export interface RevealStatusResponse {
  active?: boolean;
  revealed?: boolean;
  patient_id?: string | null;
  expires_at: string | null;
  expires_in_seconds?: number;
  remaining_seconds?: number;
  user?: string | null;
  reason?: string | null;
}

export interface AuditVerificationResponse {
  verified: boolean;
  total_events: number;
  error?: string | null;
}
