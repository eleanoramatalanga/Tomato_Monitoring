import { useState } from "react";
import { Droplets, Flame, Thermometer, ThermometerSun, Wind } from "lucide-react";
import LiveStatus from "../components/LiveStatus";
import SensorCard from "../components/SensorCard";
import { CLASS_INFO, SPOILAGE_CLASSES, type SpoilageClass } from "../config/classes";
import { FAST_DEMO_INTERVAL_S } from "../config/sampling";
import { useUnit } from "../context/UnitContext";
import { dataSource } from "../data";
import { useLiveSnapshot } from "../hooks/useLiveData";

const fmt = (n: number | null, digits = 1) => (n == null ? "—" : n.toFixed(digits));

export default function Overview() {
  const { unit } = useUnit();
  const snapshot = useLiveSnapshot(unit?.unit_id ?? null);
  const [, refresh] = useState(0);
  const controls = dataSource.mockControls;

  if (!unit || !snapshot) {
    return <p className="text-muted">Waiting for the first reading…</p>;
  }

  const { reading, prediction } = snapshot;
  const info = CLASS_INFO[prediction.predicted_class];
  const isMockPrediction = prediction.source === "mock_simulator";

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">{unit.name}</h1>
        <p className="text-sm text-muted">
          Reading from {new Date(reading.timestamp).toLocaleTimeString()}, device {reading.device_id}
        </p>
        <div className="mt-1">
          <LiveStatus unitId={unit.unit_id} showNext />
        </div>
      </div>

      <section
        className="rounded-lg border border-line border-l-8 bg-white p-5"
        style={{ borderLeftColor: info.color }}
        aria-live="polite"
      >
        <p className="text-sm text-muted">Current storage condition</p>
        <p className="mt-1 text-3xl font-semibold" style={{ color: info.color }}>
          {info.label}
        </p>
        <p className="mt-1 text-sm">
          Model confidence {(prediction.confidence * 100).toFixed(0)}%
          {isMockPrediction && (
            <span className="ml-2 rounded-full bg-amber/20 px-2 py-0.5 text-xs">
              Simulated, not validated
            </span>
          )}
        </p>
        <p className="mt-3 text-sm">
          <span className="text-muted">Recommended action: </span>
          <strong className="font-medium">{info.recommendedAction}</strong>
        </p>
      </section>

      <section className="grid grid-cols-2 gap-3 lg:grid-cols-3 xl:grid-cols-5">
        <SensorCard label="Temperature (DHT11)" value={fmt(reading.temperature_c)} unit="°C" icon={<Thermometer className="h-4 w-4" aria-hidden />} />
        <SensorCard label="Humidity (DHT11)" value={fmt(reading.humidity_rh)} unit="%RH" icon={<Droplets className="h-4 w-4" aria-hidden />} />
        <SensorCard label="Gas signal (MQ-135)" value={fmt(reading.mq135_raw, 0)} unit="raw ADC" icon={<Wind className="h-4 w-4" aria-hidden />} note="Response to various gases" />
        <SensorCard label="Gas signal (MQ-9)" value={fmt(reading.mq9_raw, 0)} unit="raw ADC" icon={<Flame className="h-4 w-4" aria-hidden />} note="CO and combustible gases" />
        <SensorCard
          label="Object temp. (MLX90614)"
          value={fmt(reading.object_temp_c)}
          unit="°C"
          icon={<ThermometerSun className="h-4 w-4" aria-hidden />}
          note={`Sensor ambient ${fmt(reading.mlx_ambient_c)} °C`}
        />
      </section>

      {controls && (
        <section className="space-y-3 rounded-lg border border-dashed border-line bg-white p-4">
          <label className="flex flex-wrap items-center gap-3 text-sm">
            <span className="font-medium">Demo scenario (mock mode only)</span>
            <select
              value={controls.getScenario(unit.unit_id)}
              onChange={(e) => {
                controls.setScenario(unit.unit_id, e.target.value as SpoilageClass);
                refresh((n) => n + 1);
              }}
              className="rounded-md border border-line bg-white px-2 py-1.5"
            >
              {SPOILAGE_CLASSES.map((c) => (
                <option key={c} value={c}>
                  {CLASS_INFO[c].label}
                </option>
              ))}
            </select>
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              className="accent-leaf"
              checked={controls.getFastDemo()}
              onChange={(e) => {
                controls.setFastDemo(e.target.checked);
                refresh((n) => n + 1);
              }}
            />
            Fast demo: a new reading every {FAST_DEMO_INTERVAL_S} s instead of every minute
          </label>
          <p className="text-xs text-muted">
            Changing the scenario updates the screen immediately. Fast demo is for presentations only; the real
            sampling interval is 1 minute.
          </p>
        </section>
      )}
    </div>
  );
}
