"""Helpers for recording the Bugify audit trail."""

from datetime import datetime, timezone
from typing import Any

from app.db import activity as activity_collection


def log_activity(
    bug_id: object,
    actor_id: object,
    actor_type: str,
    action: str,
    details: dict[str, Any] | None = None,
) -> None:
    """Write one immutable-style action record to the activity collection."""

    activity_collection().insert_one({
        "bug_id": bug_id,
        "actor_id": actor_id,
        "actor_type": actor_type,
        "action": action,
        "details": details or {},
        "timestamp": datetime.now(timezone.utc),
    })
