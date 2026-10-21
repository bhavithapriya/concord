import { PageHeader } from "@/components/layout/PageHeader";
import { BarChart, HBars, LineChart, Panel } from "@/components/healthcare/Charts";
import { SERIES } from "@/lib/mock2";
const M: [string, string, string][] = [["Auto match rate", "91.2%", "up from 88.1%"], ["Human review rate", "6.4%", "800 cases"], ["False match rate", "0.3%", "from reviewer-rejected matches"], ["False non-match rate", "1.1%", "from later-confirmed links"]];
export default function AnalyticsPage() {
  return (
    <>
      <PageHeader title="Analytics" description="Identity resolution and FHIR exchange quality, last 14 days." />
      <dl className="panel mb-4 grid grid-cols-2 lg:grid-cols-4">{M.map(([l, v, s]) => <div key={l} className="border-b border-r border-line p-4 lg:border-b-0"><dt className="text-xs text-mute">{l}</dt><dd className="text-2xl font-semibold">{v}</dd><div className="text-xs text-mute">{s}</div></div>)}</dl>
      <div className="grid gap-4 lg:grid-cols-2">
        <Panel title="Is auto matching improving?" note="Auto match rate: 88.1% to 91.2%. Dashed line is an illustrative target." data={SERIES.auto} unit="%"><LineChart values={SERIES.auto} lo={87} hi={93} target={[90, "Target 90%"]} label="Auto match rate rose from 88.1% to 91.2% over 14 days" /></Panel>
        <Panel title="Which hospital sends the most uncertain records?" note="Human review rate by source hospital"><HBars rows={[["Hospital A", "5.1%", 51], ["Hospital B", "6.8%", 68], ["Hospital C", "9.7%", 97]]} /></Panel>
        <Panel title="How are reviews resolved?" note="800 reviewed cases, share of decisions"><HBars rows={[["Confirmed", "412", 51], ["Rejected", "318", 40], ["Escalated", "70", 9]]} /></Panel>
        <Panel title="Is exchange reliable?" note="FHIR exchange success: 97.9% to 98.9%. Dashed line is an illustrative target." data={SERIES.exch} unit="%"><LineChart values={SERIES.exch} lo={97} hi={99} target={[98, "Target 98%"]} label="FHIR exchange success stayed between 97.9% and 98.9%" /></Panel>
        <Panel title="Are validation failures falling?" note="Invalid resources per day: 9 to 3" data={SERIES.fails} unit=" invalid"><BarChart values={SERIES.fails} max={10} label="Daily invalid resources fell from 9 to 3" /></Panel>
      </div>
      <p className="mt-4 text-xs text-mute">Synthetic data. Rates need reviewer-confirmed sampling to be meaningful in production.</p>
    </>
  );
}
