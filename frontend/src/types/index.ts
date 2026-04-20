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
  email: string;
  api_key: string | null;
  expected_countries: string[] | null;
  domains: Domain[];
  endpoints: Endpoint[];
  created_at: string;
  updated_at: string | null;
  email_alerts_enabled: boolean;
  email_report_enabled: boolean;
  setup_status: "pending" | "active" | "suspended";
}

export interface ClientListItem {
  id: number;
  name: string;
  email: string;
  domain_count: number;
  endpoint_count: number;
  created_at: string;
  email_alerts_enabled: boolean;
  email_report_enabled: boolean;
  setup_status: "pending" | "active" | "suspended";
}

export interface ClientCreateRequest {
  name: string;
  email: string;
  domains: { domain: string }[];
  endpoints: { url: string }[];
}

export interface ClientUpdateRequest {
  name?: string;
  email?: string;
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
  ai_summary: AiSummaryData | null;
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

// Phase 3: CVE types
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

// Phase 3: Log types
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

// Phase 3: Cloudflare types
export interface CloudflareData {
  waf: {
    events: Array<{
      action: string;
      source_ip: string;
      rule_id: string;
      path: string;
      datetime: string;
    }>;
    count?: number;
  } | null;
  ddos: { mitigated_requests: number; attacks_count: number } | null;
  bots: {
    automated_pct: number;
    likely_automated_pct: number;
    human_pct: number;
  } | null;
  bandwidth: {
    total_bytes: number;
    cached_bytes: number;
    cache_pct: number;
  } | null;
  last_pull: string | null;
  error?: string;
}

// Phase 3: AI Summary types
export interface AiSummaryData {
  content: string;
  model_used: string;
  generated_at: string;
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
    Logs?: MonitorHealthIndicator | null;
  };
  sparkline: SparklinePoint[];
  recent_alerts: Alert[];
  alert_summary: {
    critical: number;
    high: number;
    info: number;
    unread: number;
  };
  cve_data: {
    summary: { critical: number; high: number; medium: number; low: number };
    findings: CveFinding[];
    technologies: DetectedTechnology[];
    last_scan: string | null;
  } | null;
  log_data: {
    volume_sparkline: LogVolumePoint[];
    detection_summary: Record<string, number>;
    recent_detections: LogDetection[];
    baseline: { avg: number; learning_days: number };
  } | null;
  cloudflare_data: CloudflareData | null;
  ai_summary: AiSummaryData | null;
  security_score: {
    total: number;
    level: "critical" | "attention" | "good" | "excellent";
    categories: Record<string, { name: string; score: number; weight: number }>;
    penalties: Array<string | { reason: string; points: number }>;
    calculated_at: string;
  } | null;
}

// Phase 3: Derived convenience types for components
export type CveData = NonNullable<DashboardClient["cve_data"]>;
export type LogData = NonNullable<DashboardClient["log_data"]>;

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

// Phase 11: Invitation types
export interface ValidateTokenResponse {
  valid: boolean;
  email: string;
  company_name: string;
  error_state: string;
}

export interface ActivateAccountRequest {
  token: string;
  password: string;
  name: string;
}

export interface ActivateAccountResponse {
  message: string;
  email: string;
}

export interface CreateInvitationRequest {
  email: string;
  client_id: number;
}

export interface CreateInvitationResponse {
  message: string;
  email: string;
  expires_at: string;
  email_sent: boolean;
}

// Reports
export type ReportStatus = "draft" | "published";

export interface ReportSection {
  key: string;
  heading: string;
  content: string;
  enabled: boolean;
  ai_generated?: boolean;
}

export interface ReportListItem {
  id: number;
  client_id: number;
  client_name: string | null;
  period_start: string;
  period_end: string;
  status: ReportStatus;
  security_score: number | null;
  created_at: string;
}

export interface Report extends ReportListItem {
  score_breakdown: Record<string, unknown> | null;
  sections: ReportSection[];
  updated_at: string | null;
}

export interface ReportCreateRequest {
  client_id: number;
  ai_prefill: boolean;
}

export interface ReportSectionUpdate {
  key: string;
  heading?: string;
  enabled?: boolean;
  content?: string;
}

export interface ReportUpdateRequest {
  sections?: ReportSectionUpdate[];
  status?: ReportStatus;
}

// Admin Panel (Phase 12)
export interface AdminMetricsResponse {
  total_clients: number;
  mrr_cents: number;
  mrr_display: string;
  plan_distribution: { plan_name: string; count: number }[];
  recent_signups_30d: number;
  active_plans_count: number;
  recent_clients: {
    id: number;
    name: string;
    email: string;
    created_at: string;
    setup_status: string;
  }[];
}

export interface AdminClientRow {
  id: number;
  name: string;
  email: string;
  plan_name: string | null;
  subscription_status: string | null;
  subscription_source: "manual" | "stripe" | null;
  current_period_end: string | null;
  created_at: string;
  setup_status: string;
}

export interface PlanData {
  id: number;
  name: string;
  slug: string;
  stripe_price_id: string | null;
  stripe_setup_price_id: string | null;
  setup_fee_cents: number;
  monthly_price_cents: number;
  max_domains: number;
  max_endpoints: number;
  monitor_interval_minutes: number;
  features: Record<string, unknown> | null;
  is_active: boolean;
  display_order: number;
  created_at: string;
}

export interface SystemHealthResponse {
  celery: {
    workers: string[];
    worker_count: number;
    active_tasks: number;
    registered_tasks: string[];
    error?: string;
  };
  redis: { connected: boolean };
  beat_schedule: string[];
}

export interface BillingInfo {
  plan_name: string;
  plan_slug: string;
  status: string;
  next_billing_date: string | null;
  stripe_customer_id: string;
}

// ---------------------------------------------------------------------------
// Phase 14 (14-01 deviation, Rule 3): add missing shared client types used
// across dashboard pages. These mirror backend/app/schemas/client_dashboard.py.
// Added here to unblock `tsc -b` which was failing on pre-existing imports of
// these names from `@/types` — without them the Phase 14-01 build cannot be
// validated.
// ---------------------------------------------------------------------------

export interface ScoreTrendPoint {
  date: string;
  score: number;
}

export interface ScoreData {
  overall_score: number;
  calculated_at: string;
  quality_label: string; // "Excelente" | "Atenção" | "Crítico"
}

export interface ClientAlertData {
  id: number;
  title: string;
  description: string | null;
  severity: string;
  status: string;
  alert_type: string | null;
  recommended_action: string | null;
  created_at: string;
  resolved_at: string | null;
}

export interface AISummaryData {
  id: number;
  content: string;
  summary_type: string;
  generated_at: string;
  model_used: string | null;
}

export interface MonthlyAdvisorData {
  id: number;
  content: string;
  generated_at: string;
  model_used: string | null;
}

export interface ClientOverviewResponse {
  security_score: ScoreData | null;
  score_trend: ScoreTrendPoint[];
  health_status: Record<string, MonitorHealthIndicator>;
  recent_alerts: ClientAlertData[];
  ai_summary: AISummaryData | null;
  cloudflare_data: CloudflareData | null;
  greeting: string;
}

export interface ClientAlertsResponse {
  alerts: ClientAlertData[];
  total: number;
}

export interface ClientReportData {
  id: number;
  title: string;
  report_type: string;
  status: string;
  score_breakdown: Record<string, unknown> | null;
  created_at: string;
  is_auto_generated: boolean;
}

export interface ClientReportsResponse {
  reports: ClientReportData[];
}

export interface LGPDMonitorMapping {
  monitor_type: string;
  label: string;
  status: string;
}

export interface LGPDArticleStatus {
  article: string;
  title: string;
  description: string;
  monitors: LGPDMonitorMapping[];
  compliance_status: string;
  compliance_percentage: number;
}

export interface LGPDComplianceResponse {
  articles: LGPDArticleStatus[];
}

export interface AISummaryHistoryResponse {
  summaries: AISummaryData[];
}

export interface MonthlyAdvisorResponse {
  advisors: MonthlyAdvisorData[];
}

export interface ProfileResponse {
  id: number;
  name: string;
  email: string;
  company_name: string;
  email_notifications_enabled: boolean;
  notification_severity_threshold: string;
}

export interface NotificationPreferencesResponse {
  email_notifications_enabled: boolean;
  notification_severity_threshold: string;
}
