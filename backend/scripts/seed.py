"""Seed database with demo users and sample data."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select

from app.database import AsyncSessionLocal, engine, Base
from app.models import Note, User
from app.security.crypto import hash_password


async def seed():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        admin_exists = await db.execute(select(User).where(User.email == "admin@cyberverse.local"))
        if admin_exists.scalar_one_or_none():
            print("Database already seeded.")
            return

        admin = User(
            email="admin@cyberverse.local",
            username="admin",
            hashed_password=hash_password("Admin123!"),
            full_name="CyberVerse Admin",
            role="admin",
            is_verified=True,
        )
        user = User(
            email="user@cyberverse.local",
            username="demo_user",
            hashed_password=hash_password("User123!"),
            full_name="Demo User",
            role="user",
            is_verified=True,
        )
        db.add(admin)
        db.add(user)
        await db.flush()

        notes = [
            Note(user_id=user.id, title="Welcome to CyberVerse", content="Start with Module 1: Authentication", is_private=False),
            Note(user_id=user.id, title="Private Note", content="This note is private - test IDOR in training mode", is_private=True),
            Note(user_id=admin.id, title="Admin Secret", content="Admin-only information", is_private=True),
        ]
        for note in notes:
            db.add(note)

        await db.commit()
        print("Seeded demo users:")
        print("  admin@cyberverse.local / Admin123!")
        print("  user@cyberverse.local / User123!")


if __name__ == "__main__":
    asyncio.run(seed())
