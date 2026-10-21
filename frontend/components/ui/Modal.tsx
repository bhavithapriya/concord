"use client";
import { useEffect, useId, useRef } from "react";
/** Native <dialog>: focus trap, Esc to close and focus return are handled by the browser. */
export function Modal({ open, title, onClose, children, footer }: { open: boolean; title: string; onClose: () => void; children: React.ReactNode; footer?: React.ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null), id = useId();
  useEffect(() => { const d = ref.current; if (!d) return; if (open && !d.open) d.showModal(); if (!open && d.open) d.close(); }, [open]);
  return (
    <dialog ref={ref} aria-labelledby={id} onClose={onClose} className="w-[min(92vw,26rem)] rounded-xl border border-line bg-surf p-5 text-ink backdrop:bg-black/50">
      {open && <><h2 id={id} className="text-base font-semibold">{title}</h2><div className="mt-2 space-y-3">{children}</div>{footer && <div className="mt-4 flex justify-end gap-2">{footer}</div>}</>}
    </dialog>
  );
}
