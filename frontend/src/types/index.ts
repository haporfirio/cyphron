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
    Logs?: MonitorHealthIndicator;
  };
  sparkline: SparklinePoint[];
  recent_alerts: Alert[];
  alert_summary: {
    critical: number;
    high: number;
    info: number;
    unread: number;
  };
  cve_data?: CveData;
  log_data?: LogData;
  cloudflare_data?: CloudflareData | null;
  ai_summary?: AiSummaryData | null;
}

// Phase 3 types
export interface CveFinding {
  id: number;
  cve_id: string;
  technology_name: string;
  technology_version: string | null;
  description: string;
  cvss_score: number | null;
  cvss_severity: string | null;
  nvd_url: string;
  found_at: string;
}

export interface DetectedTechnology {
  id: number;
  name: string;
  version: string | null;
  category: string;
}

export interface LogDetection {
  id: number;
  detection_type: string;
  severity: string;
  source_ip: string | null;
  path: string | null;
  description: string;
  count: number;
  detected_at: string;
}

export interface LogVolumePoint {
  time: string;
  count: number;
}

export interface CveData {
  findings: CveFinding[];
  technologies: DetectedTechnology[];
  last_scan: string | null;
  next_scan: string | null;
  severity_counts: {
    critical: number;
    high: number;
    medium: number;
    low: number;
  };
}

export interface LogData {
  volume: LogVolumePoint[];
  detections: LogDetection[];
  detection_count: number;
  baseline_avg: number | null;
  baseline_days: number;
  has_api_key: boolean;
}

export interface CloudflareData {
  waf: { events: Array<Record<string, unknown>>; count: number };
  ddos: { mitigated_count: number; details: Record<string, unknown> | null };
  bots: { automated: number; likely_automated: number; human: number };
  bandwidth: { total: string; cached: string; cache_pct: number };
  last_pull: string;
  error?: string;
}

export interface AiSummaryData {
  content: string;
  model_used: string;
  generated_at: string;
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
