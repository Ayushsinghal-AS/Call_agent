import { Card } from "antd";
import { useMemo } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { OUTCOME_COLORS, type CompanyOutcomeItem } from "../types/dashboard";

interface Props {
  data: CompanyOutcomeItem[];
}

export default function CompanyOutcomeStackedChart({ data }: Props) {
  const { rows, outcomes } = useMemo(() => {
    const companyOrder: string[] = [];
    const byCompany = new Map<string, Record<string, number | string>>();
    const outcomeSet = new Set<string>();

    for (const item of data) {
      if (!byCompany.has(item.company)) {
        byCompany.set(item.company, { company: item.company });
        companyOrder.push(item.company);
      }
      byCompany.get(item.company)![item.outcome] = item.count;
      outcomeSet.add(item.outcome);
    }

    return { rows: companyOrder.map((c) => byCompany.get(c)!), outcomes: Array.from(outcomeSet) };
  }, [data]);

  return (
    <Card size="small" title="Outcome mix by top 10 companies">
      <div style={{ height: 280 }}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={rows} margin={{ top: 8, right: 16, left: 0, bottom: 48 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="company" tick={{ fontSize: 10 }} angle={-30} textAnchor="end" interval={0} />
            <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
            <Tooltip />
            <Legend wrapperStyle={{ fontSize: 11 }} />
            {outcomes.map((outcome) => (
              <Bar
                key={outcome}
                dataKey={outcome}
                stackId="outcomes"
                fill={OUTCOME_COLORS[outcome] ?? "#8c8a80"}
              />
            ))}
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
