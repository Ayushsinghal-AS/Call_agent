import { Card, Col, Row, Statistic } from "antd";
import type { KpiSummary } from "../types/dashboard";

function pct(value: number): string {
  return `${(value * 100).toFixed(1)}%`;
}

function secsToDuration(totalSecs: number): string {
  const hours = Math.floor(totalSecs / 3600);
  const mins = Math.floor((totalSecs % 3600) / 60);
  if (hours > 0) return `${hours}h ${mins}m`;
  return `${mins}m`;
}

interface Props {
  kpis: KpiSummary;
  loading: boolean;
}

export default function KpiGrid({ kpis, loading }: Props) {
  const cards: { label: string; value: string; color?: string; foot?: string }[] = [
    { label: "Leads called", value: String(kpis.leads_called) },
    { label: "Total calls", value: String(kpis.total_calls), foot: "incl. retries" },
    { label: "Unique companies", value: String(kpis.unique_companies) },
    {
      label: "Live conversation rate",
      value: pct(kpis.live_conversation_rate),
      foot: "excludes voicemail / no-answer",
    },
    {
      label: "Meetings booked",
      value: String(kpis.meetings_booked),
      color: "#0f6e56",
      foot: pct(kpis.meetings_booked_rate) + " booking rate",
    },
    { label: "Voicemail rate", value: pct(kpis.voicemail_rate), color: "#854f0b", foot: "retry candidates" },
    { label: "DNC rate", value: pct(kpis.dnc_rate), color: "#a32d2d", foot: "permanently flagged" },
    { label: "Undetermined rate", value: pct(kpis.undetermined_rate), foot: "AI classification quality" },
    { label: "Avg call duration", value: `${kpis.avg_call_duration_secs.toFixed(0)}s` },
    { label: "Total call duration", value: secsToDuration(kpis.total_call_duration_secs) },
    {
      label: "Avg cost / call",
      value: kpis.avg_cost_per_call !== null ? `$${kpis.avg_cost_per_call.toFixed(3)}` : "–",
    },
    {
      label: "Cost / meeting booked",
      value: kpis.avg_cost_per_meeting_booked !== null ? `$${kpis.avg_cost_per_meeting_booked.toFixed(2)}` : "–",
    },
  ];

  return (
    <Row gutter={[12, 12]}>
      {cards.map((card) => (
        <Col xs={12} sm={8} md={6} lg={4} key={card.label}>
          <Card size="small" loading={loading}>
            <Statistic
              title={<span style={{ fontSize: 12.5 }}>{card.label}</span>}
              value={card.value}
              styles={{ content: { fontSize: 22, fontWeight: 600, color: card.color } }}
            />
            {card.foot && <div style={{ fontSize: 11.5, color: "#8c8a80", marginTop: 4 }}>{card.foot}</div>}
          </Card>
        </Col>
      ))}
    </Row>
  );
}
