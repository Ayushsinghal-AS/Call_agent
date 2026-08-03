export interface DashboardFilters {
  outcome?: string;
  industry?: string;
  lead_intent?: string;
  campaign?: string;
  region?: string;
  sales_owner?: string;
  date_from?: string; // YYYY-MM-DD
  date_to?: string;
  attempt_number?: number;
  search?: string;
}

export interface FilterOptions {
  outcomes: string[];
  industries: string[];
  lead_intents: string[];
  campaigns: string[];
  regions: string[];
  sales_owners: string[];
}

export interface KpiSummary {
  leads_called: number;
  unique_companies: number;
  total_calls: number;
  live_conversation_rate: number;
  meetings_booked: number;
  meetings_booked_rate: number;
  voicemail_rate: number;
  dnc_rate: number;
  undetermined_rate: number;
  avg_call_duration_secs: number;
  total_call_duration_secs: number;
  avg_cost_per_call: number | null;
  avg_cost_per_meeting_booked: number | null;
}

export interface FunnelStage {
  stage: string;
  count: number;
}

export interface CountItem {
  label: string;
  count: number;
}

export interface CompanyOutcomeItem {
  company: string;
  outcome: string;
  count: number;
}

export interface AccountRow {
  company: string;
  industry: string | null;
  contacts_called: number;
  connected_live: number;
  voicemail: number;
  booked: number;
}

export interface DashboardSummary {
  kpis: KpiSummary;
  funnel: FunnelStage[];
  outcome_distribution: CountItem[];
  lead_intent_distribution: CountItem[];
  industry_breakdown: CountItem[];
  company_outcomes: CompanyOutcomeItem[];
  duration_buckets: CountItem[];
  accounts: AccountRow[];
}

export interface CallDetail {
  conversation_id: string;
  full_name: string | null;
  company_name: string | null;
  industry: string | null;
  outcome: string | null;
  call_connected: boolean;
  call_duration_secs: number | null;
  lead_intent: string | null;
  start_time: string | null;
  campaign: string | null;
  region: string | null;
  sales_owner: string | null;
  attempt_number: number;
  call_summary: string | null;
}

export interface PaginatedCalls {
  items: CallDetail[];
  total: number;
  limit: number;
  offset: number;
}

export const OUTCOME_COLORS: Record<string, string> = {
  voicemail: "#eda100",
  undetermined: "#2a78d6",
  no_answer_conversation: "#898781",
  no_answer: "#898781",
  dnc_requested: "#e34948",
  declined: "#e34948",
  booked: "#0f6e56",
  rescheduled: "#7f77dd",
  wrong_number: "#5f5e5a",
  busy: "#c9822a",
  invalid_number: "#a32d2d",
  carrier_server_error: "#a32d2d",
};
