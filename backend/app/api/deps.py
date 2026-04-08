from fastapi import Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.repositories.session_repo import SessionRepo
from app.services.auth_service import AuthService


async def get_current_user(
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> User:
    """Auth guard dependency. Extracts session_token cookie, validates it,
    and returns the authenticated User. Raises 401 if invalid."""
    token = request.cookies.get("session_token")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    user_repo = UserRepository(session)
    session_repo = SessionRepo(session)
    auth_service = AuthService(user_repo, session_repo)

    user = await auth_service.validate_session(token)
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    return user
