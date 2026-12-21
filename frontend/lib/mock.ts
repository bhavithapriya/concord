// SYNTHETIC DATA ONLY. Used when NEXT_PUBLIC_API_BASE_URL is not set.
import type { AgentRun, CaseStatus, FieldComparison, FieldLabel, FieldState, Outcome, Patient, ResolutionCase, SessionInfo, SystemStatus, Thresholds } from "./types";
const F = (label: FieldLabel, a: string, b: string, state: FieldState): FieldComparison => ({ label, a, b, state });
function run(id: string, fields: FieldComparison[], fail = false): AgentRun {
  const n = (s: FieldState) => fields.filter((f) => f.state === s).length;
  return { id: `RUN-${id.slice(-4)}A7`, model: "MedGemma 1.5 4B", orchestrator: "LangGraph", promptVersion: "resolve-v0.3 (demo)", completedAt: "09:12",
    steps: [
      { name: "Patient resolution", status: "Completed", summary: `Compared ${fields.length} identifiers: ${n("match")} match, ${n("partial")} partial, ${n("conflict")} conflict, ${n("missing")} missing` },
      { name: "Semantic matching", status: fail ? "Failed" : "Completed", summary: fail ? "Timed out after 2 retries. Rule-based comparison was used instead and the case went to human review." : "Name and address variants were compared" },
      { name: "Terminology mapping", status: "Skipped", summary: "Not needed for demographic fields" } ] };
}
function mk(id: string, confidence: number, pa: string, pb: string, reason: string, age: string, priority: ResolutionCase["priority"], reviewer: string, status: CaseStatus, fields: FieldComparison[], o: { auto?: Outcome; fail?: boolean } = {}): ResolutionCase {
  const log = [{ at: "09:12", text: "AI-assisted analysis completed" }];
  if (o.auto) log.push({ at: "09:12", text: `Auto-decided: ${o.auto}` });
  else if (reviewer !== "Unassigned") log.push({ at: "09:15", text: `Assigned to ${reviewer}` });
  return { id, patientAId: pa, patientBId: pb, confidence, reason, priority, age, reviewer, status, auto: o.auto, fields, log, run: run(id, fields, o.fail) };
}
export const CASES: ResolutionCase[] = [
  mk("RC-2041", 96.8, "A-10294", "B-88421", "Phone number differs", "3 h", "High", "Dr. Reviewer", "Open", [F("Name", "Anika Rao", "Anika Rao", "match"), F("Date of birth", "1984-03-12", "1984-03-12", "match"), F("Gender", "Female", "Female", "match"), F("Phone", "+91 98480 00123", "+91 98480 00198", "conflict"), F("Address", "12 Lake View Rd", "12 Lakeview Road", "partial")]),
  mk("RC-2042", 78.4, "A-10671", "B-90217", "Name variant, phone missing", "5 h", "Medium", "Dr. Reviewer", "Open", [F("Name", "Mateo Silva", "Mateo Da Silva", "partial"), F("Date of birth", "1976-11-02", "1976-11-02", "match"), F("Gender", "Male", "Male", "match"), F("Phone", "+91 99590 00455", "Not recorded", "missing"), F("Address", "4 Hill Rd", "4 Hill Road", "partial")]),
  mk("RC-2043", 62.1, "A-11048", "B-90533", "Date of birth conflict", "1 d", "High", "Unassigned", "Open", [F("Name", "Priya Nair", "Priya Nayar", "partial"), F("Date of birth", "1991-07-04", "1991-04-07", "conflict"), F("Gender", "Female", "Female", "match"), F("Phone", "+91 98660 00812", "+91 98660 00812", "match"), F("Address", "9 Park Ave", "22 Orchard St", "conflict")], { fail: true }),
  mk("RC-2044", 88.9, "A-11425", "B-91004", "Name order differs", "1 d", "Medium", "Dr. Okafor", "Pending", [F("Name", "Liam Chen", "Chen Liam", "partial"), F("Date of birth", "1989-01-21", "1989-01-21", "match"), F("Gender", "Male", "Male", "match"), F("Phone", "+91 98490 00340", "+91 98490 00340", "match"), F("Address", "31 Rose St", "31 Rose Street", "partial")]),
  mk("RC-2045", 41.0, "A-11802", "B-91388", "Multiple conflicts", "2 d", "Low", "Unassigned", "Open", [F("Name", "Omar Khalil", "Omar Khaleel", "partial"), F("Date of birth", "1972-05-30", "1974-05-30", "conflict"), F("Gender", "Male", "Male", "match"), F("Phone", "+91 98850 00127", "Not recorded", "missing"), F("Address", "7 Canal Rd", "18 Fort Lane", "conflict")]),
  mk("RC-2046", 93.5, "A-12179", "B-91762", "Surname changed", "2 d", "Low", "Dr. Reviewer", "Confirmed", [F("Name", "Clara Dubois", "Clara Dubois-Martin", "partial"), F("Date of birth", "1995-09-14", "1995-09-14", "match"), F("Gender", "Female", "Female", "match"), F("Phone", "+91 98480 00761", "+91 98480 00761", "match"), F("Address", "2 Mill St", "2 Mill Street", "partial")]),
  mk("RC-2047", 98.9, "A-12410", "B-92011", "Auto-matched: all identifiers agree", "-", "Low", "System", "Auto-matched", [F("Name", "Ethan Park", "Ethan Park", "match"), F("Date of birth", "1992-02-08", "1992-02-08", "match"), F("Gender", "Male", "Male", "match"), F("Phone", "+91 98490 00911", "+91 98490 00911", "match"), F("Address", "5 Pine Rd", "5 Pine Rd", "match")], { auto: "MATCH" }),
  mk("RC-2048", 99.2, "A-12455", "B-92047", "Auto-matched: all identifiers agree", "-", "Low", "System", "Auto-matched", [F("Name", "Zara Ahmed", "Zara Ahmed", "match"), F("Date of birth", "1987-06-25", "1987-06-25", "match"), F("Gender", "Female", "Female", "match"), F("Phone", "+91 98660 00342", "+91 98660 00342", "match"), F("Address", "18 Lake St", "18 Lake St", "match")], { auto: "MATCH" }),
  mk("RC-2049", 12.4, "A-12501", "B-92110", "Auto-rejected: different name and date of birth", "-", "Low", "System", "Auto-rejected", [F("Name", "Noah Berg", "Nora Bergman", "conflict"), F("Date of birth", "1979-04-11", "1983-10-02", "conflict"), F("Gender", "Male", "Female", "conflict"), F("Phone", "+91 98850 00451", "Not recorded", "missing"), F("Address", "3 Elm Ave", "90 Dock Rd", "conflict")], { auto: "NO_MATCH" }),
  mk("RC-2050", 8.7, "A-12533", "B-92144", "Auto-rejected: different date of birth and address", "-", "Low", "System", "Auto-rejected", [F("Name", "Lucas Moretti", "Lucia Moretto", "partial"), F("Date of birth", "1990-12-01", "1966-03-17", "conflict"), F("Gender", "Male", "Female", "conflict"), F("Phone", "+91 99590 00718", "+91 99590 00811", "conflict"), F("Address", "60 Bay St", "7 Hill Rd", "conflict")], { auto: "NO_MATCH" }),
];
const NAMES = ["Anika Rao", "Mateo Silva", "Priya Nair", "Liam Chen", "Sofia Haddad", "Omar Khalil", "Hannah Weiss", "Ravi Menon", "Clara Dubois", "Ethan Park", "Maya Iyer", "Noah Berg", "Zara Ahmed", "Lucas Moretti"];
const RES: Patient["resolution"][] = ["Resolved", "Resolved", "Needs review", "Resolved", "Conflict", "Resolved", "Pending"];
export const PATIENTS: Patient[] = NAMES.map((name, i) => ({ concordId: `CP-${40100 + i * 7}`, sourceId: `${i % 2 ? "B" : "A"}-${10294 + i * 377}`, name, dob: `19${60 + i * 2}-0${1 + (i % 9)}-${String(10 + i).padStart(2, "0")}`, gender: i % 2 ? "Male" : "Female", hospital: i % 2 ? "Hospital B" : "Hospital A", resolution: RES[i % 7], updatedAt: `2026-10-0${1 + (i % 6)}` }));
export const SESSIONS: SessionInfo[] = [
  { id: "s-1", device: "This browser", network: "10.2.x.x", started: "Now", current: true },
  { id: "s-2", device: "Chrome on Windows", network: "10.2.x.x", started: "08:12", current: false },
  { id: "s-3", device: "Safari on iPhone", network: "10.4.x.x", started: "Yesterday", current: false },
];
export const SYSTEM: SystemStatus[] = [
  { name: "API", state: "Connected", detail: "p99 182 ms" }, { name: "Identity Resolution", state: "Processing", detail: "37 cases queued" },
  { name: "FHIR Transformation", state: "Connected", detail: "No backlog" }, { name: "FHIR Validation", state: "Needs attention", detail: "3 invalid resources" },
  { name: "Database", state: "Connected", detail: "Replication in sync" }, { name: "Exchange", state: "Connected", detail: "Hospital A, B" },
];
export const DEFAULT_THRESHOLDS: Thresholds = { match: 90, reject: 40, term: 90 };
