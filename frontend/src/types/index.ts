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
export interface MonitorHealthIndicator {
  status: "ok" | "warn" | "crit" | "pending";
  label: string;
  value?: string | null;
  details?: Record<string, unknown> | null;
}

// Phase 1 compat -- use MonitorHealthIndicator going forward
export type HealthIndicator = MonitorHealthIndicator;

export interface SparklinePoint {
  time: string;
  ms: number;
}

export interface DashboardClient {
  id: number;
  name: string;
  health_status: {
    Uptime: MonitorHealthIndicator;
    SSL: MonitorHealthIndicator;
    Domain: MonitorHealthIndicator;
    CVE: MonitorHealthIndicator;
    Blacklist: MonitorHealthIndicator;
  };
  sparkline: SparklinePoint[];
  recent_alerts: Alert[];
  alert_summary: {
    critical: number;
    high: number;
    info: number;
    unread: number;
  };
}

// Monitor types (Phase 2)
export interface MonitorConfig {
  client_id: number;
  uptime_interval_minutes: number;
  blacklist_interval_minutes: number;
  telegram_muted: boolean;
}

export interface MonitorConfigUpdate {
  uptime_interval_minutes?: number;
  blacklist_interval_minutes?: number;
  telegram_muted?: boolean;
}

export interface OperatorSettings {
  telegram_chat_id: string | null;
  telegram_enabled: boolean;
}

export interface OperatorSettingsUpdate {
  telegram_chat_id?: string | null;
  telegram_enabled?: boolean;
}

// Phase 3 — AI Summary
export interface AiSummaryData {
  content: string;
  model_used: string;
  generated_at: string;
}
