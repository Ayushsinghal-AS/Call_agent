import { Card, Table } from "antd";
import type { AccountRow } from "../types/dashboard";

interface Props {
  data: AccountRow[];
  loading: boolean;
}

export default function AccountTable({ data, loading }: Props) {
  return (
    <Card size="small" title="Account penetration — companies with 3+ contacts called">
      <Table
        size="small"
        loading={loading}
        dataSource={data}
        rowKey="company"
        pagination={{ pageSize: 10, size: "small" }}
        scroll={{ y: 400 }}
        columns={[
          { title: "Company", dataIndex: "company", key: "company", sorter: (a, b) => a.company.localeCompare(b.company) },
          { title: "Industry", dataIndex: "industry", key: "industry" },
          {
            title: "Contacts called",
            dataIndex: "contacts_called",
            key: "contacts_called",
            sorter: (a, b) => a.contacts_called - b.contacts_called,
            defaultSortOrder: "descend",
          },
          { title: "Connected/live", dataIndex: "connected_live", key: "connected_live" },
          { title: "Voicemail", dataIndex: "voicemail", key: "voicemail" },
          { title: "Booked", dataIndex: "booked", key: "booked" },
        ]}
      />
    </Card>
  );
}
