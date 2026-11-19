import { useEffect, useState } from "react";
import type { Severity } from "../config/classes";
import { useUnit } from "../context/UnitContext";
import { dataSource } from "../data";
import type { Alert, AlertStatus } from "../types";

const SEVERITY_STYLE: Record<Severity, string> = {
  critical: "bg-tomato/15 text-tomato",
  warning: "bg-amber/20 text-ink",
  info: "bg-leaf-light text-leaf-dark",
};
const STATUS_LABEL: Record<AlertStatus, string> = { active: "Active", acknowledged: "Acknowledged", resolved: "Resolved" };

const Badge = ({ className, children }: { className: string; children: string }) => (
  <span className={`rounded-full px-2 py-0.5 text-xs font-medium capitalize ${className}`}>{children}</span>
);

export default function Alerts() {
  const { unit } = useUnit();
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [severity, setSeverity] = useState<"all" | Severity>("all");
  const [status, setStatus] = useState<"all" | AlertStatus>("all");
  const [selectedId, setSelectedId] = useState<string | null>(null);

  useEffect(() => {
    if (!unit) return;
    const load = () => dataSource.getAlerts(unit.unit_id).then(setAlerts);
    load();
    return dataSource.onAlertsChanged(load);
  }, [unit]);

  if (!unit) return <p className="text-muted">Loading…</p>;

  const shown = alerts.filter((a) => (severity === "all" || a.severity === severity) && (status === "all" || a.status === status));
  const selected = alerts.find((a) => a.alert_id === selectedId) ?? null;
  const activeCount = alerts.filter((a) => a.status === "active").length;
  const isMock = alerts.some((a) => a.data_source === "mock");

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Alerts</h1>
        <p className="text-sm text-muted">{unit.name}, {activeCount} active</p>
      </div>

      {isMock && (
        <p className="rounded-md bg-amber/15 px-3 py-2 text-sm">
          <strong className="font-semibold">Demo alerts.</strong> Changing the Demo scenario on Overview to a
          non-normal condition creates a new alert here.
        </p>
      )}

      <div className="flex flex-wrap gap-4 text-sm">
        <label className="flex items-center gap-2">
          <span className="text-muted">Severity</span>
          <select value={severity} onChange={(e) => setSeverity(e.target.value as "all" | Severity)} className="rounded-md border border-line bg-white px-2 py-1.5">
            <option value="all">All</option>
            <option value="critical">Critical</option>
            <option value="warning">Warning</option>
            <option value="info">Info</option>
          </select>
        </label>
        <label className="flex items-center gap-2">
          <span className="text-muted">Status</span>
          <select value={status} onChange={(e) => setStatus(e.target.value as "all" | AlertStatus)} className="rounded-md border border-line bg-white px-2 py-1.5">
            <option value="all">All</option>
            <option value="active">Active</option>
            <option value="acknowledged">Acknowledged</option>
            <option value="resolved">Resolved</option>
          </select>
        </label>
      </div>

      <div className="grid gap-4 lg:grid-cols-[1fr_22rem]">
        <ul className="space-y-2">
          {shown.length === 0 && <li className="text-sm text-muted">No alerts match these filters.</li>}
          {shown.map((a) => (
            <li key={a.alert_id}>
              <button
                type="button"
                onClick={() => setSelectedId(a.alert_id)}
                className={`flex w-full items-center justify-between gap-3 rounded-lg border bg-white p-4 text-left ${a.alert_id === selectedId ? "border-leaf" : "border-line"}`}
              >
                <span>
                  <span className="block font-medium">{a.message}</span>
                  <span className="text-xs text-muted">{new Date(a.created_at).toLocaleString()}</span>
                </span>
                <span className="flex shrink-0 gap-1.5">
                  <Badge className={SEVERITY_STYLE[a.severity]}>{a.severity}</Badge>
                  <Badge className="bg-paper text-muted">{STATUS_LABEL[a.status]}</Badge>
                </span>
              </button>
            </li>
          ))}
        </ul>

        <aside className="h-fit rounded-lg border border-line bg-white p-5">
          {!selected ? (
            <p className="text-sm text-muted">Select an alert to see details.</p>
          ) : (
            <div className="space-y-3 text-sm">
              <h2 className="text-lg font-semibold">{selected.message}</h2>
              <dl className="space-y-2">
                <div><dt className="text-muted">Recommended action</dt><dd className="font-medium">{selected.recommended_action}</dd></div>
                <div><dt className="text-muted">Severity</dt><dd className="capitalize">{selected.severity}</dd></div>
                <div><dt className="text-muted">Raised</dt><dd>{new Date(selected.created_at).toLocaleString()}</dd></div>
                <div><dt className="text-muted">Status</dt><dd>{STATUS_LABEL[selected.status]}{selected.acknowledged_by ? `, by ${selected.acknowledged_by}` : ""}</dd></div>
                <div><dt className="text-muted">Notified via</dt><dd className="capitalize">{selected.notified_via.join(", ")}</dd></div>
              </dl>
              <div className="flex gap-2 pt-1">
                {selected.status === "active" && (
                  <button type="button" onClick={() => dataSource.updateAlertStatus(selected.alert_id, "acknowledged")} className="rounded-md border border-line px-3 py-1.5 font-medium hover:bg-black/5">
                    Acknowledge
                  </button>
                )}
                {selected.status !== "resolved" && (
                  <button type="button" onClick={() => dataSource.updateAlertStatus(selected.alert_id, "resolved")} className="rounded-md bg-leaf px-3 py-1.5 font-medium text-white hover:bg-leaf-dark">
                    Resolve
                  </button>
                )}
              </div>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
