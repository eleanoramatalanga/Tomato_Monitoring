import { CLASS_INFO, type SpoilageClass } from "../../config/classes";
import { FAST_DEMO_INTERVAL_S, SAMPLING_INTERVAL_S } from "../../config/sampling";
import type { Alert, AlertStatus, DeviceStatus, LiveSnapshot, StorageUnit, User } from "../../types";
import type { MonitoringDataSource } from "../DataSource";
import { generatePrediction, generateReading } from "./generator";

const UNITS: StorageUnit[] = [
  { unit_id: "unitA", name: "Storage Unit A", location: "Demo store room", produce_type: "Tomatoes", device_id: "esp32-demo-01" },
  { unit_id: "unitB", name: "Storage Unit B", location: "Demo store room", produce_type: "Tomatoes", device_id: "esp32-demo-02" },
];

const USERS: User[] = [
  { user_id: "u1", name: "Demo Admin", email: "admin@example.com", role: "admin" },
  { user_id: "u2", name: "Demo Operator", email: "operator@example.com", role: "operator" },
];

/** [fraction of the history window where the segment ends, scenario] */
const STORY: [number, SpoilageClass][] = [
  [0.5, "normal_storage"],
  [0.8, "high_moisture_risk"],
  [1, "mold_growth"],
];

type Listener = (s: LiveSnapshot) => void;

export class MockDataSource implements MonitoringDataSource {
  readonly kind = "mock" as const;

  private scenarios: Record<string, SpoilageClass> = { unitA: "normal_storage", unitB: "normal_storage" };
  private seqs: Record<string, number> = {};
  private latest: Record<string, LiveSnapshot> = {};
  private lastEmit: Record<string, number> = {};
  private listeners = new Map<string, Set<Listener>>();
  private ticker: ReturnType<typeof setInterval> | null = null;
  private fastDemo = false;
  private alertListeners = new Set<() => void>();
  private alertCount = 0;
  private alerts: Alert[] = [
    this.makeAlert("unitA", "fruit_decay", 10, "active"),
    this.makeAlert("unitA", "high_moisture_risk", 180, "acknowledged"),
    this.makeAlert("unitA", "mold_growth", 1440, "resolved"),
  ];

  mockControls = {
    getScenario: (unitId: string): SpoilageClass => this.scenarios[unitId] ?? "normal_storage",
    setScenario: (unitId: string, scenario: SpoilageClass): void => {
      this.scenarios[unitId] = scenario;
      const message = `${CLASS_INFO[scenario].label} detected`;
      const alreadyActive = this.alerts.some((a) => a.unit_id === unitId && a.status === "active" && a.message === message);
      if (scenario !== "normal_storage" && !alreadyActive) {
        this.alerts.unshift(this.makeAlert(unitId, scenario, 0, "active"));
        this.alertListeners.forEach((cb) => cb());
      }
      this.emit(unitId);
    },
    getFastDemo: () => this.fastDemo,
    setFastDemo: (on: boolean): void => {
      this.fastDemo = on;
    },
  };

  private tickMs() {
    return (this.fastDemo ? FAST_DEMO_INTERVAL_S : SAMPLING_INTERVAL_S) * 1000;
  }

  private makeAlert(unitId: string, cls: SpoilageClass, minutesAgo: number, status: AlertStatus): Alert {
    const info = CLASS_INFO[cls];
    return {
      alert_id: `mock-alert-${++this.alertCount}`,
      unit_id: unitId,
      prediction_id: null,
      type: "spoilage_class",
      severity: info.severity,
      message: `${info.label} detected`,
      recommended_action: info.recommendedAction,
      status,
      created_at: new Date(Date.now() - minutesAgo * 60 * 1000).toISOString(),
      acknowledged_by: status === "active" ? null : "demo.user",
      resolved_at: status === "resolved" ? new Date().toISOString() : null,
      notified_via: ["dashboard"],
      data_source: "mock",
    };
  }

  private device(unitId: string) {
    return UNITS.find((u) => u.unit_id === unitId)?.device_id ?? "esp32-demo";
  }

  /** Creates the next reading, remembers it as the latest, and tells all listeners. */
  private emit(unitId: string): LiveSnapshot {
    const seq = (this.seqs[unitId] = (this.seqs[unitId] ?? 0) + 1);
    const scenario = this.scenarios[unitId] ?? "normal_storage";
    const reading = generateReading({ unitId, deviceId: this.device(unitId), scenario, timestamp: new Date(), seq });
    const snap = { reading, prediction: generatePrediction(reading, scenario) };
    this.latest[unitId] = snap;
    this.lastEmit[unitId] = Date.now();
    this.listeners.get(unitId)?.forEach((cb) => cb(snap));
    return snap;
  }

  /** One timer for everything: checks every second whether a unit is due a new reading. */
  private ensureTicker() {
    if (this.ticker) return;
    this.ticker = setInterval(() => {
      const now = Date.now();
      this.listeners.forEach((set, unitId) => {
        if (set.size > 0 && now - (this.lastEmit[unitId] ?? 0) >= this.tickMs()) this.emit(unitId);
      });
    }, 1000);
  }

  async getUnits() {
    return UNITS;
  }

  async getDeviceStatus(unitId: string): Promise<DeviceStatus> {
    return {
      unit_id: unitId,
      device_id: this.device(unitId),
      online: true,
      last_seen: this.latest[unitId]?.reading.timestamp ?? new Date().toISOString(),
      sampling_interval_s: this.tickMs() / 1000,
      calibration: { dht11: "not_calibrated", mq135: "not_calibrated", mq9: "not_calibrated", mlx90614: "not_calibrated" },
    };
  }

  async getLatest(unitId: string) {
    return this.latest[unitId] ?? this.emit(unitId);
  }

  /** Demo history: a scripted story (normal, then rising moisture, then mold). One point per minute. */
  async getHistory(unitId: string, hours: number): Promise<LiveSnapshot[]> {
    const n = Math.max(1, Math.round(hours * 60));
    const now = Date.now();
    return Array.from({ length: n }, (_, i) => {
      const scenario = STORY.find(([end]) => (i + 1) / n <= end)?.[1] ?? "mold_growth";
      const reading = generateReading({
        unitId,
        deviceId: this.device(unitId),
        scenario,
        timestamp: new Date(now - (n - i) * 60 * 1000),
        seq: i,
      });
      return { reading, prediction: generatePrediction(reading, scenario) };
    });
  }

  async getAlerts(unitId?: string): Promise<Alert[]> {
    return this.alerts
      .filter((a) => !unitId || a.unit_id === unitId)
      .sort((a, b) => b.created_at.localeCompare(a.created_at));
  }

  async updateAlertStatus(alertId: string, status: Exclude<AlertStatus, "active">): Promise<Alert> {
    const alert = this.alerts.find((a) => a.alert_id === alertId);
    if (!alert) throw new Error(`Alert ${alertId} not found`);
    alert.status = status;
    alert.acknowledged_by = alert.acknowledged_by ?? "demo.user";
    if (status === "resolved") alert.resolved_at = new Date().toISOString();
    this.alertListeners.forEach((cb) => cb());
    return { ...alert };
  }

  onAlertsChanged(listener: () => void) {
    this.alertListeners.add(listener);
    return () => {
      this.alertListeners.delete(listener);
    };
  }

  async getUsers() {
    return USERS;
  }

  subscribe(unitId: string, onUpdate: Listener) {
    const set = this.listeners.get(unitId) ?? new Set<Listener>();
    set.add(onUpdate);
    this.listeners.set(unitId, set);
    const latest = this.latest[unitId];
    if (latest) onUpdate(latest);
    else this.emit(unitId);
    this.ensureTicker();
    return () => {
      set.delete(onUpdate);
      if (this.ticker && [...this.listeners.values()].every((s) => s.size === 0)) {
        clearInterval(this.ticker);
        this.ticker = null;
      }
    };
  }
}
