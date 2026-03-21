import { apiClient } from "@/lib/api-client";
import type {
  MonitorConfig,
  MonitorConfigUpdate,
  SparklinePoint,
} from "@/types";

export async function getMonitorConfig(
  clientId: number,
): Promise<MonitorConfig> {
  return apiClient<MonitorConfig>(`/api/monitors/config/${clientId}`);
}

export async function updateMonitorConfig(
  clientId: number,
  data: MonitorConfigUpdate,
): Promise<MonitorConfig> {
  return apiClient<MonitorConfig>(`/api/monitors/config/${clientId}`, {
    method: "PUT",
    body: JSON.stringify(data),
  });
}

export async function getSparklineData(
  clientId: number,
): Promise<SparklinePoint[]> {
  return apiClient<SparklinePoint[]>(`/api/monitors/sparkline/${clientId}`);
}
