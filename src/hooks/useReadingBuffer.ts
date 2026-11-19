import { useBuffers } from "../context/LiveDataContext";
import type { SensorReading } from "../types";

/** Trend lines and "change" figures appear once this many readings exist (5 minutes at 1 per minute). */
export const MIN_TREND_POINTS = 5;

/** Last `max` readings of a unit, oldest first. */
export function useReadingBuffer(unitId: string | null, max = 60): SensorReading[] {
  const buffers = useBuffers();
  return unitId ? (buffers[unitId] ?? []).slice(-max).map((s) => s.reading) : [];
}
