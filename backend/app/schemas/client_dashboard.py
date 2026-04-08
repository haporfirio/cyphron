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


class ClientOverviewResponse(BaseModel):
    security_score: ScoreData | None
    score_trend: list[ScoreTrendPoint]
    health_status: dict[str, HealthIndicator]
    recent_alerts: list[ClientAlertData]
    ai_summary: AISummaryData | None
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
