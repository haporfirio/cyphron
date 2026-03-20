// Auth
export interface User {
  id: number;
  email: string;
  name: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  user: User;
}

// Clients
export interface Domain {
  id: number;
  domain: string;
}

export interface Endpoint {
  id: number;
  url: string;
}

export interface Client {
  id: number;
  name: string;
  contact_email: string;
  domains: Domain[];
  endpoints: Endpoint[];
  created_at: string;
  updated_at: string | null;
}

export interface ClientListItem {
  id: number;
  name: string;
  contact_email: string;
  domain_count: number;
  endpoint_count: number;
  created_at: string;
}

export interface ClientCreateRequest {
  name: string;
  contact_email: string;
  domains: { domain: string }[];
  endpoints: { url: string }[];
}

export interface ClientUpdateRequest {
  name?: string;
  contact_email?: string;
  domains?: { domain: string }[];
  endpoints?: { url: string }[];
}

// Alerts
export type AlertSeverity = "info" | "high" | "critical";
export type AlertStatus = "unread" | "read" | "resolved";

export interface Alert {
  id: number;
  client_id: number;
  client_name: string;
  severity: AlertSeverity;
  status: AlertStatus;
  alert_type: string;
  title: string;
  description: string;
  technical_data: Record<string, unknown> | null;
  recommended_action: string | null;
  operator_notes: string | null;
  created_at: string;
  read_at: string | null;
  resolved_at: string | null;
}

export interface AlertListResponse {
  alerts: Alert[];
  total: number;
}

export interface AlertSummary {
  critical_count: number;
  high_count: number;
  info_count: number;
  unread_count: number;
  total_30d: number;
}

export interface AlertUpdateRequest {
  status?: AlertStatus;
  operator_notes?: string;
}

// Dashboard
export interface HealthIndicator {
  status: "ok" | "warn" | "crit" | "pending";
  label: string;
}

export interface DashboardClient {
  id: number;
  name: string;
  health_status: {
    Uptime: HealthIndicator;
    SSL: HealthIndicator;
    CVE: HealthIndicator;
    Blacklist: HealthIndicator;
  };
  recent_alerts: Alert[];
  alert_summary: {
    critical: number;
    high: number;
    info: number;
    unread: number;
  };
}
