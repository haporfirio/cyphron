"""Seed script for initial operator accounts.

Usage:
    cd backend && python -m seeds.seed_operators
"""

import asyncio
import sys
import os

# Ensure backend/ is on the path when run as a module
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models.user import User
from app.utils.security import hash_password, verify_password


OPERATORS = [
    {
        "email": "henrique@cyphron.com",
        "name": "Henrique",
        "password": "CyphronAdmin1!",
    },
    {
        "email": "igor@cyphron.com",
        "name": "Igor",
        "password": "CyphronAdmin2!",
    },
]


async def seed_operators(session: AsyncSession | None = None) -> None:
    """Create operator accounts or repair stale password hashes (idempotent)."""
    own_session = session is None
    if own_session:
        session = AsyncSessionLocal()

    try:
        for op in OPERATORS:
            result = await session.execute(
                select(User).where(User.email == op["email"])
            )
            existing = result.scalar_one_or_none()
            if existing:
                # Verify stored hash still works with current library;
                # rehash if stale (e.g. after bcrypt/pwdlib upgrade).
                if not verify_password(op["password"], existing.password_hash):
                    existing.password_hash = hash_password(op["password"])
                    print(f"Operator {op['email']} password hash refreshed.")
                else:
                    print(f"Operator {op['email']} already exists, hash OK.")
                continue

            user = User(
                email=op["email"],
                name=op["name"],
                password_hash=hash_password(op["password"]),
                is_active=True,
            )
            session.add(user)
            print(f"Created operator: {op['email']}")

        await session.commit()
        print("Seed complete.")
    finally:
        if own_session:
            await session.close()


if __name__ == "__main__":
    asyncio.run(seed_operators())
