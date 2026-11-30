"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import clsx from "clsx";
import { NAV } from "@/lib/nav";
import { canAccessRoute } from "@/lib/rbac";
import { useStore } from "@/lib/store";
export function LogoMark({ size = 30 }: { size?: number }) {
  return <svg viewBox="0 0 40 40" width={size} height={size} aria-hidden className="shrink-0"><path d="M31 10a15 15 0 1 0 0 20" fill="none" stroke="currentColor" strokeWidth="5.5" strokeLinecap="round" /></svg>;
}
export function Sidebar({ open, onNavigate }: { open: boolean; onNavigate: () => void }) {
  const path = usePathname();
  const { user } = useStore();
  const visibleGroups = NAV.map((g) => ({
    ...g,
    items: g.items.filter((item) => canAccessRoute(user?.role, item.href)),
  })).filter((g) => g.items.length > 0);

  return (
    <aside aria-label="Primary" className={clsx("fixed inset-y-0 left-0 z-30 flex w-60 flex-col overflow-y-auto border-r border-sbd bg-side p-3 text-stx transition-transform duration-200 lg:sticky lg:top-0 lg:h-screen lg:translate-x-0", open ? "translate-x-0" : "-translate-x-full")}>
      <div className="px-3 pb-4 pt-1 text-sact"><div className="flex items-center gap-2 text-sacc"><LogoMark /><span className="text-[27px] font-semibold leading-none tracking-[.07em] text-sact">CONCORD</span></div><div className="mt-1 text-xs text-smut">Healthcare Interoperability</div></div>
      <nav className="flex-1">{visibleGroups.map((g, i) => (
        <div key={i} className={clsx(i > 0 && "mt-3 border-t border-sbd pt-3")}>
          {g.title && <h2 className="px-3 pb-1 text-xs font-medium text-smut">{g.title}</h2>}
          {g.items.map(({ href, label, icon: Icon }) => { const active = path === href || path.startsWith(`${href}/`);
            return <Link key={href} href={href} onClick={onNavigate} aria-current={active ? "page" : undefined} className={clsx("flex items-center gap-2.5 rounded border-l-[3px] px-3 py-2 transition-colors duration-150 hover:bg-side2", active ? "border-sacc bg-sab text-sact font-medium" : "border-transparent")}><Icon aria-hidden className="h-[18px] w-[18px]" />{label}</Link>; })}
        </div>))}
      </nav>
      {user && (
        <div className="mt-4 border-t border-sbd px-3 pt-3 text-xs text-smut">
          <div className="font-medium text-stx">{user.role}</div>
          <div className="truncate">{user.email}</div>
        </div>
      )}
    </aside>
  );
}
