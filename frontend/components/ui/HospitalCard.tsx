import { Building2 } from "lucide-react";
import clsx from "clsx";
import { StatusBadge, type Tone } from "./StatusBadge";

export interface HospitalCardProps {
  name: string;
  code?: string;
  status: string;
  statusTone?: Tone;
  patientCount?: number;
  lastSync?: string;
  action?: React.ReactNode;
  className?: string;
}

export function HospitalCard({
  name,
  code,
  status,
  statusTone = "ok",
  patientCount,
  lastSync,
  action,
  className,
}: HospitalCardProps) {
  return (
    <div className={clsx("panel flex flex-col justify-between p-4", className)}>
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-infobg text-action">
            <Building2 aria-hidden className="h-5 w-5" />
          </div>
          <div className="min-w-0">
            <h3 className="truncate text-sm font-semibold text-ink">{name}</h3>
            {code && <p className="text-xs text-mute">{code}</p>}
          </div>
        </div>
        <StatusBadge tone={statusTone}>{status}</StatusBadge>
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-line pt-3 text-xs text-mute">
        <span>
          {patientCount !== undefined ? `${patientCount.toLocaleString()} patients` : "FHIR R4 node"}
        </span>
        {lastSync && <span>Sync: {lastSync}</span>}
      </div>

      {action && <div className="mt-3">{action}</div>}
    </div>
  );
}
