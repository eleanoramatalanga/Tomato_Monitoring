import { Droplets, Flame, Thermometer, ThermometerSun, Wind } from "lucide-react";
import LiveStatus from "../components/LiveStatus";
import SensorCard from "../components/SensorCard";
import { CLASS_INFO, type SpoilageClass } from "../config/classes";
import { useUnit } from "../context/UnitContext";
import { dataSource } from "../data";
import { useLiveSnapshot } from "../hooks/useLiveData";

const fmt = (n: number | null, digits = 1) => (n == null ? "—" : n.toFixed(digits));

export default function Overview() {
  const { unit, loadError, loading } = useUnit();
  const snapshot = useLiveSnapshot(unit?.unit_id ?? null);

  if (loadError) {
    return (
      <div className="space-y-2 rounded-lg border border-dashed border-line bg-white p-5 text-sm">
        <p className="font-medium text-tomato">Cannot reach the backend</p>
        <p className="text-muted">
          The dashboard is in <strong>live</strong> mode but the API at{" "}
          <code>{import.meta.env.VITE_API_URL ?? "http://localhost:8000"}</code> is not responding.
        </p>
        <ol className="list-decimal space-y-1 pl-5 text-muted">
          <li>
            Start the API:{" "}
            <code>cd backend && .venv\Scripts\python -m uvicorn app.main:app --reload</code>
          </li>
          <li>
            Or switch to the compiled dataset: set <code>VITE_DATA_MODE=dataset</code> in{" "}
            <code>.env</code> and restart <code>npm run dev</code>.
          </li>
        </ol>
        <p className="text-xs text-muted">Details: {loadError}</p>
      </div>
    );
  }

  if (loading || !unit) {
    return <p className="text-muted">Loading storage units…</p>;
  }

  if (!snapshot) {
    return (
      <div className="space-y-2 rounded-lg border border-dashed border-line bg-white p-5 text-sm">
        <p className="font-medium">Waiting for the first reading…</p>
        <p className="text-muted">
          {dataSource.kind === "live"
            ? `Backend is up, but no sensor data has been posted yet for ${unit.name}.`
            : "The compiled dataset has not loaded yet."}
        </p>
      </div>
    );
  }

  const { reading, prediction } = snapshot;
  const info = CLASS_INFO[prediction.predicted_class as SpoilageClass];

  if (!info) {
    return (
      <p className="text-sm text-muted">
        Model returned unknown class <code>{prediction.predicted_class}</code>. Retrain with{" "}
        <code>python ml/train_model.py</code> and restart the API.
      </p>
    );
  }

  const badge =
    dataSource.kind === "dataset"
      ? "Compiled dataset · labelled rows"
      : prediction.source === "trained_model"
        ? "Trained model · pending ESP32 validation"
        : "Live backend";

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
          <span className="ml-2 rounded-full bg-leaf/15 px-2 py-0.5 text-xs">{badge}</span>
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
    </div>
  );
}
