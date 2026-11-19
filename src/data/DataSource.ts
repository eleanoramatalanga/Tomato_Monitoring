import type { SpoilageClass } from "../config/classes";
import type { Alert, AlertStatus, DeviceStatus, LiveSnapshot, StorageUnit, User } from "../types";

/**
 * The only thing the UI knows about data. Pages never talk to MQTT, REST or the mock generator directly.
 * Phase 1-3: MockDataSource. Phase 5: LiveDataSource (backend REST + WebSocket).
 */
export interface MonitoringDataSource {
  readonly kind: "mock" | "live";
  getUnits(): Promise<StorageUnit[]>;
  getDeviceStatus(unitId: string): Promise<DeviceStatus>;
  getLatest(unitId: string): Promise<LiveSnapshot>;
  /** Oldest first. Each point is a reading with its prediction. */
  getHistory(unitId: string, hours: number): Promise<LiveSnapshot[]>;
  /** Newest first. */
  getAlerts(unitId?: string): Promise<Alert[]>;
  updateAlertStatus(alertId: string, status: Exclude<AlertStatus, "active">): Promise<Alert>;
  /** Called whenever alerts are created or change. Returns an unsubscribe function. */
  onAlertsChanged(listener: () => void): () => void;
  getUsers(): Promise<User[]>;
  /** Calls `onUpdate` now and on every new reading. Returns an unsubscribe function. */
  subscribe(unitId: string, onUpdate: (snapshot: LiveSnapshot) => void): () => void;
  /** Only present on the mock source: lets you demo every class without hardware. */
  mockControls?: {
    getScenario(unitId: string): SpoilageClass;
    setScenario(unitId: string, scenario: SpoilageClass): void;
    getFastDemo(): boolean;
    setFastDemo(on: boolean): void;
  };
}
