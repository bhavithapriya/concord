"use client";
import { useEffect, useId, useRef } from "react";
import { X } from "lucide-react";

/** Native <dialog>: focus trap, Esc to close and focus return are handled by the browser. */
export function Modal({
  open,
  title,
  onClose,
  children,
  footer,
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: React.ReactNode;
  footer?: React.ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const id = useId();

  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);

  return (
    <dialog
      ref={ref}
      aria-labelledby={id}
      onClose={onClose}
      className="animate-fade-in w-[min(92vw,28rem)] rounded-xl border border-line bg-surf p-6 text-ink shadow-xl backdrop:bg-black/50 backdrop:backdrop-blur-[1px]"
    >
      {open && (
        <>
          <div className="flex items-start justify-between gap-3">
            <h2 id={id} className="text-base font-semibold text-ink">
              {title}
            </h2>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close dialog"
              className="rounded-lg p-1 text-mute transition-colors hover:bg-canvas hover:text-ink"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
          <div className="mt-3 space-y-3 text-sm text-ink">{children}</div>
          {footer && <div className="mt-5 flex justify-end gap-2">{footer}</div>}
        </>
      )}
    </dialog>
  );
}
