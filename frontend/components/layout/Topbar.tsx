"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Bell, CircleHelp, ChevronDown, Menu, Search } from "lucide-react";
import { api, isMock } from "@/lib/api";
import { canAccessRoute } from "@/lib/rbac";
import { THEMES, useStore } from "@/lib/store";

export function Topbar({ onMenu }: { onMenu: () => void }) {
  const { user, cases, theme, setTheme, lock, signOut } = useStore();
  const router = useRouter();
  const search = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState("");
  const [bell, setBell] = useState(false);
  const [menu, setMenu] = useState(false);
  const [livePendingCount, setLivePendingCount] = useState(0);

  const open = cases.filter((c) => !c.auto && ["Open", "Pending", "Escalated"].includes(c.status));
  const high = open.filter((c) => c.priority === "High");
  const pendingCount = isMock ? open.length : livePendingCount;

  const refreshPendingCount = useCallback(async () => {
    if (isMock || !user) return;
    try {
      const summary = await api.getDashboardSummary();
      setLivePendingCount(summary.reviews.pending);
    } catch {
      /* ignore transient notification polling errors */
    }
  }, [user]);

  useEffect(() => {
    void refreshPendingCount();
    const onUpdated = () => {
      void refreshPendingCount();
    };
    window.addEventListener("concord:reviews-updated", onUpdated);
    return () => window.removeEventListener("concord:reviews-updated", onUpdated);
  }, [refreshPendingCount]);

  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "k") {
        e.preventDefault();
        search.current?.focus();
      }
      if (e.key === "Escape") {
        setBell(false);
        setMenu(false);
      }
    };
    const c = () => {
      setBell(false);
      setMenu(false);
    };
    window.addEventListener("keydown", k);
    window.addEventListener("click", c);
    return () => {
      window.removeEventListener("keydown", k);
      window.removeEventListener("click", c);
    };
  }, []);

  const handleSearch = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const q = query.trim();
    router.push(q ? `/patients?q=${encodeURIComponent(q)}` : "/patients");
  };

  const ib =
    "relative rounded-lg p-2 text-mute transition-colors duration-150 hover:bg-canvas hover:text-ink";

  return (
    <header
      className="sticky top-0 z-20 flex items-center gap-3 border-b border-line bg-surf/95 px-4 py-2.5 backdrop-blur-sm lg:px-6"
      onClick={(e) => e.stopPropagation()}
    >
      <button
        type="button"
        className={ib + " lg:hidden"}
        onClick={onMenu}
        aria-label="Open navigation"
      >
        <Menu className="h-[18px] w-[18px]" />
      </button>

      <form
        onSubmit={handleSearch}
        className="flex max-w-md flex-1 items-center gap-2 rounded-lg border border-line bg-canvas px-3 py-1.5 text-mute transition-colors duration-150 focus-within:border-action focus-within:bg-surf"
      >
        <Search aria-hidden className="h-4 w-4 shrink-0" />
        <input
          ref={search}
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          aria-label="Search patients, hospitals, IDs"
          placeholder="Search patients, hospitals, IDs..."
          className="min-w-0 flex-1 bg-transparent text-sm text-ink placeholder:text-mute outline-none"
        />
        <kbd className="hidden rounded border border-line bg-surf px-1.5 py-0.5 text-[10px] font-medium text-mute sm:block">
          Ctrl K
        </kbd>
      </form>

      <div className="flex-1" />

      <select
        aria-label="Theme"
        value={theme}
        onChange={(e) => setTheme(e.target.value)}
        className="max-w-[9.5rem] rounded-lg border border-line bg-surf px-2.5 py-1.5 text-xs font-medium text-ink transition-colors hover:border-action/50"
      >
        {THEMES.map((t) => (
          <option key={t.id} value={t.id}>
            {t.label}
          </option>
        ))}
      </select>

      <div className="relative">
        <button
          type="button"
          className={ib}
          aria-label={`Notifications${pendingCount ? `, ${pendingCount} need review` : ""}`}
          aria-expanded={bell}
          onClick={() => {
            setBell((b) => !b);
            setMenu(false);
          }}
        >
          <Bell className="h-[18px] w-[18px]" />
          {pendingCount > 0 && (
            <span className="absolute right-0.5 top-0.5 grid h-4 min-w-4 place-items-center rounded-full bg-err px-1 text-[10px] font-semibold text-white">
              {pendingCount}
            </span>
          )}
        </button>
        {bell && (
          <div
            className="animate-fade-in absolute right-0 top-11 w-80 max-w-[90vw] rounded-xl border border-line bg-surf p-1.5 shadow-lg"
            role="region"
            aria-label="Notifications"
          >
            {canAccessRoute(user?.role, "/review") && (
              <Link
                href="/review"
                onClick={() => setBell(false)}
                className="block rounded-lg p-2.5 text-sm transition-colors hover:bg-canvas"
              >
                <span className="font-medium text-ink">
                  {pendingCount} patient {pendingCount === 1 ? "match needs" : "matches need"} review
                </span>
                <span className="block text-xs text-mute">
                  {isMock ? `${high.length} high priority` : "Open the human review queue"}
                </span>
              </Link>
            )}
            {canAccessRoute(user?.role, "/audit") && (
              <Link
                href="/audit"
                onClick={() => setBell(false)}
                className="block rounded-lg p-2.5 text-sm transition-colors hover:bg-canvas"
              >
                <span className="font-medium text-ink">Recent activity</span>
                <span className="block text-xs text-mute">Open the audit log</span>
              </Link>
            )}
            {!canAccessRoute(user?.role, "/review") && !canAccessRoute(user?.role, "/audit") && (
              <Link
                href="/overview"
                onClick={() => setBell(false)}
                className="block rounded-lg p-2.5 text-sm transition-colors hover:bg-canvas"
              >
                <span className="font-medium text-ink">Overview</span>
                <span className="block text-xs text-mute">View live system summary</span>
              </Link>
            )}
          </div>
        )}
      </div>

      <Link href="/about" className={ib} aria-label="About CONCORD">
        <CircleHelp className="h-[18px] w-[18px]" />
      </Link>

      <div className="relative">
        <button
          type="button"
          className="flex items-center gap-2 rounded-lg border border-transparent px-2 py-1 transition-colors hover:border-line hover:bg-canvas"
          aria-label="Account menu"
          aria-expanded={menu}
          onClick={() => {
            setMenu((m) => !m);
            setBell(false);
          }}
        >
          <span className="grid h-7 w-7 place-items-center rounded-full bg-action text-xs font-semibold text-white shadow-sm">
            {user?.name
              .split(" ")
              .map((x) => x[0])
              .join("")
              .slice(0, 2)
              .toUpperCase()}
          </span>
          <span className="hidden text-sm font-medium text-ink sm:block">{user?.name}</span>
          <ChevronDown aria-hidden className="h-4 w-4 text-mute" />
        </button>
        {menu && (
          <div className="animate-fade-in absolute right-0 top-11 w-60 rounded-xl border border-line bg-surf p-2 shadow-lg">
            <div className="border-b border-line px-2 pb-2 pt-1">
              <div className="font-semibold text-ink">{user?.name}</div>
              <div className="text-xs text-mute">{user?.role}</div>
            </div>
            <p className="px-2 py-2 text-xs text-mute">
              Signing out clears loaded patient data from this tab.
            </p>
            <button
              type="button"
              className="btn w-full"
              onClick={() => {
                setMenu(false);
                lock("manual lock");
              }}
            >
              Lock now
            </button>
            <button
              type="button"
              className="btn mt-2 w-full"
              onClick={() => {
                setMenu(false);
                signOut();
              }}
            >
              Sign out
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
