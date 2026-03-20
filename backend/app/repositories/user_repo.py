from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def find_by_email(self, email: str) -> User | None:
        result = await self.session.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def find_by_id(self, user_id: int) -> User | None:
        return await self.session.get(User, user_id)

    async def update_password(self, user_id: int, password_hash: str) -> None:
        user = await self.session.get(User, user_id)
        if user:
            user.password_hash = password_hash
            await self.session.commit()
