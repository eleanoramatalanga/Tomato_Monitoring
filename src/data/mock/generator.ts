/**
 * MOCK DATA ONLY. Every number here is an invented demo value, NOT experimental data,
 * and NOT a validated threshold. It exists so the dashboard can be built before the ESP32 is ready.
 */
import { SPOILAGE_CLASSES, type SpoilageClass } from "../../config/classes";
import { buildFeatureVector } from "../../lib/features";
import type { Prediction, SensorReading } from "../../types";

interface Profile {
  temp: number;
  rh: number;
  mq135Raw: number;
  mq9Raw: number;
  /** object temperature minus air temperature, deg C */
  objectDelta: number;
}

/** Realistic tomato-storage centres (still demo noise around them — not ESP32 logs). */
export const MOCK_PROFILES: Record<SpoilageClass, Profile> = {
  normal: { temp: 18, rh: 72, mq135Raw: 850, mq9Raw: 720, objectDelta: 0.2 },
  high_moisture_hazard: { temp: 22, rh: 94, mq135Raw: 1150, mq9Raw: 900, objectDelta: 0.4 },
  fruit_decay: { temp: 28, rh: 84, mq135Raw: 2700, mq9Raw: 2100, objectDelta: 1.8 },
  mould_growth: { temp: 26, rh: 90, mq135Raw: 2000, mq9Raw: 1150, objectDelta: 1.2 },
};

const noise = (sd: number) => (Math.random() + Math.random() + Math.random() - 1.5) * 2 * sd;
const clamp = (n: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, n));
const round2 = (n: number) => Math.round(n * 100) / 100;
const round3 = (n: number) => Math.round(n * 1000) / 1000;

interface ReadingArgs {
  unitId: string;
  deviceId: string;
  scenario: SpoilageClass;
  timestamp: Date;
  seq: number;
}

export function generateReading(a: ReadingArgs): SensorReading {
  const p = MOCK_PROFILES[a.scenario];
  const temp = p.temp + noise(0.4);
  return {
    schema_version: 1,
    reading_id: `mock-${a.unitId}-${a.seq}`,
    unit_id: a.unitId,
    device_id: a.deviceId,
    timestamp: a.timestamp.toISOString(),
    seq: a.seq,
    temperature_c: round2(temp),
    humidity_rh: round2(clamp(p.rh + noise(1.2), 0, 100)),
    mq135_raw: Math.round(clamp(p.mq135Raw + noise(p.mq135Raw * 0.04), 0, 4095)),
    mq9_raw: Math.round(clamp(p.mq9Raw + noise(p.mq9Raw * 0.04), 0, 4095)),
    object_temp_c: round2(temp + p.objectDelta + noise(0.2)),
    mlx_ambient_c: round2(temp + 0.3 + noise(0.15)),
    sensor_status: { dht11: "ok", mq135: "ok", mq9: "ok", mlx90614: "ok" },
    data_source: "mock",
  };
}

/** Fake classifier output: the scenario class gets a high probability, the rest share what is left. */
export function generatePrediction(reading: SensorReading, scenario: SpoilageClass): Prediction {
  const top = 0.72 + Math.random() * 0.22;
  const others = SPOILAGE_CLASSES.filter((c) => c !== scenario);
  const weights = others.map(() => Math.random() + 0.05);
  const total = weights.reduce((a, b) => a + b, 0);

  const probabilities = {} as Record<SpoilageClass, number>;
  probabilities[scenario] = round3(top);
  others.forEach((c, i) => {
    probabilities[c] = round3(((1 - top) * weights[i]) / total);
  });

  return {
    prediction_id: `mock-pred-${reading.unit_id}-${reading.seq}`,
    reading_id: reading.reading_id,
    unit_id: reading.unit_id,
    timestamp: reading.timestamp,
    predicted_class: scenario,
    confidence: round3(top),
    probabilities,
    feature_vector: buildFeatureVector(reading) ?? {},
    model_version: "mock-0",
    source: "mock_simulator",
    validated: false,
  };
}
