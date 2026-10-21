import { dayLabel } from "@/lib/mock2";
export function Panel({ title, note, children, data, unit = "" }: { title: string; note: string; children: React.ReactNode; data?: number[]; unit?: string }) {
  return (
    <section className="panel"><div className="border-b border-line p-3.5"><h3 className="font-semibold">{title}</h3></div>
      <div className="p-4">{children}<p className="mt-1 text-xs text-mute">{note}</p>
        {data && <details className="mt-2"><summary className="cursor-pointer text-lnk">View as table</summary><table className="mt-2 w-full text-[13px]"><thead><tr><th className="th">Date</th><th className="th">Value</th></tr></thead><tbody>{data.map((v, i) => <tr key={i}><td className="td">{dayLabel(i)}</td><td className="td">{v}{unit}</td></tr>)}</tbody></table></details>}
      </div></section>
  );
}
const W = 360, H = 170, L = 42, R = 14, T = 16, B = 26;
export function LineChart({ values, lo, hi, unit = "%", target, label }: { values: number[]; lo: number; hi: number; unit?: string; target?: [number, string]; label: string }) {
  const X = (i: number) => L + (i * (W - L - R)) / (values.length - 1), Y = (y: number) => T + ((hi - y) / (hi - lo)) * (H - T - B), e = values.length - 1;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} width="100%" role="img" aria-label={label}>
      {[lo, (lo + hi) / 2, hi].map((t) => <g key={t}><line x1={L} x2={W - R} y1={Y(t)} y2={Y(t)} stroke="var(--bd)" /><text x={L - 6} y={Y(t) + 3} textAnchor="end" fontSize="10" fill="var(--tx2)">{+t.toFixed(1)}{unit}</text></g>)}
      {target && <g><line x1={L} x2={W - R} y1={Y(target[0])} y2={Y(target[0])} stroke="var(--warn)" strokeDasharray="4 3" /><text x={W - R} y={Y(target[0]) - 4} textAnchor="end" fontSize="10" fill="var(--warn)">{target[1]}</text></g>}
      <polyline fill="none" stroke="var(--blue)" strokeWidth="2" points={values.map((v, i) => `${X(i)},${Y(v)}`).join(" ")} />
      {values.map((v, i) => <circle key={i} cx={X(i)} cy={Y(v)} r={i === e ? 4 : 3} fill="var(--blue)"><title>{dayLabel(i)}: {v}{unit}</title></circle>)}
      <text x={L} y={H - 8} fontSize="10" fill="var(--tx2)">{dayLabel(0)}</text><text x={W - R} y={H - 8} textAnchor="end" fontSize="10" fill="var(--tx2)">{dayLabel(e)}</text>
      <text x={X(e) - 4} y={Y(values[e]) - 9} textAnchor="end" fontSize="10" fontWeight="600" fill="var(--tx)">{values[e]}{unit}</text>
    </svg>
  );
}
export function BarChart({ values, max, label }: { values: number[]; max: number; label: string }) {
  const bw = (W - 34 - 10) / values.length, Y = (y: number) => T + ((max - y) / max) * (H - T - B);
  return (
    <svg viewBox={`0 0 ${W} ${H}`} width="100%" role="img" aria-label={label}>
      {[0, max / 2, max].map((t) => <g key={t}><line x1={34} x2={W - 10} y1={Y(t)} y2={Y(t)} stroke="var(--bd)" /><text x={28} y={Y(t) + 3} textAnchor="end" fontSize="10" fill="var(--tx2)">{t}</text></g>)}
      {values.map((v, i) => <g key={i}><rect x={34 + i * bw + 3} y={Y(v)} width={bw - 6} height={Y(0) - Y(v)} rx="2" fill="var(--blue)"><title>{dayLabel(i)}: {v}</title></rect><text x={34 + i * bw + bw / 2} y={Y(v) - 3} textAnchor="middle" fontSize="10" fill="var(--tx2)">{v}</text></g>)}
      <text x={34} y={H - 8} fontSize="10" fill="var(--tx2)">{dayLabel(0)}</text><text x={W - 10} y={H - 8} textAnchor="end" fontSize="10" fill="var(--tx2)">{dayLabel(values.length - 1)}</text>
    </svg>
  );
}
export function HBars({ rows }: { rows: [string, string, number][] }) {
  return <div>{rows.map(([l, v, p]) => <div key={l} className="my-2.5 grid grid-cols-[110px_1fr_64px] items-center gap-2"><span>{l}</span><i aria-hidden className="block h-2.5 rounded bg-action" style={{ width: `${p}%` }} /><b className="text-right font-medium">{v}</b></div>)}</div>;
}
