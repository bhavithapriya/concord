"use client";
import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { PageHeader } from "@/components/layout/PageHeader";
import { Skeleton } from "@/components/ui/Skeleton";
import { ErrorState } from "@/components/ui/EmptyState";
import { Status } from "@/components/ui/Status";
import { HospitalNetwork } from "@/components/healthcare/Case";
import { api } from "@/lib/api";
import { useStore } from "@/lib/store";
import type { ServiceState, SystemStatus } from "@/lib/types";
const TONE: Record<ServiceState, "ok" | "info" | "warn" | "err"> = { Connected: "ok", Processing: "info", "Needs attention": "warn", Degraded: "warn", Failed: "err" };
export default function OverviewPage() {
  const { cases, audit, loading, error, reload } = useStore();
  const [sys, setSys] = useState<SystemStatus[] | null>(null), [sysErr, setSysErr] = useState(false);
  const loadSys = useCallback(() => { setSysErr(false); setSys(null); api.systemStatus().then(setSys).catch(() => setSysErr(true)); }, []);
  useEffect(loadSys, [loadSys]);
  const open = cases.filter((c) => !c.auto && ["Open", "Pending", "Escalated"].includes(c.status));
  const high = open.filter((c) => c.priority === "High" || c.status === "Escalated");
  const auto = cases.filter((c) => c.auto === "MATCH").length;
  const decided = audit.filter((a) => a.category === "Match approval").length;
  const kpis: [string, string, string][] = [["Open review cases", String(open.length), `${high.length} high priority or escalated`], ["Auto-matched", String(auto), "decided without review"], ["Decisions recorded", String(decided), "this session"], ["Cases in view", String(cases.length), "all hospitals"]];
  return (
    <>
      <PageHeader title="Overview" description="Healthcare interoperability activity across connected hospitals." />
      {error ? <section className="panel"><ErrorState message={error} onRetry={reload} /></section> : (
        <>
          <section className="panel mb-4 border-l-[3px] border-l-warn"><div className="flex justify-between border-b border-line p-3.5"><h2 className="font-semibold">Needs attention</h2><span className="text-xs text-mute">{high.length} items</span></div>
            {loading && !cases.length ? <Skeleton rows={2} /> : high.length === 0 ? <p className="p-4 text-mute">No identity resolution cases need urgent attention.</p> :
              <ul className="divide-y divide-line">{high.map((c) => <li key={c.id} className="flex flex-wrap items-center gap-3 px-4 py-3"><Status tone={c.status === "Escalated" ? "err" : "warn"}>{c.status === "Escalated" ? "Escalated" : "High priority"}</Status><div className="min-w-0 flex-1">{c.id}: {c.reason}<div className="text-xs text-mute">Open for {c.age}</div></div><Link className="btn btn-primary" href={`/resolution?c=${c.id}`}>Open case</Link></li>)}</ul>}
          </section>
          <dl className="panel mb-4 grid grid-cols-2 lg:grid-cols-4">{kpis.map(([l, v, s]) => <div key={l} className="border-b border-r border-line p-4 last:border-r-0 lg:border-b-0"><dt className="text-xs text-mute">{l}</dt><dd className="text-2xl font-semibold">{v}</dd><div className="text-xs text-mute">{s}</div></div>)}</dl>
          <div className="mb-4 grid gap-4 lg:grid-cols-[1.6fr_1fr]">
            <section className="panel"><div className="flex justify-between border-b border-line p-3.5"><h2 className="font-semibold">Data flow</h2><span className="text-xs text-mute">Moving dashes show active transfers</span></div><div className="p-3"><HospitalNetwork reviewCount={open.length} records={1204} resources={24} /></div></section>
            <section className="panel"><div className="flex justify-between border-b border-line p-3.5"><h2 className="font-semibold">System status</h2><span className="text-xs text-mute">Mock values</span></div>
              {sysErr ? <ErrorState message="Unable to load system status." onRetry={loadSys} /> : !sys ? <Skeleton rows={5} /> : <ul className="divide-y divide-line">{sys.map((s) => <li key={s.name} className="flex items-center justify-between gap-3 px-4 py-3"><div>{s.name}<div className="text-xs text-mute">{s.detail}</div></div><Status tone={TONE[s.state]}>{s.state}</Status></li>)}</ul>}</section>
          </div>
          <section className="panel"><div className="flex justify-between border-b border-line p-3.5"><h2 className="font-semibold">Recent activity</h2><Link className="btn" href="/audit">View audit log</Link></div>
            <div className="overflow-x-auto"><table className="w-full text-[13px]"><thead><tr><th className="th">Time</th><th className="th">User</th><th className="th">Action</th><th className="th">Resource</th></tr></thead><tbody>{audit.slice(0, 6).map((a) => <tr key={a.id}><td className="td">{a.timestamp}</td><td className="td">{a.user}</td><td className="td">{a.action}</td><td className="td">{a.resource}</td></tr>)}</tbody></table></div></section>
        </>)}
      <p className="mt-4 text-xs text-mute">All figures and identifiers are synthetic demo data. No patient information is shown.</p>
    </>
  );
}
