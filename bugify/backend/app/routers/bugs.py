"""Bug query, review, edit, and status endpoints."""

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query

from app.activity import log_activity
from app.db import bugs as bugs_collection
from app.rules import validate_transition
from app.security import get_current_user, require_role


router = APIRouter(prefix="/bugs", tags=["bugs"])


def serialize_bug(row: dict[str, Any]) -> dict[str, Any]:
    """Convert MongoDB ObjectIds and timestamps into JSON-safe values."""

    result = dict(row)
    result["id"] = str(result.pop("_id"))
    for field in ("reporter_id", "owner_id", "duplicate_of"):
        if result.get(field) is not None:
            result[field] = str(result[field])
    for field in ("created_at", "updated_at"):
        if isinstance(result.get(field), datetime):
            result[field] = result[field].isoformat()
    return result


def scoped_bug(row: dict[str, Any], user: dict[str, Any]) -> bool:
    """Apply the ownership scope for tester and developer users."""

    if user["role"] == "tester":
        return row.get("reporter_id") == user["_id"]
    if user["role"] == "developer":
        return row.get("owner_id") == user["_id"] or row.get("status") in {"OPEN", "IN_PROGRESS", "FIXED"}
    return True


def find_scoped_bug(bug_id: str, user: dict[str, Any]) -> dict[str, Any]:
    """Load a bug or raise consistent 404/403 responses."""

    if not ObjectId.is_valid(bug_id):
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Bug not found"})
    row = bugs_collection().find_one({"_id": ObjectId(bug_id)})
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Bug not found"})
    if not scoped_bug(row, user):
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Bug is outside your scope"})
    return row


@router.get("")
def list_bugs(
    status: str | None = None,
    severity: str | None = None,
    mine: bool = False,
    user: dict[str, Any] = Depends(get_current_user),
) -> list[dict[str, Any]]:
    """List bugs scoped by role and optional status/severity filters."""

    query: dict[str, Any] = {}
    if status:
        query["status"] = status
    if severity:
        query["severity"] = severity
    if user["role"] == "tester":
        query["reporter_id"] = user["_id"]
    elif user["role"] == "developer":
        query["$or"] = [{"owner_id": user["_id"]}, {"status": {"$in": ["OPEN", "IN_PROGRESS", "FIXED"]}}]
        if mine:
            query = {"owner_id": user["_id"]}
    rows = bugs_collection().find(query).sort("created_at", -1)
    return [serialize_bug(row) for row in rows]


@router.get("/{bug_id}")
def get_bug(bug_id: str, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    """Return bug detail within the caller's scope."""

    return serialize_bug(find_scoped_bug(bug_id, user))


@router.get("/{bug_id}/activity")
def get_activity(bug_id: str, user: dict[str, Any] = Depends(get_current_user)) -> list[dict[str, Any]]:
    """Return the chronological audit trail for a scoped bug."""

    from app.db import activity

    row = find_scoped_bug(bug_id, user)
    items = activity().find({"bug_id": row["_id"]}).sort("timestamp", 1)
    output = []
    for item in items:
        item["id"] = str(item.pop("_id"))
        item["bug_id"] = str(item["bug_id"])
        item["actor_id"] = str(item["actor_id"])
        if isinstance(item.get("timestamp"), datetime):
            item["timestamp"] = item["timestamp"].isoformat()
        output.append(item)
    return output


@router.patch("/{bug_id}")
def edit_bug(bug_id: str, payload: dict[str, Any], user: dict[str, Any] = Depends(require_role("lead"))) -> dict[str, Any]:
    """Allow the lead to edit reviewable bug fields."""

    row = find_scoped_bug(bug_id, user)
    allowed = {"title", "severity", "owner_id", "component"}
    changes = {key: value for key, value in payload.items() if key in allowed}
    if "owner_id" in changes:
        changes["owner_id"] = ObjectId(changes["owner_id"])
    if not changes:
        raise HTTPException(status_code=422, detail={"code": "INVALID_PAYLOAD", "message": "No editable fields supplied"})
    changes["updated_at"] = datetime.now(timezone.utc)
    bugs_collection().update_one({"_id": row["_id"]}, {"$set": changes})
    log_activity(row["_id"], user["_id"], "user", "BUG_EDITED", changes)
    return serialize_bug(bugs_collection().find_one({"_id": row["_id"]}))


@router.post("/{bug_id}/approve")
def approve_bug(bug_id: str, user: dict[str, Any] = Depends(require_role("lead"))) -> dict[str, Any]:
    """Approve a pending draft as an open bug."""

    row = find_scoped_bug(bug_id, user)
    validate_transition(row["status"], "OPEN")
    bugs_collection().update_one({"_id": row["_id"]}, {"$set": {"status": "OPEN", "updated_at": datetime.now(timezone.utc)}})
    log_activity(row["_id"], user["_id"], "user", "APPROVED", {"from": "PENDING_REVIEW", "to": "OPEN"})
    return serialize_bug(bugs_collection().find_one({"_id": row["_id"]}))


@router.post("/{bug_id}/reject")
def reject_bug(bug_id: str, payload: dict[str, Any], user: dict[str, Any] = Depends(require_role("lead"))) -> dict[str, Any]:
    """Reject a pending draft with a required reason."""

    row = find_scoped_bug(bug_id, user)
    validate_transition(row["status"], "REJECTED")
    reason = str(payload.get("reason", "")).strip()
    if not reason:
        raise HTTPException(status_code=422, detail={"code": "VALIDATION_ERROR", "message": "Reject reason is required"})
    bugs_collection().update_one({"_id": row["_id"]}, {"$set": {"status": "REJECTED", "updated_at": datetime.now(timezone.utc)}})
    log_activity(row["_id"], user["_id"], "user", "REJECTED", {"reason": reason})
    return serialize_bug(bugs_collection().find_one({"_id": row["_id"]}))


@router.patch("/{bug_id}/status")
def change_status(bug_id: str, payload: dict[str, Any], user: dict[str, Any] = Depends(require_role("developer"))) -> dict[str, Any]:
    """Move an assigned bug through developer workflow statuses."""

    row = find_scoped_bug(bug_id, user)
    new_status = payload.get("status")
    if new_status not in {"IN_PROGRESS", "FIXED"}:
        raise HTTPException(status_code=422, detail={"code": "VALIDATION_ERROR", "message": "Status must be IN_PROGRESS or FIXED"})
    validate_transition(row["status"], new_status)
    bugs_collection().update_one({"_id": row["_id"]}, {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc)}})
    log_activity(row["_id"], user["_id"], "user", "STATUS_CHANGED", {"from": row["status"], "to": new_status})

    if new_status == "FIXED":
        from app.agents.notify_agent import create_fixed_notification
        create_fixed_notification(bugs_collection().find_one({"_id": row["_id"]}))

    return serialize_bug(bugs_collection().find_one({"_id": row["_id"]}))


@router.post("/{bug_id}/close")
def close_bug(bug_id: str, user: dict[str, Any] = Depends(require_role("lead"))) -> dict[str, Any]:
    """Allow the lead to close a fixed bug."""

    row = find_scoped_bug(bug_id, user)
    validate_transition(row["status"], "CLOSED")
    bugs_collection().update_one({"_id": row["_id"]}, {"$set": {"status": "CLOSED", "updated_at": datetime.now(timezone.utc)}})
    log_activity(row["_id"], user["_id"], "user", "CLOSED", {"from": "FIXED", "to": "CLOSED"})
    return serialize_bug(bugs_collection().find_one({"_id": row["_id"]}))
