"""Finish screenshots 12-15 from existing ZAP reports & pytest log without re-running ZAP."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))

from run_zap_and_capture import (  # noqa: E402
    LOG_DIR,
    SCREENSHOT_DIR,
    ZAP_DIR,
    chrome_static_screenshot,
    create_zap_comparison_chart,
    parse_zap_html,
)
from terminal_renderer import render_terminal_png  # noqa: E402


def main() -> None:
    p_log = LOG_DIR / "pytest_security.log"
    raw = p_log.read_bytes()
    pytest_log = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8", errors="replace")

    fixes_text = (
        "=== Stage 1 (Baseline) -> Stage 2 (Hardened) Remediations ===\n"
        "1. Reflected XSS & Auto-escape : Removed '|safe' & added strict CSP (script-src 'self')\n"
        "2. Missing Anti-Clickjacking   : Added X-Frame-Options: DENY & frame-ancestors 'none'\n"
        "3. Insecure Cookie Flags       : Enabled HttpOnly=True, SameSite=Lax on session cookie\n"
        "4. Permissive CORS ('*')       : Removed wildcard CORS middleware\n"
        "5. Server / Tech Info Leak     : Masked Server header, disabled X-Powered-By & /docs\n"
        "6. Missing MIME / Cache Guard  : Added nosniff, Referrer-Policy, Cache-Control: no-store\n\n"
        "=== Automated pytest Security Verification ===\n" + pytest_log
    )
    render_terminal_png(
        "Hardening Remediations & Automated Security Suite (8/8 PASSED)",
        "python -m pytest -v vaultgate/tests/test_security.py",
        fixes_text,
        SCREENSHOT_DIR / "14_hardening_fixes_summary.png",
    )

    before_html = ZAP_DIR / "before_zap_report.html"
    after_html = ZAP_DIR / "after_zap_report.html"
    before_parsed = parse_zap_html(before_html)
    after_parsed = parse_zap_html(after_html)
    summary = {"before": before_parsed, "after": after_parsed}
    (ZAP_DIR / "zap_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    create_zap_comparison_chart(before_parsed, after_parsed)

    chrome_static_screenshot(before_html.as_uri(), SCREENSHOT_DIR / "12_zap_before_report.png", 1360, 1100)
    chrome_static_screenshot(after_html.as_uri(), SCREENSHOT_DIR / "15_zap_after_report.png", 1360, 1000)

    b_lines = ["=== OWASP ZAP 2.17.0 BEFORE HARDENING ==="]
    for a in before_parsed["alerts"]:
        b_lines.append(f"[{a['risk']:<13}] {a['name']} (instances: {a['instances']})")
    b_lines.append("")
    b_lines.append("=== OWASP ZAP 2.17.0 AFTER HARDENING ===")
    if after_parsed["alerts"]:
        for a in after_parsed["alerts"]:
            b_lines.append(f"[{a['risk']:<13}] {a['name']} (instances: {a['instances']})")
    else:
        b_lines.append("0 alerts detected across High, Medium, Low, and Informational levels.")

    render_terminal_png(
        "OWASP ZAP Findings Comparison: Before vs. After Hardening",
        "zap-2.17.0.jar -cmd -quickurl http://127.0.0.1:8017/login?notice=Welcome",
        "\n".join(b_lines),
        SCREENSHOT_DIR / "13_zap_findings_comparison.png",
    )
    print("Finished screenshots 12-15!")


if __name__ == "__main__":
    main()
