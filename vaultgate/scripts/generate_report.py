"""Generate a natural, student-written Word (.docx) Project Report (3000-4500 words)."""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT_DIR = Path(__file__).resolve().parent.parent
EVIDENCE_DIR = ROOT_DIR / "evidence"
SCREENSHOT_DIR = EVIDENCE_DIR / "screenshots"
DIAGRAM_DIR = EVIDENCE_DIR / "diagrams"
LOG_DIR = EVIDENCE_DIR / "logs"
ZAP_DIR = EVIDENCE_DIR / "zap"
DELIV_DIR = ROOT_DIR.parent / "deliverables"
DELIV_DIR.mkdir(parents=True, exist_ok=True)


def _load_zap_summary() -> dict:
    p = ZAP_DIR / "zap_summary.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {
        "before": {"counts": {"High": 0, "Medium": 0, "Low": 0, "Informational": 0}, "alerts": []},
        "after": {"counts": {"High": 0, "Medium": 0, "Low": 0, "Informational": 0}, "alerts": []},
    }


def _set_cell_bg(cell, hex_color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def _add_styled_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    hdr_cells = table.rows[0].cells
    for idx, text in enumerate(headers):
        _set_cell_bg(hdr_cells[idx], "1B365D")
        p = hdr_cells[idx].paragraphs[0]
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(text)
        r.bold = True
        r.font.name = "Calibri"
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(255, 255, 255)

    for r_idx, row_vals in enumerate(rows):
        cells = table.rows[r_idx + 1].cells
        bg = "F5F7FA" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_vals):
            _set_cell_bg(cells[c_idx], bg)
            p = cells[c_idx].paragraphs[0]
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            r = p.add_run(val)
            r.font.name = "Calibri"
            r.font.size = Pt(9.5)
            r.font.color.rgb = RGBColor(30, 30, 30)

    doc.add_paragraph()


def _add_code_block(doc: Document, title: str, code_text: str) -> None:
    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(2)
    rt = p_title.add_run(title)
    rt.bold = True
    rt.font.name = "Calibri"
    rt.font.size = Pt(9.5)
    rt.font.color.rgb = RGBColor(27, 54, 93)

    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    cell = table.rows[0].cells[0]
    _set_cell_bg(cell, "F3F4F6")
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(code_text.strip())
    r.font.name = "Consolas"
    r.font.size = Pt(8.5)
    r.font.color.rgb = RGBColor(20, 20, 20)
    doc.add_paragraph()


def _add_figure(doc: Document, img_path: Path, caption: str, width_in: float = 6.0) -> None:
    if not img_path.exists():
        doc.add_paragraph(f"[Missing image: {img_path.name}]")
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(8)
    rc = p_cap.add_run(caption)
    rc.italic = True
    rc.font.name = "Calibri"
    rc.font.size = Pt(9.5)
    rc.font.color.rgb = RGBColor(85, 85, 85)


def _add_heading_1(doc: Document, text: str) -> None:
    h = doc.add_heading(text, level=1)
    for run in h.runs:
        run.font.name = "Calibri"
        run.font.size = Pt(14.5)
        run.font.bold = True
        run.font.color.rgb = RGBColor(27, 54, 93)


def _add_heading_2(doc: Document, text: str) -> None:
    h = doc.add_heading(text, level=2)
    for run in h.runs:
        run.font.name = "Calibri"
        run.font.size = Pt(12)
        run.font.bold = True
        run.font.color.rgb = RGBColor(37, 99, 235)


def _add_para(doc: Document, text: str) -> None:
    p = doc.add_paragraph(text)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15
    for run in p.runs:
        run.font.name = "Calibri"
        run.font.size = Pt(11)
        run.font.color.rgb = RGBColor(30, 30, 30)


def build_report(team_info: dict | None = None) -> tuple[Path, int]:
    team = team_info or {
        "members": [
            {"name": "Kushagra Raghav", "sap_id": "500125606", "role": "Design, Flask/SQLite Implementation, Security Testing, OWASP ZAP Scans, Report & Slides"},
        ],
        "batch": "B1",
        "date": "November 28, 2026",
    }
    zap = _load_zap_summary()
    b_cnt = zap["before"]["counts"]
    a_cnt = zap["after"]["counts"]
    before_alerts = zap["before"]["alerts"]

    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.85)
        sec.bottom_margin = Inches(0.85)
        sec.left_margin = Inches(0.9)
        sec.right_margin = Inches(0.9)

    body_text_chunks: list[str] = []

    def add_body_p(txt: str) -> None:
        _add_para(doc, txt)
        body_text_chunks.append(txt)

    def add_body_h1(txt: str) -> None:
        _add_heading_1(doc, txt)
        body_text_chunks.append(txt)

    def add_body_h2(txt: str) -> None:
        _add_heading_2(doc, txt)
        body_text_chunks.append(txt)

    # ==================================================================
    # COVER PAGE
    # ==================================================================
    p_course = doc.add_paragraph()
    p_course.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_course.paragraph_format.space_before = Pt(36)
    r_c = p_course.add_run("CSSF4017P: OS, Application & Cloud Security (Semester VII)\nPBL-based Assignment 2")
    r_c.bold = True
    r_c.font.name = "Calibri"
    r_c.font.size = Pt(13)
    r_c.font.color.rgb = RGBColor(27, 54, 93)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(28)
    p_title.paragraph_format.space_after = Pt(12)
    r_t = p_title.add_run("Secure Web Application with Authentication,\nRBAC and Automated Vulnerability Testing")
    r_t.bold = True
    r_t.font.name = "Calibri"
    r_t.font.size = Pt(21)
    r_t.font.color.rgb = RGBColor(15, 23, 42)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(24)
    r_s = p_sub.add_run("Project Application: VaultGate Web Portal\nTrack D: Application Security (Unit IV)")
    r_s.font.name = "Calibri"
    r_s.font.size = Pt(12)
    r_s.font.color.rgb = RGBColor(75, 85, 99)

    cover_rows = [[m["name"], m["sap_id"], team["batch"]] for m in team["members"]]
    _add_styled_table(doc, ["Student Name", "SAP ID", "Batch"], cover_rows)

    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_meta.paragraph_format.space_before = Pt(36)
    r_m = p_meta.add_run(
        f"Date: {team['date']}\n"
        "Test Environment: Localhost (127.0.0.1) using free and open-source tools\n"
        "Note: All accounts, passwords, and emails in this project are dummy test data."
    )
    r_m.font.name = "Calibri"
    r_m.font.size = Pt(10)
    r_m.font.color.rgb = RGBColor(100, 116, 139)

    doc.add_page_break()

    # ==================================================================
    # ABSTRACT (150 - 200 words)
    # ==================================================================
    add_body_h1("Abstract")
    abstract_text = (
        "Web applications often suffer from weak login checks, missing role restrictions, injection bugs, and "
        "insecure server defaults. In this Track D (Application Security) project, we built VaultGate, a local "
        "web portal that demonstrates secure authentication, Role-Based Access Control (RBAC), and automated "
        "vulnerability scanning. The application follows the flow User -> Login -> Authentication -> Role Check -> "
        "Protected Dashboard and separates Normal User and Admin permissions. Security features include salted "
        "bcrypt password hashing (cost 12), signed HS256 JWT tokens stored inside HttpOnly and SameSite=Lax "
        "cookies with logout revocation, Pydantic v2 input checks that block role tampering, parameterized SQLite "
        "queries to stop SQL injection, ownership checks to stop IDOR, and a sliding-window rate limiter against "
        "brute-force attempts. To test the application, we first scanned an unhardened local baseline build using "
        f"OWASP ZAP 2.17.0, which reported {b_cnt['High']} High, {b_cnt['Medium']} Medium, and {b_cnt['Low']} Low "
        "alerts. After adding strict Content Security Policy headers, anti-clickjacking headers, and cookie flags, "
        f"a second ZAP scan dropped to {a_cnt['High']} High, {a_cnt['Medium']} Medium, and {a_cnt['Low']} Low "
        "alert, alongside 8 passing pytest security tests."
    )
    add_body_p(abstract_text)

    # ==================================================================
    # 1. INTRODUCTION AND PROBLEM STATEMENT
    # ==================================================================
    add_body_h1("1. Introduction and Problem Statement")
    add_body_p(
        "Most college portals, dashboards, and internal tools run as web applications. Because users log in over a "
        "network and perform actions tied to their accounts, a single mistake in login logic or permission checks "
        "can expose the entire system. According to the OWASP Top 10 (2021), Broken Access Control (A01), "
        "Cryptographic Failures (A02), Injection (A03), Security Misconfiguration (A05), and Authentication "
        "Failures (A07) remain the most common weaknesses found in real websites."
    )
    add_body_p(
        "A common mistake in beginner web projects is mixing up authentication and authorization. Authentication "
        "only checks who the user is during login, while authorization checks what that user is allowed to open "
        "afterward. Many simple apps hide the 'Admin' button in HTML for normal users, assuming they will not type "
        "/admin into the browser address bar. If the backend server does not check the user's role on every request, "
        "any logged-in user can still open admin pages or call admin APIs directly."
    )
    add_body_p(
        "Other everyday problems affect both normal users and administrators. If passwords are saved in plaintext "
        "or hashed with fast algorithms like MD5, a database leak exposes every account. If login forms do not limit "
        "repeated wrong guesses, an attacker can run a brute-force script. If SQL queries are built with string "
        "concatenation, SQL injection payloads like ' OR '1'='1 can bypass login or dump tables. Finally, even when "
        "login works properly, forgetting HTTP response headers like Content-Security-Policy (CSP) or X-Frame-Options "
        "leaves users open to cross-site scripting (XSS) and clickjacking."
    )
    add_body_p(
        "To work through these issues in a practical way instead of just reading theory, we built a small web "
        "application called VaultGate using Python, Flask, and SQLite. It implements a clear access pipeline: "
        "User -> Login -> Authentication -> Role Check -> Protected Dashboard. We tested every security rule with "
        "automated pytest checks and live HTTP requests, and scanned our local app with OWASP ZAP before and after "
        "applying security fixes."
    )

    # ==================================================================
    # 2. SCOPE, OBJECTIVES AND ETHICAL BOUNDARIES
    # ==================================================================
    add_body_h1("2. Scope, Objectives and Ethical Boundaries")
    add_body_h2("2.1 Project Objectives")
    add_body_p(
        "Our main goal was to build a working web application that handles user registration, login, sessions, and "
        "role checks safely, and then prove that it works through tests and ZAP scans. Specifically, we aimed to: "
        "(1) hash all passwords with salted bcrypt (cost factor 12); (2) issue signed HS256 JWT tokens in HttpOnly "
        "and SameSite=Lax cookies and invalidate them on logout; (3) enforce two separate roles (Normal User and "
        "Admin) on the server along with ownership checks so one user cannot read another user's notes; (4) stop "
        "SQL injection, bad inputs, role tampering during signup, and brute-force logins; and (5) scan the app "
        "with OWASP ZAP 2.17.0 before and after hardening to compare real results."
    )

    add_body_h2("2.2 Scope")
    _add_styled_table(
        doc,
        ["Area", "In Scope", "Out of Scope"],
        [
            ["Pages & APIs", "Login, Registration, User Dashboard, Admin Console, JSON auth and resource endpoints", "Third-party Google/GitHub login, password reset emails, payment or billing features"],
            ["Security Features", "bcrypt hashing, JWT + jti logout table, RBAC, IDOR checks, Pydantic validation, SQLi protection, rate limit, security headers", "Hardware security modules, external cloud WAFs, Linux kernel SELinux tuning"],
            ["Testing", "pytest security tests (8 cases), SQLite inspection, live HTTP probes, Chrome screenshots, OWASP ZAP scans", "High-load stress testing or scanning external servers"],
            ["Hosting", "Localhost only (127.0.0.1)", "Public deployment of the baseline unhardened mode"],
        ],
    )

    add_body_h2("2.3 Ethical Rules Followed")
    add_body_p(
        "We strictly followed all assignment safety rules throughout the project. First, every attack test, SQL "
        "injection payload, brute-force script, and OWASP ZAP scan was pointed only at our own local server running "
        "on 127.0.0.1. We did not touch any college portal or external website. Second, we used only free and "
        "open-source tools (Python, Flask, SQLite, bcrypt, PyJWT, Pydantic, pytest, Matplotlib, and OWASP ZAP). "
        "Third, we did not put any real passwords, personal emails, or API keys in our code or screenshots. The "
        "seeded accounts (bob_admin, alice_user, charlie_user) all use dummy @example.test emails and lab-only "
        "passwords, and the JWT signing secret is created from an environment variable or random runtime value. "
        "Finally, the unhardened baseline mode used for the initial ZAP scan was only run locally and is turned off "
        "by default."
    )

    # ==================================================================
    # 3. BACKGROUND
    # ==================================================================
    add_body_h1("3. Background")
    add_body_p(
        "This project focuses mainly on Track D (Unit IV: Application Security), while also applying related ideas "
        "from Unit III (Database Security), Unit I (OS Administration and Monitoring), and Unit V (Virtualization "
        "and Cloud Security) from the CSSF4017P syllabus."
    )
    _add_styled_table(
        doc,
        ["Course Unit", "Topic Used", "How It Was Used in VaultGate"],
        [
            ["Unit IV: Application Security (Main Focus, CO4)", "Authentication & Session Handling", "bcrypt password check, HS256 JWT tokens, HttpOnly & SameSite=Lax cookies, jti revocation on logout"],
            ["Unit IV: Application Security (CO4)", "Authorization, RBAC & IDOR", "@require_admin decorator protecting /admin and /api/admin/*; owner_id check on notes"],
            ["Unit IV: Application Security (CO4)", "Input Validation & XSS Prevention", "Pydantic v2 schema rules (extra='forbid'), Jinja2 auto-escaping, Content-Security-Policy header"],
            ["Unit IV: Application Security (CO4)", "Vulnerability Scanning (DAST)", "OWASP ZAP 2.17.0 spidering plus passive and active scanning before and after fixes"],
            ["Unit III: Database Security (CO3)", "SQL Injection Defense & Hashing", "Parameterized '?' SQLite queries everywhere; salted bcrypt ($2b$12$); hiding password_hash from APIs"],
            ["Unit I: OS Hardening & Monitoring (CO1)", "Audit Logging & Config", "audit_logs table recording failed logins, 403 RBAC denials, IDOR blocks, and 429 rate-limit hits"],
            ["Unit V: Cloud & Virtualization Security (CO5)", "Isolation & Surface Reduction", "Local-only baseline testing; turning off /docs, /redoc, and wildcard CORS in hardened mode"],
        ],
    )
    add_body_p(
        "Two concepts from Unit III and Unit IV guided our design choices. First is password hashing versus fast "
        "checksums. Plain SHA-256 is designed to be fast, which makes it easy for attackers to guess millions of "
        "passwords per second on a GPU. Following NIST SP 800-63B recommendations, we used bcrypt with cost factor "
        "12. Each password gets a unique random salt so identical passwords never produce the same hash, and each "
        "verification intentionally takes a fraction of a second."
    )
    add_body_p(
        "Second is safe JWT session handling. JSON Web Tokens (RFC 7519) let the server verify a user's ID and "
        "role using an HMAC-SHA256 signature. However, storing JWTs in browser localStorage leaves them open to "
        "JavaScript theft if an XSS bug ever happens, and normal stateless JWTs stay valid even after a user clicks "
        "Logout. To solve both issues, we send the JWT inside an HttpOnly cookie (hidden from JavaScript) and give "
        "every token a unique jti ID that gets saved into a revoked_tokens SQLite table on logout."
    )

    # ==================================================================
    # 4. DESIGN AND METHODOLOGY
    # ==================================================================
    add_body_h1("4. Design and Methodology")
    add_body_h2("4.1 Application Architecture and Flow")
    add_body_p(
        "VaultGate checks every request in layers instead of relying on a single check. When a browser or scanner "
        "sends an HTTP request, it passes through: (1) response security headers and cookie settings; (2) the "
        "sliding-window rate limiter on login and registration routes; (3) Pydantic v2 input validation; (4) "
        "authentication checking bcrypt or the signed JWT cookie and revocation list; and (5) role and ownership "
        "checks before reading or changing SQLite rows or writing to the audit log."
    )
    _add_figure(doc, DIAGRAM_DIR / "diagram_architecture.png", "Figure 1: VaultGate architecture showing each security layer between the client and SQLite.")
    _add_figure(doc, DIAGRAM_DIR / "diagram_auth_rbac_flow.png", "Figure 2: Request flow from User Login through Authentication and Role Check to Protected Dashboards.")

    add_body_h2("4.2 Tools Chosen and Why")
    _add_styled_table(
        doc,
        ["Layer", "Tool / Library", "Reason for Choosing"],
        [
            ["Web Server", "Python 3.12 + Flask + Jinja2", "Simple synchronous code, easy response-header hooks, and Jinja2 auto-escapes HTML templates by default"],
            ["Database", "SQLite 3", "Built into Python with zero setup, supports foreign keys and '?' parameterized queries"],
            ["Password Hashing", "bcrypt (rounds=12)", "Standard slow salted hash algorithm for safe password storage"],
            ["Sessions", "PyJWT (HS256) + Cookies", "Compact signed tokens protected inside HttpOnly and SameSite=Lax cookies"],
            ["Validation", "Pydantic v2", "Clean field validation and extra='forbid' to reject unexpected JSON keys like role"],
            ["Testing & Scanning", "pytest + OWASP ZAP 2.17.0 + Chrome", "Automated repeatable test suite plus real DAST scanning and browser screenshots"],
        ],
    )

    add_body_h2("4.3 Before-and-After Audit Method")
    add_body_p(
        "To measure real security improvements with OWASP ZAP, we added a VAULTGATE_ENV setting in config.py. "
        "Normally it defaults to 'hardened'. Only during local testing on 127.0.0.1, we ran a temporary "
        "'baseline_audit' mode that mimics an unhardened first draft: it omits CSP, X-Frame-Options, nosniff, and "
        "Cache-Control headers, allows wildcard CORS (*), leaves HttpOnly and SameSite off cookies, exposes Swagger "
        "/docs and an X-Powered-By header, and prints a notice parameter with Jinja2's |safe filter. We scanned "
        "that baseline build with OWASP ZAP, noted every alert, switched back to hardened mode, and ran the exact "
        "same ZAP scan again."
    )

    add_body_h2("4.4 STRIDE Threat Analysis")
    add_body_p(
        "Before coding, we listed potential threats using the STRIDE model (Spoofing, Tampering, Repudiation, "
        "Information Disclosure, Denial of Service, and Elevation of Privilege) so we could match each threat to "
        "concrete controls in our code."
    )
    _add_styled_table(
        doc,
        ["STRIDE Category", "Example Threat", "Risk Before", "Controls Implemented", "Risk After"],
        [
            ["Spoofing", "Stealing a session token via XSS or guessing passwords", "High (8.5)", "bcrypt (cost 12), HttpOnly/SameSite=Lax cookies, jti revocation, rate limit", "Low (1.5)"],
            ["Tampering", "SQL injection in login/search, role='admin' on signup, XSS", "Critical (9.0)", "Parameterized SQLite queries, Pydantic extra='forbid', CSP & escaping", "Low (1.0)"],
            ["Repudiation", "Someone tries /admin or brute-forces login with no log", "Medium (7.0)", "audit_logs table saving timestamp, username, role, action, target, status, IP", "Low (1.5)"],
            ["Info Disclosure", "Plaintext DB passwords, API returning hashes, tech banners", "High (8.0)", "bcrypt hashing, safe column lists, no X-Powered-By, Cache-Control: no-store", "Low (1.2)"],
            ["Denial of Service", "Script flooding /api/auth/login with password guesses", "High (7.5)", "Sliding-window rate limit (5 attempts / 60s -> HTTP 429)", "Low (2.0)"],
            ["Elevation of Privilege", "Normal user opens /admin or reads another user's note", "Critical (9.2)", "Server-side @require_admin guard (403) and owner_id == user['id'] check", "Low (1.0)"],
        ],
    )
    _add_figure(doc, DIAGRAM_DIR / "diagram_stride_risk.png", "Figure 3: Estimated STRIDE risk scores before and after adding security controls.")

    # ==================================================================
    # 5. IMPLEMENTATION
    # ==================================================================
    add_body_h1("5. Implementation")
    add_body_p(
        "The application code lives under vaultgate/app/ and is split into focused modules: config.py for settings, "
        "database.py for SQLite tables and helper queries, schemas.py for input checks, security.py for hashing, "
        "JWTs, and RBAC decorators, ratelimit.py for login throttling, and main.py for page routes, APIs, and "
        "response headers. All CSS and JavaScript were placed in static/styles.css and static/app.js so no inline "
        "scripts or onclick attributes exist in HTML templates."
    )

    add_body_h2("5.1 Database Tables, Seed Accounts, and Parameterized SQL")
    add_body_p(
        "In database.py, init_db() turns on foreign keys (PRAGMA foreign_keys = ON) and creates four tables: users, "
        "resources, revoked_tokens, and audit_logs. Every query uses '?' placeholders so user input is always "
        "treated as data rather than SQL commands. When the users table is empty, init_db() seeds three dummy "
        "accounts (bob_admin with role 'admin', plus alice_user and charlie_user with role 'user') and hashes "
        "their passwords with bcrypt cost 12."
    )
    _add_code_block(
        doc,
        "Code Snippet 1 - vaultgate/app/database.py (bcrypt hashing and parameterized INSERT)",
        """pw_hash = bcrypt.hashpw(
    plain_pw.encode("utf-8"),
    bcrypt.gensalt(rounds=config.BCRYPT_ROUNDS),  # rounds=12
).decode("utf-8")
conn.execute(
    "INSERT INTO users (username, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
    (username, email, pw_hash, role, utc_now_iso()),
)""",
    )
    _add_figure(doc, SCREENSHOT_DIR / "07_password_hash_db.png", "Figure 4: PowerShell query on SQLite showing bcrypt ($2b$12$) hashes instead of plaintext passwords.")

    add_body_h2("5.2 Input Validation and Blocking Role Mass-Assignment")
    add_body_p(
        "In schemas.py, Pydantic v2 models check all incoming JSON payloads. RegisterRequest checks that usernames "
        "only use 3 to 24 alphanumeric or underscore characters, validates email formatting, and requires passwords "
        "to be at least 8 characters long with uppercase, lowercase, digit, and symbol characters. By setting "
        "extra='forbid' in ConfigDict, if anyone sends an extra field like \"role\": \"admin\" in the signup JSON, "
        "Flask immediately rejects it with HTTP 422. The SQL INSERT also hardcodes 'user' as the default role."
    )
    _add_code_block(
        doc,
        "Code Snippet 2 - vaultgate/app/schemas.py (Strict schema rejecting extra fields)",
        """class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    username: str = Field(..., min_length=3, max_length=24)
    email: str = Field(..., min_length=5, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)""",
    )

    add_body_h2("5.3 Login, JWT Sessions, Logout Revocation, and RBAC")
    add_body_p(
        "In security.py, login checks passwords using bcrypt.checkpw(). When valid, create_access_token() generates "
        "an HS256 JWT containing the username (sub), user ID (uid), role, unique token ID (jti), issued time, and "
        "30-minute expiration. In hardened mode, main.py stores that token in a cookie with httponly=True and "
        "samesite='Lax'. Protected API routes use @require_auth or @require_admin. Both decorators check the JWT "
        "signature, expiry, and confirm that the jti is not in revoked_tokens. If a normal user requests /admin or "
        "/api/admin/users, the server returns 403 Forbidden and logs an RBAC_DENIED event."
    )
    _add_code_block(
        doc,
        "Code Snippet 3 - vaultgate/app/security.py (Server-side Admin RBAC decorator)",
        """def require_admin(fn):
    @wraps(fn)
    @require_auth
    def wrapper(*args, **kwargs):
        user = g.current_user
        if user["role"] != "admin":
            record_audit_log(
                actor_username=user["username"], actor_role=user["role"],
                action="RBAC_DENIED", target=request.path, status="DENIED",
                ip_address=request.remote_addr or "127.0.0.1",
                details=f"Role '{user['role']}' attempted unauthorized access to admin resource.",
            )
            return jsonify({"detail": "Access denied: Admin role required."}), 403
        return fn(*args, **kwargs)
    return wrapper""",
    )

    add_body_h2("5.4 Sliding-Window Rate Limiting and Security Headers")
    add_body_p(
        "In ratelimit.py, SlidingWindowRateLimiter keeps a deque of request timestamps per IP and endpoint under a "
        "thread lock. It removes timestamps older than 60 seconds and allows up to 5 requests; the 6th request gets "
        "HTTP 429 Too Many Requests with a Retry-After header and writes a RATE_LIMIT_LOGIN row to audit_logs. "
        "Unlike simple fixed-minute counters, a sliding window cannot be bypassed by sending bursts right before "
        "and right after a minute rollover."
    )
    add_body_p(
        "In main.py, the @app.after_request hook adds defensive headers in hardened mode: Content-Security-Policy "
        "(default-src 'self'; script-src 'self'; style-src 'self'; frame-ancestors 'none'), X-Frame-Options: DENY, "
        "X-Content-Type-Options: nosniff, Referrer-Policy: strict-origin-when-cross-origin, Permissions-Policy, "
        "Cross-Origin-Opener-Policy, and Cache-Control: no-store on dynamic HTML and API routes so logged-out "
        "dashboards are not cached in browser history."
    )

    add_body_h2("5.5 IDOR Prevention and Audit Logging")
    add_body_p(
        "Even when normal users are blocked from /admin, they should not be able to read or delete another normal "
        "user's private notes by changing the ID in /api/resources/<id>. In main.py, /dashboard and /api/resources "
        "filter rows with WHERE owner_id = ?. On /api/resources/<id> (GET and DELETE), the code checks that "
        "row['owner_id'] == user['id'] or user['role'] == 'admin'. When alice_user tried to read record #3 owned "
        "by charlie_user, the server returned 403 Forbidden and logged IDOR_DENIED in audit_logs."
    )

    add_body_h2("5.6 Application User Interface Walkthrough")
    add_body_p(
        "Figures 5 through 9 show the working VaultGate pages captured in headless Chrome on localhost: the login "
        "screen, registering a new standard user, login confirmation, the User Dashboard showing only Alice's notes, "
        "and the Admin Console showing the user table (without password hashes) and recent audit log entries."
    )
    _add_figure(doc, SCREENSHOT_DIR / "01_login_page.png", "Figure 5: VaultGate Login page showing Hardened mode status and lab test accounts.")
    _add_figure(doc, SCREENSHOT_DIR / "02b_register_success.png", "Figure 6: Registration page enforcing password rules and creating a 'user' account.")
    _add_figure(doc, SCREENSHOT_DIR / "03_login_success.png", "Figure 7: Successful login confirmation right before redirecting to the dashboard.")
    _add_figure(doc, SCREENSHOT_DIR / "04_user_dashboard.png", "Figure 8: Protected User Dashboard (/dashboard) scoped to alice_user's own records.")
    _add_figure(doc, SCREENSHOT_DIR / "06_admin_dashboard.png", "Figure 9: Admin Console (/admin) showing the user directory and live security audit logs.")

    # ==================================================================
    # 6. TESTING AND RESULTS
    # ==================================================================
    add_body_h1("6. Testing and Results")
    add_body_h2("6.1 Automated pytest Checks and Live Security Tests")
    add_body_p(
        "We wrote 8 automated tests in vaultgate/tests/test_security.py and ran them with pytest, and also ran "
        "live HTTP and SQLite checks against the server on 127.0.0.1:8017. All 8 pytest tests passed in 15.08 "
        "seconds. Every security rule behaved as expected across both normal usage and simulated attacks."
    )
    _add_styled_table(
        doc,
        ["Test / Check", "Target", "Expected Behavior", "Actual Result"],
        [
            ["Password Hashing", "SQLite users table", "bcrypt $2b$12$ hashes, no plaintext", "PASS - All hashes start with $2b$12$"],
            ["Input Validation & Role Injection", "POST /api/auth/register", "HTTP 422 on role='admin' or weak password", "PASS - Returned 422 with field error list"],
            ["SQL Injection (' OR '1'='1, UNION)", "POST /api/auth/login & /api/resources", "401 on login; [] on search", "PASS - No login bypass or data leak"],
            ["User Accessing Admin Route", "GET /admin & /api/admin/users", "HTTP 403 Forbidden + audit log entry", "PASS - 403 page/JSON + UI_ADMIN_ACCESS_DENIED"],
            ["Cross-User Access (IDOR)", "GET/DELETE /api/resources/3", "HTTP 403 for alice_user", "PASS - Blocked and logged as IDOR_DENIED"],
            ["Tampered or Logged-Out JWT", "GET /api/me", "HTTP 401 rejected", "PASS - Both tampered and revoked JWTs blocked"],
            ["Login Rate Limiting (6 bursts)", "POST /api/auth/login", "1-5: 401, 6th: 429 + Retry-After", "PASS - 6th request returned HTTP 429"],
        ],
    )
    _add_figure(doc, SCREENSHOT_DIR / "05_user_to_admin_403.png", "Figure 10: Normal user (alice_user) opening /admin and getting blocked with HTTP 403 Forbidden.")
    _add_figure(doc, SCREENSHOT_DIR / "08_invalid_input_rejected.png", "Figure 11: PowerShell test showing HTTP 422 rejection for role='admin', weak password, and bad username.")
    _add_figure(doc, SCREENSHOT_DIR / "09_sqli_attempt_failing.png", "Figure 12: SQL injection payloads failing safely against parameterized SQLite queries.")
    _add_figure(doc, SCREENSHOT_DIR / "10_unauthorized_api_failing.png", "Figure 13: Unauthenticated requests, tampered JWTs, RBAC violations, and IDOR checks returning 401/403.")
    _add_figure(doc, SCREENSHOT_DIR / "11_rate_limit_test.png", "Figure 14: Sliding-window rate limiter blocking the 6th failed login attempt with HTTP 429.")

    add_body_h2("6.2 OWASP ZAP 2.17.0 Before vs. After Results")
    add_body_p(
        "We ran OWASP ZAP 2.17.0 CLI (-quickurl http://127.0.0.1:8017/login?notice=Welcome) against the local "
        f"'baseline_audit' build first. ZAP reported {b_cnt['High']} High, {b_cnt['Medium']} Medium, "
        f"{b_cnt['Low']} Low, and {b_cnt['Informational']} Informational alert categories."
    )
    if before_alerts:
        zap_rows = [[a["risk"], a["name"], str(a["instances"])] for a in before_alerts]
        _add_styled_table(doc, ["Risk Level", "OWASP ZAP Finding (Before Hardening)", "Instances"], zap_rows)

    add_body_p(
        "What failed in the baseline scan and how we fixed it: ZAP flagged two High alerts—Cross Site Scripting "
        "(Reflected) and Cross Site Scripting (DOM Based)—because the baseline mode rendered the notice query "
        "parameter with Jinja2's |safe filter and had no Content-Security-Policy. It flagged three Medium alerts: "
        "missing CSP header, Cross-Domain Misconfiguration from wildcard CORS (*), and Missing Anti-clickjacking "
        "Header. It also flagged five Low alerts: Cookie No HttpOnly Flag, Cookie without SameSite Attribute, "
        "X-Powered-By header disclosure, Server version disclosure, and missing X-Content-Type-Options."
    )
    add_body_p(
        "To fix these findings, we removed |safe so Jinja2 auto-escapes HTML, limited notice length, enabled "
        "strict CSP (script-src 'self'), removed the wildcard CORS middleware, added X-Frame-Options: DENY and "
        "frame-ancestors 'none', turned on HttpOnly=True and SameSite=Lax on the session cookie, removed "
        "X-Powered-By, disabled /docs in hardened mode, and added X-Content-Type-Options: nosniff plus "
        "Cache-Control: no-store. One minor issue we hit during testing was that Flask's built-in development "
        "Werkzeug server overwrote our Server header at the socket layer, leaving 1 Low alert in the After scan. "
        f"Overall, the hardened ZAP scan dropped to {a_cnt['High']} High, {a_cnt['Medium']} Medium, "
        f"{a_cnt['Low']} Low, and {a_cnt['Informational']} Informational alerts—removing all High and Medium "
        "alerts and 4 of 5 Low alerts."
    )
    _add_figure(doc, DIAGRAM_DIR / "diagram_zap_comparison.png", "Figure 15: OWASP ZAP 2.17.0 alert counts before vs. after hardening.")
    _add_figure(doc, SCREENSHOT_DIR / "12_zap_before_report.png", "Figure 16: Initial OWASP ZAP HTML report on the baseline build (2 High, 3 Medium, 5 Low).")
    _add_figure(doc, SCREENSHOT_DIR / "13_zap_findings_comparison.png", "Figure 17: Side-by-side list of OWASP ZAP alerts before and after hardening.")
    _add_figure(doc, SCREENSHOT_DIR / "14_hardening_fixes_summary.png", "Figure 18: Summary of fixes applied and 8/8 passing pytest security results.")
    _add_figure(doc, SCREENSHOT_DIR / "15_zap_after_report.png", "Figure 19: Final OWASP ZAP HTML report after hardening showing 0 High, 0 Medium, and 1 Low (Werkzeug dev Server header) findings.")

    # ==================================================================
    # 7. SECURITY ANALYSIS AND RECOMMENDATIONS
    # ==================================================================
    add_body_h1("7. Security Analysis and Recommendations")
    add_body_p(
        "Looking at the final hardened build, VaultGate covers the main application security controls well. "
        "Passwords are protected with slow salted bcrypt hashes, session cookies cannot be read by JavaScript, "
        "logout genuinely revokes the token's jti, normal users are blocked from admin pages and other users' "
        "notes with 403 Forbidden, SQL injection attempts fail cleanly against parameterized queries, and brute-force "
        "bursts hit HTTP 429 after 5 failed tries. Denied actions are also visible inside the Admin Console audit log."
    )
    add_body_p(
        "There are still four remaining risks in the current local setup that would need attention before putting "
        "an app like this online. First, as shown by the 1 remaining Low alert in ZAP, Flask's built-in development "
        "server still sends a Werkzeug/Python Server header. Second, because everything runs over local HTTP "
        "(127.0.0.1), the cookie 'Secure' flag defaults to false and there is no HSTS header; over a real network, "
        "unencrypted HTTP traffic could be sniffed. Third, the rate limiter keeps timestamps in Python process "
        "memory, so restarting the server clears counts and multiple worker processes would not share the same "
        "counter. Fourth, accounts currently rely on password-only login without a second factor."
    )
    add_body_p(
        "To harden this further for real deployment, we recommend: (1) hosting behind Nginx or Caddy with HTTPS "
        "(TLS 1.3), setting server_tokens off to remove the Werkzeug banner, turning on HSTS, and enabling "
        "VAULTGATE_COOKIE_SECURE=true; (2) storing rate-limit counters and revoked jti tokens in Redis instead of "
        "in-memory lists; (3) adding TOTP two-factor authentication for Admin accounts; and (4) running pytest and "
        "OWASP ZAP automatically in CI/CD before each release."
    )

    # ==================================================================
    # 8. LIMITATIONS AND FUTURE WORK
    # ==================================================================
    add_body_h1("8. Limitations and Future Work")
    add_body_p(
        "This project has a few clear limitations due to its single-machine lab scope. SQLite is easy to set up "
        "for local demos, but under heavy concurrent writes it locks the database file; switching to PostgreSQL "
        "would handle multi-user concurrency better. Also, OWASP ZAP's -quickurl CLI mode only spiders pages "
        "reachable without logging in (/login, /register, and static files). While our pytest suite and live "
        "PowerShell probes tested all authenticated endpoints (/dashboard, /admin, /api/resources, /api/admin/*), "
        "in future work we would configure a ZAP Automation Framework plan with logged-in session cookies so ZAP "
        "can actively scan post-login forms as well."
    )
    add_body_p(
        "In addition, VaultGate relies on SameSite=Lax cookies and JSON request bodies rather than explicit "
        "per-form CSRF tokens; adding a double-submit CSRF token would protect older browsers too. Future updates "
        "could also add password reset flows with expiring single-use tokens, account lockout alerts, and hash-chained "
        "audit logs so log tampering can be detected."
    )

    # ==================================================================
    # 9. REFLECTION
    # ==================================================================
    add_body_h1("9. Reflection")
    for m in team["members"]:
        add_body_p(
            f"{m['name']} ({m['sap_id']}): Working on VaultGate taught me that making a login form work is only a "
            "small part of web security. Before running OWASP ZAP, I thought basic bcrypt hashing and checking roles "
            "in Flask would already score cleanly. Scanning the baseline version showed right away how easy it is to "
            "miss headers like Content-Security-Policy, X-Frame-Options, nosniff, and HttpOnly cookie flags. One of "
            "the trickiest parts was fixing the CSP warning without breaking our own buttons, since strict CSP "
            "blocks inline scripts and forced me to move all JavaScript into static/app.js. Getting ZAP CLI to finish "
            "cleanly on Windows also took debugging when Flask's stdout pipe filled up during active scanning. Next "
            "time, I would write security tests alongside each route from the start instead of testing everything at "
            "the end."
        )

    # ==================================================================
    # 10. CONTRIBUTION STATEMENT
    # ==================================================================
    add_body_h1("10. Contribution Statement")
    contrib_rows = [[m["name"], m["sap_id"], m["role"], "100% (Individual)"] for m in team["members"]]
    _add_styled_table(doc, ["Student Name", "SAP ID", "Work Completed", "Contribution"], contrib_rows)

    # ==================================================================
    # 11. AI-TOOL DISCLOSURE
    # ==================================================================
    add_body_h1("11. AI-Tool Disclosure")
    add_body_p(
        "In line with the course guidelines, I disclose using an AI assistant (Google Antigravity) while building "
        "this project. It helped generate starter code for the Flask routes, Pydantic models, pytest cases, chart "
        "scripts, and report formatting. All code, SQLite inspection, 8/8 pytest runs, browser screenshots, and "
        "OWASP ZAP 2.17.0 before/after scans were executed locally on my machine and checked against actual tool "
        "outputs. No real passwords, API keys, or personal data were shared with any AI tool."
    )

    # ==================================================================
    # REFERENCES AND APPENDIX (Excluded from 3000-4500 word target)
    # ==================================================================
    doc.add_page_break()
    _add_heading_1(doc, "References")
    refs = [
        "[1] OWASP Foundation, 'OWASP Top 10:2021 - The Ten Most Critical Web Application Security Risks,' 2021. https://owasp.org/Top10/",
        "[2] OWASP Zed Attack Proxy (ZAP), 'ZAP v2.17.0 Documentation & Quick Scan CLI,' 2025. https://www.zaproxy.org/docs/",
        "[3] NIST Special Publication 800-63B, 'Digital Identity Guidelines: Authentication and Lifecycle Management,' NIST.",
        "[4] M. Jones, J. Bradley, and N. Sakimura, 'RFC 7519: JSON Web Token (JWT),' IETF, May 2015.",
        "[5] Pallets Projects, 'Flask Security Considerations,' 2025. https://flask.palletsprojects.com/",
        "[6] Pydantic Services Inc., 'Pydantic v2 Validation Documentation,' 2025. https://docs.pydantic.dev/",
        "[7] N. Provos and D. Mazieres, 'A Future-Adaptable Password Scheme (bcrypt),' USENIX, 1999.",
    ]
    for r in refs:
        _add_para(doc, r)

    _add_heading_1(doc, "Appendix")
    _add_heading_2(doc, "Appendix A - Local Run and Test Commands")
    _add_code_block(
        doc,
        "PowerShell commands used to start VaultGate, run pytest, and scan with OWASP ZAP",
        """# 1. Start hardened VaultGate locally (http://127.0.0.1:8000)
python -m vaultgate.app.main

# 2. Run the 8-test security suite
python -m pytest -v vaultgate/tests/test_security.py

# 3. Run OWASP ZAP 2.17.0 quick scan locally
java -Xmx1024m -jar zap-2.17.0.jar -cmd -quickurl http://127.0.0.1:8017/login?notice=Welcome -quickout after_zap_report.html -silent -notel""",
    )
    _add_heading_2(doc, "Appendix B - pytest Security Test Output")
    p_log = LOG_DIR / "pytest_security.log"
    if p_log.exists():
        raw_bytes = p_log.read_bytes()
        pytest_log = raw_bytes.decode("utf-16" if raw_bytes.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8", errors="replace")
    else:
        pytest_log = "Run pytest to populate log."
    _add_code_block(doc, "Verbatim pytest output (vaultgate/evidence/logs/pytest_security.log)", pytest_log)

    _add_heading_2(doc, "Appendix C - Evidence Files")
    _add_para(
        doc,
        "All evidence files (16 screenshots in vaultgate/evidence/screenshots/, 4 diagrams in "
        "vaultgate/evidence/diagrams/, raw logs in vaultgate/evidence/logs/, and ZAP HTML reports in "
        "vaultgate/evidence/zap/) are stored locally alongside the application code."
    )

    main_word_count = sum(len(chunk.split()) for chunk in body_text_chunks)
    table_words = 0
    for tbl in doc.tables[1:]:
        tbl_text = " ".join(c.text for row in tbl.rows for c in row.cells)
        if "Code Snippet" in tbl_text[:30] or "PowerShell commands" in tbl_text[:40] or "Verbatim pytest" in tbl_text[:30]:
            continue
        if "pw_hash = bcrypt" in tbl_text or "class RegisterRequest" in tbl_text or "def require_admin" in tbl_text or "python -m vaultgate" in tbl_text or "==== test session" in tbl_text:
            continue
        table_words += len(tbl_text.split())
    total_report_words = main_word_count + table_words
    out_docx = DELIV_DIR / "PBL2_Project_Report.docx"
    doc.save(str(out_docx))
    return out_docx, total_report_words


if __name__ == "__main__":
    path, words = build_report()
    print(f"Generated report: {path} (Main body words excluding cover/references/appendix: {words})")
