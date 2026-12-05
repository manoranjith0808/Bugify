"""Pydantic request, response, and domain models."""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Role(str, Enum):
    """Supported application roles."""

    tester = "tester"
    developer = "developer"
    lead = "lead"


class BugStatus(str, Enum):
    """Supported bug lifecycle statuses."""

    NEEDS_INFO = "NEEDS_INFO"
    PENDING_REVIEW = "PENDING_REVIEW"
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    FIXED = "FIXED"
    CLOSED = "CLOSED"
    REJECTED = "REJECTED"
    DUPLICATE = "DUPLICATE"


class Severity(str, Enum):
    """Supported bug severities."""

    Critical = "Critical"
    High = "High"
    Medium = "Medium"
    Low = "Low"


class LoginRequest(BaseModel):
    """Credentials submitted by a user."""

    email: str
    password: str


class LoginResponse(BaseModel):
    """Token and basic profile returned after login."""

    access_token: str
    role: Role
    name: str


class UserPublic(BaseModel):
    """Safe public user representation."""

    id: str = Field(alias="_id")
    name: str
    email: str
    role: Role

    model_config = {"populate_by_name": True}


class ChatRequest(BaseModel):
    """A tester message in a chat session."""

    session_id: str | None = None
    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    """Result returned after one triage turn."""

    session_id: str
    reply: str
    state: str
    bug_id: str | None = None
    bug_status: str | None = None


class ErrorResponse(BaseModel):
    """Consistent API error payload."""

    code: str
    message: str
    details: Any | None = None
