import { CLASS_INFO, SPOILAGE_CLASSES, type SpoilageClass } from "../config/classes";
import type { LiveSnapshot } from "../types";

/** Coloured strip: the predicted class over time, consecutive identical predictions merged. */
export default function ClassTimeline({ points }: { points: LiveSnapshot[] }) {
  const runs: { cls: SpoilageClass; count: number; from: string }[] = [];
  for (const { prediction: p } of points) {
    const last = runs[runs.length - 1];
    if (last && last.cls === p.predicted_class) last.count++;
    else runs.push({ cls: p.predicted_class, count: 1, from: p.timestamp });
  }
  return (
    <div>
      <div className="flex h-6 overflow-hidden rounded-md" role="img" aria-label="Predicted storage condition over time">
        {runs.map((r, i) => (
          <div
            key={i}
            title={`${CLASS_INFO[r.cls].label} from ${new Date(r.from).toLocaleTimeString()}`}
            style={{ flex: r.count, backgroundColor: CLASS_INFO[r.cls].color }}
          />
        ))}
      </div>
      <ul className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted">
        {SPOILAGE_CLASSES.map((c) => (
          <li key={c} className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: CLASS_INFO[c].color }} />
            {CLASS_INFO[c].label}
          </li>
        ))}
      </ul>
    </div>
  );
}
