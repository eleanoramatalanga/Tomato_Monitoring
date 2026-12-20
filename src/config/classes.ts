/**
 * THE single source of truth for spoilage classes (4-class configuration).
 * Every part of the project (ML training labels, dataset CSV, backend, API, dashboard, alerts)
 * must use these exact `id` strings.
 */
export const SPOILAGE_CLASSES = [
  "normal",
  "high_moisture_hazard",
  "fruit_decay",
  "mould_growth",
] as const;

export type SpoilageClass = (typeof SPOILAGE_CLASSES)[number];
export type Severity = "info" | "warning" | "critical";

export interface ClassInfo {
  id: SpoilageClass;
  label: string;
  /** From proposal Section 3.7.6 (Classification Output table). */
  recommendedAction: string;
  /** UI DESIGN DEFAULT, not a validated threshold. Confirm with your supervisor. */
  severity: Severity;
  color: string;
}

export const CLASS_INFO: Record<SpoilageClass, ClassInfo> = {
  normal: {
    id: "normal",
    label: "Normal",
    recommendedAction: "Continue monitoring",
    severity: "info",
    color: "#2E6B45",
  },
  high_moisture_hazard: {
    id: "high_moisture_hazard",
    label: "High Moisture Hazard",
    recommendedAction: "Increase ventilation",
    severity: "warning",
    color: "#2C7DA0",
  },
  fruit_decay: {
    id: "fruit_decay",
    label: "Fruit Decay",
    recommendedAction: "Remove spoiled produce",
    severity: "critical",
    color: "#D4402D",
  },
  mould_growth: {
    id: "mould_growth",
    label: "Mould Growth",
    recommendedAction: "Inspect affected products",
    severity: "critical",
    color: "#7A5C9E",
  },
};

export const isSpoilageClass = (v: string): v is SpoilageClass =>
  (SPOILAGE_CLASSES as readonly string[]).includes(v);
