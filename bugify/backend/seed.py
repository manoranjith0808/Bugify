"""Idempotently seed demo users, components, and sample bugs."""

from datetime import datetime, timezone

from app.db import activity, bugs, components, create_indexes, users
from app.security import hash_password
from app.agents.embeddings import embed


DEMO_PASSWORD = "Passw0rd!"


def utc_now() -> datetime:
    """Return a timezone-aware timestamp."""

    return datetime.now(timezone.utc)


def seed_users() -> dict[str, object]:
    """Create demo accounts and return their database IDs by email."""

    accounts = [
        ("Test Tester", "tester@bugify.com", "tester"),
        ("Dev One", "dev@bugify.com", "developer"),
        ("Dev Two", "dev2@bugify.com", "developer"),
        ("Triage Lead", "lead@bugify.com", "lead"),
    ]
    ids: dict[str, object] = {}
    for name, email, role in accounts:
        existing = users().find_one({"email": email})
        if existing:
            ids[email] = existing["_id"]
            continue
        result = users().insert_one({
            "name": name,
            "email": email,
            "password_hash": hash_password(DEMO_PASSWORD),
            "role": role,
        })
        ids[email] = result.inserted_id
    return ids


def seed_components(owner_ids: dict[str, object]) -> None:
    """Create component owner mappings."""

    component_rows = [
        ("Checkout/Payment", ["checkout", "payment", "pay", "card", "charge"], owner_ids["dev@bugify.com"]),
        ("Login/Auth", ["login", "logout", "password", "signin", "authentication"], owner_ids["dev2@bugify.com"]),
        ("Dashboard/UI", ["dashboard", "button", "alignment", "layout", "css"], owner_ids["dev@bugify.com"]),
        ("Search", ["search", "filter", "results", "query"], owner_ids["dev2@bugify.com"]),
    ]
    for name, keywords, owner_id in component_rows:
        components().update_one(
            {"name": name},
            {"$set": {"name": name, "keywords": keywords, "owner_id": owner_id}},
            upsert=True,
        )


def seed_bugs(owner_ids: dict[str, object]) -> None:
    """Create a small representative bug dataset only if it is empty."""

    if bugs().count_documents({}) > 0:
        return

    now = utc_now()
    tester_id = owner_ids["tester@bugify.com"]
    dev_id = owner_ids["dev@bugify.com"]
    dev2_id = owner_ids["dev2@bugify.com"]

    rows = [
        ("Payment fails on Pay click", "Checkout payment request fails after Pay is clicked.", "Critical", "Checkout/Payment", dev_id, "OPEN"),
        ("Login redirect loops", "Successful login redirects back to the login page.", "High", "Login/Auth", dev2_id, "OPEN"),
        ("Dashboard cards overlap", "Cards overlap on narrower dashboard widths.", "Low", "Dashboard/UI", dev_id, "OPEN"),
        ("Search results missing", "Search omits exact title matches.", "Medium", "Search", dev2_id, "IN_PROGRESS"),
        ("Payment receipt not displayed", "A successful charge does not show a receipt.", "High", "Checkout/Payment", dev_id, "FIXED"),
        ("Password reset email delayed", "Reset email arrives after several minutes.", "Medium", "Login/Auth", dev2_id, "OPEN"),
        ("Pay button freezes", "Pay button remains disabled after a network timeout.", "High", "Checkout/Payment", dev_id, "PENDING_REVIEW"),
        ("Filter reset on refresh", "Active search filter resets after page refresh.", "Low", "Search", dev2_id, "OPEN"),
        ("Dashboard export is blank", "CSV export downloads without data.", "High", "Dashboard/UI", dev_id, "IN_PROGRESS"),
        ("Sign-out session persists", "Signing out still allows back-navigation to private pages.", "Critical", "Login/Auth", dev2_id, "OPEN"),
        ("Card form loses input", "Checkout form clears fields after validation error.", "Medium", "Checkout/Payment", dev_id, "NEEDS_INFO"),
        ("Search highlights wrong term", "Search result highlights one word instead of the query.", "Low", "Search", dev2_id, "CLOSED"),
    ]

    for title, description, severity, component, owner_id, bug_status in rows:
        bug_id = bugs().insert_one({
            "title": title,
            "description": description,
            "steps": [],
            "expected": "",
            "actual": description,
            "environment": "",
            "component": component,
            "severity": severity,
            "owner_id": owner_id,
            "status": bug_status,
            "reporter_id": tester_id,
            "embedding": [],
            "duplicate_of": None,
            "ai_reasoning": "",
            "created_at": now,
            "updated_at": now,
        }).inserted_id
        activity().insert_one({
            "bug_id": bug_id,
            "actor_id": tester_id,
            "actor_type": "agent",
            "action": "SEEDED",
            "details": {"message": "Sample bug created by seed data"},
            "timestamp": now,
        })


def main() -> None:
    """Run all seed operations in dependency order."""

    create_indexes()
    owner_ids = seed_users()
    seed_components(owner_ids)
    seed_bugs(owner_ids)
    for row in bugs().find({}):
        text = f"{row.get('title', '')} {row.get('description', '')}"
        bugs().update_one({"_id": row["_id"]}, {"$set": {"embedding": embed(text)}})
    print("Bugify seed complete")
    print("Demo password: Passw0rd!")


if __name__ == "__main__":
    main()
