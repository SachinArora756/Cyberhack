"""
TRAINING MODE - Vulnerable REST API endpoints.
Demonstrates: IDOR, mass assignment, SQL injection patterns, missing auth.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Note, User
from app.schemas import NoteCreate, NoteResponse
from app.security.deps import get_optional_user

router = APIRouter(prefix="/notes", tags=["Training Notes - VULNERABLE"])


@router.get("/{note_id}")
async def get_note_idor(
    note_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """VULNERABLE IDOR: No ownership check."""
    result = await db.execute(select(Note).where(Note.id == note_id))
    note = result.scalar_one_or_none()
    if not note:
        raise HTTPException(status_code=404, detail="Not found")
    return note


@router.get("")
async def search_notes_sqli(
    q: str = Query(default=""),
    db: AsyncSession = Depends(get_db),
):
    """
    VULNERABLE: SQL injection via string concatenation.
    Try: ' OR '1'='1
    """
    # VULNERABLE - never concatenate user input into SQL
    query = text(f"SELECT id, user_id, title, content, is_private FROM notes WHERE title LIKE '%{q}%'")
    result = await db.execute(query)
    rows = result.fetchall()
    return [
        {"id": str(r[0]), "user_id": str(r[1]), "title": r[2], "content": r[3]}
        for r in rows
    ]


@router.post("")
async def create_note_mass_assignment(
    data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """
    VULNERABLE: Mass assignment - accepts any fields including user_id.
    Attacker can assign notes to other users or set is_private=false.
    """
    note = Note(
        user_id=data.get("user_id", current_user.id if current_user else None),
        title=data.get("title", "Untitled"),
        content=data.get("content", ""),
        is_private=data.get("is_private", True),
    )
    if note.user_id is None:
        raise HTTPException(status_code=400, detail="user_id required")
    db.add(note)
    await db.flush()
    return note


@router.delete("/{note_id}")
async def delete_note_no_auth(note_id: UUID, db: AsyncSession = Depends(get_db)):
    """VULNERABLE: Delete any note without authentication."""
    result = await db.execute(select(Note).where(Note.id == note_id))
    note = result.scalar_one_or_none()
    if note:
        await db.delete(note)
    return {"deleted": True, "vulnerability": "missing_authentication"}
