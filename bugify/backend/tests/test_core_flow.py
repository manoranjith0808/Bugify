"""Core Bugify flow tests using mongomock and mock LLM mode."""

import mongomock
from bson import ObjectId
from fastapi.testclient import TestClient

import app.db as db
from app.main import app
from app.agents.tools import create_draft_issue
from app.config import settings
from app.db import bugs
from app.rules import validate_transition
import seed
import app.agents.triage_agent as triage_agent
import app.agents.tools as agent_tools
import app.agents.notify_agent as notify_agent


client = TestClient(app)


def prepare_database() -> dict[str, str]:
    """Create an isolated seeded database and return role access tokens."""

    db.database = mongomock.MongoClient().bugify
    settings.llm_provider = "gemini"
    settings.dup_threshold = 0.55

    from app.agents import embeddings as embedding_module
    from app.agents import tools as tools_module
    from app.agents import triage_agent as triage_module
    embedding_module.embed = embedding_module.local_tfidf_embedding
    tools_module.embed = embedding_module.local_tfidf_embedding
    triage_module.embed = embedding_module.local_tfidf_embedding
    seed.embed = embedding_module.local_tfidf_embedding

    def test_generate_json(system: str, user: str) -> dict:
        lower = user.lower()
        if "notification" in system.lower():
            return {"message": "The issue is fixed. Please retry the checkout action."}
        if "duplicate" in system.lower():
            new_report = lower.split("new report:", 1)[-1]
            is_duplicate = "payment fails on pay click" in new_report
            return {"is_duplicate": is_duplicate, "reason": "The report matches the seeded payment bug." if is_duplicate else "No match."}
        return {
            "action": "ask_user" if "missing=" in lower and "[]" not in lower else "finish",
            "args": {},
            "message_to_user": "",
            "severity": "Critical",
            "owner_id": "",
            "component": "Checkout/Payment",
            "reasoning": "Payment checkout failures can prevent purchases and are Critical.",
        }

    triage_agent.generate_json = test_generate_json
    agent_tools.generate_json = test_generate_json
    notify_agent.generate_json = test_generate_json
    db.create_indexes()
    owner_ids = seed.seed_users()
    seed.seed_components(owner_ids)
    seed.seed_bugs(owner_ids)
    for row in bugs().find({}):
        from app.agents.embeddings import local_tfidf_embedding
        bugs().update_one({"_id": row["_id"]}, {"$set": {"embedding": local_tfidf_embedding(f"{row['title']} {row['description']}")}})

    tokens = {}
    for email in ("tester@bugify.com", "dev@bugify.com", "lead@bugify.com"):
        response = client.post("/auth/login", json={"email": email, "password": "Passw0rd!"})
        assert response.status_code == 200
        tokens[email] = response.json()["access_token"]
    return tokens


def auth(email: str, tokens: dict[str, str]) -> dict[str, str]:
    """Build bearer headers for a prepared token."""

    return {"Authorization": f"Bearer {tokens[email]}"}


def test_agent_cannot_create_open() -> None:
    """Reject any attempt to use the agent tool for an OPEN bug."""

    db.database = mongomock.MongoClient().bugify
    try:
        create_draft_issue({"text": "test", "reporter_id": ObjectId()}, "OPEN")
        assert False
    except ValueError:
        assert True


def test_checkout_flow_and_fixed_notification() -> None:
    """Exercise chat, review approval, developer status, and notification."""

    tokens = prepare_database()

    first = client.post("/api/chat", headers=auth("tester@bugify.com", tokens), json={"message": "Checkout page fails after clicking Pay."})
    assert first.status_code == 200
    assert first.json()["state"] == "NEEDS_INFO"
    session_id = first.json()["session_id"]

    second = client.post("/api/chat", headers=auth("tester@bugify.com", tokens), json={
        "session_id": session_id,
        "message": "Steps: add an item, open checkout, and click Pay. Chrome on Windows. Error: 500 payment declined.",
    })
    assert second.status_code == 200
    assert second.json()["bug_status"] == "PENDING_REVIEW"

    bug_id = second.json()["bug_id"]
    lead_headers = auth("lead@bugify.com", tokens)
    approved = client.post(f"/bugs/{bug_id}/approve", headers=lead_headers)
    assert approved.status_code == 200
    assert approved.json()["status"] == "OPEN"

    dev_headers = auth("dev@bugify.com", tokens)
    started = client.patch(f"/bugs/{bug_id}/status", headers=dev_headers, json={"status": "IN_PROGRESS"})
    assert started.status_code == 200
    fixed = client.patch(f"/bugs/{bug_id}/status", headers=dev_headers, json={"status": "FIXED"})
    assert fixed.status_code == 200

    notifications = client.get("/notifications", headers=auth("tester@bugify.com", tokens))
    assert notifications.status_code == 200
    assert len(notifications.json()) >= 1


def test_rbac_blocks_non_lead_approval() -> None:
    """Allow only the lead role to approve a PENDING_REVIEW bug."""

    tokens = prepare_database()
    pending = bugs().find_one({"status": "PENDING_REVIEW"})
    assert pending is not None

    tester = client.post(f"/bugs/{pending['_id']}/approve", headers=auth("tester@bugify.com", tokens))
    developer = client.post(f"/bugs/{pending['_id']}/approve", headers=auth("dev@bugify.com", tokens))
    lead = client.post(f"/bugs/{pending['_id']}/approve", headers=auth("lead@bugify.com", tokens))

    assert tester.status_code == 403
    assert developer.status_code == 403
    assert lead.status_code == 200


def test_near_duplicate_link() -> None:
    """Link a near-identical payment report to the seeded payment bug."""

    tokens = prepare_database()
    result = client.post("/api/chat", headers=auth("tester@bugify.com", tokens), json={"message": "Payment fails on Pay click at checkout."})
    assert result.status_code == 200
    assert result.json()["bug_status"] == "DUPLICATE"
    assert result.json()["state"] == "DUPLICATE"
