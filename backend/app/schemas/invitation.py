"""Pydantic schemas for invitation endpoints (Phase 11)."""
import datetime

from pydantic import BaseModel, EmailStr, Field


class CreateInvitationRequest(BaseModel):
    email: EmailStr
    client_id: int


class CreateInvitationResponse(BaseModel):
    message: str
    email: str
    expires_at: datetime.datetime
    email_sent: bool


class ActivateAccountRequest(BaseModel):
    token: str
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=2, max_length=255)


class ActivateAccountResponse(BaseModel):
    message: str
    email: str


class ValidateTokenResponse(BaseModel):
    valid: bool
    email: str = ""
    company_name: str = ""
    error_state: str = ""


class DomainCheckRequest(BaseModel):
    domain: str = Field(min_length=1, max_length=255)


class DomainCheckResponse(BaseModel):
    reachable: bool
    error: str | None = None
