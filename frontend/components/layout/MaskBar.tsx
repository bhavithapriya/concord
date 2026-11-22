"use client";
import { useState } from "react";
import clsx from "clsx";
import { useStore } from "@/lib/store";
import { RevealDialog } from "@/components/security/Dialogs";
export function MaskBar() {
  const { revealed, revealLeft, hide } = useStore(); const [open, setOpen] = useState(false);
  return (
    <>
      <div className={clsx("flex items-center justify-between gap-3 border-b border-line px-4 py-1.5 text-[13px] lg:px-6", revealed ? "bg-warnbg text-warn" : "bg-infobg text-info")}>
        {revealed ? <span>Patient details are visible for <b>{Math.floor(revealLeft / 60)}:{String(revealLeft % 60).padStart(2, "0")}</b>. Your reason is logged.</span> : <span>Patient details are hidden.</span>}
        {revealed ? <button className="btn px-2.5 py-0.5 text-ink" onClick={hide}>Hide now</button> : <button className="btn px-2.5 py-0.5 text-ink" onClick={() => setOpen(true)}>Reveal details</button>}
      </div>
      <RevealDialog open={open} onClose={() => setOpen(false)} />
    </>
  );
}
