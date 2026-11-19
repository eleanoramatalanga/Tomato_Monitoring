import { CLASS_INFO, SPOILAGE_CLASSES } from "../config/classes";
import { FEATURE_LABELS, FEATURE_NAMES } from "../config/features";
import { useUnit } from "../context/UnitContext";
import { useSnapshotBuffer } from "../hooks/useSnapshotBuffer";

export default function Predictions() {
  const { unit } = useUnit();
  const buffer = useSnapshotBuffer(unit?.unit_id ?? null);
  const latest = buffer[buffer.length - 1];
  if (!unit || !latest) return <p className="text-muted">Waiting for the first prediction…</p>;

  const p = latest.prediction;
  const info = CLASS_INFO[p.predicted_class];
  const isMock = p.source === "mock_simulator";

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Predictions</h1>
        <p className="text-sm text-muted">{unit.name}, updated {new Date(p.timestamp).toLocaleTimeString()}</p>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <section className="rounded-lg border border-line border-l-8 bg-white p-5" style={{ borderLeftColor: info.color }}>
          <p className="text-sm text-muted">Predicted condition</p>
          <p className="mt-1 text-3xl font-semibold" style={{ color: info.color }}>{info.label}</p>
          <p className="mt-1 text-sm">
            Confidence {(p.confidence * 100).toFixed(0)}%
            {isMock && <span className="ml-2 rounded-full bg-amber/20 px-2 py-0.5 text-xs">Simulated, not validated</span>}
          </p>
          <p className="mt-3 text-sm"><span className="text-muted">Recommended action: </span>{info.recommendedAction}</p>
        </section>

        <section className="rounded-lg border border-line bg-white p-5">
          <h2 className="font-medium">Probability by class</h2>
          <ul className="mt-3 space-y-3">
            {SPOILAGE_CLASSES.map((c) => (
              <li key={c}>
                <div className="flex justify-between text-sm">
                  <span>{CLASS_INFO[c].label}</span>
                  <span className="tabular-nums">{(p.probabilities[c] * 100).toFixed(1)}%</span>
                </div>
                <div className="mt-1 h-2 rounded-full bg-paper">
                  <div className="h-2 rounded-full" style={{ width: `${p.probabilities[c] * 100}%`, backgroundColor: CLASS_INFO[c].color }} />
                </div>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <section className="rounded-lg border border-line bg-white p-5">
          <h2 className="font-medium">Inputs the model received</h2>
          <dl className="mt-3 divide-y divide-line text-sm">
            {FEATURE_NAMES.map((n) => (
              <div key={n} className="flex justify-between py-1.5">
                <dt className="text-muted">{FEATURE_LABELS[n]}</dt>
                <dd className="tabular-nums">{p.feature_vector[n] ?? "—"}</dd>
              </div>
            ))}
          </dl>
        </section>

        <section className="rounded-lg border border-line bg-white p-5">
          <h2 className="font-medium">Recent predictions</h2>
          <ul className="mt-3 divide-y divide-line text-sm">
            {[...buffer].reverse().slice(0, 8).map(({ prediction: q }) => (
              <li key={q.prediction_id} className="flex items-center justify-between gap-3 py-1.5">
                <span className="tabular-nums text-muted">{new Date(q.timestamp).toLocaleTimeString()}</span>
                <span className="flex items-center gap-2">
                  <span className="h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: CLASS_INFO[q.predicted_class].color }} />
                  {CLASS_INFO[q.predicted_class].label}
                </span>
                <span className="tabular-nums">{(q.confidence * 100).toFixed(0)}%</span>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <section className="rounded-lg border border-line bg-white p-5">
        <h2 className="font-medium">Model information</h2>
        <dl className="mt-3 grid gap-x-8 gap-y-2 text-sm sm:grid-cols-3">
          <div><dt className="text-muted">Version</dt><dd>{p.model_version}</dd></div>
          <div><dt className="text-muted">Source</dt><dd>{p.source === "mock_simulator" ? "Mock simulator (no real model yet)" : "Trained Random Forest"}</dd></div>
          <div><dt className="text-muted">Validated on real data</dt><dd>{p.validated ? "Yes" : "No"}</dd></div>
        </dl>
        <div className="mt-4 rounded-md border border-dashed border-line p-4 text-sm">
          <p className="font-medium">Model evaluation: pending</p>
          <p className="mt-1 text-muted">
            No real test results exist yet. Accuracy, precision, recall, F1 and the confusion matrix will appear here
            after the Random Forest is trained and tested on real tomato storage data. The proposal's expected accuracy
            above 90% is a target, not a result.
          </p>
        </div>
      </section>
    </div>
  );
}
