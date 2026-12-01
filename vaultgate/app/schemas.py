"""Pydantic v2 input validation schemas for VaultGate."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

USERNAME_RE = re.compile(r"^[a-zA-Z0-9_]{3,24}$")
EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
DANGEROUS_HTML_RE = re.compile(r"<\s*/?\s*(script|iframe|object|embed|svg|img|on\w+)", re.IGNORECASE)


class RegisterRequest(BaseModel):
    """Strict registration payload; forbids mass-assignment of extra fields such as role."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    username: str = Field(..., min_length=3, max_length=24)
    email: str = Field(..., min_length=5, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        if not USERNAME_RE.match(value):
            raise ValueError("Username must be 3-24 characters using letters, numbers, or underscores only.")
        return value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        if not EMAIL_RE.match(value):
            raise ValueError("Please provide a valid email address.")
        return value.lower()

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        checks = [
            (any(c.isupper() for c in value), "one uppercase letter"),
            (any(c.islower() for c in value), "one lowercase letter"),
            (any(c.isdigit() for c in value), "one digit"),
            (any(c in "!@#$%^&*()-_=+[]{};:,.<>?/" for c in value), "one special character"),
        ]
        missing = [label for ok, label in checks if not ok]
        if missing:
            raise ValueError(f"Password must contain at least {', '.join(missing)}.")
        return value


class LoginRequest(BaseModel):
    """Login credential payload."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class ResourceCreate(BaseModel):
    """Schema for creating a protected workspace note/record."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(..., min_length=3, max_length=80)
    content: str = Field(..., min_length=3, max_length=1000)
    classification: Literal["Internal", "Confidential"] = "Internal"

    @field_validator("title", "content")
    @classmethod
    def reject_script_markup(cls, value: str) -> str:
        if DANGEROUS_HTML_RE.search(value):
            raise ValueError("Potentially unsafe HTML or script markup is not permitted.")
        return value
