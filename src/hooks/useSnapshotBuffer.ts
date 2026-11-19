import { useBuffers } from "../context/LiveDataContext";
import type { LiveSnapshot } from "../types";

/** Last `max` snapshots (reading + prediction) of a unit, oldest first. */
export function useSnapshotBuffer(unitId: string | null, max = 30): LiveSnapshot[] {
  const buffers = useBuffers();
  return unitId ? (buffers[unitId] ?? []).slice(-max) : [];
}
