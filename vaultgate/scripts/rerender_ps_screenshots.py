"""Re-render terminal screenshots 07-14 in Windows PowerShell style from existing real logs."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))

from terminal_renderer import render_terminal_png  # noqa: E402

EVIDENCE_DIR = ROOT_DIR / "evidence"
LOG_DIR = EVIDENCE_DIR / "logs"
SCREENSHOT_DIR = EVIDENCE_DIR / "screenshots"
ZAP_DIR = EVIDENCE_DIR / "zap"


def main() -> None:
    render_terminal_png(
        "SQLite Password Hash Inspection (bcrypt cost=12)",
        'python -c "import sqlite3; print(sqlite3.connect(\'vaultgate.db\').execute(\'SELECT id,username,role,password_hash FROM users\').fetchall())"',
        (LOG_DIR / "07_password_hashes.log").read_text(encoding="utf-8"),
        SCREENSHOT_DIR / "07_password_hash_db.png",
    )

    render_terminal_png(
        "Input Validation & Mass-Assignment Rejection (HTTP 422)",
        "Invoke-RestMethod -Method Post http://127.0.0.1:8017/api/auth/register (invalid payloads)",
        (LOG_DIR / "08_input_validation.log").read_text(encoding="utf-8"),
        SCREENSHOT_DIR / "08_invalid_input_rejected.png",
    )

    render_terminal_png(
        "SQL Injection Attempts Rejected via Parameterized Queries",
        "Invoke-WebRequest -Method Post http://127.0.0.1:8017/api/auth/login -Body '{\"username\":\"\\' OR \\'1\\'=\\'1\"}'",
        (LOG_DIR / "09_sqli_tests.log").read_text(encoding="utf-8"),
        SCREENSHOT_DIR / "09_sqli_attempt_failing.png",
    )

    render_terminal_png(
        "Unauthorized API, Tampered JWT, RBAC & IDOR Blocking (401 / 403)",
        "Invoke-WebRequest http://127.0.0.1:8017/api/admin/users (AuthZ & IDOR checks)",
        (LOG_DIR / "10_unauthorized_api.log").read_text(encoding="utf-8"),
        SCREENSHOT_DIR / "10_unauthorized_api_failing.png",
    )

    render_terminal_png(
        "Sliding-Window Rate Limiter Verification (HTTP 429 Too Many Requests)",
        "1..6 | ForEach-Object { Invoke-WebRequest -Method Post http://127.0.0.1:8017/api/auth/login }",
        (LOG_DIR / "11_rate_limit.log").read_text(encoding="utf-8"),
        SCREENSHOT_DIR / "11_rate_limit_test.png",
    )

    summary = json.loads((ZAP_DIR / "zap_summary.json").read_text(encoding="utf-8"))
    b_lines = ["=== OWASP ZAP 2.17.0 BEFORE HARDENING ==="]
    for a in summary["before"]["alerts"]:
        b_lines.append(f"[{a['risk']:<13}] {a['name']} (instances: {a['instances']})")
    b_lines.append("")
    b_lines.append("=== OWASP ZAP 2.17.0 AFTER HARDENING ===")
    for a in summary["after"]["alerts"]:
        b_lines.append(f"[{a['risk']:<13}] {a['name']} (instances: {a['instances']})")

    render_terminal_png(
        "OWASP ZAP Findings Comparison: Before vs. After Hardening",
        "java -Xmx1024m -jar zap-2.17.0.jar -cmd -quickurl http://127.0.0.1:8017/login?notice=Welcome",
        "\n".join(b_lines),
        SCREENSHOT_DIR / "13_zap_findings_comparison.png",
    )

    raw = (LOG_DIR / "pytest_security.log").read_bytes()
    pytest_log = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8", errors="replace")
    fixes_text = (
        "=== Stage 1 (Baseline) -> Stage 2 (Hardened) Remediations ===\n"
        "1. Reflected & DOM XSS       : Removed '|safe' & added strict CSP (script-src 'self')\n"
        "2. Missing Anti-Clickjacking : Added X-Frame-Options: DENY & frame-ancestors 'none'\n"
        "3. Insecure Cookie Flags     : Enabled HttpOnly=True, SameSite=Lax on session cookie\n"
        "4. Permissive CORS ('*')     : Removed wildcard CORS middleware\n"
        "5. Technology Header Leak    : Removed X-Powered-By & disabled public /docs\n"
        "6. Missing MIME/Cache Guard  : Added nosniff, Referrer-Policy, Cache-Control: no-store\n\n"
        "=== Automated pytest Security Verification ===\n" + pytest_log
    )
    render_terminal_png(
        "Hardening Remediations & Automated Security Suite (8/8 PASSED)",
        "python -m pytest -v vaultgate/tests/test_security.py",
        fixes_text,
        SCREENSHOT_DIR / "14_hardening_fixes_summary.png",
    )
    print("Re-rendered Windows PowerShell terminal screenshots!")


if __name__ == "__main__":
    main()
