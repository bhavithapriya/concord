import type { IngestionResponse } from "./api";

export type Row = Record<string, string>;
export type FieldKey = "id" | "name" | "dob" | "sex" | "phone";
export const FIELDS: { key: FieldKey; label: string; required: boolean; hints: string[] }[] = [
  { key: "id", label: "Source ID", required: true, hints: ["patient_id", "mrn", "pid", "id"] },
  { key: "name", label: "Name", required: true, hints: ["full_name", "patient_name", "name"] },
  { key: "dob", label: "Date of birth", required: true, hints: ["date_of_birth", "birth_date", "birthdate", "dob", "birth"] },
  { key: "sex", label: "Sex", required: false, hints: ["sex", "gender"] },
  { key: "phone", label: "Phone", required: false, hints: ["mobile", "phone", "tel", "contact"] },
];
export interface Norm { id: string; name: string; dob: string; sex: string; phone: string }
export interface Issue { rec: number; msg: string }
export interface RunResult { ok: Norm[]; bad: Issue[]; warn: Issue[] }
export interface ColProfile { col: string; type: string; missing: number; pct: number; distinct: number; top: [string, number][]; min: string | null; max: string | null; issues: string[]; pii: boolean }
export interface Profile { n: number; cols: ColProfile[]; dup: number; more: number }
export interface Dataset { id: string; name: string; format: "CSV" | "Excel" | "JSON"; size: number; hospital: string; rows: Row[]; cols: string[]; map: Record<FieldKey, string>; addedAt: string; status: "Uploaded" | "Processed"; result?: RunResult; backendResult?: IngestionResponse; profile?: Profile }
export const MAX_BYTES = 5 * 1024 * 1024;

export function parseCSV(text: string): Row[] {
  const first = text.split(/\r?\n/, 1)[0] ?? "";
  const dl = [",", ";", "\t"].map((d) => [d, first.split(d).length] as const).sort((a, b) => b[1] - a[1])[0][0];
  const rows: string[][] = []; let r: string[] = [], c = "", q = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (q) { if (ch === '"') { if (text[i + 1] === '"') { c += '"'; i++; } else q = false; } else c += ch; }
    else if (ch === '"') q = true;
    else if (ch === dl) { r.push(c); c = ""; }
    else if (ch === "\n" || ch === "\r") { if (ch === "\r" && text[i + 1] === "\n") i++; r.push(c); c = ""; rows.push(r); r = []; }
    else c += ch;
  }
  if (c !== "" || r.length) { r.push(c); rows.push(r); }
  const head = (rows.shift() ?? []).map((x) => x.trim());
  return rows.filter((x) => x.some((v) => v.trim() !== "")).map((x) => Object.fromEntries(head.map((k, i) => [k || `col${i + 1}`, x[i] ?? ""])));
}
function flat(o: Record<string, unknown>, p = "", out: Row = {}): Row {
  for (const [k, v] of Object.entries(o)) {
    const key = p ? `${p}.${k}` : k;
    if (v && typeof v === "object" && !Array.isArray(v)) flat(v as Record<string, unknown>, key, out);
    else out[key] = Array.isArray(v) ? JSON.stringify(v) : v == null ? "" : String(v);
  }
  return out;
}
export function parseJSON(text: string): Row[] {
  let o: unknown = JSON.parse(text);
  if (o && typeof o === "object" && (o as { resourceType?: string }).resourceType === "Bundle") o = ((o as { entry?: { resource?: unknown }[] }).entry ?? []).map((e) => e.resource ?? {});
  else if (o && !Array.isArray(o) && typeof o === "object") o = Object.values(o as object).find(Array.isArray) ?? [o];
  if (!Array.isArray(o)) throw new Error("JSON must contain a list of records");
  return o.filter((x): x is Record<string, unknown> => !!x && typeof x === "object").map((x) => flat(x));
}
/** Reads CSV, XLSX or JSON in the browser. In production, parse uploads on the server in isolation. */
export async function parseFile(f: File): Promise<{ rows: Row[]; format: Dataset["format"] }> {
  const ext = (f.name.split(".").pop() ?? "").toLowerCase();
  if (ext === "xls") throw new Error("Legacy .xls files are not supported. Save the file as .xlsx, CSV or JSON.");
  if (!["csv", "xlsx", "json"].includes(ext)) throw new Error(`Unsupported file type ".${ext}". Use CSV, Excel (.xlsx) or JSON.`);
  if (f.size > MAX_BYTES) throw new Error("This file is larger than 5 MB, the limit for this preview.");
  if (ext === "json") return { rows: parseJSON(await f.text()), format: "JSON" };
  if (ext === "csv") return { rows: parseCSV((await f.text()).replace(/^\uFEFF/, "")), format: "CSV" };
  const { default: readXlsx } = await import("read-excel-file");
  const sheet = await readXlsx(f);
  const head = (sheet[0] ?? []).map((x, i) => (x == null || x === "" ? `col${i + 1}` : String(x)));
  const val = (x: unknown) => (x instanceof Date ? x.toISOString().slice(0, 10) : x == null ? "" : String(x));
  return { rows: sheet.slice(1).map((r) => Object.fromEntries(head.map((k, i) => [k, val(r[i])]))).filter((r) => Object.values(r).some((v) => v !== "")), format: "Excel" };
}
export function guessMap(cols: string[]): Record<FieldKey, string> {
  const m = {} as Record<FieldKey, string>;
  for (const f of FIELDS) {
    let hit = "";
    for (const h of f.hints) { hit = cols.find((c) => c.toLowerCase().replace(/[^a-z_]/g, "") === h) ?? cols.find((c) => c.toLowerCase().includes(h)) ?? ""; if (hit) break; }
    m[f.key] = hit;
  }
  return m;
}
const MONTHS: Record<string, number> = { jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6, jul: 7, aug: 8, sep: 9, oct: 10, nov: 11, dec: 12 };
export function isoDate(v: string): string {
  v = v.trim(); let y: number, m: number, d: number, x: RegExpMatchArray | null;
  if ((x = v.match(/^(\d{4})-(\d{2})-(\d{2})/))) { y = +x[1]; m = +x[2]; d = +x[3]; }
  else if ((x = v.match(/^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})$/))) { d = +x[1]; m = +x[2]; y = +x[3]; }
  else if ((x = v.match(/^(\d{1,2})[\s/-]([a-zA-Z]{3})[\s/-](\d{4})$/))) { d = +x[1]; m = MONTHS[x[2].toLowerCase()] ?? 0; y = +x[3]; }
  else return "";
  if (!m) return "";
  const t = new Date(Date.UTC(y, m - 1, d));
  return t.getUTCFullYear() === y && t.getUTCMonth() === m - 1 && t.getUTCDate() === d ? `${y}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}` : "";
}
const title = (s: string) => s.toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase());
const normName = (v: string) => title(v.includes(",") ? v.split(",").map((x) => x.trim()).reverse().join(" ") : v.trim());
const normSex = (v: string) => { const s = v.trim().toLowerCase(); return ["m", "male"].includes(s) ? "male" : ["f", "female"].includes(s) ? "female" : s ? "other" : "unknown"; };
export const mapped = (d: Dataset) => !!(d.map.id && d.map.name && d.map.dob);

export function findEncounterColumn(cols: string[]): string | undefined {
  return cols.find((c) => {
    const norm = c.toLowerCase().replace(/[^a-z_]/g, "");
    return norm === "encounter_id" || norm === "encounterid";
  });
}

export function isEncounterLevelDataset(d: Dataset): boolean {
  return Boolean(d.map.id && findEncounterColumn(d.cols));
}

function resolveRowName(d: Dataset, r: Row, mappedName: string): string {
  const firstCol = d.cols.find((c) => c.toLowerCase().replace(/[^a-z_]/g, "") === "first_name");
  const lastCol = d.cols.find((c) => c.toLowerCase().replace(/[^a-z_]/g, "") === "last_name");
  if (firstCol && lastCol && (d.map.name === firstCol || d.map.name === lastCol)) {
    const combined = `${String(r[firstCol] ?? "").trim()} ${String(r[lastCol] ?? "").trim()}`.trim();
    return normName(combined);
  }
  return normName(mappedName);
}

export function runDataset(d: Dataset): RunResult {
  const encounterCol = findEncounterColumn(d.cols);
  if (encounterCol && d.map.id) {
    return runEncounterDataset(d, encounterCol);
  }
  return runFlatDataset(d);
}

function runFlatDataset(d: Dataset): RunResult {
  const seen = new Set<string>(), ok: Norm[] = [], bad: Issue[] = [], warn: Issue[] = [];
  d.rows.forEach((r, i) => {
    const g = (k: FieldKey) => (d.map[k] ? String(r[d.map[k]] ?? "").trim() : "");
    const o: Norm = { id: g("id"), name: normName(g("name")), dob: isoDate(g("dob")), sex: normSex(g("sex")), phone: g("phone").replace(/[^\d+]/g, "") };
    const e: string[] = [];
    if (!o.id) e.push("Source ID is missing"); else if (seen.has(o.id)) e.push(`Duplicate Source ID ${o.id}`);
    if (o.id) seen.add(o.id);
    if (!o.name) e.push("Name is missing");
    if (!o.dob) e.push(g("dob") ? "Date of birth is not a valid date" : "Date of birth is missing");
    if (e.length) bad.push({ rec: i + 1, msg: e.join("; ") });
    else { ok.push(o); if (o.sex === "unknown" || !o.phone) warn.push({ rec: i + 1, msg: o.sex === "unknown" ? "Sex is missing" : "Phone is missing" }); }
  });
  return { ok, bad, warn };
}

interface EncounterRowData {
  rec: number;
  name: string;
  rawDob: string;
  dob: string;
  sex: string;
  phone: string;
}

function runEncounterDataset(d: Dataset, encounterCol: string): RunResult {
  const ok: Norm[] = [], bad: Issue[] = [], warn: Issue[] = [];
  const seenEncounters = new Set<string>();
  const groups = new Map<string, EncounterRowData[]>();

  d.rows.forEach((r, i) => {
    const rec = i + 1;
    const g = (k: FieldKey) => (d.map[k] ? String(r[d.map[k]] ?? "").trim() : "");
    const id = g("id");
    const encounterId = String(r[encounterCol] ?? "").trim();
    const rawDob = g("dob");
    const dob = isoDate(rawDob);
    const name = resolveRowName(d, r, g("name"));
    const sex = normSex(g("sex"));
    const phone = g("phone").replace(/[^\d+]/g, "");

    const rowErrors: string[] = [];
    if (!id) rowErrors.push("Source ID is missing");
    if (!encounterId) rowErrors.push("Encounter ID is missing");
    if (id && encounterId) {
      const pairKey = `${id}\u0000${encounterId}`;
      if (seenEncounters.has(pairKey)) {
        rowErrors.push(`Duplicate Encounter ID ${encounterId} for patient ${id}`);
      } else {
        seenEncounters.add(pairKey);
      }
    }
    if (rawDob && !dob) {
      rowErrors.push("Date of birth is not a valid date");
    }

    if (rowErrors.length > 0) {
      bad.push({ rec, msg: rowErrors.join("; ") });
      return;
    }

    const list = groups.get(id) ?? [];
    list.push({ rec, name, rawDob, dob, sex, phone });
    groups.set(id, list);
  });

  for (const [id, rows] of groups.entries()) {
    const firstRec = rows[0].rec;
    const mergedName = rows.find((x) => x.name)?.name ?? "";
    const mergedDob = rows.find((x) => x.dob)?.dob ?? "";
    const mergedSex = rows.find((x) => x.sex !== "unknown")?.sex ?? "unknown";
    const mergedPhone = rows.find((x) => x.phone)?.phone ?? "";

    const distinctNames = new Set(rows.map((x) => x.name.toLowerCase()).filter(Boolean));
    const distinctDobs = new Set(rows.map((x) => x.dob).filter(Boolean));
    const distinctSexes = new Set(rows.map((x) => x.sex).filter((s) => s !== "unknown"));

    const conflicts: string[] = [];
    if (distinctNames.size > 1) conflicts.push("name");
    if (distinctDobs.size > 1) conflicts.push("date of birth");
    if (distinctSexes.size > 1) conflicts.push("sex");

    if (conflicts.length > 0) {
      warn.push({
        rec: firstRec,
        msg: `Conflicting ${conflicts.join(", ")} across encounters for patient ${id}`,
      });
    }

    if (!mergedName) {
      bad.push({ rec: firstRec, msg: `Name is missing for patient ${id}` });
      continue;
    }

    if (!mergedDob) {
      warn.push({ rec: firstRec, msg: `Date of birth is missing for patient ${id}` });
    }
    if (mergedSex === "unknown") {
      warn.push({ rec: firstRec, msg: `Sex is missing for patient ${id}` });
    }
    if (!mergedPhone) {
      warn.push({ rec: firstRec, msg: `Phone is missing for patient ${id}` });
    }

    ok.push({
      id,
      name: mergedName,
      dob: mergedDob,
      sex: mergedSex,
      phone: mergedPhone,
    });
  }

  return { ok, bad, warn };
}
export const PII = /name|dob|birth|phone|mobile|email|address|ssn|aadhaar|aadhar|passport|mrn|insurance/i;
export const maskCell = (col: string, v: string, revealed: boolean) => (revealed || !PII.test(col) || !v ? v : v[0] + "•".repeat(Math.max(2, v.length - 1)));
const MISS = /^(|n\/a|na|null|none|nan|-|--|unknown|not recorded)$/i;
const isNum = (v: string) => /^-?\d+(\.\d+)?$/.test(v), isDt = (v: string) => /^\d{4}-\d{2}-\d{2}/.test(v) || /^\d{1,2}[/.-]\d{1,2}[/.-]\d{4}$/.test(v);
export function profile(d: Dataset): Profile {
  const n = d.rows.length, cols = d.cols.slice(0, 60), today = new Date().toISOString().slice(0, 10);
  const out = cols.map((c): ColProfile => {
    let miss = 0, pad = 0, bad = 0, fut = 0, old = 0; const rg: { mn: string | null; mx: string | null } = { mn: null, mx: null };
    const cnt: Record<string, number> = {}, ty = { date: 0, number: 0, text: 0 };
    for (const r of d.rows) {
      const raw = String(r[c] ?? ""), v = raw.trim();
      if (raw !== v) pad++;
      if (MISS.test(v)) { miss++; continue; }
      const k = v.toLowerCase(); cnt[k] = (cnt[k] ?? 0) + 1;
      if (isDt(v)) { ty.date++; const i = isoDate(v); if (!i) bad++; else { if (i > today) fut++; if (i < "1900-01-01") old++; rg.mn = !rg.mn || i < rg.mn ? i : rg.mn; rg.mx = !rg.mx || i > rg.mx ? i : rg.mx; } }
      else if (isNum(v)) { ty.number++; rg.mn = rg.mn === null || +v < +rg.mn ? v : rg.mn; rg.mx = rg.mx === null || +v > +rg.mx ? v : rg.mx; }
      else ty.text++;
    }
    const nn = n - miss, dist = Object.keys(cnt).length, top = Object.entries(cnt).sort((a, b) => b[1] - a[1]).slice(0, 3);
    const e = (Object.entries(ty) as [string, number][]).sort((a, b) => b[1] - a[1])[0], type = nn === 0 ? "empty" : e[1] / nn >= 0.8 ? e[0] : "mixed";
    const iss: string[] = [];
    if (n && miss / n > 0.2) iss.push("Over 20% missing"); if (bad) iss.push(`${bad} invalid dates`); if (fut) iss.push(`${fut} future dates`); if (old) iss.push(`${old} dates before 1900`);
    if (pad) iss.push(`${pad} padded with spaces`); if (type === "mixed") iss.push("Mixed value types");
    if (/(^|[^a-z])(id|mrn|pid)([^a-z]|$)/i.test(c) && nn > dist) iss.push(`${nn - dist} duplicate values`);
    return { col: c, type, missing: miss, pct: n ? Math.round((miss / n) * 1000) / 10 : 0, distinct: dist, top, min: rg.mn, max: rg.mx, issues: iss, pii: PII.test(c) };
  });
  const seen = new Set<string>(); let dup = 0;
  for (const r of d.rows) { const k = JSON.stringify(r); if (seen.has(k)) dup++; else seen.add(k); }
  return { n, cols: out, dup, more: d.cols.length - cols.length };
}
export function sampleRows(): Row[] {
  const n = ["Anika Rao", "Mateo Silva", "Priya Nair", "Liam Chen", "Sofia Haddad", "Omar Khalil", "Hannah Weiss", "Ravi Menon", "Clara Dubois", "Ethan Park", "Maya Iyer", "Noah Berg"];
  const rows: Row[] = n.map((x, i) => ({ patient_id: `A-${10294 + i * 7}`, full_name: i === 5 ? x.split(" ").reverse().join(", ").toUpperCase() : x, dob: `${10 + i}/0${1 + (i % 9)}/19${60 + i * 2}`, sex: i % 2 ? "M" : "F", phone: i === 7 ? "" : `98480${10000 + i * 37}` }));
  rows[3].dob = ""; rows[8].dob = "31/02/1995"; rows[10].patient_id = rows[0].patient_id; return rows;
}
export const OUT_HEAD = ["source_id", "name", "date_of_birth", "sex", "phone"];
export const outRows = (r: RunResult) => r.ok.map((o) => [o.id, o.name, o.dob, o.sex, o.phone]);
export function fhirBundle(r: RunResult) {
  return { resourceType: "Bundle", type: "collection", entry: r.ok.map((o) => ({ resource: { resourceType: "Patient", identifier: [{ value: o.id }], name: [{ text: o.name }], gender: o.sex, birthDate: o.dob, ...(o.phone ? { telecom: [{ system: "phone", value: o.phone }] } : {}) } })) };
}

export interface ValidationOutcome {
  passed: boolean;
  status: "passed" | "passed_with_warnings" | "failed";
  validCount: number;
  errorCount: number;
  warningCount: number;
  errors: Issue[];
  warnings: Issue[];
  mappingError: string | null;
  result: RunResult | null;
}

export function validateDatasetForIngestion(d: Dataset): ValidationOutcome {
  if (!mapped(d)) {
    return {
      passed: false,
      status: "failed",
      validCount: 0,
      errorCount: 1,
      warningCount: 0,
      errors: [{ rec: 0, msg: "Map Source ID, Name and Date of birth before validating." }],
      warnings: [],
      mappingError: "Map Source ID, Name and Date of birth before validating.",
      result: null,
    };
  }
  const result = runDataset(d);
  const passed = result.ok.length > 0 && result.bad.length === 0;
  const status = !passed
    ? "failed"
    : result.warn.length > 0
      ? "passed_with_warnings"
      : "passed";
  return {
    passed,
    status,
    validCount: result.ok.length,
    errorCount: result.bad.length,
    warningCount: result.warn.length,
    errors: result.bad,
    warnings: result.warn,
    mappingError: null,
    result,
  };
}
