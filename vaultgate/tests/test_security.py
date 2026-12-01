"""Automated security & functional test suite for VaultGate (Hardened Mode)."""

from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

import pytest

# Configure isolated test database before importing app modules.
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

TEST_DB = ROOT_DIR / "data" / "test_vaultgate.db"
os.environ["VAULTGATE_ENV"] = "hardened"
os.environ["VAULTGATE_DB_PATH"] = str(TEST_DB)
os.environ["VAULTGATE_JWT_SECRET"] = "pytest-ephemeral-test-secret-key-2026-only"

from app.database import init_db  # noqa: E402
from app.main import app, auth_limiter  # noqa: E402


@pytest.fixture(autouse=True)
def clean_environment():
    """Re-initialize fresh SQLite test DB and clear rate limiter before each test."""
    if TEST_DB.exists():
        TEST_DB.unlink()
    auth_limiter.reset()
    init_db()
    yield
    if TEST_DB.exists():
        TEST_DB.unlink()


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def _login(client, username: str, password: str):
    return client.post("/api/auth/login", json={"username": username, "password": password})


def test_passwords_are_hashed_with_bcrypt():
    """Verify no plaintext passwords are stored in SQLite; all hashes use bcrypt $2b$12$."""
    conn = sqlite3.connect(str(TEST_DB))
    rows = conn.execute("SELECT username, password_hash FROM users").fetchall()
    conn.close()
    assert len(rows) >= 3
    for username, pw_hash in rows:
        assert pw_hash.startswith("$2b$12$"), f"Expected bcrypt cost-12 hash for {username}"
        assert "Demo!" not in pw_hash


def test_registration_validation_and_mass_assignment_blocked(client):
    """Reject weak passwords, script markup, invalid usernames, and role escalation attempts."""
    res_role = client.post(
        "/api/auth/register",
        json={
            "username": "mallory_attacker",
            "email": "mallory@example.test",
            "password": "StrongPass!2026",
            "role": "admin",
        },
    )
    assert res_role.status_code == 422

    res_weak = client.post(
        "/api/auth/register",
        json={"username": "new_user1", "email": "new1@example.test", "password": "password"},
    )
    assert res_weak.status_code == 422

    res_sqli_user = client.post(
        "/api/auth/register",
        json={"username": "admin' OR 1=1--", "email": "sqli@example.test", "password": "StrongPass!2026"},
    )
    assert res_sqli_user.status_code == 422

    res_ok = client.post(
        "/api/auth/register",
        json={"username": "dave_user", "email": "dave@example.test", "password": "StrongPass!2026"},
    )
    assert res_ok.status_code == 201
    assert res_ok.get_json()["user"]["role"] == "user"


def test_sql_injection_attempts_fail_safely(client):
    """Confirm SQLi payloads in login and search endpoints cannot bypass auth or leak rows."""
    res_login_sqli = _login(client, "' OR '1'='1", "' OR '1'='1")
    assert res_login_sqli.status_code == 401
    assert res_login_sqli.get_json()["detail"] == "Invalid username or password."

    res_union_sqli = _login(client, "alice_user' UNION SELECT 1,2,3,4,5,6--", "anything")
    assert res_union_sqli.status_code == 401

    assert _login(client, "alice_user", "AliceDemo!2026").status_code == 200
    res_search = client.get("/api/resources", query_string={"q": "' OR '1'='1"})
    assert res_search.status_code == 200
    assert res_search.get_json()["items"] == []


def test_rbac_user_denied_admin_routes_and_admin_allowed(client):
    """Verify User -> 403 Forbidden on admin endpoints/UI, Admin -> 200 OK."""
    assert client.get("/api/admin/users").status_code == 401

    assert _login(client, "alice_user", "AliceDemo!2026").status_code == 200
    assert client.get("/api/admin/users").status_code == 403
    assert client.get("/api/admin/audit-logs").status_code == 403
    assert client.get("/admin").status_code == 403

    assert client.post("/api/auth/logout").status_code == 200
    auth_limiter.reset()
    assert _login(client, "bob_admin", "AdminDemo!2026").status_code == 200
    res_users = client.get("/api/admin/users")
    assert res_users.status_code == 200
    for u in res_users.get_json()["users"]:
        assert "password_hash" not in u
    assert client.get("/admin").status_code == 200


def test_idor_cross_user_access_blocked(client):
    """Verify alice_user cannot read or delete charlie_user's confidential resource."""
    assert _login(client, "alice_user", "AliceDemo!2026").status_code == 200
    assert client.get("/api/resources/3").status_code == 403
    assert client.delete("/api/resources/3").status_code == 403


def test_jwt_tampering_and_revocation(client):
    """Verify tampered JWTs and revoked tokens after logout are rejected with 401."""
    res_login = _login(client, "alice_user", "AliceDemo!2026")
    assert res_login.status_code == 200
    token = res_login.get_json()["access_token"]

    tampered = token[:-4] + "XXXX"
    res_tampered = client.get("/api/me", headers={"Authorization": f"Bearer {tampered}"})
    assert res_tampered.status_code == 401

    assert client.post("/api/auth/logout").status_code == 200
    res_replayed = client.get("/api/me", headers={"Authorization": f"Bearer {token}"})
    assert res_replayed.status_code == 401


def test_rate_limiting_blocks_brute_force(client):
    """Verify 6th rapid login attempt returns 429 Too Many Requests with Retry-After."""
    for i in range(5):
        res = _login(client, "alice_user", f"WrongPass{i}!")
        assert res.status_code == 401

    res_blocked = _login(client, "alice_user", "AliceDemo!2026")
    assert res_blocked.status_code == 429
    assert "Retry-After" in res_blocked.headers


def test_security_headers_and_cookie_flags(client):
    """Verify defensive headers, cookie HttpOnly/SameSite flags, and XSS auto-escaping."""
    res = client.get("/login", query_string={"notice": "<script>alert(1)</script>"})
    assert res.status_code == 200
    assert b"<script>alert(1)</script>" not in res.data
    assert b"&lt;script&gt;alert(1)&lt;/script&gt;" in res.data
    assert "Content-Security-Policy" in res.headers
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"

    res_login = _login(client, "alice_user", "AliceDemo!2026")
    set_cookie = res_login.headers.get("Set-Cookie", "").lower()
    assert "httponly" in set_cookie
    assert "samesite=lax" in set_cookie
