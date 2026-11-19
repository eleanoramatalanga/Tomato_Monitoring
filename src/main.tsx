import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import { LiveDataProvider } from "./context/LiveDataContext";
import { UnitProvider } from "./context/UnitContext";
import "./index.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <UnitProvider>
        <LiveDataProvider>
          <App />
        </LiveDataProvider>
      </UnitProvider>
    </BrowserRouter>
  </StrictMode>,
);
