import { useEffect, useState } from "react";
import { OFFLINE_AFTER_MISSED, SAMPLING_INTERVAL_S } from "../config/sampling";
import { dataSource } from "../data";
import { useSnapshotBuffer } from "../hooks/useSnapshotBuffer";

const ago = (s: number) => (s < 60 ? `${s} s ago` : `${Math.floor(s / 60)} min ago`);

/** Pulsing dot, "Updated 23 s ago", and (optionally) a countdown to the next reading. */
export default function LiveStatus({ unitId, showNext = false }: { unitId: string | null; showNext?: boolean }) {
  const last = useSnapshotBuffer(unitId, 1)[0];
  const [now, setNow] = useState(Date.now());
  const [intervalS, setIntervalS] = useState(SAMPLING_INTERVAL_S);

  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);

  useEffect(() => {
    if (!unitId) return;
    const load = () => dataSource.getDeviceStatus(unitId).then((d) => setIntervalS(d.sampling_interval_s));
    load();
    const t = setInterval(load, 5000);
    return () => clearInterval(t);
  }, [unitId]);

  if (!last) return null;
  const age = Math.max(0, Math.round((now - Date.parse(last.reading.timestamp)) / 1000));
  const stale = age > intervalS * OFFLINE_AFTER_MISSED;
  const next = Math.max(0, intervalS - age);

  return (
    <span className="flex items-center gap-2 text-xs text-muted">
      <span className={`h-2.5 w-2.5 shrink-0 rounded-full ${stale ? "bg-muted" : "animate-pulse bg-leaf"}`} aria-hidden />
      <span>
        {stale ? `No new data since ${ago(age)}` : `Updated ${ago(age)}`}
        {showNext && !stale ? `, next reading in about ${next} s` : ""}
      </span>
    </span>
  );
}
