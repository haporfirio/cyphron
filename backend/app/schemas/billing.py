"""Billing schemas for Plan CRUD and Subscription responses."""

import datetime
from typing import Literal

from pydantic import BaseModel, Field


class PlanCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    slug: str = Field(min_length=1, max_length=100)
    monthly_price_cents: int = Field(ge=0)
    setup_fee_cents: int = Field(ge=0, default=0)
    max_domains: int = Field(ge=1, default=5)
    max_endpoints: int = Field(ge=1, default=10)
    monitor_interval_minutes: Literal[1, 3, 5, 10, 15] = 3
    features: dict | None = None
    is_active: bool = True
    stripe_price_id: str | None = None
    stripe_setup_price_id: str | None = None


class PlanUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    slug: str | None = Field(default=None, min_length=1, max_length=100)
    monthly_price_cents: int | None = Field(default=None, ge=0)
    setup_fee_cents: int | None = Field(default=None, ge=0)
    max_domains: int | None = Field(default=None, ge=1)
    max_endpoints: int | None = Field(default=None, ge=1)
    monitor_interval_minutes: Literal[1, 3, 5, 10, 15] | None = None
    features: dict | None = None
    is_active: bool | None = None
    stripe_price_id: str | None = None
    stripe_setup_price_id: str | None = None
    display_order: int | None = None


class PlanResponse(BaseModel):
    id: int
    name: str
    slug: str
    stripe_price_id: str | None = None
    stripe_setup_price_id: str | None = None
    setup_fee_cents: int
    monthly_price_cents: int
    max_domains: int
    max_endpoints: int
    monitor_interval_minutes: int
    features: dict | None = None
    is_active: bool
    display_order: int
    created_at: datetime.datetime
    updated_at: datetime.datetime | None = None

    model_config = {"from_attributes": True}


class BillingInfoResponse(BaseModel):
    plan_name: str
    plan_slug: str
    status: str
    next_billing_date: str | None = None
    stripe_customer_id: str


class SubscriptionResponse(BaseModel):
    id: int
    client_id: int
    plan_id: int
    status: str
    stripe_subscription_id: str | None = None
    current_period_end: datetime.datetime | None = None
    grace_expires_at: datetime.datetime | None = None
    created_at: datetime.datetime

    model_config = {"from_attributes": True}
