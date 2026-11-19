/**
 * ML feature vector (order matters for the model).
 * PROVISIONAL: confirm with your supervisor and finalise during ML work (Phase 6).
 * Raw MQ signals are used because the gas sensors are not calibrated to concentrations yet.
 */
export const FEATURE_NAMES = [
  "temperature_c",
  "humidity_rh",
  "mq135_raw",
  "mq9_raw",
  "object_temp_c",
  "mlx_ambient_c",
  "object_minus_ambient_c",
] as const;

export type FeatureName = (typeof FEATURE_NAMES)[number];

/** Human-readable names with units, for tables and charts. */
export const FEATURE_LABELS: Record<FeatureName, string> = {
  temperature_c: "Temperature, DHT11 (°C)",
  humidity_rh: "Relative humidity, DHT11 (%RH)",
  mq135_raw: "MQ-135 raw signal (ADC)",
  mq9_raw: "MQ-9 raw signal (ADC)",
  object_temp_c: "Object temperature, MLX90614 (°C)",
  mlx_ambient_c: "Sensor ambient, MLX90614 (°C)",
  object_minus_ambient_c: "Object minus ambient (°C)",
};
