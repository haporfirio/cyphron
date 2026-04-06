"""Pydantic schemas for client authentication (Phase 9)."""
from pydantic import BaseModel, EmailStr, Field


class ClientSignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=2, max_length=255)
    company_name: str = Field(min_length=2, max_length=255)


class ClientSignupResponse(BaseModel):
    message: str
    client_id: int
    email: str


class ClientMeResponse(BaseModel):
    id: int
    email: str
    name: str
    client_id: int
    role: str
    company_name: str

    model_config = {"from_attributes": True}
