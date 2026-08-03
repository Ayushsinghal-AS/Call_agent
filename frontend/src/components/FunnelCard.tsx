import { Card } from "antd";
import type { FunnelStage } from "../types/dashboard";

interface Props {
  funnel: FunnelStage[];
}

export default function FunnelCard({ funnel }: Props) {
  const max = Math.max(1, ...funnel.map((f) => f.count));

  return (
    <Card size="small" title="Conversion funnel">
      {funnel.map((stage) => {
        const widthPct = Math.max(4, (stage.count / max) * 100);
        return (
          <div key={stage.stage} style={{ display: "flex", alignItems: "center", marginBottom: 10 }}>
            <div style={{ width: 160, fontSize: 12.5, color: "#5c5a53", flexShrink: 0 }}>{stage.stage}</div>
            <div
              style={{
                height: 32,
                width: `${widthPct}%`,
                background: "#2a78d6",
                borderRadius: 6,
                display: "flex",
                alignItems: "center",
                color: "#fff",
                fontSize: 12.5,
                fontWeight: 600,
                padding: "0 12px",
                whiteSpace: "nowrap",
                minWidth: 40,
              }}
            >
              {stage.count}
            </div>
          </div>
        );
      })}
    </Card>
  );
}
