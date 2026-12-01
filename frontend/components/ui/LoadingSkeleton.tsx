import clsx from "clsx";

export function LoadingSkeleton({ rows = 4, className }: { rows?: number; className?: string }) {
  return (
    <div role="status" aria-label="Loading" className={clsx("space-y-3 p-4", className)}>
      {Array.from({ length: rows }, (_, i) => (
        <div
          key={i}
          className="h-4 animate-pulse rounded-md bg-line"
          style={{ width: `${Math.max(45, 95 - i * 9)}%` }}
        />
      ))}
      <span className="sr-only">Loading</span>
    </div>
  );
}
