import { useBuffers } from "../context/LiveDataContext";
import type { LiveSnapshot } from "../types";

/** Latest reading + prediction for a unit. */
export function useLiveSnapshot(unitId: string | null): LiveSnapshot | null {
  const buffers = useBuffers();
  const list = unitId ? buffers[unitId] : undefined;
  return list?.[list.length - 1] ?? null;
}
