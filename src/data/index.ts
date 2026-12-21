import type { MonitoringDataSource } from "./DataSource";
import { DatasetDataSource } from "./dataset/DatasetDataSource";
import { LiveDataSource } from "./live/LiveDataSource";

/**
 * Default is the compiled project dataset (no mock profiles).
 * Set VITE_DATA_MODE=live and VITE_API_URL to use the Pi / FastAPI backend.
 */
const mode = (import.meta.env.VITE_DATA_MODE ?? "dataset").toLowerCase();

export const dataSource: MonitoringDataSource =
  mode === "live"
    ? new LiveDataSource(import.meta.env.VITE_API_URL ?? "")
    : new DatasetDataSource();
