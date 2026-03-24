import { apiClient } from "@/lib/api-client";
import type {
  Report,
  ReportCreateRequest,
  ReportListItem,
  ReportUpdateRequest,
} from "@/types";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

export function listReports(
  clientId?: number,
  status?: string,
): Promise<ReportListItem[]> {
  const params = new URLSearchParams();
  if (clientId) params.set("client_id", String(clientId));
  if (status) params.set("status", status);
  const qs = params.toString();
  return apiClient<ReportListItem[]>(`/api/reports/${qs ? `?${qs}` : ""}`);
}

export function getReport(id: number): Promise<Report> {
  return apiClient<Report>(`/api/reports/${id}`);
}

export function createReport(data: ReportCreateRequest): Promise<Report> {
  return apiClient<Report>("/api/reports/", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function updateReport(
  id: number,
  data: ReportUpdateRequest,
): Promise<Report> {
  return apiClient<Report>(`/api/reports/${id}`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export function deleteReport(id: number): Promise<void> {
  return apiClient<void>(`/api/reports/${id}`, {
    method: "DELETE",
  });
}

export function getPreviewUrl(id: number): string {
  return `${API_BASE}/api/reports/${id}/preview`;
}

export function getPdfUrl(id: number): string {
  return `${API_BASE}/api/reports/${id}/pdf`;
}
