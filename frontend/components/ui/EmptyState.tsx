export function EmptyState({ title, hint, action }: { title: string; hint?: string; action?: React.ReactNode }) {
  return <div className="px-4 py-12 text-center text-mute"><h3 className="text-base font-semibold text-ink">{title}</h3>{hint && <p className="mt-1">{hint}</p>}{action && <div className="mt-4">{action}</div>}</div>;
}
export function ErrorState({ message, onRetry }: { message: string; onRetry: () => void }) {
  return <div role="alert" className="m-4 rounded border border-line bg-errbg p-4 text-err"><p>{message}</p><button className="btn mt-3" onClick={onRetry}>Try again</button></div>;
}
