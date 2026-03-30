from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.limiter import limiter
from app.api.deps import get_current_user
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.repositories.session_repo import SessionRepo
from app.services.auth_service import AuthService
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    UserResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    ChangePasswordRequest,
    MessageResponse,
)
from app.utils.audit import record_audit

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
@limiter.limit("10/15minutes")
async def login(
    request: Request,
    data: LoginRequest,
    session: AsyncSession = Depends(get_db),
):
    """Authenticate with email/password, set session cookie."""
    user_repo = UserRepository(session)
    session_repo = SessionRepo(session)
    auth_service = AuthService(user_repo, session_repo)

    user = await auth_service.authenticate(data.email, data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = await auth_service.create_session(user.id)

    response_data = LoginResponse(user=UserResponse.model_validate(user))
    response = JSONResponse(
        content=response_data.model_dump(),
        status_code=200,
    )
    # secure=True in production (HTTPS), False in development/testing
    is_secure = not settings.BACKEND_URL.startswith("http://localhost")
    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        secure=is_secure,
        samesite="strict",
        max_age=7 * 24 * 60 * 60,  # 7 days
    )

    await record_audit(
        session=session,
        user_id=user.id,
        action="login",
        resource_type="session",
        ip_address=request.client.host if request.client else "unknown",
    )

    return response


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
@limiter.limit("3/15minutes")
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
