import datetime

from pydantic import BaseModel, Field

from app.models.alert import AlertSeverity, AlertStatus


class AiSummaryEmbedded(BaseModel):
    content: str
    model_used: str
    generated_at: datetime.datetime

    model_config = {"from_attributes": True}


class AlertResponse(BaseModel):
    id: int
    client_id: int
    client_name: str
    severity: AlertSeverity
    status: AlertStatus
    alert_type: str
    title: str
    description: str
    technical_data: dict | None = None
    recommended_action: str | None = None
    operator_notes: str | None = None
    ai_summary: AiSummaryEmbedded | None = None
    created_at: datetime.datetime
    read_at: datetime.datetime | None = None
    resolved_at: datetime.datetime | None = None
    notification_sent: bool = False
    client_has_email: bool = False
    client_email: str | None = None

    model_config = {"from_attributes": True}


class AlertUpdateRequest(BaseModel):
    status: AlertStatus | None = None
    operator_notes: str | None = Field(default=None, max_length=5000)


class AlertListResponse(BaseModel):
    alerts: list[AlertResponse]
    total: int


class AlertSummary(BaseModel):
    critical_count: int
    high_count: int
    info_count: int
    unread_count: int
    total_30d: int
