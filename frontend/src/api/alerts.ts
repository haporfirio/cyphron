import { apiClient } from "@/lib/api-client";
import type { Alert, AlertListResponse, AlertSummary, AlertUpdateRequest } from "@/types";

export function listAlerts(params?: {
  client_id?: number;
  severity?: string;
  status?: string;
  limit?: number;
  offset?: number;
}): Promise<AlertListResponse> {
  const searchParams = new URLSearchParams();
  if (params?.client_id != null)
    searchParams.set("client_id", String(params.client_id));
  if (params?.severity) searchParams.set("severity", params.severity);
  if (params?.status) searchParams.set("status", params.status);
  if (params?.limit != null)
    searchParams.set("limit", String(params.limit));
  if (params?.offset != null)
    searchParams.set("offset", String(params.offset));

  const qs = searchParams.toString();
  return apiClient<AlertListResponse>(`/api/alerts/${qs ? `?${qs}` : ""}`);
}

export function getAlert(id: number): Promise<Alert> {
  return apiClient<Alert>(`/api/alerts/${id}`);
}

export function updateAlert(
  id: number,
  data: AlertUpdateRequest,
): Promise<Alert> {
  return apiClient<Alert>(`/api/alerts/${id}`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export function getAlertSummary(clientId?: number): Promise<AlertSummary> {
  const qs = clientId != null ? `?client_id=${clientId}` : "";
  return apiClient<AlertSummary>(`/api/alerts/summary${qs}`);
}

export function getUnreadCount(): Promise<{ count: number }> {
  return apiClient<{ count: number }>("/api/alerts/unread-count");
}

export function notifyClient(
  id: number,
  message: string,
): Promise<{ status: string }> {
  return apiClient<{ status: string }>(`/api/alerts/${id}/notify`, {
    method: "POST",
    body: JSON.stringify({ message }),
  });
}

export function deleteAlert(id: number): Promise<void> {
  return apiClient<void>(`/api/alerts/${id}`, { method: "DELETE" });
}

export function bulkDeleteAlerts(
  ids: number[],
): Promise<{ deleted: number }> {
  return apiClient<{ deleted: number }>("/api/alerts/bulk", {
    method: "DELETE",
    body: JSON.stringify({ ids }),
  });
}
