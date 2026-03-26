"""Client schemas for API serialization."""

import datetime

from pydantic import BaseModel, EmailStr


class DomainCreate(BaseModel):
    domain: str


class DomainResponse(BaseModel):
    id: int
    domain: str

    model_config = {"from_attributes": True}


class EndpointCreate(BaseModel):
    url: str


class EndpointResponse(BaseModel):
    id: int
    url: str

    model_config = {"from_attributes": True}


class ClientCreate(BaseModel):
    name: str
    email: EmailStr
    domains: list[DomainCreate] = []
    endpoints: list[EndpointCreate] = []


class ClientUpdate(BaseModel):
    name: str | None = None
    email: EmailStr | None = None
    domains: list[DomainCreate] | None = None
    endpoints: list[EndpointCreate] | None = None


class ClientResponse(BaseModel):
    id: int
    name: str
    email: str
    email_alerts_enabled: bool = False
    email_report_enabled: bool = False
    setup_status: str = "pending"
    api_key: str | None = None
    expected_countries: list[str] | None = None
    domains: list[DomainResponse]
    endpoints: list[EndpointResponse]
    created_at: datetime.datetime
    updated_at: datetime.datetime | None = None

    model_config = {"from_attributes": True}


class ClientListResponse(BaseModel):
    id: int
    name: str
    email: str
    email_alerts_enabled: bool = False
    email_report_enabled: bool = False
    setup_status: str = "pending"
    domain_count: int
    endpoint_count: int
    created_at: datetime.datetime
