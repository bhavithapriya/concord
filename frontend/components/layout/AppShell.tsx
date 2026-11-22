"use client";
import { useState } from "react";
import { Sidebar } from "./Sidebar";
import { Topbar } from "./Topbar";
import { MaskBar } from "./MaskBar";
import { Toast } from "@/components/ui/Toast";
import { IdleBanner, LockScreen, StepUpDialog, Watermark } from "@/components/security/Dialogs";
import { useStore } from "@/lib/store";
export function AppShell({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = useState(false); const { locked } = useStore();
  return (
    <>
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-2 focus:top-2 focus:z-50 focus:rounded focus:bg-surf focus:p-2">Skip to content</a>
      <div className={locked ? "invisible" : "lg:grid lg:grid-cols-[15rem_1fr]"} inert={locked ? ("" as unknown as boolean) : undefined}>
        <Sidebar open={open} onNavigate={() => setOpen(false)} />
        {open && <button aria-label="Close navigation" className="fixed inset-0 z-20 bg-black/50 lg:hidden" onClick={() => setOpen(false)} />}
        <div className="min-w-0"><Topbar onMenu={() => setOpen((o) => !o)} /><MaskBar /><main id="main" tabIndex={-1} className="mx-auto max-w-7xl p-4 outline-none lg:p-6">{children}</main></div>
      </div>
      <IdleBanner /><LockScreen /><StepUpDialog /><Watermark /><Toast />
    </>
  );
}
