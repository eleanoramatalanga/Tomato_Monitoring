import { Route, Routes } from "react-router-dom";
import AppShell from "./components/layout/AppShell";
import Alerts from "./pages/Alerts";
import History from "./pages/History";
import LiveSensors from "./pages/LiveSensors";
import Overview from "./pages/Overview";
import Predictions from "./pages/Predictions";
import Settings from "./pages/Settings";
import Units from "./pages/Units";

export default function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<Overview />} />
        <Route path="sensors" element={<LiveSensors />} />
        <Route path="history" element={<History />} />
        <Route path="predictions" element={<Predictions />} />
        <Route path="alerts" element={<Alerts />} />
        <Route path="units" element={<Units />} />
        <Route path="settings" element={<Settings />} />
      </Route>
    </Routes>
  );
}
