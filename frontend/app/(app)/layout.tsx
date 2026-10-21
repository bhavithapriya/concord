"use client";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/layout/AppShell";
import { useStore } from "@/lib/store";
/** Client-side guard for the demo. The real guard is the server: every API call must check the session. */
export default function AppLayout({ children }: { children: React.ReactNode }) {
  const { user } = useStore(); const router = useRouter();
  useEffect(() => { if (!user) router.replace("/login"); }, [user, router]);
  if (!user) return <div role="status" className="grid min-h-screen place-items-center text-mute">Loading…</div>;
  return <AppShell>{children}</AppShell>;
}
