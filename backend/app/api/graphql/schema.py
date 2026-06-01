"""
GraphQL endpoints - Secure and Training implementations.

GraphQL-specific security concerns:
- Introspection exposure
- Depth/complexity attacks
- Field-level authorization
- Batching/alias abuse
"""

from uuid import UUID

import strawberry
from fastapi import HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Note, User

@strawberry.type
class SecureNote:
    id: str
    title: str
    content: str
    is_private: bool
    user_id: str


@strawberry.type
class SecureQuery:
    @strawberry.field
    async def my_notes(self, info) -> list[SecureNote]:
        """Returns only authenticated user's notes."""
        request: Request = info.context["request"]
        db: AsyncSession = info.context["db"]

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Authentication required")

        from app.security.crypto import decode_token
        try:
            payload = decode_token(auth_header[7:])
            user_id = UUID(payload["sub"])
        except Exception:
            raise HTTPException(status_code=401, detail="Invalid token")

        result = await db.execute(select(Note).where(Note.user_id == user_id))
        notes = result.scalars().all()
        return [
            SecureNote(
                id=str(n.id), title=n.title, content=n.content,
                is_private=n.is_private, user_id=str(n.user_id),
            )
            for n in notes
        ]

    @strawberry.field
    async def note(self, info, note_id: str) -> SecureNote | None:
        """Single note with ownership check."""
        request: Request = info.context["request"]
        db: AsyncSession = info.context["db"]

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Authentication required")

        from app.security.crypto import decode_token
        payload = decode_token(auth_header[7:])
        user_id = UUID(payload["sub"])
        role = payload.get("role", "user")

        result = await db.execute(select(Note).where(Note.id == UUID(note_id)))
        note = result.scalar_one_or_none()
        if not note:
            return None
        if note.user_id != user_id and role != "admin":
            raise HTTPException(status_code=403, detail="Access denied")

        return SecureNote(
            id=str(note.id), title=note.title, content=note.content,
            is_private=note.is_private, user_id=str(note.user_id),
        )


@strawberry.type
class SecureMutation:
    @strawberry.mutation
    async def create_note(self, info, title: str, content: str = "") -> SecureNote:
        request: Request = info.context["request"]
        db: AsyncSession = info.context["db"]

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Authentication required")

        from app.security.crypto import decode_token
        payload = decode_token(auth_header[7:])
        user_id = UUID(payload["sub"])

        note = Note(user_id=user_id, title=title, content=content)
        db.add(note)
        await db.flush()

        return SecureNote(
            id=str(note.id), title=note.title, content=note.content,
            is_private=note.is_private, user_id=str(note.user_id),
        )


secure_schema = strawberry.Schema(query=SecureQuery, mutation=SecureMutation)


# ── Training GraphQL (Vulnerable) ─────────────────────────────────────────────

@strawberry.type
class TrainingNote:
    id: str
    title: str
    content: str
    user_id: str
    owner_email: str | None = None


@strawberry.type
class TrainingUser:
    id: str
    email: str
    username: str
    role: str
    hashed_password: str


@strawberry.type
class TrainingQuery:
    @strawberry.field
    async def all_notes(self, info) -> list[TrainingNote]:
        """VULNERABLE: Returns ALL notes without authentication."""
        db: AsyncSession = info.context["db"]
        result = await db.execute(select(Note))
        notes = result.scalars().all()
        output = []
        for n in notes:
            user_result = await db.execute(select(User).where(User.id == n.user_id))
            user = user_result.scalar_one_or_none()
            output.append(TrainingNote(
                id=str(n.id), title=n.title, content=n.content,
                user_id=str(n.user_id),
                owner_email=user.email if user else None,
            ))
        return output

    @strawberry.field
    async def all_users(self, info) -> list[TrainingUser]:
        """VULNERABLE: Exposes all users including password hashes."""
        db: AsyncSession = info.context["db"]
        result = await db.execute(select(User))
        return [
            TrainingUser(
                id=str(u.id), email=u.email, username=u.username,
                role=u.role, hashed_password=u.hashed_password,
            )
            for u in result.scalars().all()
        ]

    @strawberry.field
    async def note_by_id(self, info, note_id: str) -> TrainingNote | None:
        """VULNERABLE IDOR via GraphQL."""
        db: AsyncSession = info.context["db"]
        result = await db.execute(select(Note).where(Note.id == UUID(note_id)))
        note = result.scalar_one_or_none()
        if not note:
            return None
        return TrainingNote(
            id=str(note.id), title=note.title, content=note.content,
            user_id=str(note.user_id),
        )


training_schema = strawberry.Schema(query=TrainingQuery)
