"""Notification agent that safely confirms fixed bugs."""

from datetime import datetime, timezone

from app.activity import log_activity
from app.agents.llm import generate_json
from app.agents.prompts import NOTIFICATION_SYSTEM_PROMPT
from app.db import bugs, notifications, users


def create_fixed_notification(bug: dict) -> None:
    """Create a fallback-safe fix notification for the original tester."""

    try:
        generated = generate_json(NOTIFICATION_SYSTEM_PROMPT, f"Notification for bug: {bug.get('title')}\nDescription: {bug.get('description')}")
        message = generated.get("message") or f"The issue '{bug['title']}' has been fixed. Please retry it and verify the result."
    except Exception:
        message = f"The issue '{bug['title']}' has been fixed. Please retry it and verify the result."

    notifications().insert_one({
        "user_id": bug["reporter_id"],
        "bug_id": bug["_id"],
        "message": message,
        "read": False,
        "created_at": datetime.now(timezone.utc),
    })
    log_activity(bug["_id"], bug["reporter_id"], "agent", "FIX_NOTIFICATION_SENT", {"message": message})
