"use client";
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { useStore } from "./store";
import { EXCHANGES, MAPPINGS, type Exchange, type Mapping } from "./mock2";
import type { Dataset } from "./ingest";

const hm = () => new Date().toTimeString().slice(0, 5);
export interface Work {
  datasets: Dataset[]; addDataset: (d: Dataset) => void; patchDataset: (id: string, p: Partial<Dataset>) => void; removeDataset: (id: string) => void;
  mappings: Mapping[]; aiDown: boolean; setAiDown: (v: boolean) => void;
  approve: (ids: string[]) => void; setMapping: (id: string, st: "Corrected" | "Rejected", fin: Mapping["fin"] | undefined, note: string) => void;
  exchanges: Exchange[]; retryExchange: (id: string) => void;
}
const Ctx = createContext<Work | null>(null);
export const useWork = () => { const c = useContext(Ctx); if (!c) throw new Error("useWork outside provider"); return c; };

/** Datasets, terminology mappings and exchanges. Everything is cleared on sign-out so no patient data lingers in memory. */
export function WorkProvider({ children }: { children: ReactNode }) {
  const { user, addAudit, notify } = useStore();
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [mappings, setMappings] = useState<Mapping[]>(() => structuredClone(MAPPINGS));
  const [exchanges, setExchanges] = useState<Exchange[]>(() => structuredClone(EXCHANGES));
  const [aiDown, setAiDown] = useState(false);
  useEffect(() => { if (!user) { setDatasets([]); setMappings(structuredClone(MAPPINGS)); setExchanges(structuredClone(EXCHANGES)); setAiDown(false); } }, [user]);
  const who = user?.name ?? "user";

  const addDataset = useCallback((d: Dataset) => { setDatasets((x) => [...x, d]); addAudit("Dataset added", `${d.format}, ${d.rows.length} records`, "Record change"); }, [addAudit]);
  const patchDataset = useCallback((id: string, p: Partial<Dataset>) => setDatasets((x) => x.map((d) => (d.id === id ? { ...d, ...p } : d))), []);
  const removeDataset = useCallback((id: string) => {
    const idx = datasets.findIndex((d) => d.id === id); if (idx < 0) return; const d = datasets[idx];
    setDatasets((x) => x.filter((y) => y.id !== id)); addAudit("Dataset removed", "Dataset removed from this session", "Record change");
    notify("Dataset removed.", () => setDatasets((x) => { const c = [...x]; c.splice(Math.min(idx, c.length), 0, d); return c; }));
  }, [datasets, addAudit, notify]);

  const snap = (ids: string[]) => mappings.filter((m) => ids.includes(m.id)).map((m) => ({ ...m, log: [...m.log] }));
  const restore = (s: Mapping[]) => setMappings((x) => x.map((m) => s.find((y) => y.id === m.id) ?? m));
  const approve = useCallback((ids: string[]) => {
    const before = snap(ids); if (!before.length) return;
    setMappings((x) => x.map((m) => (ids.includes(m.id) ? { ...m, st: "Approved", log: [...m.log, { at: hm(), text: `Approved${ids.length > 1 ? " in bulk" : ""} by ${who}` }] } : m)));
    before.forEach((m) => addAudit(ids.length > 1 ? "Mapping approved (bulk)" : "Mapping approved", `${m.id} ${m.local} to ${(m.fin ?? m).sys} ${(m.fin ?? m).code}`, "Terminology mapping"));
    notify(ids.length > 1 ? `${ids.length} mappings approved.` : `${ids[0]}: approved.`, () => { restore(before); });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mappings, who, addAudit, notify]);
  const setMapping = useCallback((id: string, st: "Corrected" | "Rejected", fin: Mapping["fin"] | undefined, note: string) => {
    const before = snap([id]); const m = before[0]; if (!m) return;
    setMappings((x) => x.map((y) => (y.id === id ? { ...y, st, fin: fin ?? y.fin, log: [...y.log, { at: hm(), text: `${st} by ${who}${note ? ". " + note : ""}` }] } : y)));
    addAudit(`Mapping ${st.toLowerCase()}`, `${id} ${m.local}${fin ? ` to ${fin.sys} ${fin.code}` : ""}`, "Terminology mapping");
    notify(`${id}: ${st.toLowerCase()}.`, () => restore(before));
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mappings, who, addAudit, notify]);
  const retryExchange = useCallback((id: string) => {
    const before = exchanges.find((e) => e.id === id); if (!before) return;
    setExchanges((x) => x.map((e) => (e.id === id ? { ...e, request: "Retrying" } : e))); addAudit("Exchange retried", id, "Exchange");
    notify(`${id}: retry queued.`);
  }, [exchanges, addAudit, notify]);

  const value = useMemo<Work>(() => ({ datasets, addDataset, patchDataset, removeDataset, mappings, aiDown, setAiDown, approve, setMapping, exchanges, retryExchange }), [datasets, addDataset, patchDataset, removeDataset, mappings, aiDown, approve, setMapping, exchanges, retryExchange]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
