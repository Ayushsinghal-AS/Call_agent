import { Card, Table, Tag } from "antd";
import type { SorterResult } from "antd/es/table/interface";
import { useEffect, useState } from "react";
import { fetchCalls } from "../api/dashboardApi";
import { OUTCOME_COLORS, type CallDetail, type DashboardFilters } from "../types/dashboard";

interface Props {
  filters: DashboardFilters;
}

const SORT_FIELD_MAP: Record<string, string> = {
  full_name: "full_name",
  company_name: "company_name",
  industry: "industry",
  outcome: "outcome",
  call_duration_secs: "call_duration_secs",
  lead_intent: "lead_intent",
  start_time: "start_time",
  attempt_number: "attempt_number",
};

export default function LeadDetailTable({ filters }: Props) {
  const [items, setItems] = useState<CallDetail[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [sortBy, setSortBy] = useState("start_time");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("desc");

  useEffect(() => {
    setPage(1);
  }, [filters]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    fetchCalls({
      ...filters,
      sort_by: sortBy,
      sort_dir: sortDir,
      limit: pageSize,
      offset: (page - 1) * pageSize,
    })
      .then((result) => {
        if (cancelled) return;
        setItems(result.items);
        setTotal(result.total);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [filters, sortBy, sortDir, page, pageSize]);

  return (
    <Card size="small" title="Lead-level detail">
      <Table<CallDetail>
        size="small"
        rowKey="conversation_id"
        loading={loading}
        dataSource={items}
        scroll={{ x: 900, y: 480 }}
        pagination={{
          current: page,
          pageSize,
          total,
          showSizeChanger: true,
          pageSizeOptions: [20, 50, 100],
          showTotal: (t) => `${t} rows`,
        }}
        onChange={(pagination, _filters, sorter) => {
          if (pagination.current) setPage(pagination.current);
          if (pagination.pageSize) setPageSize(pagination.pageSize);
          const s = sorter as SorterResult<CallDetail>;
          if (s.field && typeof s.field === "string" && SORT_FIELD_MAP[s.field]) {
            setSortBy(SORT_FIELD_MAP[s.field]);
            setSortDir(s.order === "ascend" ? "asc" : "desc");
          }
        }}
        columns={[
          { title: "Name", dataIndex: "full_name", key: "full_name", sorter: true, width: 140 },
          { title: "Company", dataIndex: "company_name", key: "company_name", sorter: true, width: 160 },
          { title: "Industry", dataIndex: "industry", key: "industry", width: 150 },
          {
            title: "Outcome",
            dataIndex: "outcome",
            key: "outcome",
            sorter: true,
            width: 140,
            render: (outcome: string | null) =>
              outcome ? (
                <Tag color={OUTCOME_COLORS[outcome] ?? "#8c8a80"}>{outcome.replace(/_/g, " ")}</Tag>
              ) : (
                "-"
              ),
          },
          {
            title: "Duration (s)",
            dataIndex: "call_duration_secs",
            key: "call_duration_secs",
            sorter: true,
            width: 100,
          },
          { title: "Intent", dataIndex: "lead_intent", key: "lead_intent", width: 130 },
          { title: "Region", dataIndex: "region", key: "region", width: 100 },
          { title: "Attempt #", dataIndex: "attempt_number", key: "attempt_number", sorter: true, width: 90 },
          {
            title: "Call date",
            dataIndex: "start_time",
            key: "start_time",
            sorter: true,
            width: 140,
            render: (value: string | null) => (value ? new Date(value).toLocaleString() : "-"),
          },
          { title: "Summary", dataIndex: "call_summary", key: "call_summary", width: 260, ellipsis: true },
        ]}
      />
    </Card>
  );
}
