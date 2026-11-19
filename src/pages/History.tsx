import { Download } from "lucide-react";
import { useEffect, useState } from "react";
import ClassTimeline from "../components/ClassTimeline";
import TimeSeriesChart from "../components/TimeSeriesChart";
import { useUnit } from "../context/UnitContext";
import { dataSource } from "../data";
import { downloadText, snapshotsToCsv } from "../lib/csv";
import type { LiveSnapshot, SensorReading } from "../types";

const RANGES = [1, 6, 24] as const;

const SENSORS: { id: string; label: string; unit: string; color: string; pick: (r: SensorReading) => number | null }[] = [
  { id: "temp", label: "Temperature (DHT11)", unit: "°C", color: "#D4402D", pick: (r) => r.temperature_c },
  { id: "rh", label: "Humidity (DHT11)", unit: "%RH", color: "#2C7DA0", pick: (r) => r.humidity_rh },
  { id: "mq135", label: "MQ-135 raw signal", unit: "ADC", color: "#7A5C9E", pick: (r) => r.mq135_raw },
  { id: "mq9", label: "MQ-9 raw signal", unit: "ADC", color: "#D99A1E", pick: (r) => r.mq9_raw },
  { id: "obj", label: "Object temperature (MLX90614)", unit: "°C", color: "#2E6B45", pick: (r) => r.object_temp_c },
  { id: "amb", label: "Sensor ambient (MLX90614)", unit: "°C", color: "#5B6B60", pick: (r) => r.mlx_ambient_c },
];

export default function History() {
  const { unit } = useUnit();
  const [hours, setHours] = useState<number>(6);
  const [selected, setSelected] = useState<string[]>(SENSORS.map((s) => s.id));
  const [points, setPoints] = useState<LiveSnapshot[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!unit) return;
    let cancelled = false;
    setLoading(true);
    dataSource.getHistory(unit.unit_id, hours).then((p) => {
      if (!cancelled) {
        setPoints(p);
        setLoading(false);
      }
    });
    return () => {
      cancelled = true;
    };
  }, [unit, hours]);

  if (!unit) return <p className="text-muted">Loading…</p>;

  const isMock = points[0]?.reading.data_source === "mock";
  const toggle = (id: string) =>
    setSelected((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">History</h1>
          <p className="text-sm text-muted">{unit.name}, last {hours} hour(s)</p>
        </div>
        <button
          type="button"
          disabled={points.length === 0}
          onClick={() => downloadText(`tomatoguard_${unit.unit_id}_last${hours}h_${isMock ? "mock" : "device"}.csv`, snapshotsToCsv(points))}
          className="flex items-center gap-2 rounded-md border border-line bg-white px-3 py-2 text-sm font-medium hover:bg-black/5 disabled:opacity-50"
        >
          <Download className="h-4 w-4" aria-hidden /> Download CSV
        </button>
      </div>

      {isMock && (
        <p className="rounded-md bg-amber/15 px-3 py-2 text-sm">
          <strong className="font-semibold">Demo history.</strong> A scripted story (normal, then rising moisture, then
          mold), generated for demonstration. It is not experimental data.
        </p>
      )}

      <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
        <div className="flex gap-1" role="group" aria-label="Time range">
          {RANGES.map((h) => (
            <button
              key={h}
              type="button"
              aria-pressed={hours === h}
              onClick={() => setHours(h)}
              className={`rounded-md px-3 py-1.5 text-sm font-medium ${hours === h ? "bg-leaf text-white" : "border border-line bg-white hover:bg-black/5"}`}
            >
              {h} h
            </button>
          ))}
        </div>
        <fieldset className="flex flex-wrap gap-x-4 gap-y-1">
          <legend className="sr-only">Sensors to show</legend>
          {SENSORS.map((s) => (
            <label key={s.id} className="flex items-center gap-1.5 text-sm">
              <input type="checkbox" checked={selected.includes(s.id)} onChange={() => toggle(s.id)} className="accent-leaf" />
              {s.label}
            </label>
          ))}
        </fieldset>
      </div>

      {loading ? (
        <p className="text-muted">Loading history…</p>
      ) : (
        <>
          <section className="rounded-lg border border-line bg-white p-4">
            <h2 className="mb-3 font-medium">Predicted storage condition</h2>
            <ClassTimeline points={points} />
          </section>
          <section className="grid gap-3 lg:grid-cols-2">
            {SENSORS.filter((s) => selected.includes(s.id)).map((s) => (
              <TimeSeriesChart
                key={s.id}
                title={s.label}
                unit={s.unit}
                color={s.color}
                data={points.map(({ reading: r }) => ({ t: Date.parse(r.timestamp), v: s.pick(r) }))}
              />
            ))}
          </section>
          {selected.length === 0 && <p className="text-sm text-muted">Select at least one sensor to see its chart.</p>}
        </>
      )}
    </div>
  );
}
