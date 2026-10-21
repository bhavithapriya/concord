"use client";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Bell, CircleHelp, ChevronDown, Menu, Search } from "lucide-react";
import { THEMES, useStore } from "@/lib/store";
export function Topbar({ onMenu }: { onMenu: () => void }) {
  const { user, cases, theme, setTheme, lock, signOut } = useStore();
  const search = useRef<HTMLInputElement>(null);
  const [bell, setBell] = useState(false), [menu, setMenu] = useState(false);
  const open = cases.filter((c) => !c.auto && ["Open", "Pending", "Escalated"].includes(c.status));
  const high = open.filter((c) => c.priority === "High");
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if ((e.ctrlKey || e.metaKey) && e.key === "k") { e.preventDefault(); search.current?.focus(); } if (e.key === "Escape") { setBell(false); setMenu(false); } };
    const c = () => { setBell(false); setMenu(false); };
    window.addEventListener("keydown", k); window.addEventListener("click", c);
    return () => { window.removeEventListener("keydown", k); window.removeEventListener("click", c); };
  }, []);
  const ib = "relative rounded p-2 text-mute hover:bg-canvas";
  return (
    <header className="sticky top-0 z-20 flex items-center gap-3 border-b border-line bg-surf px-4 py-2.5 lg:px-6" onClick={(e) => e.stopPropagation()}>
      <button className={ib + " lg:hidden"} onClick={onMenu} aria-label="Open navigation"><Menu className="h-[18px] w-[18px]" /></button>
      <label className="flex max-w-lg flex-1 items-center gap-2 rounded-lg border border-line bg-canvas px-3 py-1.5 text-mute focus-within:border-action"><Search aria-hidden className="h-[18px] w-[18px]" />
        <input ref={search} type="search" aria-label="Search patients, hospitals, IDs" placeholder="Search patients, hospitals, IDs..." className="min-w-0 flex-1 bg-transparent text-ink outline-none" /><kbd className="hidden rounded border border-line px-1.5 text-[11px] sm:block">Ctrl K</kbd></label>
      <div className="flex-1" />
      <select aria-label="Theme" value={theme} onChange={(e) => setTheme(e.target.value)} className="max-w-[9.5rem] rounded border border-line bg-surf px-2 py-1.5 text-xs">{THEMES.map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}</select>
      <div className="relative">
        <button className={ib} aria-label={`Notifications${open.length ? `, ${open.length} need review` : ""}`} aria-expanded={bell} onClick={() => { setBell((b) => !b); setMenu(false); }}><Bell className="h-[18px] w-[18px]" />{open.length > 0 && <span className="absolute right-0 top-0 grid h-4 min-w-4 place-items-center rounded-full bg-err px-1 text-[11px] text-surf">{open.length}</span>}</button>
        {bell && <div className="absolute right-0 top-11 w-80 max-w-[90vw] rounded-lg border border-line bg-surf p-1.5 shadow-lg" role="region" aria-label="Notifications">
          <Link href="/review" className="block rounded p-2.5 hover:bg-canvas">{open.length} patient matches need review<span className="block text-xs text-mute">{high.length} high priority</span></Link>
          <Link href="/audit" className="block rounded p-2.5 hover:bg-canvas">Recent activity<span className="block text-xs text-mute">Open the audit log</span></Link></div>}
      </div>
      <button className={ib} aria-label="Help"><CircleHelp className="h-[18px] w-[18px]" /></button>
      <div className="relative">
        <button className="flex items-center gap-2 rounded p-1" aria-label="Account menu" aria-expanded={menu} onClick={() => { setMenu((m) => !m); setBell(false); }}>
          <span className="grid h-7 w-7 place-items-center rounded-full bg-action text-xs font-semibold text-white">{user?.name.split(" ").map((x) => x[0]).join("").slice(0, 2).toUpperCase()}</span><span className="hidden sm:block">{user?.name}</span><ChevronDown aria-hidden className="h-4 w-4" /></button>
        {menu && <div className="absolute right-0 top-11 w-60 rounded-lg border border-line bg-surf p-2 shadow-lg"><div className="p-2"><b>{user?.name}</b><div className="text-xs text-mute">{user?.role}</div></div>
          <p className="px-2 pb-2 text-xs text-mute">Signing out clears loaded patient data from this tab.</p>
          <button className="btn w-full" onClick={() => { setMenu(false); lock("manual lock"); }}>Lock now</button><button className="btn mt-2 w-full" onClick={() => { setMenu(false); signOut(); }}>Sign out</button></div>}
      </div>
    </header>
  );
}
