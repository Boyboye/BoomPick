"""Authentication routes.

Supabase Auth is the primary mode; the legacy local login remains available
for local development when AUTH_MODE=local.
"""

import hmac

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from ..auth import (
    SESSION_COOKIE_NAME,
    create_session_token,
    get_current_principal,
    verify_password,
)
from ..config import Settings, get_settings
from ..domain.models import LoginRequest, SessionStatus

auth_router = APIRouter(prefix="/api/auth", tags=["Auth"])


@auth_router.get("/session", response_model=SessionStatus)
def get_session(
    request: Request, settings: Settings = Depends(get_settings)
) -> SessionStatus:
    principal = get_current_principal(request, settings)
    if principal is None:
        return SessionStatus(authenticated=False)
    return SessionStatus(
        authenticated=True,
        email=principal.get("email"),
        role=principal.get("role", "founder"),
    )


@auth_router.post("/login", response_model=SessionStatus)
def login(
    payload: LoginRequest,
    response: Response,
    settings: Settings = Depends(get_settings),
) -> SessionStatus:
    if settings.auth_mode.lower() == "supabase":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Use Supabase sign-in on the login page in Supabase auth mode.",
        )
    if not settings.auth_enabled:
        return SessionStatus(authenticated=True, email=settings.founder_email, role="founder")
    if not hmac.compare_digest(payload.email.strip().lower(), settings.founder_email.strip().lower()) or not verify_password(payload.password, settings):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    token = create_session_token(settings.founder_email, settings)
    response.set_cookie(
        SESSION_COOKIE_NAME,
        token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.session_ttl_seconds,
        path="/",
    )
    return SessionStatus(authenticated=True, email=settings.founder_email, role="founder")


@auth_router.post("/logout")
def logout(response: Response) -> dict:
    response.delete_cookie(SESSION_COOKIE_NAME, path="/")
    return {"ok": True}
