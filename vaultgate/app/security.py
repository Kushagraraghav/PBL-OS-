"""Authentication, bcrypt password hashing, JWT verification, and RBAC helpers."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Any, Callable

import bcrypt
import jwt
from flask import g, jsonify, redirect, request, url_for

from . import config
from .database import get_db, record_audit_log, utc_now_iso


class AuthError(Exception):
    """Authentication or authorization failure with HTTP status code."""

    def __init__(self, message: str, status_code: int = 401) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt with configured work factor."""
    salt = bcrypt.gensalt(rounds=config.BCRYPT_ROUNDS)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Constant-time verification of plaintext password against stored bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: int, username: str, role: str) -> tuple[str, str]:
    """Mint a signed HS256 JWT with unique jti and bounded lifetime."""
    now = datetime.now(timezone.utc)
    jti = str(uuid.uuid4())
    payload = {
        "sub": username,
        "uid": user_id,
        "role": role,
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=config.ACCESS_TOKEN_EXPIRE_MINUTES)).timestamp()),
    }
    token = jwt.encode(payload, config.JWT_SECRET_KEY, algorithm=config.JWT_ALGORITHM)
    return token, jti


def revoke_token(jti: str) -> None:
    """Persist a revoked JWT identifier so logged-out tokens cannot be replayed."""
    with get_db() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO revoked_tokens (jti, revoked_at) VALUES (?, ?)",
            (jti, utc_now_iso()),
        )


def extract_token() -> str | None:
    """Extract bearer token from Authorization header or session cookie."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
        if token:
            return token
    cookie_token = request.cookies.get(config.COOKIE_NAME)
    return cookie_token.strip() if cookie_token else None


def decode_and_verify_token(token: str) -> dict[str, Any]:
    """Validate JWT signature, expiration, and revocation list."""
    try:
        payload = jwt.decode(token, config.JWT_SECRET_KEY, algorithms=[config.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError as exc:
        raise AuthError("Session expired. Please log in again.", 401) from exc
    except jwt.InvalidTokenError as exc:
        raise AuthError("Invalid authentication token.", 401) from exc

    jti = payload.get("jti")
    if not jti:
        raise AuthError("Malformed token.", 401)

    with get_db() as conn:
        revoked = conn.execute("SELECT 1 FROM revoked_tokens WHERE jti = ?", (jti,)).fetchone()
        if revoked:
            raise AuthError("Session has been revoked. Please log in again.", 401)
        user_row = conn.execute(
            "SELECT id, username, email, role, is_active FROM users WHERE id = ? AND username = ?",
            (payload.get("uid"), payload.get("sub")),
        ).fetchone()

    if not user_row or not user_row["is_active"]:
        raise AuthError("Account unavailable.", 401)

    return {
        "id": user_row["id"],
        "username": user_row["username"],
        "email": user_row["email"],
        "role": user_row["role"],
        "jti": jti,
    }


def get_optional_user() -> dict[str, Any] | None:
    """Return authenticated user if cookie/token is valid, otherwise None."""
    token = extract_token()
    if not token:
        return None
    try:
        return decode_and_verify_token(token)
    except AuthError:
        return None


def require_auth(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator enforcing valid authentication on JSON API routes."""
    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any):
        token = extract_token()
        if not token:
            return jsonify({"detail": "Authentication credentials were not provided."}), 401
        try:
            g.current_user = decode_and_verify_token(token)
        except AuthError as exc:
            return jsonify({"detail": exc.message}), exc.status_code
        return fn(*args, **kwargs)
    return wrapper


def require_admin(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator enforcing Admin RBAC authorization on JSON API routes."""
    @wraps(fn)
    @require_auth
    def wrapper(*args: Any, **kwargs: Any):
        user = g.current_user
        if user["role"] != "admin":
            client_ip = request.remote_addr or "127.0.0.1"
            record_audit_log(
                actor_username=user["username"],
                actor_role=user["role"],
                action="RBAC_DENIED",
                target=request.path,
                status="DENIED",
                ip_address=client_ip,
                details=f"Role '{user['role']}' attempted unauthorized access to admin resource.",
            )
            return jsonify({"detail": "Access denied: Admin role required."}), 403
        return fn(*args, **kwargs)
    return wrapper


def require_page_login(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator redirecting unauthenticated browser requests to /login."""
    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any):
        user = get_optional_user()
        if not user:
            return redirect(url_for("login_page"))
        g.current_user = user
        return fn(*args, **kwargs)
    return wrapper
