"""Authentication endpoints."""

from fastapi import APIRouter, Depends, HTTPException

from app.db import users
from app.models import LoginRequest, LoginResponse, UserPublic
from app.security import create_access_token, get_current_user, verify_password


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
def login(credentials: LoginRequest) -> LoginResponse:
    """Authenticate credentials and return a signed access token."""

    user = users().find_one({"email": credentials.email.lower().strip()})
    if user is None or not verify_password(credentials.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail={"code": "INVALID_CREDENTIALS", "message": "Email or password is incorrect"})

    token = create_access_token(str(user["_id"]), user["role"])
    return LoginResponse(access_token=token, role=user["role"], name=user["name"])


@router.get("/me", response_model=UserPublic)
def me(user: dict = Depends(get_current_user)) -> dict:
    """Return the profile of the currently authenticated user."""

    return {**user, "_id": str(user["_id"])}
