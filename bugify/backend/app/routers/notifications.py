"""User notifications endpoints."""

from datetime import datetime

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException

from app.db import notifications
from app.security import get_current_user


router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("")
def list_notifications(user: dict = Depends(get_current_user)) -> list[dict]:
    """List notifications owned by the current user, newest first."""

    output = []
    for row in notifications().find({"user_id": user["_id"]}).sort("created_at", -1):
        item = dict(row)
        item["id"] = str(item.pop("_id"))
        item["user_id"] = str(item["user_id"])
        item["bug_id"] = str(item["bug_id"])
        if isinstance(item.get("created_at"), datetime):
            item["created_at"] = item["created_at"].isoformat()
        output.append(item)
    return output


@router.post("/{notification_id}/read")
def mark_read(notification_id: str, user: dict = Depends(get_current_user)) -> dict:
    """Mark one owned notification as read."""

    if not ObjectId.is_valid(notification_id):
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Notification not found"})
    result = notifications().update_one(
        {"_id": ObjectId(notification_id), "user_id": user["_id"]},
        {"$set": {"read": True}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Notification not found"})
    return {"ok": True}
