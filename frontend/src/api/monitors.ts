import { apiClient } from "@/lib/api-client";
import type {
  CveFinding,
  DetectedTechnology,
  LogDetection,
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

// Phase 3: CVE endpoints

export async function triggerCveScan(
  clientId: number,
): Promise<{ message: string }> {
  return apiClient<{ message: string }>(`/api/monitors/cve/scan/${clientId}`, {
    method: "POST",
  });
}

export async function getCveFindings(clientId: number): Promise<{
  summary: { critical: number; high: number; medium: number; low: number };
  findings: CveFinding[];
  technologies: DetectedTechnology[];
  last_scan: string | null;
}> {
  return apiClient(`/api/monitors/cve/${clientId}`);
}

// Phase 3: AI Summary endpoints

export async function triggerAiSummary(
  clientId: number,
): Promise<{ message: string }> {
  return apiClient<{ message: string }>(
    `/api/monitors/ai/summary/${clientId}`,
    { method: "POST" },
  );
}

export async function triggerAlertAiSummary(
  alertId: number,
): Promise<{ message: string }> {
  return apiClient<{ message: string }>(
    `/api/monitors/ai/summary/alert/${alertId}`,
    { method: "POST" },
  );
}

// Phase 3: Log detection endpoints

export async function getLogDetections(
  clientId: number,
  params?: { hours?: number; offset?: number; limit?: number },
): Promise<{
  detections: LogDetection[];
  total: number;
  offset: number;
  limit: number;
}> {
  const searchParams = new URLSearchParams();
  if (params?.hours) searchParams.set("hours", String(params.hours));
  if (params?.offset) searchParams.set("offset", String(params.offset));
  if (params?.limit) searchParams.set("limit", String(params.limit));
  const qs = searchParams.toString();
  return apiClient(
    `/api/monitors/logs/${clientId}/detections${qs ? `?${qs}` : ""}`,
  );
}
