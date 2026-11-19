import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

interface Props {
  title: string;
  unit: string;
  color: string;
  data: { t: number; v: number | null }[];
}

const clock = (t: number) => new Date(t).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

export default function TimeSeriesChart({ title, unit, color, data }: Props) {
  return (
    <div className="rounded-lg border border-line bg-white p-4">
      <p className="font-medium">
        {title} <span className="text-sm font-normal text-muted">({unit})</span>
      </p>
      <div className="mt-2 h-44">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 5, right: 8, bottom: 0, left: -12 }}>
            <CartesianGrid stroke="#DDE3DA" strokeDasharray="3 3" />
            <XAxis dataKey="t" type="number" scale="time" domain={["dataMin", "dataMax"]} tickFormatter={clock} tick={{ fontSize: 11 }} minTickGap={30} />
            <YAxis domain={["auto", "auto"]} tick={{ fontSize: 11 }} width={44} />
            <Tooltip labelFormatter={(t) => clock(Number(t))} formatter={(v) => [`${v} ${unit}`, title]} />
            <Line type="monotone" dataKey="v" stroke={color} dot={false} strokeWidth={1.5} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
