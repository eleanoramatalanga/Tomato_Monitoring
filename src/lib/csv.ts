import { FEATURE_NAMES } from "../config/features";
import type { LiveSnapshot } from "../types";

const cell = (v: string | number | null) => (v == null ? "" : String(v));

/** One row per reading. Includes data_source so a mock export can never be mistaken for real data. */
export function snapshotsToCsv(points: LiveSnapshot[]): string {
  const head = ["timestamp", "unit_id", ...FEATURE_NAMES, "predicted_class", "confidence", "prediction_source", "data_source"];
  const rows = points.map(({ reading: r, prediction: p }) =>
    [
      r.timestamp, r.unit_id, ...FEATURE_NAMES.map((n) => p.feature_vector[n] ?? null),
      p.predicted_class, p.confidence, p.source, r.data_source,
    ].map(cell).join(","),
  );
  return [head.join(","), ...rows].join("\n");
}

export function downloadText(filename: string, text: string) {
  const url = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
