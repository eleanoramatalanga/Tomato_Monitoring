import { CLASS_INFO, SPOILAGE_CLASSES, type SpoilageClass } from "../../config/classes";
import { SAMPLING_INTERVAL_S } from "../../config/sampling";
import type { Alert, AlertStatus, DeviceStatus, LiveSnapshot, Prediction, SensorReading, StorageUnit, User } from "../../types";
import type { MonitoringDataSource } from "../DataSource";
import readings from "./project_readings.json";

type CompiledRow = {
  timestamp: string;
  unit_id: string;
  device_id: string;
  seq: number;
  temperature_c: number;
  humidity_rh: number;
  mq135_raw: number;
  mq9_raw: number;
  object_temp_c: number;
  mlx_ambient_c: number;
  object_minus_ambient_c: number;
  label: SpoilageClass;
  split: string;
  source: string;
};

const ROWS = readings as CompiledRow[];

const UNITS: StorageUnit[] = [
  { unit_id: "unitA", name: "Storage Unit A", location: "Compiled dataset", produce_type: "Tomatoes", device_id: "dataset-compiled" },
];

const USERS: User[] = [
  { user_id: "u1", name: "Demo Admin", email: "admin@example.com", role: "admin" },
  { user_id: "u2", name: "Demo Operator", email: "operator@example.com", role: "operator" },
];

type Listener = (s: LiveSnapshot) => void;

function emptyProbs(top: SpoilageClass, confidence: number): Record<SpoilageClass, number> {
  const rest = (1 - confidence) / (SPOILAGE_CLASSES.length - 1);
  const probs = {} as Record<SpoilageClass, number>;
  for (const c of SPOILAGE_CLASSES) probs[c] = c === top ? confidence : rest;
  return probs;
}

function toSnapshot(row: CompiledRow, index: number): LiveSnapshot {
  const reading: SensorReading = {
    schema_version: 1,
    reading_id: `dataset-${index}`,
    unit_id: row.unit_id,
    device_id: row.device_id,
    timestamp: row.timestamp,
    seq: row.seq,
    temperature_c: row.temperature_c,
    humidity_rh: row.humidity_rh,
    mq135_raw: row.mq135_raw,
    mq9_raw: row.mq9_raw,
    object_temp_c: row.object_temp_c,
    mlx_ambient_c: row.mlx_ambient_c,
    sensor_status: { dht11: "ok", mq135: "ok", mq9: "ok", mlx90614: "ok" },
    data_source: "device",
  };
  const prediction: Prediction = {
    prediction_id: `pred-dataset-${index}`,
    reading_id: reading.reading_id,
    unit_id: row.unit_id,
    timestamp: row.timestamp,
    predicted_class: row.label,
    confidence: 0.92,
    probabilities: emptyProbs(row.label, 0.92),
    feature_vector: {
      temperature_c: row.temperature_c,
      humidity_rh: row.humidity_rh,
      mq135_raw: row.mq135_raw,
      mq9_raw: row.mq9_raw,
      object_temp_c: row.object_temp_c,
      mlx_ambient_c: row.mlx_ambient_c,
      object_minus_ambient_c: row.object_minus_ambient_c,
    },
    model_version: "compiled-dataset",
    source: "trained_model",
    validated: false,
  };
  return { reading, prediction };
}

/**
 * Plays the compiled project CSV (project_readings.json) through the dashboard.
 * No invented mock profiles — values come from the Dataset compile step.
 */
export class DatasetDataSource implements MonitoringDataSource {
  readonly kind = "dataset" as const;

  private cursor = 0;
  private listeners = new Map<string, Set<Listener>>();
  private alertListeners = new Set<() => void>();
  private ticker: ReturnType<typeof setInterval> | null = null;
  private snapshots = ROWS.map((row, i) => toSnapshot(row, i));
  private alerts: Alert[] = this.buildAlerts();

  private buildAlerts(): Alert[] {
    const out: Alert[] = [];
    for (const cls of SPOILAGE_CLASSES) {
      if (cls === "normal") continue;
      const hit = this.snapshots.find((s) => s.prediction.predicted_class === cls);
      if (!hit) continue;
      const info = CLASS_INFO[cls];
      out.push({
        alert_id: `dataset-alert-${cls}`,
        unit_id: "unitA",
        prediction_id: hit.prediction.prediction_id,
        type: "spoilage_class",
        severity: info.severity,
        message: `${info.label} in compiled dataset`,
        recommended_action: info.recommendedAction,
        status: "active",
        created_at: hit.reading.timestamp,
        acknowledged_by: null,
        resolved_at: null,
        notified_via: ["dashboard"],
        data_source: "device",
      });
    }
    return out;
  }

  private ensureTicker() {
    if (this.ticker) return;
    this.ticker = setInterval(() => {
      this.cursor = (this.cursor + 1) % this.snapshots.length;
      const snap = this.snapshots[this.cursor];
      const set = this.listeners.get(snap.reading.unit_id);
      set?.forEach((cb) => cb(snap));
    }, SAMPLING_INTERVAL_S * 1000);
  }

  async getUnits(): Promise<StorageUnit[]> {
    return UNITS;
  }

  async getDeviceStatus(unitId: string): Promise<DeviceStatus> {
    const latest = this.snapshots[this.cursor] ?? this.snapshots[0];
    return {
      unit_id: unitId,
      device_id: "dataset-compiled",
      online: true,
      last_seen: latest.reading.timestamp,
      sampling_interval_s: SAMPLING_INTERVAL_S,
      calibration: { dht11: "not_calibrated", mq135: "not_calibrated", mq9: "not_calibrated", mlx90614: "not_calibrated" },
    };
  }

  async getLatest(unitId: string): Promise<LiveSnapshot> {
    void unitId;
    return this.snapshots[this.cursor] ?? this.snapshots[0];
  }

  async getHistory(unitId: string, hours: number): Promise<LiveSnapshot[]> {
    void unitId;
    const n = Math.max(12, Math.min(this.snapshots.length, Math.round(hours * 60)));
    const start = Math.max(0, this.cursor - n + 1);
    return this.snapshots.slice(start, this.cursor + 1);
  }

  async getAlerts(unitId?: string): Promise<Alert[]> {
    return unitId ? this.alerts.filter((a) => a.unit_id === unitId) : [...this.alerts];
  }

  async updateAlertStatus(alertId: string, status: Exclude<AlertStatus, "active">): Promise<Alert> {
    const alert = this.alerts.find((a) => a.alert_id === alertId);
    if (!alert) throw new Error(`Alert ${alertId} not found`);
    alert.status = status;
    alert.acknowledged_by = alert.acknowledged_by ?? "operator";
    if (status === "resolved") alert.resolved_at = new Date().toISOString();
    this.alertListeners.forEach((cb) => cb());
    return alert;
  }

  onAlertsChanged(listener: () => void): () => void {
    this.alertListeners.add(listener);
    return () => this.alertListeners.delete(listener);
  }

  async getUsers(): Promise<User[]> {
    return USERS;
  }

  subscribe(unitId: string, onUpdate: (snapshot: LiveSnapshot) => void): () => void {
    if (!this.listeners.has(unitId)) this.listeners.set(unitId, new Set());
    this.listeners.get(unitId)!.add(onUpdate);
    onUpdate(this.snapshots[this.cursor] ?? this.snapshots[0]);
    this.ensureTicker();
    return () => {
      this.listeners.get(unitId)?.delete(onUpdate);
    };
  }
}
