"use client";
import { CheckCircle2, X } from "lucide-react";
import { useStore } from "@/lib/store";

export function Toast() {
  const { toast, dismissToast } = useStore();
  if (!toast) return <div role="status" aria-live="polite" className="sr-only" />;
  return (
    <div
      role="status"
      aria-live="polite"
      className="animate-fade-in fixed bottom-6 left-1/2 z-40 flex -translate-x-1/2 items-center gap-3 rounded-xl border border-sbd bg-side px-4 py-3 text-sm font-medium text-sact shadow-xl"
    >
      <CheckCircle2 aria-hidden className="h-4 w-4 shrink-0 text-sacc" />
      <span>{toast.msg}</span>
      {toast.undo && (
        <button
          type="button"
          className="rounded-lg bg-surf px-2.5 py-1 text-xs font-semibold text-ink transition-colors hover:bg-canvas"
          onClick={() => {
            toast.undo?.();
            dismissToast();
          }}
        >
          Undo
        </button>
      )}
      <button
        type="button"
        onClick={dismissToast}
        aria-label="Dismiss notification"
        className="rounded p-0.5 text-smut transition-colors hover:text-sact"
      >
        <X className="h-3.5 w-3.5" />
      </button>
    </div>
  );
}
