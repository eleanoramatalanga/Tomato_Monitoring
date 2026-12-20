import type { SpoilageClass } from "../../config/classes";
import { SAMPLING_INTERVAL_S } from "../../config/sampling";
import type { Alert, AlertStatus, DeviceStatus, LiveSnapshot, StorageUnit, User } from "../../types";
import type { MonitoringDataSource } from "../DataSource";

type Listener = (s: LiveSnapshot) => void;

const DEMO_USERS: User[] = [
  { user_id: "u1", name: "Demo Admin", email: "admin@example.com", role: "admin" },
  { user_id: "u2", name: "Demo Operator", email: "operator@example.com", role: "operator" },
];

/**
 * Live backend data source.
 * Polls FastAPI so the dashboard shows predictions from the trained Random Forest
 * (fed by simulate.py now, ESP32 later).
 */
export class LiveDataSource implements MonitoringDataSource {
  readonly kind = "live" as const;

  private listeners = new Map<string, Set<Listener>>();
  private alertListeners = new Set<() => void>();
  private pollers = new Map<string, ReturnType<typeof setInterval>>();
  private latestIds = new Map<string, string>();
  private alertFingerprint = "";

  constructor(readonly apiUrl: string) {
    if (!apiUrl) {
      throw new Error("VITE_API_URL is required when VITE_DATA_MODE=live");
    }
  }

  private url(path: string) {
    return `${this.apiUrl.replace(/\/$/, "")}${path}`;
  }

  private async getJson<T>(path: string): Promise<T> {
    const res = await fetch(this.url(path));
    if (!res.ok) {
      const body = await res.text().catch(() => "");
      throw new Error(`${res.status} ${res.statusText} for ${path}${body ? `: ${body}` : ""}`);
    }
    return res.json() as Promise<T>;
  }

  async getUnits(): Promise<StorageUnit[]> {
    return this.getJson("/api/units");
  }

  async getDeviceStatus(unitId: string): Promise<DeviceStatus> {
    return this.getJson(`/api/units/${encodeURIComponent(unitId)}/device-status`);
  }

  async getLatest(unitId: string): Promise<LiveSnapshot> {
    const snap = await this.getJson<LiveSnapshot | { reading: LiveSnapshot["reading"]; prediction: LiveSnapshot["prediction"] | null }>(
      `/api/units/${encodeURIComponent(unitId)}/latest`,
    );
    if (!snap.prediction) {
      throw new Error(`No ML prediction yet for ${unitId}. Is the Random Forest loaded?`);
    }
    return snap as LiveSnapshot;
  }

  async getHistory(unitId: string, hours: number): Promise<LiveSnapshot[]> {
    const rows = await this.getJson<Array<{ reading: LiveSnapshot["reading"]; prediction: LiveSnapshot["prediction"] | null }>>(
      `/api/units/${encodeURIComponent(unitId)}/history?hours=${hours}`,
    );
    // Keep only rows the model has scored so charts stay consistent
    return rows.filter((r): r is LiveSnapshot => r.prediction != null);
  }

  async getAlerts(unitId?: string): Promise<Alert[]> {
    const q = unitId ? `?unit_id=${encodeURIComponent(unitId)}` : "";
    return this.getJson(`/api/alerts${q}`);
  }

  async updateAlertStatus(alertId: string, status: Exclude<AlertStatus, "active">): Promise<Alert> {
    const res = await fetch(this.url(`/api/alerts/${encodeURIComponent(alertId)}`), {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    });
    if (!res.ok) throw new Error(`Failed to update alert ${alertId}`);
    const alert = (await res.json()) as Alert;
    this.alertListeners.forEach((cb) => cb());
    return alert;
  }

  onAlertsChanged(listener: () => void) {
    this.alertListeners.add(listener);
    // Poll alerts so new spoilage classes from the simulator show up
    const id = setInterval(() => {
      void this.getAlerts().then((alerts) => {
        const fp = alerts.map((a) => `${a.alert_id}:${a.status}`).join("|");
        if (fp !== this.alertFingerprint) {
          this.alertFingerprint = fp;
          this.alertListeners.forEach((cb) => cb());
        }
      });
    }, 5000);
    return () => {
      this.alertListeners.delete(listener);
      clearInterval(id);
    };
  }

  async getUsers(): Promise<User[]> {
    return DEMO_USERS;
  }

  subscribe(unitId: string, onUpdate: Listener) {
    const set = this.listeners.get(unitId) ?? new Set<Listener>();
    set.add(onUpdate);
    this.listeners.set(unitId, set);

    const poll = async () => {
      try {
        const snap = await this.getLatest(unitId);
        const prevId = this.latestIds.get(unitId);
        if (prevId === snap.reading.reading_id) return;
        this.latestIds.set(unitId, snap.reading.reading_id);
        this.listeners.get(unitId)?.forEach((cb) => cb(snap));
      } catch {
        // Backend may be empty until simulate.py posts the first reading
      }
    };

    void poll();
    if (!this.pollers.has(unitId)) {
      // Poll faster than the 60 s sample rate so the UI feels live during demos
      this.pollers.set(unitId, setInterval(poll, Math.min(5000, SAMPLING_INTERVAL_S * 1000)));
    }

    return () => {
      set.delete(onUpdate);
      if (set.size === 0) {
        const timer = this.pollers.get(unitId);
        if (timer) clearInterval(timer);
        this.pollers.delete(unitId);
        this.listeners.delete(unitId);
      }
    };
  }

  /** Optional helper for typed scenario checks in live demos (not used by UI controls). */
  static isSpoilageClass(v: string): v is SpoilageClass {
    return ["normal", "high_moisture_hazard", "fruit_decay", "mould_growth"].includes(v);
  }
}
