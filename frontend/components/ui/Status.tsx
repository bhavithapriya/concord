import { AlertTriangle, CheckCircle2, Info, Loader2, XCircle } from "lucide-react";
import clsx from "clsx";
export type Tone = "ok" | "info" | "warn" | "err";
const T = { ok: ["bg-okbg text-ok", CheckCircle2], info: ["bg-infobg text-info", Info], warn: ["bg-warnbg text-warn", AlertTriangle], err: ["bg-errbg text-err", XCircle] } as const;
/** Always icon + text, never colour alone. */
export function Status({ tone, children, spin }: { tone: Tone; children: React.ReactNode; spin?: boolean }) {
  const [cls, Icon] = T[tone]; const I = spin ? Loader2 : Icon;
  return <span className={clsx("inline-flex items-center gap-1.5 rounded px-2 py-0.5 text-xs font-medium", cls)}><I aria-hidden className={clsx("h-3.5 w-3.5", spin && "animate-spin")} />{children}</span>;
}
