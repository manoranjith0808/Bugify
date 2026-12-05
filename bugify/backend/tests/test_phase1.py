"""Phase 1 smoke tests for transitions and authentication behavior."""

import mongomock
from fastapi.testclient import TestClient

import app.db as db
from app.main import app
from app.rules import ALLOWED_TRANSITIONS, validate_transition
import seed


client = TestClient(app)


def test_transition_map_contains_lifecycle() -> None:
    """Verify the lifecycle map is present and central."""

    assert "PENDING_REVIEW" in ALLOWED_TRANSITIONS
    assert "OPEN" in ALLOWED_TRANSITIONS["PENDING_REVIEW"]


def test_forbidden_transition_is_rejected() -> None:
    """Verify an illegal transition raises HTTP 409."""

    try:
        validate_transition("OPEN", "CLOSED")
        assert False, "illegal transition should have raised"
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 409


def test_demo_users_can_login_for_all_roles() -> None:
    """Seed one test database and verify tester, developer, and lead login."""

    db.database = mongomock.MongoClient().bugify
    seed.seed_users()

    cases = [
        ("tester@bugify.com", "tester"),
        ("dev@bugify.com", "developer"),
        ("lead@bugify.com", "lead"),
    ]
    for email, expected_role in cases:
        response = client.post("/auth/login", json={"email": email, "password": seed.DEMO_PASSWORD})
        assert response.status_code == 200
        assert response.json()["role"] == expected_role

    me_response = client.get("/auth/me", headers={"Authorization": f"Bearer {client.post('/auth/login', json={'email': 'lead@bugify.com', 'password': seed.DEMO_PASSWORD}).json()['access_token']}"})
    assert me_response.status_code == 200
    assert me_response.json()["email"] == "lead@bugify.com"
