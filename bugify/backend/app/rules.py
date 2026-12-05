"""Server-side bug status transition rules."""

from fastapi import HTTPException, status


ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "NEEDS_INFO": {"PENDING_REVIEW", "REJECTED", "DUPLICATE"},
    "PENDING_REVIEW": {"OPEN", "REJECTED"},
    "OPEN": {"IN_PROGRESS"},
    "IN_PROGRESS": {"FIXED"},
    "FIXED": {"CLOSED"},
    "REJECTED": set(),
    "DUPLICATE": set(),
    "CLOSED": set(),
}


def validate_transition(current: str, new: str) -> None:
    """Raise HTTP 409 when a status change is not allowed."""

    if new not in ALLOWED_TRANSITIONS.get(current, set()):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "INVALID_TRANSITION", "message": f"Cannot change bug from {current} to {new}"},
        )
