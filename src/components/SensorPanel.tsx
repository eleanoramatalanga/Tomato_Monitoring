import type { SensorStatus } from "../types";
import Sparkline from "./Sparkline";

export interface PanelRow {
  label: string;
  value: string;
  unit: string;
  series: number[];
  minSpan?: number;
}

interface Props {
  title: string;
  part: string;
  status: SensorStatus;
  rows: PanelRow[];
  details?: [string, string][];
  note?: string;
}

const STATUS: Record<SensorStatus, [string, string]> = {
  ok: ["OK", "bg-leaf-light text-leaf-dark"],
  missing: ["Missing", "bg-amber/20 text-ink"],
  out_of_range: ["Out of range", "bg-amber/20 text-ink"],
};

export default function SensorPanel({ title, part, status, rows, details, note }: Props) {
  const [statusLabel, statusClass] = STATUS[status];
  return (
    <div className="rounded-lg border border-line bg-white p-4">
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="font-medium">{title}</p>
          <p className="text-xs text-muted">{part}</p>
        </div>
        <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${statusClass}`}>{statusLabel}</span>
      </div>
      <div className="mt-3 space-y-3">
        {rows.map((r) => (
          <div key={r.label}>
            <p className="text-xs text-muted">{r.label}</p>
            <p className="text-xl font-semibold tabular-nums">
              {r.value} <span className="text-sm font-normal text-muted">{r.unit}</span>
            </p>
            <Sparkline values={r.series} />
          </div>
        ))}
      </div>
      {details && details.length > 0 && (
        <dl className="mt-2 space-y-1 text-xs text-muted">
          {details.map(([label, value]) => (
            <div key={label} className="flex justify-between gap-2">
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
      )}
      {note && <p className="mt-2 text-xs text-muted">{note}</p>}
    </div>
  );
}
