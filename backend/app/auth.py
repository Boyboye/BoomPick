"""Authentication helpers.

Supports:
- Supabase Auth access tokens (Bearer) validated via Supabase /auth/v1/user
- Legacy local founder signed-cookie session (dev fallback)
- Cron secret for scheduled endpoints
"""

import base64
import hashlib
import hmac
import json
import time
from typing import Any

import httpx
from fastapi import Depends, HTTPException, Request, status

from .config import Settings, get_settings

SESSION_COOKIE_NAME = "boompick_session"


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _b64decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def verify_password(plain_password: str, settings: Settings) -> bool:
    """Verify founder password against configured hash or plaintext dev secret."""
    if settings.founder_password_hash:
        stored = settings.founder_password_hash
        if stored.startswith("pbkdf2_sha256$"):
            try:
                _, iter_str, salt, expected_hex = stored.split("$", 3)
                derived = hashlib.pbkdf2_hmac(
                    "sha256",
                    plain_password.encode("utf-8"),
                    salt.encode("utf-8"),
                    int(iter_str),
                ).hex()
                return hmac.compare_digest(derived, expected_hex)
            except Exception:
                return False
        return hmac.compare_digest(plain_password, stored)
    return hmac.compare_digest(plain_password, settings.founder_password)


def _sign(payload_b64: str, secret: str) -> str:
    sig = hmac.new(secret.encode("utf-8"), payload_b64.encode("utf-8"), hashlib.sha256).digest()
    return _b64encode(sig)


def create_session_token(email: str, settings: Settings) -> str:
    now = int(time.time())
    payload = {
        "sub": email,
        "role": "founder",
        "iat": now,
        "exp": now + settings.session_ttl_seconds,
    }
    payload_b64 = _b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    return f"{payload_b64}.{_sign(payload_b64, settings.auth_secret)}"


def read_session(request: Request, settings: Settings) -> dict | None:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token or "." not in token:
        return None
    payload_b64, sig = token.split(".", 1)
    expected = _sign(payload_b64, settings.auth_secret)
    if not hmac.compare_digest(sig, expected):
        return None
    try:
        payload = json.loads(_b64decode(payload_b64))
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None
    exp = payload.get("exp")
    if not isinstance(exp, int) or exp < int(time.time()):
        return None
    return payload


def _extract_bearer(request: Request) -> str | None:
    auth = request.headers.get("Authorization", "")
    if auth.lower().startswith("bearer "):
        token = auth.split(" ", 1)[1].strip()
        return token or None
    return None


def _validate_supabase_token(token: str, settings: Settings) -> dict[str, Any] | None:
    if not settings.supabase_url or not (settings.supabase_service_key or settings.supabase_anon_key):
        return None
    # Use anon key for auth user endpoint when available; service key also works.
    api_key = settings.supabase_anon_key or settings.supabase_service_key
    url = settings.supabase_url.rstrip("/") + "/auth/v1/user"
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url, headers={"apikey": api_key, "Authorization": f"Bearer {token}"})
    except httpx.HTTPError:
        return None
    if resp.status_code != 200:
        return None
    data = resp.json()
    if not isinstance(data, dict) or not data.get("id"):
        return None
    return data


def get_current_principal(request: Request, settings: Settings = Depends(get_settings)) -> dict | None:
    """Return authenticated principal dict or None."""
    if not settings.auth_enabled:
        return {"email": settings.founder_email, "role": "founder", "provider": "disabled"}

    # Supabase bearer token (preferred for hosted MVP)
    if settings.auth_mode.lower() == "supabase":
        token = _extract_bearer(request)
        if token:
            user = _validate_supabase_token(token, settings)
            if user:
                return {
                    "email": user.get("email"),
                    "role": "founder",
                    "provider": "supabase",
                    "user_id": user.get("id"),
                }
        # fall through to local cookie only if explicitly allowed? no: keep strict
        return None

    # Local signed-cookie mode
    payload = read_session(request, settings)
    if payload is None:
        return None
    return {"email": str(payload.get("sub", settings.founder_email)), "role": "founder", "provider": "local"}


def require_founder(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> dict:
    principal = get_current_principal(request, settings)
    if principal is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    return principal


def is_valid_cron_secret(request: Request, settings: Settings) -> bool:
    if not settings.cron_secret:
        return False
    provided = request.headers.get("X-Cron-Secret") or request.headers.get("x-cron-secret")
    return bool(provided) and hmac.compare_digest(provided, settings.cron_secret)


def require_founder_or_cron(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> dict:
    if is_valid_cron_secret(request, settings):
        return {"role": "cron"}
    return require_founder(request, settings)
