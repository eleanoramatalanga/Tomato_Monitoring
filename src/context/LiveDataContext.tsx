import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { dataSource } from "../data";
import type { LiveSnapshot } from "../types";
import { useUnit } from "./UnitContext";

const MAX_SNAPSHOTS = 240;
const Ctx = createContext<Record<string, LiveSnapshot[]>>({});

/**
 * One app-wide subscription per unit. Pages read from here, so trends keep building
 * while you move between pages (important when readings arrive only once a minute).
 */
export function LiveDataProvider({ children }: { children: ReactNode }) {
  const { units } = useUnit();
  const [buffers, setBuffers] = useState<Record<string, LiveSnapshot[]>>({});

  useEffect(() => {
    const unsubscribers = units.map((u) =>
      dataSource.subscribe(u.unit_id, (snap) =>
        setBuffers((prev) => {
          const current = prev[u.unit_id] ?? [];
          if (current[current.length - 1]?.reading.reading_id === snap.reading.reading_id) return prev;
          return { ...prev, [u.unit_id]: [...current, snap].slice(-MAX_SNAPSHOTS) };
        }),
      ),
    );
    return () => unsubscribers.forEach((off) => off());
  }, [units]);

  return <Ctx.Provider value={buffers}>{children}</Ctx.Provider>;
}

export const useBuffers = () => useContext(Ctx);
