from pydantic import BaseModel, Field


class OperatorSettingsResponse(BaseModel):
    telegram_chat_id: str | None
    telegram_enabled: bool

    model_config = {"from_attributes": True}


class OperatorSettingsUpdate(BaseModel):
    telegram_chat_id: str | None = Field(default=None, max_length=255)
    telegram_enabled: bool | None = None


class TelegramTestRequest(BaseModel):
    chat_id: str = Field(min_length=1, max_length=255)
