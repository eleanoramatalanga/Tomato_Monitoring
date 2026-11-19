import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { dataSource } from "../data";
import type { StorageUnit } from "../types";

interface UnitCtx {
  units: StorageUnit[];
  unit: StorageUnit | null;
  setUnitId: (id: string) => void;
}

const Ctx = createContext<UnitCtx>({ units: [], unit: null, setUnitId: () => {} });

export function UnitProvider({ children }: { children: ReactNode }) {
  const [units, setUnits] = useState<StorageUnit[]>([]);
  const [unitId, setUnitId] = useState<string | null>(null);

  useEffect(() => {
    dataSource.getUnits().then((u) => {
      setUnits(u);
      setUnitId((prev) => prev ?? u[0]?.unit_id ?? null);
    });
  }, []);

  const unit = units.find((u) => u.unit_id === unitId) ?? null;
  return <Ctx.Provider value={{ units, unit, setUnitId }}>{children}</Ctx.Provider>;
}

export const useUnit = () => useContext(Ctx);
