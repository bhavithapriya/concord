import type { FieldLabel } from "./types";

const FALLBACK = "—";
const NR = /^not recorded$/i;
const dots = (n: number) => "•".repeat(Math.max(2, n));

function safeText(v: unknown): string | null {
  if (v === null || v === undefined) return null;
  const s = String(v).trim();
  return s.length > 0 ? s : null;
}

export const maskName = (v: string | null | undefined): string => {
  const s = safeText(v);
  if (!s) return FALLBACK;
  return s
    .split(/\s+/)
    .map((w) => (w ? w[0] + dots(w.length - 1) : w))
    .join(" ");
};

export const maskDob = (v: string | null | undefined): string => {
  const s = safeText(v);
  if (!s) return FALLBACK;
  return s
    .replace(/^(\d{4})-\d{2}-\d{2}.*$/, "$1-••-••")
    .replace(/^\d{1,2}[/.-]\d{1,2}[/.-](\d{4})$/, "••/••/$1");
};

export const maskPhone = (v: string | null | undefined): string => {
  const s = safeText(v);
  if (!s) return FALLBACK;
  return NR.test(s) ? s : s.replace(/\d(?=(?:\D*\d){3})/g, "•");
};

export const maskAddress = (v: string | null | undefined): string => {
  const s = safeText(v);
  if (!s) return FALLBACK;
  if (NR.test(s)) return s;
  const w = s.split(/\s+/);
  return w.map((x, i) => (i < w.length - 1 ? dots(x.length) : x)).join(" ");
};

export function maskField(label: FieldLabel, v: string | null | undefined): string {
  const s = safeText(v);
  if (!s) return FALLBACK;
  switch (label) {
    case "Name":
      return maskName(s);
    case "Date of birth":
      return maskDob(s);
    case "Phone":
      return maskPhone(s);
    case "Address":
      return maskAddress(s);
    default:
      return s;
  }
}
