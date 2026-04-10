/**
 * Client dashboard API functions (Phase 10).
 * All calls use clientApiClient which adds Supabase Bearer token.
 */
import { clientApiClient } from "@/api/client-auth"
import { supabase } from "@/lib/supabase"
import type {
  ClientOverviewResponse,
  ClientAlertsResponse,
  ClientReportsResponse,
  LGPDComplianceResponse,
  AISummaryHistoryResponse,
  MonthlyAdvisorResponse,
  ProfileResponse,
  NotificationPreferencesResponse,
  BillingInfo,
} from "@/types"

// ---------------------------------------------------------------------------
// Phase 14 — Client CVE dashboard types (D-01..D-05)
// ---------------------------------------------------------------------------

export type CveSeverity = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW"

export interface CveFindingData {
  id: number
  cve_id: string
  description: string
  cvss_score: number | null
  severity: CveSeverity
  published: string | null
  nvd_url: string
  technology_id: number
  technology_name: string
  /** Always null per Phase 14 amendment 1 (model lacks column). */
  fixed_version: string | null
  /** Template string synthesized at API layer. */
  remediation: string
  found_at: string
  last_checked: string
}

export interface TechnologyCveGroup {
  technology_id: number
  technology_name: string
  critical_count: number
  high_count: number
  medium_count: number
  low_count: number
  findings: CveFindingData[]
}

export interface ClientCveResponse {
  total: number
  groups: TechnologyCveGroup[]
  indicator: {
    status: "ok" | "warn" | "crit" | "pending"
    label: string
    value: string | null
    details?: Record<string, unknown> | null
  }
}

// --- Dashboard Overview ---
export function getClientOverview(): Promise<ClientOverviewResponse> {
  return clientApiClient<ClientOverviewResponse>("/api/client/dashboard/overview")
}

// --- CVEs (Phase 14, VULN-01) ---
export function getClientCves(params?: {
  severity?: CveSeverity
  technology_id?: number
}): Promise<ClientCveResponse> {
  const searchParams = new URLSearchParams()
  if (params?.severity) searchParams.set("severity", params.severity)
  if (params?.technology_id !== undefined) {
    searchParams.set("technology_id", String(params.technology_id))
  }
  const qs = searchParams.toString()
  return clientApiClient<ClientCveResponse>(
    `/api/client/cves${qs ? `?${qs}` : ""}`,
  )
}

// --- Alerts ---
export function getClientAlerts(params?: {
  severity?: string
  limit?: number
  offset?: number
}): Promise<ClientAlertsResponse> {
  const searchParams = new URLSearchParams()
  if (params?.severity) searchParams.set("severity", params.severity)
  if (params?.limit !== undefined) searchParams.set("limit", String(params.limit))
  if (params?.offset !== undefined) searchParams.set("offset", String(params.offset))
  const qs = searchParams.toString()
  return clientApiClient<ClientAlertsResponse>(
    `/api/client/alerts${qs ? `?${qs}` : ""}`
  )
}

// --- Reports ---
export function getClientReports(): Promise<ClientReportsResponse> {
  return clientApiClient<ClientReportsResponse>("/api/client/reports")
}

export async function downloadReportPdf(reportId: number): Promise<void> {
  const { data: { session } } = await supabase.auth.getSession()
  if (!session?.access_token) throw new Error("Not authenticated")

  const API_BASE = import.meta.env.VITE_API_URL || ""
  const response = await fetch(`${API_BASE}/api/client/reports/${reportId}/pdf`, {
    headers: { Authorization: `Bearer ${session.access_token}` },
  })

  if (!response.ok) {
    throw new Error("Erro ao baixar o relatorio. Tente novamente em alguns instantes.")
  }

  const blob = await response.blob()
  const url = window.URL.createObjectURL(blob)
  const a = document.createElement("a")
  a.href = url
  a.download = `cyphron-relatorio-${reportId}.pdf`
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  window.URL.revokeObjectURL(url)
}

// --- LGPD ---
export function getClientLGPD(): Promise<LGPDComplianceResponse> {
  return clientApiClient<LGPDComplianceResponse>("/api/client/lgpd")
}

// --- AI Summaries ---
export function getClientAISummaries(limit?: number): Promise<AISummaryHistoryResponse> {
  const qs = limit ? `?limit=${limit}` : ""
  return clientApiClient<AISummaryHistoryResponse>(`/api/client/ai-summaries/daily${qs}`)
}

export function getClientMonthlyAdvisors(limit?: number): Promise<MonthlyAdvisorResponse> {
  const qs = limit ? `?limit=${limit}` : ""
  return clientApiClient<MonthlyAdvisorResponse>(`/api/client/ai-summaries/monthly-advisor${qs}`)
}

// --- Settings ---
export function getClientProfile(): Promise<ProfileResponse> {
  return clientApiClient<ProfileResponse>("/api/client/settings/profile")
}

export function updateClientProfile(data: {
  name?: string
  email?: string
}): Promise<ProfileResponse> {
  return clientApiClient<ProfileResponse>("/api/client/settings/profile", {
    method: "PUT",
    body: JSON.stringify(data),
  })
}

export function getClientNotifications(): Promise<NotificationPreferencesResponse> {
  return clientApiClient<NotificationPreferencesResponse>("/api/client/settings/notifications")
}

export function updateClientNotifications(data: {
  email_notifications_enabled: boolean
  notification_severity_threshold: string
}): Promise<NotificationPreferencesResponse> {
  return clientApiClient<NotificationPreferencesResponse>("/api/client/settings/notifications", {
    method: "PUT",
    body: JSON.stringify(data),
  })
}

// --- Billing (Phase 12, BILL-03) ---
export function getBillingInfo(): Promise<BillingInfo> {
  return clientApiClient<BillingInfo>("/api/client/billing/info")
}

export function createPortalSession(): Promise<{ portal_url: string }> {
  return clientApiClient<{ portal_url: string }>("/api/client/billing/portal-session", { method: "POST" })
}
