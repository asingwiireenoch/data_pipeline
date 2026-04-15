import { Cell, Pie, PieChart as RPieChart, ResponsiveContainer, Tooltip } from "recharts";

const COLORS = ["#3b82f6", "#22c55e", "#f59e0b", "#a855f7", "#ec4899", "#14b8a6"];

export default function PieChart({ data, nameKey = "name", valueKey = "value" }) {
  if (!data?.length) {
    return <p className="text-sm text-slate-500">No distribution data.</p>;
  }
  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <RPieChart>
          <Pie
            data={data}
            dataKey={valueKey}
            nameKey={nameKey}
            cx="50%"
            cy="50%"
            outerRadius={90}
            label
          >
            {data.map((_, i) => (
              <Cell key={i} fill={COLORS[i % COLORS.length]} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={{ background: "#0f172a", border: "1px solid #334155" }}
            labelStyle={{ color: "#e2e8f0" }}
          />
        </RPieChart>
      </ResponsiveContainer>
    </div>
  );
}
