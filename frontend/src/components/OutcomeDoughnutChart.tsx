import { Card } from "antd";
import { Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { OUTCOME_COLORS, type CountItem } from "../types/dashboard";

interface Props {
  data: CountItem[];
}

export default function OutcomeDoughnutChart({ data }: Props) {
  return (
    <Card size="small" title="Call outcome distribution">
      <div style={{ height: 260 }}>
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              dataKey="count"
              nameKey="label"
              innerRadius="55%"
              outerRadius="80%"
              paddingAngle={1}
            >
              {data.map((entry) => (
                <Cell key={entry.label} fill={OUTCOME_COLORS[entry.label] ?? "#8c8a80"} />
              ))}
            </Pie>
            <Tooltip />
            <Legend wrapperStyle={{ fontSize: 12 }} />
          </PieChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
