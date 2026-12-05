"""Role-aware dashboard summaries."""

from fastapi import APIRouter, Depends

from app.db import bugs
from app.security import require_role


router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("")
def dashboard(user: dict = Depends(require_role("developer", "lead"))) -> dict:
    """Return prioritized bugs and status/severity counts."""

    query = {}
    if user["role"] == "developer":
        query = {"status": {"$in": ["OPEN", "IN_PROGRESS", "FIXED"]}}

    rows = list(bugs().find(query))
    open_rows = [row for row in rows if row["status"] in {"OPEN", "IN_PROGRESS"}]
    priority = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    open_rows.sort(key=lambda row: priority.get(row.get("severity", "Low"), 4))

    statuses: dict[str, int] = {}
    severities: dict[str, int] = {}
    for row in rows:
        statuses[row["status"]] = statuses.get(row["status"], 0) + 1
        severities[row["severity"]] = severities.get(row["severity"], 0) + 1

    output = []
    for row in open_rows:
        output.append({
            "id": str(row["_id"]),
            "title": row["title"],
            "severity": row["severity"],
            "status": row["status"],
            "component": row["component"],
            "owner_id": str(row["owner_id"]),
        })
    return {"bugs": output, "counts_by_status": statuses, "counts_by_severity": severities}
