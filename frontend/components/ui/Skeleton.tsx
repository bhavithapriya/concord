export function Skeleton({ rows = 4 }: { rows?: number }) {
  return <div role="status" aria-label="Loading" className="space-y-3 p-4">{Array.from({ length: rows }, (_, i) => <div key={i} className="h-5 animate-pulse rounded bg-line" style={{ width: `${95 - i * 9}%` }} />)}<span className="sr-only">Loading</span></div>;
}
