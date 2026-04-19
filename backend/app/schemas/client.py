"""Client schemas for API serialization."""

import datetime

from pydantic import BaseModel, EmailStr, Field


class DomainCreate(BaseModel):
    domain: str = Field(min_length=1, max_length=255, pattern=r'^[a-zA-Z0-9]([a-zA-Z0-9\-]*[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9\-]*[a-zA-Z0-9])?)*\.[a-zA-Z]{2,}$')


class DomainResponse(BaseModel):
    id: int
    domain: str

    model_config = {"from_attributes": True}


class EndpointCreate(BaseModel):
    url: str = Field(min_length=1, max_length=2048, pattern=r'^https?://')


class EndpointResponse(BaseModel):
    id: int
    url: str

    model_config = {"from_attributes": True}


class ClientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    domains: list[DomainCreate] = Field(default=[], max_length=50)
    endpoints: list[EndpointCreate] = Field(default=[], max_length=100)
    # Phase 8: Wizard fields (optional, default False to preserve backward compat)
    # Phase 18 D-02: consolidated into single flag (email_notifications_enabled)
    email_notifications_enabled: bool = False
    cloudflare_token: str | None = Field(default=None, max_length=1024)


class ClientUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    email: EmailStr | None = None
    domains: list[DomainCreate] | None = Field(default=None, max_length=50)
    endpoints: list[EndpointCreate] | None = Field(default=None, max_length=100)


class ClientResponse(BaseModel):
    id: int
    name: str
    email: str
    email_notifications_enabled: bool = False
    setup_status: str = "pending"
    api_key: str | None = None
    expected_countries: list[str] | None = None
    # Surfaced for the admin edit form: it lets the CloudflareTokenSection
    # decide whether to render the "paste token" input or the "connected"
    # badge when the operator reopens the client page. Never includes the
    # raw token itself — only whether one is persisted.
    has_cloudflare_token: bool = False
    cloudflare_zone_id: str | None = None
    domains: list[DomainResponse]
    endpoints: list[EndpointResponse]
    created_at: datetime.datetime
    updated_at: datetime.datetime | None = None

    model_config = {"from_attributes": True}


class ClientListResponse(BaseModel):
    id: int
    name: str
    email: str
    email_notifications_enabled: bool = False
    setup_status: str = "pending"
    domain_count: int
    endpoint_count: int
    created_at: datetime.datetime


# --- Phase 8: Onboarding wizard models ---


class EndpointValidateRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048, pattern=r'^https?://')


class EndpointValidateResponse(BaseModel):
    reachable: bool
    status_code: int | None = None
    error: str | None = None


class ActivateWarning(BaseModel):
    """D-13: per-scan dispatch warning.

    Never leaks raw exception strings to the operator (T-14-03-B Information
    Disclosure mitigation). `reason` is always the generic string "dispatch failed";
    the raw exception is logged server-side only.
    """
    scan: str
    reason: str = "dispatch failed"


class ActivateResponse(BaseModel):
    setup_status: str
    scans_dispatched: list[str] = []
    warnings: list[ActivateWarning] = []
