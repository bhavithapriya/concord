import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState } from "@/components/ui/EmptyState";
export function Placeholder({ title, note }: { title: string; note?: string }) {
  return <><PageHeader title={title} /><section className="panel"><EmptyState title={`${title} is not ported yet.`} hint={note ?? "Route, navigation and permissions are in place. The behaviour exists in the HTML preview."} /></section></>;
}
