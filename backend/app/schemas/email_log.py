from pydantic import BaseModel, Field


class NotifyRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)


class NotifyResponse(BaseModel):
    status: str
    email_log_id: int
