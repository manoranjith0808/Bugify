"""User lookup endpoints for role-specific workflows."""

from fastapi import APIRouter, Depends, Query

from app.db import users
from app.security import require_role


router = APIRouter(prefix="/users", tags=["users"])


@router.get("")
def list_users(role: str | None = Query(default=None), lead: dict = Depends(require_role("lead"))) -> list[dict]:
    """Let the lead list users, optionally filtered by role."""

    query = {"role": role} if role else {}
    output = []
    for row in users().find(query):
        output.append({"id": str(row["_id"]), "name": row["name"], "email": row["email"], "role": row["role"]})
    return output
