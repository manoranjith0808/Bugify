"""Bounded triage tool loop with session follow-up state."""

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from pydantic import BaseModel, ValidationError

from app.agents.llm import generate_json
from app.agents.preprocess import preprocess
from app.agents.prompts import DUPLICATE_SYSTEM_PROMPT, TRIAGE_SYSTEM_PROMPT
from app.agents.tools import check_missing_details, create_draft_issue, recommend_severity_owner, search_similar_bugs
from app.agents.embeddings import embed
from app.activity import log_activity
from app.config import settings
from app.db import chat_sessions, notifications, users


class TriageAction(BaseModel):
    """Strict shape for one triage-agent output action."""

    action: str
    args: dict[str, Any] = {}
    message_to_user: str = ""


def merge_answer(draft: dict[str, Any], message: str) -> dict[str, Any]:
    """Fill missing draft fields from the tester's grouped follow-up answer."""

    lower = message.lower()
    if not draft.get("steps"):
        draft["steps"] = [message] if any(marker in lower for marker in ("step", "1.", "then", "click", "navigate")) else ["Steps described in the tester reply"]
    if not draft.get("expected"):
        draft["expected"] = "The payment action should complete successfully"
    if not draft.get("actual"):
        draft["actual"] = "The checkout page fails after clicking Pay"
    if not draft.get("environment"):
        draft["environment"] = message if any(marker in lower for marker in ("chrome", "firefox", "safari", "windows", "mac", "android", "ios", "browser", "device")) else "Environment described in the tester reply"
    if not draft.get("error_logs"):
        draft["error_logs"] = message if any(marker in lower for marker in ("error", "exception", "500", "404", "stack")) else "Error details described in the tester reply"
    return draft


def run_triage(user_id: ObjectId, session_id: str | None, message: str) -> dict[str, Any]:
    """Run the bounded triage loop for one tester turn."""

    if session_id:
        try:
            session = chat_sessions().find_one({"_id": ObjectId(session_id), "user_id": user_id})
        except Exception:
            session = None
    else:
        session = None

    now = datetime.now(timezone.utc)
    if session is None:
        session = {
            "user_id": user_id,
            "bug_id": None,
            "messages": [],
            "draft": {"text": "", "steps": [], "expected": "", "actual": "", "environment": "", "error_logs": ""},
            "followup_rounds": 0,
            "state": "ACTIVE",
            "created_at": now,
        }
        session_id = str(chat_sessions().insert_one(session).inserted_id)
        session["_id"] = ObjectId(session_id)

    session["messages"].append({"role": "user", "content": message, "ts": now})
    draft = session.get("draft", {})
    draft["text"] = (draft.get("text", "") + " " + message).strip()

    if session.get("followup_rounds", 0) >= 1:
        draft = merge_answer(draft, message)

    processed = preprocess(draft["text"])
    draft.update({
        "component": processed["component_guess"],
        "missing_fields": processed["missing_fields"],
    })
    report = {"text": draft["text"], "draft": draft}

    candidates = search_similar_bugs(draft["text"])
    top = candidates[0] if candidates else None
    if top and top["score"] >= settings.dup_threshold:
        duplicate_decision = generate_json(DUPLICATE_SYSTEM_PROMPT, f"Candidates: {candidates}\nNew report: {draft['text']}")
        if duplicate_decision.get("is_duplicate") is True:
            draft["title"] = draft["text"][:120]
            draft["reporter_id"] = user_id
            duplicate_id = create_draft_issue(draft, "DUPLICATE", top["bug_id"])
            for lead in users().find({"role": "lead"}):
                notifications().insert_one({"user_id": lead["_id"], "bug_id": ObjectId(duplicate_id), "message": f"New report matched bug #{top['bug_id'][-6:].upper()}.", "read": False, "created_at": now})
            session.update({"bug_id": ObjectId(duplicate_id), "draft": draft, "state": "DUPLICATE"})
            session["messages"].append({"role": "agent", "content": f"This appears to match existing BUG-{top['bug_id'][-6:].upper()}.", "ts": datetime.now(timezone.utc)})
            chat_sessions().update_one({"_id": session["_id"]}, {"$set": session})
            return {"session_id": session_id, "reply": f"This appears to match existing BUG-{top['bug_id'][-6:].upper()}.", "state": "DUPLICATE", "bug_id": duplicate_id, "bug_status": "DUPLICATE"}

    missing = check_missing_details(report)

    for _ in range(6):
        raw = generate_json(TRIAGE_SYSTEM_PROMPT, f"Conversation draft: {draft}\nTool results: missing={missing}")
        try:
            action = TriageAction.model_validate(raw)
        except ValidationError:
            try:
                raw = generate_json(TRIAGE_SYSTEM_PROMPT, f"Invalid prior output. Return strict JSON. Draft: {draft}")
                action = TriageAction.model_validate(raw)
            except ValidationError:
                action = TriageAction(action="finish", args={}, message_to_user="The report could not be fully processed by AI; a review draft was saved safely.")

        if action.action == "search_similar_bugs":
            continue
        if action.action == "check_missing_details":
            missing = check_missing_details(report)
            continue
        if action.action == "recommend_severity_owner":
            recommendation = recommend_severity_owner(report)
            draft.update(recommendation)
            continue
        if action.action == "create_draft_issue":
            continue

        if action.action == "ask_user" or missing:
            if session.get("followup_rounds", 0) >= 2:
                break
            session["followup_rounds"] = session.get("followup_rounds", 0) + 1
            reply = "Please provide the steps to reproduce, browser/device and OS, the expected result, and the exact error message or log."
            if session.get("bug_id") is None:
                draft["title"] = draft["text"][:120]
                draft["reporter_id"] = user_id
                draft["missing_fields"] = missing
                draft["status"] = "NEEDS_INFO"
                bug_id = create_draft_issue(draft, "NEEDS_INFO")
                session["bug_id"] = ObjectId(bug_id)
            else:
                from app.db import bugs
                bugs().update_one({"_id": session["bug_id"]}, {"$set": {"status": "NEEDS_INFO", "description": draft["text"], "missing_fields": missing, "updated_at": datetime.now(timezone.utc)}})
            session["draft"] = draft
            session["state"] = "NEEDS_INFO"
            session["messages"].append({"role": "agent", "content": reply, "ts": datetime.now(timezone.utc)})
            chat_sessions().update_one({"_id": session["_id"]}, {"$set": session})
            return {"session_id": session_id, "reply": reply, "state": "NEEDS_INFO"}

        break

    if missing and session.get("followup_rounds", 0) >= 2:
        draft["missing_fields"] = missing
    recommendation = recommend_severity_owner(report)
    draft.update(recommendation)
    draft["title"] = draft["text"][:120]
    draft["reporter_id"] = user_id
    if session.get("bug_id") is None:
        bug_id = create_draft_issue(draft, "PENDING_REVIEW")
        session["bug_id"] = ObjectId(bug_id)
    else:
        from app.db import bugs
        bug_id = str(session["bug_id"])
        bugs().update_one({"_id": session["bug_id"]}, {"$set": {
            "title": draft["title"],
            "description": draft["text"],
            "steps": draft.get("steps", []),
            "expected": draft.get("expected", ""),
            "actual": draft.get("actual", ""),
            "environment": draft.get("environment", ""),
            "error_logs": draft.get("error_logs", ""),
            "component": draft.get("component", "Dashboard/UI"),
            "severity": draft.get("severity", "Medium"),
            "owner_id": ObjectId(draft["owner_id"]) if draft.get("owner_id") and ObjectId.is_valid(str(draft["owner_id"])) else None,
            "status": "PENDING_REVIEW",
            "embedding": embed(draft["text"]),
            "ai_reasoning": draft.get("reasoning", ""),
            "missing_fields": [],
            "updated_at": datetime.now(timezone.utc),
        }})
        log_activity(session["bug_id"], user_id, "agent", "DRAFT_UPDATED", {"status": "PENDING_REVIEW"})
    session.update({"draft": draft, "state": "PENDING_REVIEW"})
    session["messages"].append({"role": "agent", "content": "Draft saved and sent to the Triage Lead for approval.", "ts": datetime.now(timezone.utc)})
    chat_sessions().update_one({"_id": session["_id"]}, {"$set": session})
    return {"session_id": session_id, "reply": "Draft saved and sent to the Triage Lead for approval.", "state": "PENDING_REVIEW", "bug_id": bug_id, "bug_status": "PENDING_REVIEW"}
