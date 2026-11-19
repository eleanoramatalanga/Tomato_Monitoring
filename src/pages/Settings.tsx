import { useEffect, useState } from "react";
import { CLASS_INFO, SPOILAGE_CLASSES } from "../config/classes";
import { dataSource } from "../data";
import type { User } from "../types";

const Section = ({ title, note, children }: { title: string; note?: string; children: React.ReactNode }) => (
  <section className="rounded-lg border border-line bg-white p-5">
    <h2 className="font-medium">{title}</h2>
    {note && <p className="mt-1 text-xs text-muted">{note}</p>}
    <div className="mt-3">{children}</div>
  </section>
);

export default function Settings() {
  const [users, setUsers] = useState<User[]>([]);
  useEffect(() => {
    dataSource.getUsers().then(setUsers);
  }, []);

  return (
    <div className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-semibold">Settings</h1>
      <p className="text-sm text-muted">Everything here is display-only until the backend exists (Phase 4).</p>

      <Section title="Data source">
        <p className="text-sm">
          {dataSource.kind === "mock" ? "Mock data (simulated, no ESP32 connected)" : "Live data from the backend"}
        </p>
      </Section>

      <Section title="Users and roles" note={dataSource.kind === "mock" ? "Demo accounts. Login and role-based access arrive with the backend." : undefined}>
        <ul className="divide-y divide-line text-sm">
          {users.map((u) => (
            <li key={u.user_id} className="flex flex-wrap justify-between gap-2 py-2">
              <span>{u.name} <span className="text-muted">({u.email})</span></span>
              <span className="capitalize">{u.role}</span>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Alert rules" note="Severity levels are UI design defaults, not validated thresholds. Alerts are raised when the predicted class is not Normal Storage.">
        <ul className="divide-y divide-line text-sm">
          {SPOILAGE_CLASSES.filter((c) => c !== "normal_storage").map((c) => (
            <li key={c} className="flex flex-wrap justify-between gap-2 py-2">
              <span>{CLASS_INFO[c].label}</span>
              <span className="capitalize text-muted">{CLASS_INFO[c].severity}, {CLASS_INFO[c].recommendedAction.toLowerCase()}</span>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Notification channels" note="Email and SMS need the backend. Only the dashboard is available now.">
        <div className="space-y-2 text-sm">
          <label className="flex items-center gap-2"><input type="checkbox" checked disabled /> Dashboard</label>
          <label className="flex items-center gap-2 text-muted"><input type="checkbox" disabled /> Email (not available yet)</label>
          <label className="flex items-center gap-2 text-muted"><input type="checkbox" disabled /> SMS, optional (not available yet)</label>
        </div>
      </Section>
    </div>
  );
}
