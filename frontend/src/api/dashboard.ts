import { apiClient } from "@/lib/api-client";
import type { DashboardClient } from "@/types";

export function getDashboardData(): Promise<DashboardClient[]> {
  return apiClient<{ clients: DashboardClient[] }>("/api/dashboard/").then(
    (res) => res.clients,
  );
}

export function triggerCveScan(clientId: number): Promise<void> {
  return apiClient<void>(`/api/clients/${clientId}/cve-scan`, {
    method: "POST",
  });
}

export function triggerAiSummary(clientId: number): Promise<void> {
  return apiClient<void>(`/api/clients/${clientId}/ai-summary`, {
    method: "POST",
  });
}
