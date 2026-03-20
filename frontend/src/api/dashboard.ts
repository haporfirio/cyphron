import { apiClient } from "@/lib/api-client";
import type { DashboardClient } from "@/types";

export function getDashboardData(): Promise<DashboardClient[]> {
  return apiClient<{ clients: DashboardClient[] }>("/api/dashboard/").then(
    (res) => res.clients,
  );
}
