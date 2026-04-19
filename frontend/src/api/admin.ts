import { apiClient } from "@/lib/api-client";
import type {
  AdminMetricsResponse,
  AdminClientRow,
  PlanData,
  SystemHealthResponse,
} from "@/types";

// Phase 14-03: D-13 — activate response carries warnings for scans whose
// Celery dispatch failed. The backend never raises, so the operator UI can
// show a "ativado com avisos" toast instead of blocking activation.
export interface ActivateClientWarning {
  scan: string;
  reason: string;
}

export interface ActivateClientResponse {
  setup_status: string;
  scans_dispatched: string[];
  warnings: ActivateClientWarning[];
}

export function activateClient(clientId: number): Promise<ActivateClientResponse> {
  return apiClient<ActivateClientResponse>(
    `/api/clients/${clientId}/activate`,
    { method: "POST" },
  );
}

export function getAdminMetrics(): Promise<AdminMetricsResponse> {
  return apiClient<AdminMetricsResponse>("/api/admin/metrics");
}

export async function getAdminClients(): Promise<AdminClientRow[]> {
  const res = await apiClient<{ clients: AdminClientRow[] }>("/api/admin/clients");
  return res.clients;
}

export function sendCheckoutLink(
  clientId: number,
): Promise<{ status: string; email: string }> {
  return apiClient<{ status: string; email: string }>(
    `/api/admin/clients/${clientId}/send-checkout-link`,
    { method: "POST" },
  );
}

export interface ActivateManualResponse {
  status: string;
  client_id: number;
  email: string;
  invitation_created: boolean;
  email_sent: boolean;
}

export function activateClientManually(
  clientId: number,
): Promise<ActivateManualResponse> {
  return apiClient<ActivateManualResponse>(
    `/api/admin/clients/${clientId}/activate-manual`,
    { method: "POST" },
  );
}

export interface RenewManualResponse {
  status: string;
  client_id: number;
  email: string;
  current_period_end: string;
  email_sent: boolean;
}

export function renewClientManually(
  clientId: number,
): Promise<RenewManualResponse> {
  return apiClient<RenewManualResponse>(
    `/api/admin/clients/${clientId}/renew-manual`,
    { method: "POST" },
  );
}

// Phase 14-02 D-07: admin dispatches Monthly Advisor generation for one
// client. LGPD Art. 46 — the response contains ONLY the dispatch status,
// NEVER the advisor content. The advisor is written by the Celery worker
// directly to AiSummary and is only visible to the authenticated client.
export interface TriggerAdvisorResponse {
  status: string;
  client_id: number;
}

export function triggerMonthlyAdvisor(
  clientId: number,
): Promise<TriggerAdvisorResponse> {
  return apiClient<TriggerAdvisorResponse>(
    `/api/admin/clients/${clientId}/generate-advisor`,
    { method: "POST" },
  );
}

export function deleteClient(clientId: number): Promise<{ status: string; client_id: number }> {
  return apiClient<{ status: string; client_id: number }>(
    `/api/admin/clients/${clientId}`,
    { method: "DELETE" },
  );
}

export function getAdminPlans(): Promise<PlanData[]> {
  return apiClient<PlanData[]>("/api/admin/plans");
}

export function createPlan(data: Partial<PlanData>): Promise<PlanData> {
  return apiClient<PlanData>("/api/admin/plans", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function updatePlan(
  planId: number,
  data: Partial<PlanData>,
): Promise<PlanData> {
  return apiClient<PlanData>(`/api/admin/plans/${planId}`, {
    method: "PUT",
    body: JSON.stringify(data),
  });
}

export function deactivatePlan(planId: number): Promise<PlanData> {
  return apiClient<PlanData>(`/api/admin/plans/${planId}/deactivate`, {
    method: "PATCH",
  });
}

export function getSystemHealth(): Promise<SystemHealthResponse> {
  return apiClient<SystemHealthResponse>("/api/admin/system-health");
}
