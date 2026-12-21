import type { FieldComparison, FieldLabel, FieldState, Outcome, Thresholds } from "./types";
export function lev(a: string, b: string): number {
  a = a.toLowerCase().trim(); b = b.toLowerCase().trim();
  if (a === b) return 100;
  if (!a || !b) return 0;
  const m = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    let p = m[0]; m[0] = i;
    for (let j = 1; j <= b.length; j++) {
      const t = m[j];
      m[j] = Math.min(m[j] + 1, m[j - 1] + 1, p + (a[i - 1] === b[j - 1] ? 0 : 1));
      p = t;
    }
  }
  return Math.round((1 - m[b.length] / Math.max(a.length, b.length)) * 100);
}
export function fieldState(label: FieldLabel, a: string, b: string): FieldState {
  const n = (x: string) => x.trim().toLowerCase().replace(/\s+/g, " ");
  const x = n(a), y = n(b);
  if (!x || !y || x === "not recorded" || y === "not recorded") return "missing";
  if (x === y) return "match";
  if (label === "Phone" || label === "Date of birth" || label === "Gender") return "conflict";
  return lev(x, y) >= 70 ? "partial" : "conflict";
}
export const similarity = (f: FieldComparison) => (f.state === "missing" ? 0 : lev(f.a, f.b));
export const hasConflict = (f: FieldComparison[]) => f.some((x) => x.state === "conflict");
export function outcomeOf(confidence: number, conflict: boolean, t: Thresholds): Outcome {
  if (confidence >= t.match && !conflict) return "MATCH";
  return confidence < t.reject ? "NO_MATCH" : "REVIEW";
}
const W: Record<FieldLabel, number> = { Name: 30, "Date of birth": 30, Gender: 10, Phone: 15, Address: 15 };
/** Demo scoring only. The real score comes from the backend analysis. */
export function demoScore(fields: FieldComparison[]): number {
  let t = 0, w = 0;
  for (const f of fields) { t += W[f.label] * (f.state === "missing" ? 50 : similarity(f)); w += W[f.label]; }
  let v = Math.round((t / w) * 10) / 10;
  if (hasConflict(fields)) v = Math.min(v, 84.9);
  return v;
}
// Synthetic population for the threshold impact preview.
export const POP: [number, boolean][] = (() => {
  let x = 7; const u = () => { x = (x * 1103515245 + 12345) % 2147483648; return x / 2147483648; };
  return Array.from({ length: 500 }, (_, i) => {
    const a = u(), v = u();
    const s = a < 0.7 ? 85 + v * 15 : a < 0.85 ? 60 + v * 25 : a < 0.93 ? 30 + v * 30 : v * 30;
    return [Math.round(s * 10) / 10, i % 11 === 0] as [number, boolean];
  });
})();
export function countOutcomes(t: Thresholds): Record<Outcome, number> {
  const c: Record<Outcome, number> = { MATCH: 0, REVIEW: 0, NO_MATCH: 0 };
  for (const [s, k] of POP) c[outcomeOf(s, k, t)]++;
  return c;
}
