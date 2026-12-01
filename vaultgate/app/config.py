"""Configuration settings for VaultGate application."""

from __future__ import annotations

import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Security mode: "hardened" by default.
# "baseline_audit" is strictly for local-only OWASP ZAP pre-hardening comparison.
APP_ENV = os.getenv("VAULTGATE_ENV", "hardened").strip().lower()
IS_HARDENED = APP_ENV != "baseline_audit"

DB_PATH = Path(os.getenv("VAULTGATE_DB_PATH", str(DATA_DIR / "vaultgate.db")))

# Ephemeral secret generated if VAULTGATE_JWT_SECRET is not provided via environment.
# Never store real production secrets in source control.
JWT_SECRET_KEY = os.getenv("VAULTGATE_JWT_SECRET") or secrets.token_urlsafe(32)
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

BCRYPT_ROUNDS = 12
RATE_LIMIT_MAX_ATTEMPTS = 5
RATE_LIMIT_WINDOW_SECONDS = 60

COOKIE_NAME = "vaultgate_session"
COOKIE_SECURE = os.getenv("VAULTGATE_COOKIE_SECURE", "false").lower() == "true"
