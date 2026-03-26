import datetime

from sqlalchemy import select, delete, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.session import Session


class SessionRepo:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, user_id: int, token: str, expires_at: datetime.datetime) -> Session:
        db_session = Session(
            user_id=user_id,
            token=token,
            expires_at=expires_at,
        )
        self.session.add(db_session)
        await self.session.commit()
        await self.session.refresh(db_session)
        return db_session

    async def find_by_token(self, token: str) -> Session | None:
        result = await self.session.execute(
            select(Session)
            .options(selectinload(Session.user))
            .where(
                Session.token == token,
                Session.expires_at > datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None),
            )
        )
        return result.scalar_one_or_none()

    async def delete_by_token(self, token: str) -> None:
        await self.session.execute(
            delete(Session).where(Session.token == token)
        )
        await self.session.commit()

    async def delete_all_by_user_id(self, user_id: int) -> int:
        """Delete all sessions for a user. Returns count of deleted sessions."""
        result = await self.session.execute(
            delete(Session).where(Session.user_id == user_id)
        )
        await self.session.commit()
        return result.rowcount

    async def extend_session(self, token: str, new_expires_at: datetime.datetime) -> None:
        await self.session.execute(
            update(Session)
            .where(Session.token == token)
            .values(expires_at=new_expires_at)
        )
        await self.session.commit()
