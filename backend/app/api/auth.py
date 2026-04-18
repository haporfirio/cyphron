from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.limiter import limiter
from app.api.deps import get_current_user
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.repositories.session_repo import SessionRepo
from app.services.auth_service import AuthService
from app.schemas.auth import (
    UserResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    ChangePasswordRequest,
    MessageResponse,
)
from app.utils.audit import record_audit

router = APIRouter(prefix="/api/auth", tags=["auth"])

# Phase 18 Plan 18-07 Task 5 (D-07, D-09, T-18-14):
# The bcrypt POST /api/auth/login endpoint was REMOVED. Admin login is now
# handled directly by the frontend via supabase.auth.signInWithPassword()
# (see frontend/src/components/features/auth/LoginForm.tsx). Client login
# was already Supabase-native (see frontend/src/pages/client/ClientLoginPage.tsx).
#
# The remaining endpoints below (/me, DELETE /session, /forgot-password,
# /reset-password, /change-password) still use the legacy bcrypt User table
# via get_current_user / AuthService. They are unreachable from the current
# frontend but kept importable so non-admin legacy routers (clients.py,
# alerts.py, dashboard.py, monitors.py, reports.py, scores.py, settings.py)
# that also depend on get_current_user continue to load.
#
# TODO Phase 19: migrate or delete these endpoints + their callers, then
# delete app/services/auth_service.py + app/utils/security.py + the User
# model, and apply migration 019 to drop public.users / public.sessions.


@router.get("/me", response_model=UserResponse)
async def me(current_user: User = Depends(get_current_user)):
    """Return the currently authenticated user."""
    return UserResponse.model_validate(current_user)


@router.delete("/session", response_model=MessageResponse)
async def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Logout: delete session from DB and clear cookie."""
    token = request.cookies.get("session_token")
    if token:
        session_repo = SessionRepo(session)
        await session_repo.delete_by_token(token)

    await record_audit(
        session=session,
        user_id=current_user.id,
        action="logout",
        resource_type="session",
        ip_address=request.client.host if request.client else "unknown",
    )

    response = JSONResponse(
        content=MessageResponse(message="Logged out successfully").model_dump(),
        status_code=200,
    )
    response.delete_cookie(key="session_token")
    return response


@router.post("/forgot-password", response_model=MessageResponse)
@limiter.limit("5/15minutes")
async def forgot_password(
    request: Request,
    data: ForgotPasswordRequest,
    session: AsyncSession = Depends(get_db),
):
    """Request a password reset email. Always returns success (no user enumeration)."""
    user_repo = UserRepository(session)
    session_repo = SessionRepo(session)
    auth_service = AuthService(user_repo, session_repo)

    await auth_service.forgot_password(data.email)
    return MessageResponse(message="If account exists, reset email sent")


@router.post("/reset-password", response_model=MessageResponse)
@limiter.limit("5/15minutes")
async def reset_password(
    request: Request,
    data: ResetPasswordRequest,
    session: AsyncSession = Depends(get_db),
):
    """Reset password using a valid JWT token from the reset email."""
    user_repo = UserRepository(session)
    session_repo = SessionRepo(session)
    auth_service = AuthService(user_repo, session_repo)

    try:
        await auth_service.reset_password(data.token, data.new_password)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")

    return MessageResponse(message="Password reset successfully")


@router.put("/change-password", response_model=MessageResponse)
@limiter.limit("5/15minutes")
async def change_password(
    request: Request,
    data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Change password for the currently authenticated user."""
    user_repo = UserRepository(session)
    session_repo = SessionRepo(session)
    auth_service = AuthService(user_repo, session_repo)

    try:
        await auth_service.change_password(current_user.id, data.current_password, data.new_password)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    await record_audit(
        session=session,
        user_id=current_user.id,
        action="change_password",
        resource_type="user",
        ip_address=request.client.host if request.client else "unknown",
    )

    return MessageResponse(message="Senha alterada com sucesso")
