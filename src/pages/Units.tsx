import { useEffect, useState } from "react";
import { useUnit } from "../context/UnitContext";
import { dataSource } from "../data";
import type { DeviceStatus, SensorId, StorageUnit } from "../types";

const SENSOR_LABELS: Record<SensorId, string> = {
  dht11: "DHT11 (air temperature, humidity)",
  mq135: "MQ-135 (various gases)",
  mq9: "MQ-9 (CO, combustible gases)",
  mlx90614: "MLX90614 (object, ambient temp.)",
};

const fmtInterval = (s: number) => (s >= 60 && s % 60 === 0 ? `${s / 60} min` : `${s} s`);

function UnitCard({ unit }: { unit: StorageUnit }) {
  const [dev, setDev] = useState<DeviceStatus | null>(null);
  useEffect(() => {
    dataSource.getDeviceStatus(unit.unit_id).then(setDev);
  }, [unit.unit_id]);

  return (
    <section className="rounded-lg border border-line bg-white p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold">{unit.name}</h2>
          <p className="text-sm text-muted">{unit.location}, {unit.produce_type}</p>
        </div>
        {dev && (
          <span className={`rounded-full px-2.5 py-1 text-xs font-medium ${dev.online ? "bg-leaf-light text-leaf-dark" : "bg-tomato/15 text-tomato"}`}>
            {dev.online ? "Online" : "Offline"}
          </span>
        )}
      </div>
      {dev && (
        <dl className="mt-4 grid gap-x-8 gap-y-3 text-sm sm:grid-cols-2">
          <div><dt className="text-muted">Device</dt><dd>{dev.device_id}</dd></div>
          <div><dt className="text-muted">Last seen</dt><dd>{new Date(dev.last_seen).toLocaleTimeString()}</dd></div>
          <div>
            <dt className="text-muted">Sampling interval</dt>
            <dd>Every {fmtInterval(dev.sampling_interval_s)} <span className="text-xs text-muted">(read-only for now)</span></dd>
          </div>
          <div className="sm:col-span-2">
            <dt className="text-muted">Calibration</dt>
            <dd className="mt-1 grid gap-1 sm:grid-cols-2">
              {(Object.keys(SENSOR_LABELS) as SensorId[]).map((id) => (
                <span key={id} className="flex justify-between gap-2 rounded-md bg-paper px-2 py-1">
                  <span>{SENSOR_LABELS[id]}</span>
                  <span className="text-muted">{dev.calibration[id] === "calibrated" ? "Calibrated" : "Not calibrated"}</span>
                </span>
              ))}
            </dd>
          </div>
        </dl>
      )}
    </section>
  );
}

export default function Units() {
  const { units } = useUnit();
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Storage Units</h1>
        {dataSource.kind === "dataset" && (
          <p className="text-sm text-muted">Units backed by the compiled project dataset.</p>
        )}
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        {units.map((u) => <UnitCard key={u.unit_id} unit={u} />)}
      </div>
      <p className="text-sm text-muted">
        Editing the sampling interval and entering calibration values will work once the backend and ESP32 are connected.
      </p>
    </div>
  );
}
