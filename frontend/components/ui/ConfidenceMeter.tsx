import clsx from "clsx";

export interface ConfidenceMeterProps {
  value: number;
  label?: string;
  showValue?: boolean;
  rejectThreshold?: number;
  matchThreshold?: number;
  className?: string;
}

export function ConfidenceMeter({
  value,
  label,
  showValue = true,
  rejectThreshold = 50,
  matchThreshold = 85,
  className,
}: ConfidenceMeterProps) {
  const clamped = Math.max(0, Math.min(100, value));
  const barTone =
    clamped >= matchThreshold
      ? "bg-accent"
      : clamped >= rejectThreshold
        ? "bg-action"
        : "bg-err";

  return (
    <div className={clsx("w-full", className)}>
      {(label || showValue) && (
        <div className="mb-1.5 flex items-center justify-between text-xs">
          {label && <span className="font-medium text-ink">{label}</span>}
          {showValue && <span className="font-semibold text-ink">{clamped}%</span>}
        </div>
      )}
      <div
        role="progressbar"
        aria-valuenow={clamped}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={label ? `${label}: ${clamped}%` : `Confidence ${clamped}%`}
        className="relative h-2 w-full overflow-hidden rounded-full bg-line"
      >
        <div
          className={clsx("h-full rounded-full transition-all duration-300", barTone)}
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  );
}
