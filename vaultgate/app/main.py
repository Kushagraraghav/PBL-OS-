"""Main Flask application for VaultGate (Track D: Application Security)."""

from __future__ import annotations

from pathlib import Path

from flask import Flask, Response, g, jsonify, make_response, redirect, render_template, request, url_for
from pydantic import ValidationError

from . import config
from .database import get_db, init_db, record_audit_log, utc_now_iso
from .ratelimit import SlidingWindowRateLimiter
from .schemas import LoginRequest, RegisterRequest, ResourceCreate
from .security import (
    create_access_token,
    get_optional_user,
    hash_password,
    require_admin,
    require_auth,
    require_page_login,
    revoke_token,
    verify_password,
)

APP_DIR = Path(__file__).resolve().parent

app = Flask(
    __name__,
    template_folder=str(APP_DIR / "templates"),
    static_folder=str(APP_DIR / "static"),
)

auth_limiter = SlidingWindowRateLimiter(
    max_attempts=config.RATE_LIMIT_MAX_ATTEMPTS,
    window_seconds=config.RATE_LIMIT_WINDOW_SECONDS,
)


def _client_ip() -> str:
    return request.remote_addr or "127.0.0.1"


def _validation_error_response(exc: ValidationError):
    errors = []
    for err in exc.errors():
        loc = ".".join(str(x) for x in err.get("loc", []))
        errors.append({"field": loc or "request", "message": err.get("msg", "Invalid input")})
    return jsonify({"detail": "Input validation failed.", "errors": errors}), 422


def _set_session_cookie(response: Response, token: str) -> None:
    if config.IS_HARDENED:
        response.set_cookie(
            key=config.COOKIE_NAME,
            value=token,
            httponly=True,
            samesite="Lax",
            secure=config.COOKIE_SECURE,
            max_age=config.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            path="/",
        )
    else:
        # Baseline audit mode intentionally omits HttpOnly and SameSite for ZAP demonstration.
        response.set_cookie(
            key=config.COOKIE_NAME,
            value=token,
            httponly=False,
            samesite=None,
            secure=False,
            max_age=config.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            path="/",
        )


@app.after_request
def apply_security_headers(response: Response) -> Response:
    """Attach defensive HTTP response headers in hardened mode; expose baseline gaps in audit mode."""
    if config.IS_HARDENED:
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self'; "
            "img-src 'self' data:; "
            "font-src 'self'; "
            "connect-src 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "frame-ancestors 'none'; "
            "form-action 'self'"
        )
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        response.headers["Server"] = "VaultGate"
        if not request.path.startswith("/static"):
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
            response.headers["Pragma"] = "no-cache"
    else:
        # Baseline audit mode exposes permissive CORS & server banner for ZAP before-scan comparison.
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["X-Powered-By"] = "Flask/3.x Python/3.12"
    return response


# ---------------------------------------------------------------------------
# HTML UI Pages
# ---------------------------------------------------------------------------


@app.get("/")
def index_page():
    user = get_optional_user()
    if user:
        return redirect(url_for("user_dashboard_page"))
    return render_template("login.html", app_mode=config.APP_ENV, is_hardened=config.IS_HARDENED, notice="", user=None)


@app.get("/login")
def login_page():
    user = get_optional_user()
    if user:
        return redirect(url_for("user_dashboard_page"))
    notice = request.args.get("notice", "")
    resp = make_response(
        render_template(
            "login.html",
            app_mode=config.APP_ENV,
            is_hardened=config.IS_HARDENED,
            notice=notice[:120] if config.IS_HARDENED else notice,
            user=None,
        )
    )
    if not config.IS_HARDENED:
        resp.set_cookie("vg_client_pref", "standard", httponly=False, samesite=None, path="/")
    return resp


@app.get("/register")
def register_page():
    user = get_optional_user()
    if user:
        return redirect(url_for("user_dashboard_page"))
    return render_template("register.html", app_mode=config.APP_ENV, is_hardened=config.IS_HARDENED, user=None)


@app.get("/dashboard")
@require_page_login
def user_dashboard_page():
    user = g.current_user
    q = request.args.get("q", "").strip()
    with get_db() as conn:
        if q:
            like_q = f"%{q}%"
            rows = conn.execute(
                """
                SELECT id, owner_id, title, content, classification, created_at
                FROM resources
                WHERE owner_id = ? AND (title LIKE ? OR content LIKE ?)
                ORDER BY id DESC
                """,
                (user["id"], like_q, like_q),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, owner_id, title, content, classification, created_at
                FROM resources
                WHERE owner_id = ?
                ORDER BY id DESC
                """,
                (user["id"],),
            ).fetchall()

    return render_template(
        "user_dashboard.html",
        user=user,
        resources=[dict(r) for r in rows],
        search_query=q,
        is_hardened=config.IS_HARDENED,
    )


@app.get("/admin")
@require_page_login
def admin_dashboard_page():
    user = g.current_user
    if user["role"] != "admin":
        record_audit_log(
            actor_username=user["username"],
            actor_role=user["role"],
            action="UI_ADMIN_ACCESS_DENIED",
            target="/admin",
            status="DENIED",
            ip_address=_client_ip(),
            details="Non-admin user attempted to open /admin HTML dashboard.",
        )
        return (
            render_template(
                "error.html",
                user=user,
                status_code=403,
                title="403 Forbidden — Admin Privileges Required",
                message=(
                    f"Account '{user['username']}' holds role '{user['role']}'. "
                    "Access to the Admin Control Console is restricted by server-side RBAC."
                ),
                is_hardened=config.IS_HARDENED,
            ),
            403,
        )

    with get_db() as conn:
        users = conn.execute(
            "SELECT id, username, email, role, is_active, created_at FROM users ORDER BY id ASC"
        ).fetchall()
        logs = conn.execute(
            """
            SELECT id, timestamp, actor_username, actor_role, action, target, status, ip_address, details
            FROM audit_logs
            ORDER BY id DESC
            LIMIT 25
            """
        ).fetchall()
        total_resources = conn.execute("SELECT COUNT(*) AS cnt FROM resources").fetchone()["cnt"]
        denied_count = conn.execute(
            "SELECT COUNT(*) AS cnt FROM audit_logs WHERE status IN ('DENIED', 'BLOCKED')"
        ).fetchone()["cnt"]

    return render_template(
        "admin_dashboard.html",
        user=user,
        users=[dict(u) for u in users],
        logs=[dict(l) for l in logs],
        stats={
            "total_users": len(users),
            "total_resources": total_resources,
            "security_blocks": denied_count,
        },
        is_hardened=config.IS_HARDENED,
    )


@app.get("/logout")
def logout_page():
    user = get_optional_user()
    if user:
        revoke_token(user["jti"])
        record_audit_log(
            actor_username=user["username"],
            actor_role=user["role"],
            action="LOGOUT",
            target="/logout",
            status="SUCCESS",
            ip_address=_client_ip(),
            details="Session token revoked via jti blacklist.",
        )
    response = redirect(url_for("login_page"))
    response.delete_cookie(config.COOKIE_NAME, path="/")
    return response


# ---------------------------------------------------------------------------
# JSON API Endpoints
# ---------------------------------------------------------------------------


@app.get("/api/health")
def api_health():
    return jsonify(
        {
            "status": "ok",
            "service": "VaultGate",
            "mode": "hardened" if config.IS_HARDENED else config.APP_ENV,
        }
    )


@app.post("/api/auth/register")
def api_register():
    raw = request.get_json(silent=True) or {}
    try:
        payload = RegisterRequest.model_validate(raw)
    except ValidationError as exc:
        return _validation_error_response(exc)

    ip = _client_ip()
    if config.IS_HARDENED:
        allowed, remaining, retry_after = auth_limiter.check(f"{ip}:register")
        if not allowed:
            record_audit_log(
                actor_username=payload.username,
                actor_role="anonymous",
                action="RATE_LIMIT_REGISTER",
                target="/api/auth/register",
                status="BLOCKED",
                ip_address=ip,
                details="Exceeded registration rate limit.",
            )
            return (
                jsonify({"detail": f"Too many registration attempts. Retry after {retry_after} seconds."}),
                429,
                {"Retry-After": str(retry_after), "X-RateLimit-Remaining": str(remaining)},
            )

    pw_hash = hash_password(payload.password)
    with get_db() as conn:
        dup = conn.execute(
            "SELECT id FROM users WHERE username = ? OR email = ?",
            (payload.username, payload.email),
        ).fetchone()
        if dup:
            return jsonify({"detail": "An account with that username or email already exists."}), 409

        cursor = conn.execute(
            "INSERT INTO users (username, email, password_hash, role, created_at) VALUES (?, ?, ?, 'user', ?)",
            (payload.username, payload.email, pw_hash, utc_now_iso()),
        )
        new_id = cursor.lastrowid

    record_audit_log(
        actor_username=payload.username,
        actor_role="user",
        action="USER_REGISTERED",
        target="/api/auth/register",
        status="SUCCESS",
        ip_address=ip,
        details="New user registered with bcrypt-hashed password and default 'user' role.",
    )
    return (
        jsonify(
            {
                "message": "Account registered successfully.",
                "user": {"id": new_id, "username": payload.username, "email": payload.email, "role": "user"},
            }
        ),
        201,
    )


@app.post("/api/auth/login")
def api_login():
    raw = request.get_json(silent=True) or {}
    try:
        payload = LoginRequest.model_validate(raw)
    except ValidationError as exc:
        return _validation_error_response(exc)

    ip = _client_ip()
    if config.IS_HARDENED:
        allowed, remaining, retry_after = auth_limiter.check(f"{ip}:login")
        if not allowed:
            record_audit_log(
                actor_username=payload.username[:32],
                actor_role="anonymous",
                action="RATE_LIMIT_LOGIN",
                target="/api/auth/login",
                status="BLOCKED",
                ip_address=ip,
                details="Exceeded login rate limit threshold (5 attempts / 60s).",
            )
            return (
                jsonify({"detail": f"Too many login attempts. Retry after {retry_after} seconds."}),
                429,
                {"Retry-After": str(retry_after), "X-RateLimit-Remaining": str(remaining)},
            )

    with get_db() as conn:
        user = conn.execute(
            "SELECT id, username, email, password_hash, role, is_active FROM users WHERE username = ?",
            (payload.username,),
        ).fetchone()

    if not user or not user["is_active"] or not verify_password(payload.password, user["password_hash"]):
        record_audit_log(
            actor_username=payload.username[:32],
            actor_role="anonymous",
            action="LOGIN_FAILED",
            target="/api/auth/login",
            status="DENIED",
            ip_address=ip,
            details="Invalid credentials rejected.",
        )
        return jsonify({"detail": "Invalid username or password."}), 401

    token, _ = create_access_token(user["id"], user["username"], user["role"])
    resp = make_response(
        jsonify(
            {
                "message": "Authentication successful.",
                "access_token": token,
                "token_type": "bearer",
                "user": {
                    "id": user["id"],
                    "username": user["username"],
                    "email": user["email"],
                    "role": user["role"],
                },
            }
        )
    )
    _set_session_cookie(resp, token)
    record_audit_log(
        actor_username=user["username"],
        actor_role=user["role"],
        action="LOGIN_SUCCESS",
        target="/api/auth/login",
        status="SUCCESS",
        ip_address=ip,
        details="Authenticated via bcrypt + HS256 JWT.",
    )
    return resp


@app.post("/api/auth/logout")
@require_auth
def api_logout():
    user = g.current_user
    revoke_token(user["jti"])
    resp = make_response(jsonify({"message": "Logged out and token revoked."}))
    resp.delete_cookie(config.COOKIE_NAME, path="/")
    record_audit_log(
        actor_username=user["username"],
        actor_role=user["role"],
        action="API_LOGOUT",
        target="/api/auth/logout",
        status="SUCCESS",
        ip_address=_client_ip(),
        details="JWT identifier added to revocation table.",
    )
    return resp


@app.get("/api/me")
@require_auth
def api_me():
    user = g.current_user
    return jsonify(
        {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "role": user["role"],
        }
    )


@app.get("/api/resources")
@require_auth
def api_list_resources():
    user = g.current_user
    clean_q = request.args.get("q", "").strip()[:80]
    with get_db() as conn:
        if clean_q:
            like_q = f"%{clean_q}%"
            rows = conn.execute(
                """
                SELECT id, owner_id, title, content, classification, created_at
                FROM resources
                WHERE owner_id = ? AND (title LIKE ? OR content LIKE ?)
                ORDER BY id DESC
                """,
                (user["id"], like_q, like_q),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, owner_id, title, content, classification, created_at
                FROM resources
                WHERE owner_id = ?
                ORDER BY id DESC
                """,
                (user["id"],),
            ).fetchall()
    return jsonify({"items": [dict(r) for r in rows]})


@app.post("/api/resources")
@require_auth
def api_create_resource():
    raw = request.get_json(silent=True) or {}
    try:
        payload = ResourceCreate.model_validate(raw)
    except ValidationError as exc:
        return _validation_error_response(exc)

    user = g.current_user
    created_at = utc_now_iso()
    with get_db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO resources (owner_id, title, content, classification, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user["id"], payload.title, payload.content, payload.classification, created_at),
        )
        new_id = cursor.lastrowid
    record_audit_log(
        actor_username=user["username"],
        actor_role=user["role"],
        action="RESOURCE_CREATED",
        target=f"/api/resources/{new_id}",
        status="SUCCESS",
        ip_address=_client_ip(),
        details=f"Created {payload.classification} note '{payload.title}'.",
    )
    return (
        jsonify(
            {
                "id": new_id,
                "owner_id": user["id"],
                "title": payload.title,
                "content": payload.content,
                "classification": payload.classification,
                "created_at": created_at,
            }
        ),
        201,
    )


@app.get("/api/resources/<int:resource_id>")
@require_auth
def api_get_resource(resource_id: int):
    user = g.current_user
    with get_db() as conn:
        row = conn.execute(
            "SELECT id, owner_id, title, content, classification, created_at FROM resources WHERE id = ?",
            (resource_id,),
        ).fetchone()
    if not row:
        return jsonify({"detail": "Resource not found."}), 404
    if row["owner_id"] != user["id"] and user["role"] != "admin":
        record_audit_log(
            actor_username=user["username"],
            actor_role=user["role"],
            action="IDOR_DENIED",
            target=f"/api/resources/{resource_id}",
            status="DENIED",
            ip_address=_client_ip(),
            details=f"Blocked cross-user read attempt on resource owned by user_id={row['owner_id']}.",
        )
        return jsonify({"detail": "Access denied: Not resource owner."}), 403
    return jsonify(dict(row))


@app.delete("/api/resources/<int:resource_id>")
@require_auth
def api_delete_resource(resource_id: int):
    user = g.current_user
    with get_db() as conn:
        row = conn.execute("SELECT id, owner_id FROM resources WHERE id = ?", (resource_id,)).fetchone()
        if not row:
            return jsonify({"detail": "Resource not found."}), 404
        if row["owner_id"] != user["id"] and user["role"] != "admin":
            record_audit_log(
                actor_username=user["username"],
                actor_role=user["role"],
                action="IDOR_DELETE_DENIED",
                target=f"/api/resources/{resource_id}",
                status="DENIED",
                ip_address=_client_ip(),
                details=f"Blocked cross-user delete attempt on resource owned by user_id={row['owner_id']}.",
            )
            return jsonify({"detail": "Access denied: Not resource owner."}), 403
        conn.execute("DELETE FROM resources WHERE id = ?", (resource_id,))
    return jsonify({"message": "Resource deleted."})


@app.get("/api/admin/users")
@require_admin
def api_admin_users():
    with get_db() as conn:
        users = conn.execute(
            "SELECT id, username, email, role, is_active, created_at FROM users ORDER BY id ASC"
        ).fetchall()
    return jsonify({"users": [dict(u) for u in users]})


@app.get("/api/admin/audit-logs")
@require_admin
def api_admin_audit_logs():
    with get_db() as conn:
        logs = conn.execute(
            """
            SELECT id, timestamp, actor_username, actor_role, action, target, status, ip_address, details
            FROM audit_logs
            ORDER BY id DESC
            LIMIT 50
            """
        ).fetchall()
    return jsonify({"logs": [dict(l) for l in logs]})


init_db()

if __name__ == "__main__":
    import os
    port = int(os.getenv("VAULTGATE_PORT", "8000"))
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)
