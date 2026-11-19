import type { MonitoringDataSource } from "../DataSource";

const notReady = (): never => {
  throw new Error("LiveDataSource is not implemented yet (planned for Phase 5: backend + MQTT).");
};

/** Placeholder so the switch between mock and live already exists in the code. */
export class LiveDataSource implements MonitoringDataSource {
  readonly kind = "live" as const;
  constructor(readonly apiUrl: string) {}
  getUnits = notReady;
  getDeviceStatus = notReady;
  getLatest = notReady;
  getHistory = notReady;
  getAlerts = notReady;
  updateAlertStatus = notReady;
  onAlertsChanged = notReady;
  getUsers = notReady;
  subscribe = notReady;
}
