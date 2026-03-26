import datetime
import logging

import jwt
from jwt import InvalidTokenError

from app.config import settings
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.repositories.session_repo import SessionRepo
from app.utils.security import verify_password, generate_session_token, hash_password
from app.utils.email import send_password_reset_email

logger = logging.getLogger(__name__)

RESET_TOKEN_ALGORITHM = "HS256"
RESET_TOKEN_EXPIRE_MINUTES = 15


class AuthService:
    def __init__(self, user_repo: UserRepository, session_repo: SessionRepo):
        self.user_repo = user_repo
        self.session_repo = session_repo

    async def authenticate(self, email: str, password: str) -> User | None:
        """Find user by email and verify password. Returns User or None."""
        user = await self.user_repo.find_by_email(email)
        if user is None:
            return None
        if not verify_password(password, user.password_hash):
            return None
        return user

    async def create_session(self, user_id: int) -> str:
        """Generate a session token, store it in DB, return the token string."""
        token = generate_session_token()
        expires_at = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(
            days=settings.SESSION_EXPIRE_DAYS
        )
        await self.session_repo.create(user_id, token, expires_at)
        return token

    async def validate_session(self, token: str) -> User | None:
        """Validate a session token. If valid, extend session and return user."""
        db_session = await self.session_repo.find_by_token(token)
        if db_session is None:
            return None

        # Auto-renew session on each access (per CONTEXT.md)
        new_expires_at = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(
            days=settings.SESSION_EXPIRE_DAYS
        )
        await self.session_repo.extend_session(token, new_expires_at)

        return db_session.user

    async def logout(self, token: str) -> None:
        """Delete the session by token."""
        await self.session_repo.delete_by_token(token)

    async def forgot_password(self, email: str) -> None:
        """Generate a password reset JWT and send it via email.

        If user not found, do nothing (no user enumeration).
        """
        user = await self.user_repo.find_by_email(email)
        if user is None:
            return

        payload = {
            "sub": str(user.id),
            "exp": datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
            + datetime.timedelta(minutes=RESET_TOKEN_EXPIRE_MINUTES),
        }
        token = jwt.encode(payload, settings.SECRET_KEY, algorithm=RESET_TOKEN_ALGORITHM)

        await send_password_reset_email(email, token, settings.FRONTEND_URL)

    async def reset_password(self, token: str, new_password: str) -> None:
        """Decode the JWT reset token and update the user's password."""
        try:
            payload = jwt.decode(
                token, settings.SECRET_KEY, algorithms=[RESET_TOKEN_ALGORITHM]
            )
        except InvalidTokenError as exc:
            raise ValueError("Invalid or expired reset token") from exc

        user_id = int(payload["sub"])
        new_hash = hash_password(new_password)
        await self.user_repo.update_password(user_id, new_hash)
        # HARD-08: Invalidate all existing sessions after password reset
        await self.session_repo.delete_all_by_user_id(user_id)
