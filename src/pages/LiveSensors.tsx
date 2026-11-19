import SensorPanel from "../components/SensorPanel";
import { useUnit } from "../context/UnitContext";
import { MIN_TREND_POINTS, useReadingBuffer } from "../hooks/useReadingBuffer";
import type { SensorReading } from "../types";

const fmt = (n: number | null, digits = 1) => (n == null ? "—" : n.toFixed(digits));
const series = (buf: SensorReading[], pick: (r: SensorReading) => number | null) =>
  buf.map(pick).filter((v): v is number => v != null);
const avg = (a: number[]) => a.reduce((x, y) => x + y, 0) / a.length;

/** % change between the first and last few readings shown. A plain comparison, no thresholds. */
function changePct(values: number[]): string {
  if (values.length < MIN_TREND_POINTS) return "—";
  const w = Math.max(1, Math.min(5, Math.floor(values.length / 2)));
  const first = avg(values.slice(0, w));
  const last = avg(values.slice(-w));
  if (first === 0) return "—";
  const p = ((last - first) / first) * 100;
  return `${p >= 0 ? "+" : ""}${p.toFixed(1)}`;
}

function describeSpan(buf: SensorReading[]): string {
  const secs = Math.round((Date.parse(buf[buf.length - 1].timestamp) - Date.parse(buf[0].timestamp)) / 1000);
  return secs < 90 ? `${secs} seconds` : `${Math.round(secs / 60)} minutes`;
}

export default function LiveSensors() {
  const { unit } = useUnit();
  const buffer = useReadingBuffer(unit?.unit_id ?? null);
  const latest = buffer[buffer.length - 1];

  if (!unit || !latest) return <p className="text-muted">Waiting for the first reading…</p>;

  const st = latest.sensor_status;
  const gasNote = "Raw sensor signal. Not calibrated to gas concentrations yet.";
  const mq135 = series(buffer, (r) => r.mq135_raw);
  const mq9 = series(buffer, (r) => r.mq9_raw);
  const diff = latest.object_temp_c != null && latest.mlx_ambient_c != null ? latest.object_temp_c - latest.mlx_ambient_c : null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Live Sensors</h1>
        <p className="text-sm text-muted">
          {unit.name}, updated {new Date(latest.timestamp).toLocaleTimeString()}.{" "}
          {buffer.length >= MIN_TREND_POINTS
            ? `Trend lines show the last ${describeSpan(buffer)}.`
            : "Trend lines appear once enough readings have arrived."}
        </p>
      </div>

      <section className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        <SensorPanel
          title="Temperature and humidity"
          part="DHT11 (air)"
          status={st.dht11}
          rows={[
            { label: "Temperature", value: fmt(latest.temperature_c), unit: "°C", series: series(buffer, (r) => r.temperature_c), minSpan: 2 },
            { label: "Relative humidity", value: fmt(latest.humidity_rh), unit: "%RH", series: series(buffer, (r) => r.humidity_rh), minSpan: 6 },
          ]}
        />
        <SensorPanel
          title="Air quality gases"
          part="MQ-135 (response to various gases)"
          status={st.mq135}
          rows={[{ label: "Change over the period shown", value: changePct(mq135), unit: "%", series: mq135, minSpan: 300 }]}
          details={[["Raw sensor signal", `${fmt(latest.mq135_raw, 0)} ADC counts`]]}
          note={gasNote}
        />
        <SensorPanel
          title="CO and combustible gases"
          part="MQ-9"
          status={st.mq9}
          rows={[{ label: "Change over the period shown", value: changePct(mq9), unit: "%", series: mq9, minSpan: 300 }]}
          details={[["Raw sensor signal", `${fmt(latest.mq9_raw, 0)} ADC counts`]]}
          note={gasNote}
        />
        <SensorPanel
          title="Object temperature"
          part="MLX90614 (object and sensor ambient)"
          status={st.mlx90614}
          rows={[
            { label: "Object", value: fmt(latest.object_temp_c), unit: "°C", series: series(buffer, (r) => r.object_temp_c), minSpan: 2 },
            { label: "Sensor ambient", value: fmt(latest.mlx_ambient_c), unit: "°C", series: series(buffer, (r) => r.mlx_ambient_c), minSpan: 2 },
          ]}
        />
      </section>

      <section className="rounded-lg border border-line bg-white p-4 md:p-5">
        <h2 className="text-lg font-semibold">Object compared with its surroundings</h2>
        <dl className="mt-3 grid gap-3 sm:grid-cols-3">
          {([
            ["Object temperature", `${fmt(latest.object_temp_c)} °C`],
            ["Sensor ambient", `${fmt(latest.mlx_ambient_c)} °C`],
            ["Difference (object minus ambient)", `${diff == null ? "—" : (diff >= 0 ? "+" : "") + diff.toFixed(1)} °C`],
          ] as const).map(([label, value]) => (
            <div key={label} className="rounded-md bg-paper p-3">
              <dt className="text-xs text-muted">{label}</dt>
              <dd className="text-lg font-semibold tabular-nums">{value}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-3 text-xs text-muted">
          The MLX90614 measures the surface it is pointed at, as one value for its whole field of view.
        </p>
      </section>
    </div>
  );
}
