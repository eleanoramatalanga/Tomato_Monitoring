import type { FeatureName } from "../config/features";
import type { SensorReading } from "../types";

const round2 = (n: number) => Math.round(n * 100) / 100;

/** Builds the model input from one reading; null if any required value is missing. */
export function buildFeatureVector(r: SensorReading): Record<FeatureName, number> | null {
  const { temperature_c, humidity_rh, mq135_raw, mq9_raw, object_temp_c, mlx_ambient_c } = r;
  if (
    temperature_c == null || humidity_rh == null || mq135_raw == null ||
    mq9_raw == null || object_temp_c == null || mlx_ambient_c == null
  ) {
    return null;
  }
  return {
    temperature_c,
    humidity_rh,
    mq135_raw,
    mq9_raw,
    object_temp_c,
    mlx_ambient_c,
    object_minus_ambient_c: round2(object_temp_c - mlx_ambient_c),
  };
}
