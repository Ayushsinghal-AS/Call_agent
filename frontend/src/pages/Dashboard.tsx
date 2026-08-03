import { useEffect, useState } from "react";
import { fetchCalls, fetchDashboardSummary, fetchFilterOptions } from "../api/dashboardApi";
import AccountTable from "../components/AccountTable";
import CompanyOutcomeStackedChart from "../components/CompanyOutcomeStackedChart";
import CostSummaryCard from "../components/CostSummaryCard";
import DurationDistributionChart from "../components/DurationDistributionChart";
import FilterBar from "../components/FilterBar";
import FunnelCard from "../components/FunnelCard";
import IndustryBarChart from "../components/IndustryBarChart";
import KpiGrid from "../components/KpiGrid";
import LeadDetailTable from "../components/LeadDetailTable";
import LeadIntentBarChart from "../components/LeadIntentBarChart";
import OutcomeDoughnutChart from "../components/OutcomeDoughnutChart";
import type { DashboardFilters, DashboardSummary, FilterOptions } from "../types/dashboard";

const NAV_SECTIONS = [
  { id: "exec", label: "Executive" },
  { id: "campaign", label: "Campaign & funnel" },
  { id: "accounts", label: "Accounts & industry" },
  { id: "agent", label: "AI agent & cost" },
  { id: "detail", label: "Lead detail" },
];

function toCsvValue(value: unknown): string {
  const s = value === null || value === undefined ? "" : String(value);
  return `"${s.replace(/"/g, '""')}"`;
}

export default function Dashboard() {
  const [filters, setFilters] = useState<DashboardFilters>({});
  const [filterOptions, setFilterOptions] = useState<FilterOptions | null>(null);
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loadingSummary, setLoadingSummary] = useState(true);
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    fetchFilterOptions().then(setFilterOptions);
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoadingSummary(true);
    fetchDashboardSummary(filters)
      .then((data) => {
        if (!cancelled) setSummary(data);
      })
      .finally(() => {
        if (!cancelled) setLoadingSummary(false);
      });
    return () => {
      cancelled = true;
    };
  }, [filters]);

  function handleFilterChange(patch: Partial<DashboardFilters>) {
    setFilters((prev) => ({ ...prev, ...patch }));
  }

  function handleReset() {
    setFilters({});
  }

  async function handleExportCsv() {
    setExporting(true);
    try {
      const result = await fetchCalls({ ...filters, limit: 5000, offset: 0 });
      const columns: (keyof (typeof result.items)[number])[] = [
        "full_name",
        "company_name",
        "industry",
        "outcome",
        "call_duration_secs",
        "lead_intent",
        "region",
        "campaign",
        "attempt_number",
        "start_time",
        "call_summary",
      ];
      const header = columns.join(",");
      const lines = result.items.map((row) => columns.map((c) => toCsvValue(row[c])).join(","));
      const csv = [header, ...lines].join("\n");
      const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `dashboard-export-${new Date().toISOString().slice(0, 10)}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    } finally {
      setExporting(false);
    }
  }

  return (
    <div style={{ maxWidth: 1320, margin: "0 auto", padding: 24 }}>
      <header style={{ marginBottom: 14 }}>
        <h1 style={{ fontSize: 20, fontWeight: 600, margin: 0 }}>AI voice calling — sales intelligence dashboard</h1>
        <div style={{ color: "#5c5a53", fontSize: 13, marginTop: 4 }}>
          Live from the sales_call_agent database — every number recomputes from the current filter set.
        </div>
      </header>

      <nav
        style={{
          display: "flex",
          gap: 6,
          flexWrap: "wrap",
          marginBottom: 22,
          position: "sticky",
          top: 0,
          background: "#f6f5f2",
          padding: "8px 0",
          zIndex: 5,
        }}
      >
        {NAV_SECTIONS.map((s) => (
          <a
            key={s.id}
            href={`#${s.id}`}
            style={{
              fontSize: 12.5,
              fontWeight: 600,
              color: "#5c5a53",
              textDecoration: "none",
              padding: "6px 12px",
              border: "1px solid #e3e1da",
              borderRadius: 20,
              background: "#fff",
            }}
          >
            {s.label}
          </a>
        ))}
      </nav>

      <FilterBar
        options={filterOptions}
        filters={filters}
        onChange={handleFilterChange}
        onReset={handleReset}
        onExportCsv={handleExportCsv}
        exporting={exporting}
      />

      {summary && (
        <>
          <section id="exec" style={{ marginBottom: 36, scrollMarginTop: 60 }}>
            <div style={{ fontSize: 16, fontWeight: 600, marginBottom: 4 }}>1. Executive summary</div>
            <div style={{ color: "#8c8a80", fontSize: 12.5, marginBottom: 14 }}>
              Campaign reach, outreach volume, pipeline, and data quality.
            </div>
            <KpiGrid kpis={summary.kpis} loading={loadingSummary} />
          </section>

          <section id="campaign" style={{ marginBottom: 36, scrollMarginTop: 60 }}>
            <div style={{ fontSize: 16, fontWeight: 600, marginBottom: 4 }}>2. Campaign &amp; conversion funnel</div>
            <div style={{ color: "#8c8a80", fontSize: 12.5, marginBottom: 14 }}>
              Real counts from the currently filtered dataset.
            </div>
            <div style={{ marginBottom: 16 }}>
              <FunnelCard funnel={summary.funnel} />
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1.1fr 1fr", gap: 16 }}>
              <OutcomeDoughnutChart data={summary.outcome_distribution} />
              <LeadIntentBarChart data={summary.lead_intent_distribution} />
            </div>
          </section>

          <section id="accounts" style={{ marginBottom: 36, scrollMarginTop: 60 }}>
            <div style={{ fontSize: 16, fontWeight: 600, marginBottom: 4 }}>3. Accounts &amp; industry intelligence</div>
            <div style={{ color: "#8c8a80", fontSize: 12.5, marginBottom: 14 }}>
              Account-level rollup — one company can have several contacts called separately.
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1.1fr 1fr", gap: 16, marginBottom: 16 }}>
              <IndustryBarChart data={summary.industry_breakdown} />
              <CompanyOutcomeStackedChart data={summary.company_outcomes} />
            </div>
            <AccountTable data={summary.accounts} loading={loadingSummary} />
          </section>

          <section id="agent" style={{ marginBottom: 36, scrollMarginTop: 60 }}>
            <div style={{ fontSize: 16, fontWeight: 600, marginBottom: 4 }}>4. AI agent performance &amp; cost</div>
            <div style={{ color: "#8c8a80", fontSize: 12.5, marginBottom: 14 }}>
              Cost figures are a real aggregate across every call in view, not a single sample.
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
              <DurationDistributionChart data={summary.duration_buckets} />
              <CostSummaryCard kpis={summary.kpis} />
            </div>
          </section>
        </>
      )}

      <div id="detail" style={{ scrollMarginTop: 60 }}>
        <div style={{ fontSize: 16, fontWeight: 600, marginBottom: 4, marginTop: 36 }}>5. Lead-level detail</div>
        <LeadDetailTable filters={filters} />
      </div>

      <footer style={{ color: "#8c8a80", fontSize: 11.5, textAlign: "center", padding: "24px 0 8px" }}>
        Sales Call Agent — live dashboard
      </footer>
    </div>
  );
}
