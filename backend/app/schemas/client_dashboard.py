"""Pydantic schemas for client dashboard API responses (Phase 10)."""
import datetime
from pydantic import BaseModel, ConfigDict


class HealthIndicator(BaseModel):
    status: str   # "ok" | "warn" | "crit" | "pending"
    label: str
    value: str | None
    details: dict | None = None


class ScoreData(BaseModel):
    overall_score: int
    calculated_at: datetime.datetime
    quality_label: str   # "Excelente" | "Atencao" | "Critico"

    model_config = ConfigDict(from_attributes=True)


class ScoreTrendPoint(BaseModel):
    date: str     # dd/MM format
    score: int


class AISummaryData(BaseModel):
    id: int
    content: str
    summary_type: str
    generated_at: datetime.datetime
    model_used: str | None = None

    model_config = ConfigDict(from_attributes=True)


class ClientAlertData(BaseModel):
    id: int
    title: str
    description: str | None = None
    severity: str
    status: str
    alert_type: str | None = None
    recommended_action: str | None = None
    created_at: datetime.datetime
    resolved_at: datetime.datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class CloudflareDataResponse(BaseModel):
    """Aggregated latest-snapshot data from the CF integration.

    Built from up to four cloudflare_snapshots rows (one per snapshot_type)
    picked by most-recent pulled_at. Any of these sub-objects can be None if
    that snapshot_type has never been collected; error is populated when the
    pull ran but failed (e.g. token revoked after save).
    """

    waf: dict | None = None
    ddos: dict | None = None
    bots: dict | None = None
    bandwidth: dict | None = None
    last_pull: str | None = None
    error: str | None = None


class ClientOverviewResponse(BaseModel):
    security_score: ScoreData | None
    score_trend: list[ScoreTrendPoint]
    health_status: dict[str, HealthIndicator]
    recent_alerts: list[ClientAlertData]
    ai_summary: AISummaryData | None
    cloudflare_data: CloudflareDataResponse | None = None
    greeting: str


class ClientAlertsResponse(BaseModel):
    alerts: list[ClientAlertData]
    total: int


class ClientReportData(BaseModel):
    id: int
    title: str
    report_type: str
    status: str
    score_breakdown: dict | None = None
    created_at: datetime.datetime
    is_auto_generated: bool = False

    model_config = ConfigDict(from_attributes=True)


class ClientReportsResponse(BaseModel):
    reports: list[ClientReportData]


class LGPDMonitorMapping(BaseModel):
    monitor_type: str
    label: str
    status: str   # "ok" | "warn" | "crit" | "pending"


class LGPDArticleStatus(BaseModel):
    article: str         # "Art. 46"
    title: str
    description: str
    monitors: list[LGPDMonitorMapping]
    compliance_status: str  # "conforme" | "parcial" | "nao_conforme"
    compliance_percentage: int  # 0-100


class LGPDComplianceResponse(BaseModel):
    articles: list[LGPDArticleStatus]


class AISummaryHistoryResponse(BaseModel):
    summaries: list[AISummaryData]


class MonthlyAdvisorData(BaseModel):
    id: int
    content: str
    generated_at: datetime.datetime
    model_used: str | None = None

    model_config = ConfigDict(from_attributes=True)


class MonthlyAdvisorResponse(BaseModel):
    advisors: list[MonthlyAdvisorData]


class ProfileUpdateRequest(BaseModel):
    name: str | None = None
    email: str | None = None


class PasswordChangeRequest(BaseModel):
    """Note: actual password change goes through Supabase client-side.
    This schema is for any backend-side validation if needed."""
    current_password: str
    new_password: str


class NotificationPreferencesRequest(BaseModel):
    email_notifications_enabled: bool
    notification_severity_threshold: str  # "all" | "critical" | "high" | "medium"


class NotificationPreferencesResponse(BaseModel):
    email_notifications_enabled: bool
    notification_severity_threshold: str

    model_config = ConfigDict(from_attributes=True)


class ProfileResponse(BaseModel):
    id: int
    name: str
    email: str
    company_name: str
    email_notifications_enabled: bool
    notification_severity_threshold: str

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Phase 14 — Client CVE dashboard (D-01 to D-05)
# ---------------------------------------------------------------------------


class CveFindingData(BaseModel):
    """CVE finding exposed to client dashboard.

    NOTE (Phase 14 orchestrator amendment 1): the CveFinding model does not
    persist `fixed_version` or `remediation` columns. They are synthesized in
    the API layer (see `app/api/client_api/cves.py`):
      - `fixed_version` is always None
      - `remediation` is a template string built from technology_name + cve_id
    This avoids a schema migration while still exposing actionable guidance.
    """

    id: int
    cve_id: str
    description: str
    cvss_score: float | None
    severity: str  # "CRITICAL" | "HIGH" | "MEDIUM" | "LOW"
    published: str | None
    nvd_url: str
    technology_id: int
    technology_name: str
    fixed_version: str | None  # always None per amendment 1
    remediation: str  # template string computed at API layer
    found_at: datetime.datetime
    last_checked: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


class TechnologyCveGroup(BaseModel):
    """CVE findings grouped by detected technology (per D-02)."""

    technology_id: int
    technology_name: str
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    findings: list[CveFindingData]


class ClientCveResponse(BaseModel):
    """Response for GET /api/client/cves.

    Groups CVE findings by technology (per D-02), with per-severity counts.
    Filters (severity, technology_id) are applied server-side BEFORE grouping.
    The `indicator` field reuses the HealthIndicator schema populated from
    `indicator_service.compute_cve_indicator`.
    """

    total: int
    groups: list[TechnologyCveGroup]
    indicator: HealthIndicator

    model_config = ConfigDict(from_attributes=True)
