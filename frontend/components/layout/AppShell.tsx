"use client";
import { useState } from "react";
import { Sidebar } from "./Sidebar";
import { Topbar } from "./Topbar";
import { MaskBar } from "./MaskBar";
import { Toast } from "@/components/ui/Toast";
import { IdleBanner, LockScreen, StepUpDialog } from "@/components/security/Dialogs";
import { useStore } from "@/lib/store";

export function AppShell({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = useState(false);
  const { locked } = useStore();
  return (
    <>
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-2 focus:top-2 focus:z-50 focus:rounded-lg focus:bg-surf focus:px-3 focus:py-2 focus:text-ink focus:shadow-md"
      >
        Skip to content
      </a>
      <div
        className={locked ? "invisible" : "min-h-screen bg-canvas lg:grid lg:grid-cols-[220px_1fr]"}
        inert={locked ? ("" as unknown as boolean) : undefined}
      >
        <Sidebar open={open} onNavigate={() => setOpen(false)} />
        {open && (
          <button
            type="button"
            aria-label="Close navigation"
            className="fixed inset-0 z-20 bg-black/50 backdrop-blur-[1px] lg:hidden"
            onClick={() => setOpen(false)}
          />
        )}
        <div className="flex min-w-0 flex-col">
          <Topbar onMenu={() => setOpen((o) => !o)} />
          <MaskBar />
          <main id="main" tabIndex={-1} className="mx-auto w-full max-w-7xl flex-1 p-4 outline-none lg:p-6">
            {children}
          </main>
        </div>
      </div>
      <IdleBanner />
      <LockScreen />
      <StepUpDialog />
      <Toast />
    </>
  );
}
