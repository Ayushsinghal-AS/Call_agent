import type {
  DashboardFilters,
  DashboardSummary,
  FilterOptions,
  PaginatedCalls,
} from "../types/dashboard";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

function buildQuery(params: Record<string, string | number | undefined>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, String(value));
    }
  }
  const qs = search.toString();
  return qs ? `?${qs}` : "";
}

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`);
  if (!response.ok) {
    const body = await response.text();
    throw new Error(`Request to ${path} failed (${response.status}): ${body}`);
  }
  return response.json() as Promise<T>;
}

export function fetchFilterOptions(): Promise<FilterOptions> {
  return getJson<FilterOptions>("/dashboard/filter-options");
}

export function fetchDashboardSummary(filters: DashboardFilters): Promise<DashboardSummary> {
  const query = buildQuery({ ...filters });
  return getJson<DashboardSummary>(`/dashboard/summary${query}`);
}

export interface CallsQuery extends DashboardFilters {
  sort_by?: string;
  sort_dir?: "asc" | "desc";
  limit?: number;
  offset?: number;
}

export function fetchCalls(query: CallsQuery): Promise<PaginatedCalls> {
  const qs = buildQuery({ ...query });
  return getJson<PaginatedCalls>(`/calls${qs}`);
}
