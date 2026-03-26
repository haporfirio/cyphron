import { apiClient } from "@/lib/api-client";
import type { DashboardClient } from "@/types";

export function getDashboardData(): Promise<DashboardClient[]> {
  return apiClient<{ clients: DashboardClient[] }>("/api/dashboard/").then(
    (res) => res.clients,
  );
}

export function triggerCveScan(clientId: number): Promise<void> {
  return apiClient<void>(`/api/monitors/cve/scan/${clientId}`, {
    method: "POST",
  });
}

export function getCveScanStatus(
  clientId: number,
): Promise<{ scanning: boolean }> {
  return apiClient<{ scanning: boolean }>(
    `/api/monitors/cve/scan/${clientId}/status`,
  );
}

export function triggerAiSummary(clientId: number): Promise<void> {
  return apiClient<void>(`/api/monitors/ai/summary/${clientId}`, {
    method: "POST",
  });
}
