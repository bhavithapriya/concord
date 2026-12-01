import Link from "next/link";
import clsx from "clsx";
import type { LucideIcon } from "lucide-react";

export interface StatCardProps {
  label: string;
  value: string | number;
  description?: string;
  trend?: string;
  trendTone?: "ok" | "warn" | "err" | "info";
  icon?: LucideIcon;
  href?: string;
  className?: string;
}

const TREND_TONES = {
  ok: "text-ok bg-okbg",
  warn: "text-warn bg-warnbg",
  err: "text-err bg-errbg",
  info: "text-info bg-infobg",
} as const;

export function StatCard({
  label,
  value,
  description,
  trend,
  trendTone = "ok",
  icon: Icon,
  href,
  className,
}: StatCardProps) {
  const content = (
    <div
      className={clsx(
        "panel flex flex-col justify-between p-4",
        href && "panel-interactive",
        className
      )}
    >
      <div className="flex items-start justify-between gap-2">
        <span className="text-xs font-medium text-mute">{label}</span>
        {Icon && (
          <span className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-infobg text-action">
            <Icon aria-hidden className="h-4 w-4" />
          </span>
        )}
      </div>

      <div className="mt-2 flex items-baseline gap-2">
        <span className="text-2xl font-bold tracking-tight text-ink">
          {typeof value === "number" ? value.toLocaleString() : value}
        </span>
        {trend && (
          <span
            className={clsx(
              "rounded-full px-2 py-0.5 text-[11px] font-medium",
              TREND_TONES[trendTone]
            )}
          >
            {trend}
          </span>
        )}
      </div>

      {description && <p className="mt-1.5 text-xs text-mute">{description}</p>}
    </div>
  );

  if (href) {
    return (
      <Link href={href} className="block rounded-xl focus-visible:outline-none">
        {content}
      </Link>
    );
  }
  return content;
}
