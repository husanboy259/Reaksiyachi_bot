"""Authentication helpers shared by dashboard and JSON API routes."""

from __future__ import annotations

from fastapi import HTTPException, Request, status

from app.core.config import settings
from app.core.security import constant_time_compare


def current_user(request: Request) -> dict | None:
    try:
        user_id = request.session.get("user_id")
    except AssertionError:  # pragma: no cover - session middleware missing
        return None
    if not user_id:
        # Backward compat for existing password sessions.
        if request.session.get("authenticated"):
            return {"id": 0, "is_admin": True, "name": "admin"}
        return None
    return {
        "id": int(user_id),
        "is_admin": bool(request.session.get("is_admin")),
        "name": str(request.session.get("name") or ""),
    }


def is_dashboard_authenticated(request: Request) -> bool:
    return current_user(request) is not None


def require_login(request: Request) -> dict:
    user = current_user(request)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER, headers={"Location": "/login"}
        )
    return user


def require_admin(request: Request) -> dict:
    user = require_login(request)
    if not user["is_admin"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")
    return user


def require_api_admin(request: Request) -> None:
    token = request.headers.get("X-Admin-Token", "")
    if token and constant_time_compare(token, settings.dashboard_password):
        return
    user = current_user(request)
    if user and user["is_admin"]:
        return
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Provide a valid X-Admin-Token header or log in as admin.",
    )
