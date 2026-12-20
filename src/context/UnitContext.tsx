import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { dataSource } from "../data";
import type { StorageUnit } from "../types";

interface UnitCtx {
  units: StorageUnit[];
  unit: StorageUnit | null;
  setUnitId: (id: string) => void;
  loadError: string | null;
  loading: boolean;
}

const Ctx = createContext<UnitCtx>({
  units: [],
  unit: null,
  setUnitId: () => {},
  loadError: null,
  loading: true,
});

export function UnitProvider({ children }: { children: ReactNode }) {
  const [units, setUnits] = useState<StorageUnit[]>([]);
  const [unitId, setUnitId] = useState<string | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    const load = () => {
      setLoading(true);
      dataSource
        .getUnits()
        .then((u) => {
          if (cancelled) return;
          setUnits(u);
          setLoadError(null);
          setUnitId((prev) => prev ?? u[0]?.unit_id ?? null);
        })
        .catch((err: unknown) => {
          if (cancelled) return;
          const msg = err instanceof Error ? err.message : String(err);
          setLoadError(msg);
          setUnits([]);
        })
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
    };
    load();
    // Retry every 5s while the backend is down (live mode)
    const id = setInterval(() => {
      if (cancelled) return;
      if (dataSource.kind === "live") load();
    }, 5000);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, []);

  const unit = units.find((u) => u.unit_id === unitId) ?? null;
  return (
    <Ctx.Provider value={{ units, unit, setUnitId, loadError, loading }}>{children}</Ctx.Provider>
  );
}

export const useUnit = () => useContext(Ctx);
