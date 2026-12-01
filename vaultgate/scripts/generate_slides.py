"""Generate a clean, natural, academic 11-slide PowerPoint presentation (.pptx)."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image as PILImage
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT_DIR = Path(__file__).resolve().parent.parent
EVIDENCE_DIR = ROOT_DIR / "evidence"
SCREENSHOT_DIR = EVIDENCE_DIR / "screenshots"
DIAGRAM_DIR = EVIDENCE_DIR / "diagrams"
ZAP_DIR = EVIDENCE_DIR / "zap"
DELIV_DIR = ROOT_DIR.parent / "deliverables"
DELIV_DIR.mkdir(parents=True, exist_ok=True)

# Clean academic light theme (white slide, navy header, dark slate text)
BG_WHITE = RGBColor(255, 255, 255)
BOX_BG = RGBColor(246, 248, 251)
BOX_BORDER = RGBColor(208, 215, 222)
NAVY = RGBColor(27, 54, 93)
BLUE_ACCENT = RGBColor(37, 99, 235)
TEXT_DARK = RGBColor(31, 41, 55)
TEXT_GRAY = RGBColor(100, 116, 139)
RED_DARK = RGBColor(185, 28, 28)
GREEN_DARK = RGBColor(21, 128, 61)
AMBER_DARK = RGBColor(180, 83, 9)


def _load_zap_summary() -> dict:
    p = ZAP_DIR / "zap_summary.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {
        "before": {"counts": {"High": 0, "Medium": 0, "Low": 0, "Informational": 0}, "alerts": []},
        "after": {"counts": {"High": 0, "Medium": 0, "Low": 0, "Informational": 0}, "alerts": []},
    }


def _set_slide_bg(slide, color: RGBColor = BG_WHITE) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_header(slide, slide_num: int, title: str, subtitle: str = "") -> None:
    # Classic navy top header strip
    hdr = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
    hdr.fill.solid()
    hdr.fill.fore_color.rgb = NAVY
    hdr.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.16), Inches(11.8), Inches(0.5))
    tf = tb.text_frame
    tf.margin_left = tf.margin_top = 0
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = "Calibri"
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = BG_WHITE

    if subtitle:
        sub = slide.shapes.add_textbox(Inches(0.55), Inches(0.66), Inches(11.8), Inches(0.3))
        tf_s = sub.text_frame
        tf_s.margin_left = tf_s.margin_top = 0
        ps = tf_s.paragraphs[0]
        ps.text = subtitle
        ps.font.name = "Calibri"
        ps.font.size = Pt(12.5)
        ps.font.color.rgb = RGBColor(203, 213, 225)

    # Simple bottom divider + slide number
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(7.05), Inches(12.23), Inches(0.015))
    line.fill.solid()
    line.fill.fore_color.rgb = BOX_BORDER
    line.line.fill.background()

    ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.1), Inches(10.0), Inches(0.3))
    pf = ft.text_frame.paragraphs[0]
    pf.text = "CSSF4017P | PBL Assignment 2 - Track D (Application Security)"
    pf.font.name = "Calibri"
    pf.font.size = Pt(10)
    pf.font.color.rgb = TEXT_GRAY

    pg = slide.shapes.add_textbox(Inches(11.8), Inches(7.1), Inches(0.98), Inches(0.3))
    pp = pg.text_frame.paragraphs[0]
    pp.alignment = PP_ALIGN.RIGHT
    pp.text = f"Slide {slide_num} of 11"
    pp.font.name = "Calibri"
    pp.font.size = Pt(10)
    pp.font.color.rgb = TEXT_GRAY


def _add_box(slide, left: float, top: float, width: float, height: float,
             heading: str = "", bullets: list[str] | None = None,
             heading_color: RGBColor = NAVY, body_size: int = 14) -> None:
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = BOX_BG
    shape.line.color.rgb = BOX_BORDER
    shape.line.width = Pt(1.0)

    tb = slide.shapes.add_textbox(Inches(left + 0.2), Inches(top + 0.15), Inches(width - 0.4), Inches(height - 0.25))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    first = True
    if heading:
        p = tf.paragraphs[0]
        p.text = heading
        p.font.name = "Calibri"
        p.font.size = Pt(16)
        p.font.bold = True
        p.font.color.rgb = heading_color
        p.space_after = Pt(6)
        first = False

    for b in (bullets or []):
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.text = f"-  {b}"
        p.font.name = "Calibri"
        p.font.size = Pt(body_size)
        p.font.color.rgb = TEXT_DARK
        p.space_after = Pt(5)


def _add_picture_box(slide, img_path: Path, left: float, top: float, width: float, height: float, caption: str) -> None:
    frame = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height + 0.34))
    frame.fill.solid()
    frame.fill.fore_color.rgb = BOX_BG
    frame.line.color.rgb = BOX_BORDER
    frame.line.width = Pt(1.0)

    if img_path.exists():
        max_w = width - 0.12
        max_h = height - 0.06
        with PILImage.open(img_path) as im:
            iw, ih = im.size
        aspect = iw / max(1, ih)
        if max_w / max_h > aspect:
            draw_h = max_h
            draw_w = draw_h * aspect
        else:
            draw_w = max_w
            draw_h = draw_w / aspect
        img_left = left + (width - draw_w) / 2
        img_top = top + (height - draw_h) / 2 + 0.02
        slide.shapes.add_picture(str(img_path), Inches(img_left), Inches(img_top), width=Inches(draw_w), height=Inches(draw_h))

    cap = slide.shapes.add_textbox(Inches(left + 0.08), Inches(top + height + 0.02), Inches(width - 0.16), Inches(0.28))
    tf = cap.text_frame
    tf.word_wrap = True
    tf.margin_top = tf.margin_left = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = caption
    p.font.name = "Calibri"
    p.font.size = Pt(10.5)
    p.font.color.rgb = TEXT_GRAY


def build_slides(team_info: dict | None = None) -> Path:
    team = team_info or {
        "name": "Kushagra Raghav",
        "sap_id": "500125606",
        "batch": "B1",
        "course": "CSSF4017P: OS, Application & Cloud Security (Semester VII)",
        "date": "November 28, 2026",
    }
    zap = _load_zap_summary()
    b_cnt = zap["before"]["counts"]
    a_cnt = zap["after"]["counts"]

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # Slide 1: Title & Team
    s1 = prs.slides.add_slide(blank)
    _set_slide_bg(s1)
    top_band = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.35))
    top_band.fill.solid()
    top_band.fill.fore_color.rgb = NAVY
    top_band.line.fill.background()

    track_tb = s1.shapes.add_textbox(Inches(0.9), Inches(1.1), Inches(11.5), Inches(0.4))
    p_tr = track_tb.text_frame.paragraphs[0]
    p_tr.text = "PBL ASSIGNMENT 2  |  TRACK D: APPLICATION SECURITY (UNIT IV)"
    p_tr.font.name = "Calibri"
    p_tr.font.size = Pt(13)
    p_tr.font.bold = True
    p_tr.font.color.rgb = BLUE_ACCENT

    title_tb = s1.shapes.add_textbox(Inches(0.9), Inches(1.65), Inches(11.5), Inches(1.7))
    tf_t = title_tb.text_frame
    tf_t.word_wrap = True
    pt = tf_t.paragraphs[0]
    pt.text = "Secure Web Application with Authentication,\nRBAC and Automated Vulnerability Testing"
    pt.font.name = "Calibri"
    pt.font.size = Pt(36)
    pt.font.bold = True
    pt.font.color.rgb = NAVY

    sub_tb = s1.shapes.add_textbox(Inches(0.9), Inches(3.55), Inches(11.2), Inches(0.6))
    ps = sub_tb.text_frame.paragraphs[0]
    ps.text = "Application: VaultGate Portal  |  Tested locally using pytest & OWASP ZAP 2.17.0"
    ps.font.name = "Calibri"
    ps.font.size = Pt(17)
    ps.font.color.rgb = TEXT_GRAY

    _add_box(
        s1, 0.9, 4.55, 11.5, 2.0,
        heading="Student & Course Information",
        bullets=[
            f"Name: {team['name']}   |   SAP ID: {team['sap_id']}   |   Batch: {team['batch']}",
            f"Course: {team['course']}",
            f"Date: {team['date']}   |   Environment: Localhost (127.0.0.1) with dummy lab accounts",
        ],
        heading_color=NAVY, body_size=15,
    )

    # Slide 2: Problem & Context
    s2 = prs.slides.add_slide(blank)
    _set_slide_bg(s2)
    _add_header(s2, 2, "Problem & Context", "Why login, role checks, and security testing matter")

    _add_box(
        s2, 0.55, 1.35, 6.0, 2.75,
        heading="What Goes Wrong in Basic Web Apps",
        bullets=[
            "Many small web apps only check login on the frontend or hide admin links in HTML without checking permissions on the server.",
            "Passwords are sometimes stored poorly, or login endpoints lack rate limiting against brute-force guessing.",
            "Default frameworks often miss browser protection headers like CSP, X-Frame-Options, and HttpOnly cookie flags.",
        ],
        heading_color=RED_DARK,
    )
    _add_box(
        s2, 6.78, 1.35, 6.0, 2.75,
        heading="Who Is Affected",
        bullets=[
            "Normal Users: Can lose accounts to brute-force or have private notes viewed by other users (IDOR).",
            "Admins / Owners: Face SQL injection leaks or users escalating privileges to admin.",
            "Developers: Without scanning their own app, basic misconfigurations go unnoticed.",
        ],
        heading_color=AMBER_DARK,
    )
    _add_box(
        s2, 0.55, 4.3, 12.23, 2.4,
        heading="What We Did in This Project",
        bullets=[
            "Built a working Flask + SQLite web app (VaultGate) with User -> Login -> Auth Check -> Role Check -> Protected Dashboard.",
            "Scanned a baseline build locally with OWASP ZAP 2.17.0, fixed the High, Medium, and 4 of 5 Low findings, and verified with ZAP and pytest.",
        ],
        heading_color=GREEN_DARK, body_size=15,
    )

    # Slide 3: Objectives & Scope
    s3 = prs.slides.add_slide(blank)
    _set_slide_bg(s3)
    _add_header(s3, 3, "Objectives & Scope", "What we built, what is out of scope, and lab rules")

    _add_box(
        s3, 0.55, 1.35, 4.0, 5.4,
        heading="Main Objectives",
        bullets=[
            "Hash passwords using bcrypt (cost 12) instead of plaintext.",
            "Use signed HS256 JWT tokens in HttpOnly + SameSite=Lax cookies, with logout revocation.",
            "Enforce User (/dashboard) vs Admin (/admin) roles on the server, plus record ownership checks.",
            "Block SQL injection, XSS, invalid inputs (422), and login bursts (429).",
            "Run OWASP ZAP before and after fixes.",
        ],
        body_size=13.5,
    )
    _add_box(
        s3, 4.75, 1.35, 3.9, 5.4,
        heading="Scope",
        bullets=[
            "In Scope: Local Flask app, SQLite DB, registration/login, 2 roles (User & Admin), notes CRUD, audit logs, pytest, OWASP ZAP.",
            "Out of Scope: Public cloud hosting, external OAuth/email servers, production SSL certificates.",
            "Tools: 100% free and open-source.",
        ],
        body_size=13.5,
    )
    _add_box(
        s3, 8.85, 1.35, 3.93, 5.4,
        heading="Ethical & Safety Rules",
        bullets=[
            "Scanned only our own local app on 127.0.0.1 (never any external or college site).",
            "Used only dummy accounts (alice_user, bob_admin, charlie_user) with @example.test emails.",
            "Baseline unhardened mode was run strictly locally and never put online.",
            "No real passwords or API keys in code, slides, or report.",
        ],
        heading_color=GREEN_DARK, body_size=13.5,
    )

    # Slide 4: Course Concepts Applied
    s4 = prs.slides.add_slide(blank)
    _set_slide_bg(s4)
    _add_header(s4, 4, "Course Concepts Applied", "Connecting CSSF4017P syllabus units to VaultGate")

    _add_box(
        s4, 0.55, 1.35, 6.0, 2.65,
        heading="Unit IV: Application Security (Main Track - CO4)",
        bullets=[
            "OWASP Top 10: Broken Access Control (RBAC + IDOR), Injection (SQLi & XSS), Security Misconfiguration, Auth Failures.",
            "Session security: HttpOnly, SameSite=Lax cookies, 30-min JWT expiry, jti logout blacklist.",
            "DAST scanning using OWASP ZAP 2.17.0.",
        ],
        body_size=13.5,
    )
    _add_box(
        s4, 6.78, 1.35, 6.0, 2.65,
        heading="Unit III: Database Security (CO3)",
        bullets=[
            "Parameterized SQL queries (?) so user text never changes SQL commands.",
            "Salted bcrypt ($2b$12$) hashes in SQLite users table.",
            "Least privilege: password_hash column is excluded from API and UI queries.",
        ],
        heading_color=GREEN_DARK, body_size=13.5,
    )
    _add_box(
        s4, 0.55, 4.2, 6.0, 2.55,
        heading="Unit I: OS Hardening & Logging (CO1)",
        bullets=[
            "Audit logging in audit_logs table (tracks logins, 403 denied routes, IDOR blocks, and 429 rate limits).",
            "Secrets read from environment variables rather than hardcoded.",
        ],
        heading_color=AMBER_DARK, body_size=13.5,
    )
    _add_box(
        s4, 6.78, 4.2, 6.0, 2.55,
        heading="Unit V: Isolation & Attack Surface Reduction (CO5)",
        bullets=[
            "Tested baseline build only on local loopback (127.0.0.1).",
            "Disabled /docs, /redoc, wildcard CORS, and X-Powered-By header in hardened mode.",
        ],
        heading_color=NAVY, body_size=13.5,
    )

    # Slide 5: Design, Architecture & Threat Model
    s5 = prs.slides.add_slide(blank)
    _set_slide_bg(s5)
    _add_header(s5, 5, "Design, Architecture & Threat Model", "Layered security pipeline and STRIDE risk analysis")

    _add_picture_box(
        s5, DIAGRAM_DIR / "diagram_architecture.png", 0.55, 1.3, 6.05, 3.65,
        "Fig 1. VaultGate request pipeline (Headers -> Rate Limit -> Validation -> Auth -> SQLite)",
    )
    _add_picture_box(
        s5, DIAGRAM_DIR / "diagram_stride_risk.png", 6.78, 1.3, 6.0, 3.65,
        "Fig 2. STRIDE threat risk before vs. after adding security controls",
    )
    _add_box(
        s5, 0.55, 5.45, 12.23, 1.35,
        heading="Access Flow Summary",
        bullets=[
            "User -> Login -> Rate Limit (5/60s) & Input Check -> bcrypt + JWT Cookie -> Role Check -> /dashboard (User) or /admin (Admin) | 403 Denied.",
        ],
        body_size=13.5,
    )

    # Slide 6: Implementation
    s6 = prs.slides.add_slide(blank)
    _set_slide_bg(s6)
    _add_header(s6, 6, "Implementation", "How each security control was built in Python & Flask")

    _add_box(
        s6, 0.55, 1.3, 5.95, 5.5,
        heading="Modules Built (vaultgate/app/)",
        bullets=[
            "database.py: SQLite tables (users, resources, revoked_tokens, audit_logs) with '?' parameterized queries.",
            "security.py: bcrypt hashing (cost 12), HS256 JWT with jti revocation check, @require_auth and @require_admin decorators.",
            "schemas.py: Pydantic v2 validation; extra='forbid' blocks role escalation during signup.",
            "ratelimit.py: Sliding-window counter (5 attempts / 60s) returning HTTP 429.",
            "main.py: Adds CSP, X-Frame-Options: DENY, nosniff, Referrer-Policy, and Cache-Control: no-store.",
        ],
        body_size=13,
    )
    _add_picture_box(
        s6, DIAGRAM_DIR / "diagram_auth_rbac_flow.png", 6.72, 1.3, 6.06, 2.45,
        "Fig 3. Role-based routing and 403 enforcement",
    )
    _add_picture_box(
        s6, SCREENSHOT_DIR / "07_password_hash_db.png", 6.72, 4.18, 6.06, 2.28,
        "Fig 4. SQLite query confirming bcrypt ($2b$12$) hashes",
    )

    # Slide 7: Demo & Screenshots
    s7 = prs.slides.add_slide(blank)
    _set_slide_bg(s7)
    _add_header(s7, 7, "Demo, Results & Screenshots", "Working login, dashboards, and 403 RBAC access denial")

    _add_picture_box(
        s7, SCREENSHOT_DIR / "01_login_page.png", 0.55, 1.28, 5.95, 2.45,
        "1. Home / Login page (/login)",
    )
    _add_picture_box(
        s7, SCREENSHOT_DIR / "04_user_dashboard.png", 6.8, 1.28, 5.95, 2.45,
        "2. User Dashboard (/dashboard) for alice_user",
    )
    _add_picture_box(
        s7, SCREENSHOT_DIR / "05_user_to_admin_403.png", 0.55, 4.18, 5.95, 2.45,
        "3. Normal user blocked from /admin (HTTP 403 Forbidden)",
    )
    _add_picture_box(
        s7, SCREENSHOT_DIR / "06_admin_dashboard.png", 6.8, 4.18, 5.95, 2.45,
        "4. Admin Console (/admin) showing users & security audit logs",
    )

    # Slide 8: Security Analysis & OWASP ZAP Before vs After
    s8 = prs.slides.add_slide(blank)
    _set_slide_bg(s8)
    _add_header(s8, 8, "Security Analysis", "Live security probes and OWASP ZAP Before vs. After results")

    _add_picture_box(
        s8, DIAGRAM_DIR / "diagram_zap_comparison.png", 0.55, 1.28, 6.0, 2.55,
        f"OWASP ZAP Before (H:{b_cnt['High']}, M:{b_cnt['Medium']}, L:{b_cnt['Low']}) vs After (H:{a_cnt['High']}, M:{a_cnt['Medium']}, L:{a_cnt['Low']})",
    )
    _add_picture_box(
        s8, SCREENSHOT_DIR / "13_zap_findings_comparison.png", 6.75, 1.28, 6.03, 2.55,
        "ZAP alert breakdown before and after hardening",
    )
    _add_picture_box(
        s8, SCREENSHOT_DIR / "10_unauthorized_api_failing.png", 0.55, 4.25, 6.0, 2.35,
        "Unauthorized API, tampered JWT, RBAC & IDOR tests (401 / 403)",
    )
    _add_picture_box(
        s8, SCREENSHOT_DIR / "11_rate_limit_test.png", 6.75, 4.25, 6.03, 2.35,
        "Rate limit blocking 6th failed login attempt (HTTP 429)",
    )

    # Slide 9: Limitations & Recommendations
    s9 = prs.slides.add_slide(blank)
    _set_slide_bg(s9)
    _add_header(s9, 9, "Limitations & Recommendations", "Remaining gaps in our local setup and how to improve them")

    _add_box(
        s9, 0.55, 1.35, 6.0, 5.4,
        heading="Current Limitations",
        bullets=[
            "Server Header (1 Low ZAP alert): Flask's built-in development WSGI server adds its own Werkzeug Server banner.",
            "HTTP-only local lab: Cookie 'Secure' flag and HSTS are off on http://127.0.0.1 because there is no TLS certificate.",
            "In-memory rate limiter: Resets when the server restarts and would not share counts across multiple workers.",
            "SQLite database: Good for a small lab, but not meant for heavy concurrent writes.",
        ],
        heading_color=AMBER_DARK, body_size=14,
    )
    _add_box(
        s9, 6.78, 1.35, 6.0, 5.4,
        heading="Recommendations",
        bullets=[
            "Run behind Nginx or Gunicorn with HTTPS (TLS) enabled, HSTS header, server_tokens off, and Secure=True cookies.",
            "Move rate limiting and revoked JWT tracking into Redis for multi-worker deployments.",
            "Add Two-Factor Authentication (TOTP) for Admin logins.",
            "Run pytest + ZAP checks automatically in CI/CD before pushing updates.",
        ],
        heading_color=GREEN_DARK, body_size=14,
    )

    # Slide 10: Reflection & Key Learnings
    s10 = prs.slides.add_slide(blank)
    _set_slide_bg(s10)
    _add_header(s10, 10, "Reflection & Key Learnings", "Takeaways from building and testing VaultGate")

    _add_box(
        s10, 0.55, 1.35, 3.9, 5.4,
        heading="What I Learned",
        bullets=[
            "Having a working login page is not enough; OWASP ZAP immediately caught missing headers and cookie flags.",
            "Security needs both authentication (who you are) and authorization (what you can touch) on every route.",
            "Strict CSP stops inline script attacks by forcing JS into separate static files.",
        ],
        body_size=13.5,
    )
    _add_box(
        s10, 4.7, 1.35, 3.9, 5.4,
        heading="What Was Hard",
        bullets=[
            "Removing inline JS/onclick handlers so strict CSP (script-src 'self') would not block our own buttons.",
            "Setting up OWASP ZAP CLI on Windows without hanging or scanning outside localhost.",
            "Making sure normal users could neither open /admin nor view another user's note ID (IDOR).",
        ],
        heading_color=AMBER_DARK, body_size=13.5,
    )
    _add_box(
        s10, 8.85, 1.35, 3.93, 5.4,
        heading="What I Would Do Next",
        bullets=[
            "Write automated pytest checks earlier while building each endpoint.",
            "Configure ZAP authenticated scan contexts so it also fuzzes pages behind login.",
            "Add anti-CSRF tokens alongside SameSite=Lax cookies.",
        ],
        heading_color=GREEN_DARK, body_size=13.5,
    )

    # Slide 11: AI-Tool Disclosure & References
    s11 = prs.slides.add_slide(blank)
    _set_slide_bg(s11)
    _add_header(s11, 11, "AI-Tool Disclosure & References", "Academic honesty disclosure and sources used")

    _add_box(
        s11, 0.55, 1.35, 12.23, 2.45,
        heading="AI-Tool Disclosure",
        bullets=[
            "An AI coding assistant (Google Antigravity) was used to help draft boilerplate Flask routes, pytest test templates, diagram scripts, and text editing.",
            "All code, database inspection, 8/8 pytest runs, browser screenshots, and OWASP ZAP 2.17.0 before/after scans were executed locally and verified directly.",
            "No real passwords, personal keys, or sensitive data were shared with any AI tool.",
        ],
        heading_color=AMBER_DARK, body_size=14,
    )
    _add_box(
        s11, 0.55, 4.05, 12.23, 2.75,
        heading="References",
        bullets=[
            "OWASP Top 10:2021 - Web Application Security Risks (A01, A02, A03, A05, A07). https://owasp.org/Top10/",
            "OWASP ZAP v2.17.0 Documentation (CLI Quick Scan & Alert Reference). https://www.zaproxy.org/docs/",
            "NIST SP 800-63B - Digital Identity Guidelines (Password Hashing & Authentication).",
            "RFC 7519 (JSON Web Token), Flask Security Docs, Pydantic v2 Docs, and bcrypt Specification.",
        ],
        heading_color=NAVY, body_size=13.5,
    )

    out_pptx = DELIV_DIR / "PBL2_Presentation.pptx"
    try:
        prs.save(str(out_pptx))
    except PermissionError:
        out_pptx = DELIV_DIR / "PBL2_Presentation_v2.pptx"
        prs.save(str(out_pptx))
    return out_pptx


if __name__ == "__main__":
    p = build_slides()
    print("Generated slides:", p)
