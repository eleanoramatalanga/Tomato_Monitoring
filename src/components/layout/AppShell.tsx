import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  BellRing,
  Boxes,
  BrainCircuit,
  LayoutDashboard,
  Leaf,
  LineChart,
  MoreHorizontal,
  Settings,
} from "lucide-react";
import { useUnit } from "../../context/UnitContext";
import { dataSource } from "../../data";
import LiveStatus from "../LiveStatus";

const MAIN = [
  { to: "/", label: "Overview", short: "Overview", icon: LayoutDashboard, end: true },
  { to: "/sensors", label: "Live Sensors", short: "Sensors", icon: Activity },
  { to: "/history", label: "History", short: "History", icon: LineChart },
  { to: "/predictions", label: "Predictions", short: "Predict", icon: BrainCircuit },
  { to: "/alerts", label: "Alerts", short: "Alerts", icon: BellRing },
];
const SECONDARY = [
  { to: "/units", label: "Storage Units", icon: Boxes },
  { to: "/settings", label: "Settings", icon: Settings },
];

const sideLink = ({ isActive }: { isActive: boolean }) =>
  `flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium ${
    isActive ? "bg-leaf-light text-leaf-dark" : "text-muted hover:bg-black/5"
  }`;

const tabLink = ({ isActive }: { isActive: boolean }) =>
  `flex flex-1 flex-col items-center gap-0.5 py-2 text-[11px] font-medium ${
    isActive ? "text-leaf" : "text-muted"
  }`;

export default function AppShell() {
  const { units, unit, setUnitId, loadError, loading } = useUnit();
  const [moreOpen, setMoreOpen] = useState(false);
  const isDataset = dataSource.kind === "dataset";

  return (
    <div className="min-h-screen bg-paper text-ink">
      {/* Desktop sidebar */}
      <aside className="fixed inset-y-0 left-0 hidden w-60 flex-col border-r border-line bg-white md:flex">
        <div className="flex items-center gap-2 px-5 py-5">
          <Leaf className="h-6 w-6 text-leaf" aria-hidden />
          <div>
            <p className="text-base font-semibold leading-tight">TomatoGuard</p>
            <p className="text-xs text-muted">Smart Post-Harvest Monitoring</p>
          </div>
        </div>
        <nav className="flex flex-1 flex-col gap-1 px-3" aria-label="Main">
          {MAIN.map(({ to, label, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end} className={sideLink}>
              <Icon className="h-4 w-4" aria-hidden /> {label}
            </NavLink>
          ))}
          <div className="my-2 border-t border-line" />
          {SECONDARY.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} className={sideLink}>
              <Icon className="h-4 w-4" aria-hidden /> {label}
            </NavLink>
          ))}
        </nav>
      </aside>

      <div className="flex min-h-screen flex-col md:pl-60">
        {isDataset && (
          <div className="flex items-start gap-2 border-b border-leaf/30 bg-leaf/10 px-4 py-2 text-xs md:text-sm">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-leaf" aria-hidden />
            <p>
              <strong className="font-semibold">Compiled dataset.</strong> Readings come from{" "}
              <code>ml/outputs/project_training_dataset.csv</code> (Final Year Project Dataset compile).
              Switch to live mode with the Pi API when the ESP32 is connected.
            </p>
          </div>
        )}

        <header className="sticky top-0 z-10 flex items-center justify-between gap-3 border-b border-line bg-paper/95 px-4 py-3 backdrop-blur md:px-8">
          <div className="flex items-center gap-2 md:hidden">
            <Leaf className="h-5 w-5 text-leaf" aria-hidden />
            <span className="font-semibold">TomatoGuard</span>
          </div>
          <label className="flex items-center gap-2 text-sm">
            <span className="hidden text-muted sm:inline">Storage unit</span>
            <select
              value={unit?.unit_id ?? ""}
              onChange={(e) => setUnitId(e.target.value)}
              className="rounded-md border border-line bg-white px-2 py-1.5 text-sm"
              disabled={units.length === 0}
            >
              {units.length === 0 ? (
                <option value="">{loading ? "Loading…" : loadError ? "Backend offline" : "No units"}</option>
              ) : (
                units.map((u) => (
                  <option key={u.unit_id} value={u.unit_id}>
                    {u.name}
                  </option>
                ))
              )}
            </select>
          </label>
          <LiveStatus unitId={unit?.unit_id ?? null} />
          <span
            className={`rounded-full px-2.5 py-1 text-xs font-medium ${
              isDataset ? "bg-leaf/15 text-leaf-dark" : "bg-leaf-light text-leaf-dark"
            }`}
          >
            {isDataset ? "Dataset" : "Live"}
          </span>
        </header>

        <main className="flex-1 px-4 py-6 pb-28 md:px-8 md:pb-10">
          <Outlet />
        </main>
      </div>

      {/* Mobile bottom tabs */}
      <nav
        className="fixed inset-x-0 bottom-0 z-20 flex border-t border-line bg-white md:hidden"
        aria-label="Main"
      >
        {MAIN.map(({ to, short, icon: Icon, end }) => (
          <NavLink key={to} to={to} end={end} className={tabLink}>
            <Icon className="h-5 w-5" aria-hidden /> {short}
          </NavLink>
        ))}
        <button
          type="button"
          onClick={() => setMoreOpen((o) => !o)}
          className="flex flex-1 flex-col items-center gap-0.5 py-2 text-[11px] font-medium text-muted"
          aria-expanded={moreOpen}
        >
          <MoreHorizontal className="h-5 w-5" aria-hidden /> More
        </button>
        {moreOpen && (
          <div className="absolute bottom-full right-2 mb-2 w-48 rounded-lg border border-line bg-white p-1 shadow-lg">
            {SECONDARY.map(({ to, label, icon: Icon }) => (
              <NavLink key={to} to={to} className={sideLink} onClick={() => setMoreOpen(false)}>
                <Icon className="h-4 w-4" aria-hidden /> {label}
              </NavLink>
            ))}
          </div>
        )}
      </nav>
    </div>
  );
}
