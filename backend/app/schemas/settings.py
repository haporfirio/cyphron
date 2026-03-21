from pydantic import BaseModel


class OperatorSettingsResponse(BaseModel):
    telegram_chat_id: str | None
    telegram_enabled: bool

    model_config = {"from_attributes": True}


class OperatorSettingsUpdate(BaseModel):
    telegram_chat_id: str | None = None
    telegram_enabled: bool | None = None


class TelegramTestRequest(BaseModel):
    chat_id: str
