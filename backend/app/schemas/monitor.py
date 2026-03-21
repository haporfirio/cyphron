from pydantic import BaseModel


class MonitorConfigResponse(BaseModel):
    client_id: int
    uptime_interval_minutes: int
    blacklist_interval_minutes: int
    telegram_muted: bool

    model_config = {"from_attributes": True}


class MonitorConfigUpdate(BaseModel):
    uptime_interval_minutes: int | None = None
    blacklist_interval_minutes: int | None = None
    telegram_muted: bool | None = None


class SparklinePoint(BaseModel):
    time: str
    ms: float


class MonitorHealthStatus(BaseModel):
    status: str  # "ok", "warn", "crit", "pending"
    label: str
    value: str | None = None  # e.g. "99.8%", "42 dias", "Limpo"
    details: dict | None = None  # extra info for expanded view
