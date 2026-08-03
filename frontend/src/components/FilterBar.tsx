import { Button, Card, DatePicker, Input, InputNumber, Select, Space } from "antd";
import dayjs, { type Dayjs } from "dayjs";
import type { DashboardFilters, FilterOptions } from "../types/dashboard";

const { RangePicker } = DatePicker;

interface Props {
  options: FilterOptions | null;
  filters: DashboardFilters;
  onChange: (patch: Partial<DashboardFilters>) => void;
  onReset: () => void;
  onExportCsv: () => void;
  exporting: boolean;
}

function toSelectOptions(values: string[]) {
  return values.map((v) => ({ label: v, value: v }));
}

export default function FilterBar({ options, filters, onChange, onReset, onExportCsv, exporting }: Props) {
  const dateRange: [Dayjs, Dayjs] | null =
    filters.date_from && filters.date_to ? [dayjs(filters.date_from), dayjs(filters.date_to)] : null;

  return (
    <Card size="small" style={{ marginBottom: 16 }}>
      <Space wrap size="small">
        <Select
          allowClear
          placeholder="All outcomes"
          style={{ width: 160 }}
          value={filters.outcome}
          options={toSelectOptions(options?.outcomes ?? [])}
          onChange={(v) => onChange({ outcome: v })}
        />
        <Select
          allowClear
          placeholder="All industries"
          style={{ width: 180 }}
          value={filters.industry}
          options={toSelectOptions(options?.industries ?? [])}
          onChange={(v) => onChange({ industry: v })}
        />
        <Select
          allowClear
          placeholder="All lead intents"
          style={{ width: 170 }}
          value={filters.lead_intent}
          options={toSelectOptions(options?.lead_intents ?? [])}
          onChange={(v) => onChange({ lead_intent: v })}
        />
        <Select
          allowClear
          placeholder="All campaigns"
          style={{ width: 200 }}
          value={filters.campaign}
          options={toSelectOptions(options?.campaigns ?? [])}
          onChange={(v) => onChange({ campaign: v })}
        />
        <Select
          allowClear
          placeholder="All regions"
          style={{ width: 150 }}
          value={filters.region}
          options={toSelectOptions(options?.regions ?? [])}
          onChange={(v) => onChange({ region: v })}
        />
        <Select
          allowClear
          placeholder="Sales owner"
          style={{ width: 160 }}
          value={filters.sales_owner}
          options={toSelectOptions(options?.sales_owners ?? [])}
          onChange={(v) => onChange({ sales_owner: v })}
          notFoundContent="Not assigned upstream yet"
        />
        <InputNumber
          placeholder="Attempt #"
          min={1}
          style={{ width: 110 }}
          value={filters.attempt_number}
          onChange={(v) => onChange({ attempt_number: v ?? undefined })}
        />
        <RangePicker
          value={dateRange}
          onChange={(range) =>
            onChange({
              date_from: range?.[0]?.format("YYYY-MM-DD"),
              date_to: range?.[1]?.format("YYYY-MM-DD"),
            })
          }
        />
        <Input.Search
          allowClear
          placeholder="Search name or company"
          style={{ width: 220 }}
          defaultValue={filters.search}
          onSearch={(v) => onChange({ search: v || undefined })}
        />
        <Button onClick={onReset}>Reset filters</Button>
        <Button type="primary" loading={exporting} onClick={onExportCsv}>
          Export CSV
        </Button>
      </Space>
    </Card>
  );
}
