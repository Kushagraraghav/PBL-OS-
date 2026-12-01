# VaultGate — Secure Web Application with Authentication, RBAC & Automated Vulnerability Testing

**Course:** CSSF4017P — OS, Application & Cloud Security (Semester VII, PBL Assignment 2)  
**Track:** Track D — Application Security (Unit IV, CO4)  
**Batch:** B1  
**Team Members:**
- **Kushagra Raghav** (SAP ID: `500125606`)
- **Neeraj Kumar**

---

## Project Links

| Resource | URL | Notes |
| --- | --- | --- |
| Live Deployment | https://pbl-h3gh.onrender.com/ | Hardened VaultGate build hosted on Render |
| GitHub Repository | https://github.com/Kushagraraghav/PBL-OS- | Application source code, tests, scripts, and evidence |

> **Security & Ethics Notice:** Only the default **hardened** configuration (`VAULTGATE_ENV=hardened`) is deployed online. All seeded accounts (`bob_admin`, `alice_user`, `charlie_user`) use fictional `@example.test` emails and dummy lab credentials. The temporary `baseline_audit` mode used for the initial OWASP ZAP scan was run strictly locally on `127.0.0.1` and is never exposed publicly.

---

## Overview

VaultGate is a Flask + SQLite web application implementing a layered authentication and authorization pipeline:

```text
User -> Login -> Rate Limit & Input Validation -> bcrypt + JWT Auth -> Role Check -> Protected Dashboard
```

It separates **Normal User** (`/dashboard`) and **Admin** (`/admin`) access on the server and demonstrates practical defenses against common OWASP Top 10 risks, verified with an automated `pytest` security suite and before-vs-after **OWASP ZAP 2.17.0** scans.

---

## Implemented Security Features

- **Salted Password Hashing:** `bcrypt` with cost factor `12` (`$2b$12$`); no plaintext passwords stored in SQLite (`vaultgate/app/security.py`, `vaultgate/app/database.py`).
- **JWT Sessions & Logout Revocation:** HS256 JSON Web Tokens with `30`-minute expiry delivered in `HttpOnly`, `SameSite=Lax` cookies and tracked by `jti` in the `revoked_tokens` table so logged-out tokens cannot be replayed.
- **Role-Based Access Control (RBAC):** Server-side `@require_auth` and `@require_admin` checks enforce `user` vs. `admin` permissions on both UI pages (`/admin`) and JSON APIs (`/api/admin/users`, `/api/admin/audit-logs`), returning `403 Forbidden` and logging violations.
- **IDOR Prevention:** Queries filter workspace notes by `owner_id = ?`, and single-record endpoints (`/api/resources/<id>`) block cross-user reads and deletes with `403 Forbidden`.
- **Input Validation & Mass-Assignment Block:** Pydantic v2 schemas (`ConfigDict(extra="forbid")`) enforce username/email/password rules, block script tags, and reject role-escalation payloads such as `"role": "admin"` with `422 Unprocessable Entity` (`vaultgate/app/schemas.py`).
- **SQL Injection Defense:** All SQLite queries use `?` parameterized placeholders.
- **Sliding-Window Rate Limiting:** Limits `/api/auth/login` and `/api/auth/register` to `5` attempts per `60` seconds per IP, returning `429 Too Many Requests` with `Retry-After` (`vaultgate/app/ratelimit.py`).
- **Security Headers Middleware:** Injects strict `Content-Security-Policy` (`script-src 'self'`), `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Permissions-Policy`, `Cross-Origin-Opener-Policy`, `Cross-Origin-Resource-Policy`, and `Cache-Control: no-store` (`vaultgate/app/main.py`).
- **Audit Logging:** Records login successes/failures, `RBAC_DENIED`, `IDOR_DENIED`, and `RATE_LIMIT_LOGIN` events in the `audit_logs` table.

---

## Project Structure

```text
├── deliverables/
│   ├── PBL2_Project_Report.docx        # Full project report
│   └── PBL2_Presentation.pptx          # 11-slide presentation deck
└── vaultgate/
    ├── requirements.txt                # Flask, bcrypt, PyJWT, pydantic, gunicorn
    ├── app/
    │   ├── config.py                   # Configuration & hardened default mode
    │   ├── database.py                 # SQLite schema, parameterized queries, dummy seed data
    │   ├── schemas.py                  # Pydantic v2 input validation schemas
    │   ├── security.py                 # bcrypt, JWT + jti revocation, RBAC decorators
    │   ├── ratelimit.py                # Sliding-window rate limiter
    │   ├── main.py                     # Flask routes, APIs, and security headers middleware
    │   ├── templates/                  # Jinja2 HTML templates (zero inline JS/CSS)
    │   └── static/                     # Externalized styles.css and app.js
    ├── tests/
    │   └── test_security.py            # 8 automated pytest security tests
    ├── scripts/
    │   ├── run_zap_and_capture.py      # OWASP ZAP before/after scan & evidence runner
    │   ├── generate_diagrams.py        # Architecture, Auth/RBAC flow, STRIDE charts
    │   ├── generate_report.py          # Word report generator
    │   └── generate_slides.py          # PowerPoint slide generator
    └── evidence/
        ├── diagrams/                   # Architecture, flow, STRIDE, and ZAP comparison charts
        ├── logs/                       # pytest, SQLite, HTTP probe, and ZAP scan logs
        ├── screenshots/                # UI, PowerShell security test, and ZAP report captures
        └── zap/                        # before_zap_report.html, after_zap_report.html, zap_summary.json
```

---

## Running Locally

### 1. Install Dependencies

```powershell
pip install -r vaultgate/requirements.txt
```

### 2. Start the Hardened Server

```powershell
python -m vaultgate.app.main
```

Open `http://127.0.0.1:8000` in your browser.

**Dummy Lab Accounts (for local testing only):**
- **Normal User:** `alice_user` / `AliceDemo!2026`
- **Admin User:** `bob_admin` / `AdminDemo!2026`

*(Optional environment variables: `VAULTGATE_JWT_SECRET`, `VAULTGATE_PORT`, `VAULTGATE_DB_PATH`, `VAULTGATE_COOKIE_SECURE`.)*

### 3. Run the Automated Security Test Suite

```powershell
python -m pytest -v vaultgate/tests/test_security.py
```

---

## Testing & OWASP ZAP Before vs. After Results

- **Automated `pytest` Suite:** **8 / 8 tests passed** (`vaultgate/tests/test_security.py`), covering bcrypt `$2b$12$` storage, mass-assignment rejection (`422`), SQL injection blocking, RBAC `403` enforcement, IDOR blocking (`403`), JWT tampering/revocation (`401`), brute-force rate limiting (`429`), and response security headers/cookie flags.
- **OWASP ZAP 2.17.0 Quick Scan (`-quickurl http://127.0.0.1:8017/login?notice=Welcome`):**

| Risk Level | Before Hardening (`baseline_audit`) | After Hardening (`hardened`) |
| --- | :---: | :---: |
| High | 2 | 0 |
| Medium | 3 | 0 |
| Low | 5 | 1 *(Werkzeug dev `Server` header)* |
| Informational | 2 | 2 |

All High and Medium alerts (Reflected/DOM XSS, missing CSP, missing `X-Frame-Options`, wildcard CORS) and 4 of 5 Low alerts (`HttpOnly`, `SameSite`, `X-Powered-By`, `X-Content-Type-Options`) were eliminated in the hardened build.
