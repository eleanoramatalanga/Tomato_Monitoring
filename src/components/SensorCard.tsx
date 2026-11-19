import type { ReactNode } from "react";

interface Props {
  label: string;
  value: string;
  unit: string;
  icon: ReactNode;
  note?: string;
}

export default function SensorCard({ label, value, unit, icon, note }: Props) {
  return (
    <div className="rounded-lg border border-line bg-white p-4">
      <div className="flex items-center justify-between text-muted">
        <span className="text-sm">{label}</span>
        {icon}
      </div>
      <p className="mt-2 text-2xl font-semibold tabular-nums">
        {value} <span className="text-sm font-normal text-muted">{unit}</span>
      </p>
      {note && <p className="mt-1 text-xs text-muted">{note}</p>}
    </div>
  );
}
