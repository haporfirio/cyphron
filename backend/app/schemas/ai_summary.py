"""Ai summary Pydantic schemas (Phase 14 Monthly Advisor).

D-06 / D-09: MonthlyAdvisorContent is the structured JSON contract between
the Gemini model and the backend storage layer. The model is instructed to
return JSON matching this schema via response_mime_type=application/json +
response_schema. The service layer then validates the response before
persisting it in AiSummary.content as a JSON string.

Rejects:
- score_trajectory values outside the Literal enum
- priorities lists longer than 5 items
- unknown fields (extra="forbid")
"""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AdvisorPriority(BaseModel):
    """One priority in the Monthly Advisor (per Phase 14 D-06)."""

    rank: int = Field(ge=1, le=10)
    title: str
    description: str
    impact: Literal["high", "medium", "low"]
    action: str

    model_config = ConfigDict(extra="forbid")


class MonthlyAdvisorContent(BaseModel):
    """Schema for Monthly Security Advisor output from Gemini (D-06).

    Validated BEFORE saving to AiSummary.content (as JSON string).
    Ref: Phase 14 CONTEXT.md D-06.
    """

    priorities: list[AdvisorPriority] = Field(max_length=5)
    summary: str
    score_trajectory: Literal["melhorando", "estavel", "piorando"]

    model_config = ConfigDict(extra="forbid")
