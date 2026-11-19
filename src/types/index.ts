/**
 * Types mirror the JSON that travels over MQTT / REST / the database,
 * so field names are snake_case on purpose (one naming style everywhere).
 */
import type { Severity, SpoilageClass } from "../config/classes";

export type DataProvenance = "mock" | "device";
export type PredictionSource = "mock_simulator" | "trained_model";
export type SensorId = "dht11" | "mq135" | "mq9" | "mlx90614";
export type SensorStatus = "ok" | "missing" | "out_of_range";

export interface SensorReading {
  schema_version: 1;
  reading_id: string;
  unit_id: string;
  device_id: string;
  timestamp: string; // ISO 8601, UTC
  seq: number;
  temperature_c: number | null; // DHT11 air temperature
  humidity_rh: number | null; // DHT11
  mq135_raw: number | null; // ESP32 ADC counts (0-4095): response to various gases
  mq9_raw: number | null; // response to CO and combustible gases
  object_temp_c: number | null; // MLX90614 object temperature
  mlx_ambient_c: number | null; // MLX90614 sensor ambient temperature
  sensor_status: Record<SensorId, SensorStatus>;
  data_source: DataProvenance;
}

export interface Prediction {
  prediction_id: string;
  reading_id: string;
  unit_id: string;
  timestamp: string;
  predicted_class: SpoilageClass;
  confidence: number; // 0..1
  probabilities: Record<SpoilageClass, number>;
  feature_vector: Record<string, number>;
  model_version: string;
  source: PredictionSource;
  /** false until the model has been evaluated on real, held-out tomato data. */
  validated: boolean;
}

export type AlertType = "spoilage_class" | "sensor_fault" | "device_offline" | "user_rule";
export type AlertStatus = "active" | "acknowledged" | "resolved";

export interface Alert {
  alert_id: string;
  unit_id: string;
  prediction_id: string | null;
  type: AlertType;
  severity: Severity;
  message: string;
  recommended_action: string;
  status: AlertStatus;
  created_at: string;
  acknowledged_by: string | null;
  resolved_at: string | null;
  notified_via: Array<"dashboard" | "email" | "sms">;
  data_source: DataProvenance;
}

export interface StorageUnit {
  unit_id: string;
  name: string;
  location: string;
  produce_type: string;
  device_id: string;
}

export interface LiveSnapshot {
  reading: SensorReading;
  prediction: Prediction;
}

export interface DeviceStatus {
  unit_id: string;
  device_id: string;
  online: boolean;
  last_seen: string;
  sampling_interval_s: number;
  calibration: Record<SensorId, "calibrated" | "not_calibrated">;
}

export interface User {
  user_id: string;
  name: string;
  email: string;
  role: "admin" | "operator";
}
