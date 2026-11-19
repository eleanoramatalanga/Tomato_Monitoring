interface Props {
  title: string;
  phase: string;
  description: string;
  planned: string[];
}

/** Used for pages whose real content arrives in a later phase. */
export default function PagePlaceholder({ title, phase, description, planned }: Props) {
  return (
    <section className="max-w-2xl">
      <h1 className="text-2xl font-semibold">{title}</h1>
      <p className="mt-1 text-muted">{description}</p>
      <div className="mt-6 rounded-lg border border-dashed border-line bg-white p-5">
        <p className="text-sm font-medium">Planned for {phase}</p>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-muted">
          {planned.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </div>
    </section>
  );
}
