import { AlertTriangle, CheckCircle2, Info, Loader2, XCircle } from "lucide-react";
import clsx from "clsx";

export type Tone = "ok" | "info" | "warn" | "err";

const TONE_MAP = {
  ok: ["bg-okbg text-ok border-ok/20", CheckCircle2],
  info: ["bg-infobg text-info border-info/20", Info],
  warn: ["bg-warnbg text-warn border-warn/20", AlertTriangle],
  err: ["bg-errbg text-err border-err/20", XCircle],
} as const;

export interface StatusBadgeProps {
  tone: Tone;
  children: React.ReactNode;
  spin?: boolean;
  className?: string;
}

/** Always icon + text, never colour alone. */
export function StatusBadge({ tone, children, spin, className }: StatusBadgeProps) {
  const [cls, Icon] = TONE_MAP[tone];
  const I = spin ? Loader2 : Icon;
  return (
    <span
      className={clsx(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        cls,
        className
      )}
    >
      <I aria-hidden className={clsx("h-3.5 w-3.5 shrink-0", spin && "animate-spin")} />
      <span>{children}</span>
    </span>
  );
}
