"use client";
import { useEffect } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ShieldAlert } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { canAccessRoute, requiredRolesForRoute } from "@/lib/rbac";
import { useStore } from "@/lib/store";
/** Client-side guard for route UX and RBAC navigation. The real guard is the server: every API call checks the session and role. */
export default function AppLayout({ children }: { children: React.ReactNode }) {
  const { user, authReady } = useStore();
  const router = useRouter();
  const pathname = usePathname();
  useEffect(() => { if (authReady && !user) router.replace("/login"); }, [authReady, user, router]);
  if (!authReady || !user) return <div role="status" className="grid min-h-screen place-items-center text-mute">Loading…</div>;
  const allowed = canAccessRoute(user.role, pathname);
  const roles = requiredRolesForRoute(pathname);
  return (
    <AppShell>
      {allowed ? children : (
        <section role="alert" className="panel animate-fade-in mx-auto mt-8 max-w-xl p-6">
          <div className="flex items-start gap-3">
            <ShieldAlert aria-hidden className="mt-0.5 h-6 w-6 shrink-0 text-err" />
            <div>
              <h1 className="text-lg font-semibold">Access restricted</h1>
              <p className="mt-1 text-sm text-mute">
                Your current role (<b>{user.role}</b>) does not have permission to view <code className="rounded bg-canvas px-1">{pathname}</code>.
              </p>
              {roles.length > 0 && (
                <p className="mt-2 text-xs text-mute">Authorized roles: {roles.join(", ")}.</p>
              )}
              <Link href="/overview" className="btn btn-primary mt-4 inline-flex">Return to Overview</Link>
            </div>
          </div>
        </section>
      )}
    </AppShell>
  );
}
