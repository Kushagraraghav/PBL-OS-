"""SQLite persistence layer with parameterized queries and seed dummy data."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Iterator

import bcrypt

from . import config


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    """Yield a configured SQLite connection with row dictionary access and FK enforcement."""
    conn = sqlite3.connect(str(config.DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Initialize schema and seed deterministic dummy accounts if empty."""
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'admin')),
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS resources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                classification TEXT NOT NULL CHECK(classification IN ('Internal', 'Confidential')),
                created_at TEXT NOT NULL,
                FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS revoked_tokens (
                jti TEXT PRIMARY KEY,
                revoked_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                actor_username TEXT NOT NULL,
                actor_role TEXT NOT NULL,
                action TEXT NOT NULL,
                target TEXT NOT NULL,
                status TEXT NOT NULL,
                ip_address TEXT NOT NULL,
                details TEXT NOT NULL
            );
            """
        )

        existing = conn.execute("SELECT COUNT(*) AS cnt FROM users").fetchone()["cnt"]
        if existing == 0:
            # Dummy lab accounts only; no real credentials or PII.
            seed_users = [
                ("bob_admin", "bob.admin@example.test", "AdminDemo!2026", "admin"),
                ("alice_user", "alice.user@example.test", "AliceDemo!2026", "user"),
                ("charlie_user", "charlie.user@example.test", "CharlieDemo!2026", "user"),
            ]
            for username, email, plain_pw, role in seed_users:
                pw_hash = bcrypt.hashpw(
                    plain_pw.encode("utf-8"),
                    bcrypt.gensalt(rounds=config.BCRYPT_ROUNDS),
                ).decode("utf-8")
                conn.execute(
                    "INSERT INTO users (username, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
                    (username, email, pw_hash, role, utc_now_iso()),
                )

            alice_id = conn.execute("SELECT id FROM users WHERE username = ?", ("alice_user",)).fetchone()["id"]
            charlie_id = conn.execute("SELECT id FROM users WHERE username = ?", ("charlie_user",)).fetchone()["id"]
            bob_id = conn.execute("SELECT id FROM users WHERE username = ?", ("bob_admin",)).fetchone()["id"]

            seed_resources = [
                (alice_id, "Q4 Dependency Audit", "Verified zero critical CVEs in Python dependencies.", "Internal"),
                (alice_id, "SSH Key Rotation Note", "Rotated lab bastion keys per Unit I hardening policy.", "Confidential"),
                (charlie_id, "Charlie Private Incident Draft", "Draft review for lab sandbox firewall rule change.", "Confidential"),
                (bob_id, "Admin RBAC Policy Baseline", "Enforce least privilege across all /api/admin endpoints.", "Confidential"),
            ]
            for owner_id, title, content, classification in seed_resources:
                conn.execute(
                    "INSERT INTO resources (owner_id, title, content, classification, created_at) VALUES (?, ?, ?, ?, ?)",
                    (owner_id, title, content, classification, utc_now_iso()),
                )

            conn.execute(
                """
                INSERT INTO audit_logs (timestamp, actor_username, actor_role, action, target, status, ip_address, details)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    utc_now_iso(),
                    "system",
                    "system",
                    "DB_SEED",
                    "users,resources",
                    "SUCCESS",
                    "127.0.0.1",
                    "Initialized schema with bcrypt-hashed dummy lab accounts.",
                ),
            )


def record_audit_log(
    actor_username: str,
    actor_role: str,
    action: str,
    target: str,
    status: str,
    ip_address: str,
    details: str,
) -> None:
    """Append an immutable security event to the audit_logs table."""
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO audit_logs (timestamp, actor_username, actor_role, action, target, status, ip_address, details)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (utc_now_iso(), actor_username, actor_role, action, target, status, ip_address, details),
        )
