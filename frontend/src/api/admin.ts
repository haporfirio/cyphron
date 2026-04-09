import { apiClient } from "@/lib/api-client";
import type {
  AdminMetricsResponse,
  AdminClientRow,
  PlanData,
  SystemHealthResponse,
} from "@/types";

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
