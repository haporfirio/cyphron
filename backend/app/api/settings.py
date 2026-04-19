"""Operator settings API for Telegram configuration."""
import asyncio

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.limiter import limiter

from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.repositories.monitor_repo import MonitorRepository
from app.schemas.settings import OperatorSettingsResponse, OperatorSettingsUpdate, TelegramTestRequest
from app.services.telegram_service import send_telegram_message
from app.utils.audit import record_audit

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("/", response_model=OperatorSettingsResponse)
async def get_operator_settings(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get current operator's Telegram settings."""
    repo = MonitorRepository(session)
    op_settings = await repo.get_operator_settings(current_user.id)
    if op_settings is None:
        return OperatorSettingsResponse(telegram_chat_id=None, telegram_enabled=False)
    return OperatorSettingsResponse.model_validate(op_settings)


@router.put("/", response_model=OperatorSettingsResponse)
@limiter.limit("60/minute")
async def update_operator_settings(
    request: Request,
    data: OperatorSettingsUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update current operator's Telegram settings."""
    update_data = data.model_dump(exclude_unset=True)
    if not update_data:
        return await get_operator_settings(session=session, current_user=current_user)

    repo = MonitorRepository(session)
    op_settings = await repo.upsert_operator_settings(current_user.id, update_data)
    await record_audit(session=session, user_id=current_user.id, action="update", resource_type="config", ip_address=request.client.host if request.client else "unknown", details={"type": "operator_settings"})
    return OperatorSettingsResponse.model_validate(op_settings)


@router.post("/telegram-test")
@limiter.limit("60/minute")
async def test_telegram(
    request: Request,
    data: TelegramTestRequest,
    current_user: User = Depends(get_current_user),
):
    """Send a test Telegram message to verify configuration."""
    text = (
        "Mensagem de teste do Cyphron! "
        "Se voce recebeu esta mensagem, as notificacoes estao configuradas corretamente."
    )
    success = await asyncio.to_thread(send_telegram_message, data.chat_id, text)
    if success:
        return {"success": True, "message": "Mensagem de teste enviada com sucesso!"}
    return {"success": False, "message": "Falha ao enviar mensagem. Verifique o chat_id e o token do bot."}
