import type { MonitoringDataSource } from "./DataSource";
import { LiveDataSource } from "./live/LiveDataSource";
import { MockDataSource } from "./mock/MockDataSource";

/** Set VITE_DATA_MODE=live in .env to switch. Default is mock. */
const mode = import.meta.env.VITE_DATA_MODE ?? "mock";

export const dataSource: MonitoringDataSource =
  mode === "live" ? new LiveDataSource(import.meta.env.VITE_API_URL ?? "") : new MockDataSource();
