"use client";
import { useStore } from "@/lib/store";
export function Toast() {
  const { toast, dismissToast } = useStore();
  if (!toast) return <div role="status" aria-live="polite" className="sr-only" />;
  return (
    <div role="status" aria-live="polite" className="fixed bottom-6 left-1/2 z-40 flex -translate-x-1/2 items-center gap-3 rounded-lg bg-side px-4 py-2.5 text-sact shadow-lg">
      <span>{toast.msg}</span>
      {toast.undo && <button className="btn text-ink" onClick={() => { toast.undo?.(); dismissToast(); }}>Undo</button>}
    </div>
  );
}
