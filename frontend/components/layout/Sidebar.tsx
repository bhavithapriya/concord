"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import clsx from "clsx";
import { NAV } from "@/lib/nav";
import { canAccessRoute } from "@/lib/rbac";
import { useStore } from "@/lib/store";

export function LogoMark({ size = 28 }: { size?: number }) {
  return (
    <svg viewBox="0 0 40 40" width={size} height={size} aria-hidden className="shrink-0">
      <path
        d="M31 10a15 15 0 1 0 0 20"
        fill="none"
        stroke="currentColor"
        strokeWidth="5.5"
        strokeLinecap="round"
      />
    </svg>
  );
}

export function Sidebar({ open, onNavigate }: { open: boolean; onNavigate: () => void }) {
  const path = usePathname();
  const { user } = useStore();
  const visibleGroups = NAV.map((g) => ({
    ...g,
    items: g.items.filter((item) => canAccessRoute(user?.role, item.href)),
  })).filter((g) => g.items.length > 0);

  return (
    <aside
      aria-label="Primary"
      className={clsx(
        "fixed inset-y-0 left-0 z-30 flex w-[220px] flex-col overflow-y-auto border-r border-sbd bg-side px-3 py-4 text-stx transition-transform duration-200 lg:sticky lg:top-0 lg:h-screen lg:translate-x-0",
        open ? "translate-x-0" : "-translate-x-full"
      )}
    >
      <Link
        href="/overview"
        onClick={onNavigate}
        className="mb-5 flex items-center gap-2.5 rounded-lg px-2 py-1 text-sact transition-opacity hover:opacity-90"
      >
        <div className="grid h-8 w-8 place-items-center rounded-lg bg-sacc/15 text-sacc">
          <LogoMark size={20} />
        </div>
        <div>
          <div className="text-[19px] font-bold leading-none tracking-[0.08em] text-sact">
            CONCORD
          </div>
          <div className="mt-0.5 text-[10px] font-medium tracking-wide text-smut">
            Interoperability Platform
          </div>
        </div>
      </Link>

      <nav className="flex-1 space-y-1" aria-label="Sidebar navigation">
        {visibleGroups.map((g, i) => (
          <div key={i} className={clsx(i > 0 && "mt-3 border-t border-sbd pt-3")}>
            {g.title && (
              <h2 className="px-2.5 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-smut">
                {g.title}
              </h2>
            )}
            <div className="space-y-0.5">
              {g.items.map(({ href, label, icon: Icon }) => {
                const active = path === href || path.startsWith(`${href}/`);
                return (
                  <Link
                    key={href}
                    href={href}
                    onClick={onNavigate}
                    aria-current={active ? "page" : undefined}
                    className={clsx(
                      "group flex items-center gap-2.5 rounded-lg border-l-[3px] px-2.5 py-2 text-[13px] transition-all duration-150",
                      active
                        ? "border-sacc bg-sab font-semibold text-sact shadow-sm"
                        : "border-transparent text-stx hover:bg-side2 hover:text-sact"
                    )}
                  >
                    <Icon
                      aria-hidden
                      className={clsx(
                        "h-[17px] w-[17px] shrink-0 transition-colors",
                        active ? "text-sacc" : "text-smut group-hover:text-sact"
                      )}
                    />
                    <span className="truncate">{label}</span>
                  </Link>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {user && (
        <div className="mt-4 rounded-lg border border-sbd bg-side2/50 px-3 py-2.5 text-xs text-smut">
          <div className="font-semibold text-sact">{user.role}</div>
          <div className="truncate text-[11px]">{user.email}</div>
        </div>
      )}
    </aside>
  );
}
