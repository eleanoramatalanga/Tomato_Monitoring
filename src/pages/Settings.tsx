import { useEffect, useState } from "react";
import { CLASS_INFO, SPOILAGE_CLASSES, type SpoilageClass } from "../config/classes";
import { dataSource } from "../data";
import type { User } from "../types";

const API = (import.meta.env.VITE_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

const Section = ({ title, note, children }: { title: string; note?: string; children: React.ReactNode }) => (
  <section className="rounded-lg border border-line bg-white p-5">
    <h2 className="font-medium">{title}</h2>
    {note && <p className="mt-1 text-xs text-muted">{note}</p>}
    <div className="mt-3">{children}</div>
  </section>
);

interface CollectionStatus {
  dataset_csv: string;
  rows: number;
  labelled_rows: number;
  unlabelled_rows: number;
  label_counts: Record<string, number>;
  session_label: string | null;
}

export default function Settings() {
  const [users, setUsers] = useState<User[]>([]);
  const [collection, setCollection] = useState<CollectionStatus | null>(null);
  const [sessionLabel, setSessionLabel] = useState<SpoilageClass | "">("");
  const [message, setMessage] = useState<string | null>(null);
  const live = dataSource.kind === "live";

  const refreshCollection = () => {
    if (!live) return;
    fetch(`${API}/api/collection`)
      .then((r) => r.json())
      .then(setCollection)
      .catch(() => setCollection(null));
  };

  useEffect(() => {
    dataSource.getUsers().then(setUsers);
    refreshCollection();
  }, []);

  async function saveSessionLabel() {
    const label = sessionLabel || null;
    const res = await fetch(`${API}/api/collection/label`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ label }),
    });
    if (!res.ok) {
      setMessage("Could not save the session label.");
      return;
    }
    setCollection(await res.json());
    setMessage(label ? `New readings will be labelled ${CLASS_INFO[label].label}.` : "Auto-labelling stopped.");
  }

  async function labelUnlabelled() {
    if (!sessionLabel) {
      setMessage("Choose a class first.");
      return;
    }
    const res = await fetch(`${API}/api/collection/label-unlabelled`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ label: sessionLabel }),
    });
    const body = await res.json();
    if (!res.ok) {
      setMessage(typeof body.detail === "string" ? body.detail : "Could not label rows.");
      return;
    }
    setCollection(body);
    setMessage(`Filled ${body.rows_labelled_now} previously unlabelled rows.`);
  }

  async function retrain() {
    setMessage("Retraining from labelled rows only…");
    const res = await fetch(`${API}/api/model/retrain`, { method: "POST" });
    const body = await res.json();
    if (!res.ok) {
      setMessage(typeof body.detail === "string" ? body.detail : "Retrain failed. Label more rows first.");
      return;
    }
    setMessage(`Retrain finished. Model version ${body.model?.model_version ?? "updated"}.`);
    refreshCollection();
  }

  return (
    <div className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-semibold">Settings</h1>
      <p className="text-sm text-muted">
        Default mode plays the compiled dataset. Collection, labelling, and retraining use the Pi backend when live mode is on.
      </p>

      <Section title="Data source">
        <p className="text-sm">
          {dataSource.kind === "dataset"
            ? "Compiled project dataset (ml/outputs/project_training_dataset.csv)"
            : "Live data from the backend"}
        </p>
      </Section>

      <Section
        title="Dataset collection (CSV / Excel)"
        note="Every reading is appended to backend/data/collected/dataset.csv. Open that file in Excel. Retrain uses only rows whose label column is filled."
      >
        {!live && (
          <p className="text-sm text-muted">
            Dataset mode is on. The labelled training CSV is{" "}
            <code>ml/outputs/project_training_dataset.csv</code>. Switch to{" "}
            <code>VITE_DATA_MODE=live</code> to collect new ESP32 rows on the Pi.
          </p>
        )}
        {live && collection && (
          <div className="space-y-3 text-sm">
            <p>
              Rows: <strong>{collection.rows}</strong> · labelled: <strong>{collection.labelled_rows}</strong> ·
              unlabelled: <strong>{collection.unlabelled_rows}</strong>
            </p>
            <p className="text-muted">File: {collection.dataset_csv}</p>
            <label className="flex flex-wrap items-center gap-2">
              Observed class for this session
              <select
                className="rounded-md border border-line bg-white px-2 py-1.5"
                value={sessionLabel}
                onChange={(e) => setSessionLabel(e.target.value as SpoilageClass | "")}
              >
                <option value="">None (leave new rows unlabelled)</option>
                {SPOILAGE_CLASSES.map((c) => (
                  <option key={c} value={c}>
                    {CLASS_INFO[c].label}
                  </option>
                ))}
              </select>
            </label>
            <div className="flex flex-wrap gap-2">
              <button type="button" onClick={() => void saveSessionLabel()} className="rounded-md bg-leaf px-3 py-1.5 font-medium text-white">
                Save session label
              </button>
              <button type="button" onClick={() => void labelUnlabelled()} className="rounded-md border border-line px-3 py-1.5">
                Apply to unlabelled rows
              </button>
              <a
                href={`${API}/api/collection/dataset.csv`}
                className="rounded-md border border-line px-3 py-1.5"
              >
                Download CSV
              </a>
              <button type="button" onClick={() => void retrain()} className="rounded-md border border-line px-3 py-1.5">
                Retrain labelled rows
              </button>
            </div>
            {message && <p className="text-muted">{message}</p>}
          </div>
        )}
        {live && !collection && <p className="text-sm text-muted">Backend collection endpoint is not reachable yet.</p>}
      </Section>

      <Section title="Users and roles" note={dataSource.kind === "dataset" ? "Demo accounts until login is wired to the backend." : undefined}>
        <ul className="divide-y divide-line text-sm">
          {users.map((u) => (
            <li key={u.user_id} className="flex flex-wrap justify-between gap-2 py-2">
              <span>{u.name} <span className="text-muted">({u.email})</span></span>
              <span className="capitalize">{u.role}</span>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Alert rules" note="Severity levels are UI design defaults, not validated thresholds. Alerts are raised when the predicted class is not Normal.">
        <ul className="divide-y divide-line text-sm">
          {SPOILAGE_CLASSES.filter((c) => c !== "normal").map((c) => (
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
