import { AlertCircle, Inbox } from "lucide-react";

export function EmptyState({
  title,
  hint,
  action,
}: {
  title: string;
  hint?: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center px-6 py-12 text-center text-mute">
      <div className="mb-3 grid h-11 w-11 place-items-center rounded-xl bg-canvas text-mute">
        <Inbox aria-hidden className="h-5 w-5" />
      </div>
      <h3 className="text-base font-semibold text-ink">{title}</h3>
      {hint && <p className="mt-1 max-w-md text-sm text-mute">{hint}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div
      role="alert"
      className="m-4 flex items-start gap-3 rounded-xl border border-err/30 bg-errbg p-4 text-err"
    >
      <AlertCircle aria-hidden className="mt-0.5 h-5 w-5 shrink-0" />
      <div className="flex-1">
        <p className="text-sm font-medium">{message}</p>
        <button type="button" className="btn mt-3" onClick={onRetry}>
          Try again
        </button>
      </div>
    </div>
  );
}
