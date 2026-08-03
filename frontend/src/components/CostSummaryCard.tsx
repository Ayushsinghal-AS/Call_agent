import { Card, Table } from "antd";
import type { KpiSummary } from "../types/dashboard";

interface Props {
  kpis: KpiSummary;
}

export default function CostSummaryCard({ kpis }: Props) {
  const rows = [
    { label: "Total calls in view", value: String(kpis.total_calls) },
    { label: "Avg cost per call", value: kpis.avg_cost_per_call !== null ? `$${kpis.avg_cost_per_call.toFixed(4)}` : "no cost data" },
    {
      label: "Cost per meeting booked",
      value: kpis.avg_cost_per_meeting_booked !== null ? `$${kpis.avg_cost_per_meeting_booked.toFixed(2)}` : "no meetings booked in view",
    },
    { label: "Avg call duration", value: `${kpis.avg_call_duration_secs.toFixed(1)}s` },
  ];

  return (
    <Card size="small" title="Unit economics (real aggregate, not a sample)">
      <Table
        size="small"
        showHeader={false}
        pagination={false}
        dataSource={rows}
        rowKey="label"
        columns={[
          { dataIndex: "label", key: "label" },
          { dataIndex: "value", key: "value", align: "right" },
        ]}
      />
    </Card>
  );
}
