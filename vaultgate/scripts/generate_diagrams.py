"""Generate clean, non-overlapping architecture, auth/RBAC flow, and STRIDE threat model diagrams."""

from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as patches

OUT_DIR = Path(__file__).resolve().parent.parent / "evidence" / "diagrams"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _draw_box(ax, x, y, w, h, title, subtitle="", facecolor="#1e293b", edgecolor="#38bdf8", title_color="#f8fafc"):
    # pad=0 ensures the drawn rectangle strictly matches [x, x+w] x [y, y+h]
    box = patches.FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0,rounding_size=0.018",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=2.0,
    )
    ax.add_patch(box)
    if subtitle:
        ax.text(x + w / 2, y + h * 0.68, title, ha="center", va="center", fontsize=11, fontweight="bold", color=title_color)
        ax.text(x + w / 2, y + h * 0.31, subtitle, ha="center", va="center", fontsize=8.5, color="#cbd5e1", linespacing=1.35)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=11, fontweight="bold", color=title_color)


def _draw_arrow(ax, x1, y1, x2, y2, label="", color="#94a3b8", lx=None, ly=None):
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>,head_width=0.32,head_length=0.5", color=color, lw=1.9, shrinkA=0, shrinkB=0),
    )
    if label:
        mx = lx if lx is not None else (x1 + x2) / 2
        my = ly if ly is not None else (y1 + y2) / 2
        ax.text(
            mx,
            my,
            label,
            ha="center",
            va="center",
            fontsize=8.2,
            fontweight="bold",
            color="#e2e8f0",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#0b1120", edgecolor="#334155", linewidth=0.8),
        )


def create_architecture_diagram() -> Path:
    fig, ax = plt.subplots(figsize=(13.5, 7.2), dpi=200)
    fig.patch.set_facecolor("#0b1120")
    ax.set_facecolor("#0b1120")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.94, "VaultGate Defense-in-Depth Application Architecture", ha="center", va="center",
            fontsize=15.5, fontweight="bold", color="#f8fafc")
    ax.text(0.5, 0.895, "Flask + SQLite + bcrypt (cost 12) + HS256 JWT + RBAC + Sliding-Window Rate Limiter (Local Lab)",
            ha="center", va="center", fontsize=9.8, color="#94a3b8")

    # Column 1: Clients / Scanner (x: 0.02..0.19)
    _draw_box(ax, 0.02, 0.56, 0.17, 0.22, "Browser Client", "HTML/JS + HttpOnly Cookie\nZero Inline Scripts (CSP)", "#172554", "#60a5fa")
    _draw_box(ax, 0.02, 0.16, 0.17, 0.22, "OWASP ZAP 2.17", "Spider + Passive & Active\nBefore vs. After Scans", "#31102f", "#f472b6")

    # Column 2: Perimeter Middleware & Validation (x: 0.27..0.46)
    _draw_box(ax, 0.27, 0.62, 0.19, 0.19, "Security Headers", "CSP, X-Frame-Options: DENY\nnosniff, Cache-Control", "#1e293b", "#10b981")
    _draw_box(ax, 0.27, 0.37, 0.19, 0.19, "Rate Limiter", "Sliding Window: 5 req / 60s\nHTTP 429 + Retry-After", "#1e293b", "#f59e0b")
    _draw_box(ax, 0.27, 0.12, 0.19, 0.19, "Pydantic v2 Schemas", "Regex, Password Strength\nextra='forbid' (No Mass-Assign)", "#1e293b", "#38bdf8")

    # Column 3: AuthN & AuthZ (x: 0.54..0.72)
    _draw_box(ax, 0.54, 0.56, 0.18, 0.22, "AuthN Engine", "bcrypt (rounds=12) Verify\nHS256 JWT + jti Revocation", "#1e293b", "#a78bfa")
    _draw_box(ax, 0.54, 0.16, 0.18, 0.22, "AuthZ / RBAC Guard", "role='user' -> /dashboard\nrole='admin' -> /admin\nIDOR owner_id == uid Check", "#1e293b", "#f87171")

    # Column 4: Data & Telemetry (x: 0.80..0.98)
    _draw_box(ax, 0.80, 0.56, 0.18, 0.22, "SQLite Data Store", "Parameterized Queries (?)\nusers, resources, revoked", "#0f291e", "#34d399")
    _draw_box(ax, 0.80, 0.16, 0.18, 0.22, "Audit Telemetry", "Immutable audit_logs Table\nLOGIN, RBAC_DENIED, IDOR", "#291d0f", "#fbbf24")

    # Clean non-overlapping arrows sitting strictly inside gaps
    _draw_arrow(ax, 0.195, 0.70, 0.265, 0.70, "HTTP/JSON", "#60a5fa", lx=0.23, ly=0.745)
    _draw_arrow(ax, 0.195, 0.27, 0.265, 0.44, "DAST", "#f472b6", lx=0.225, ly=0.38)
    _draw_arrow(ax, 0.365, 0.615, 0.365, 0.565)
    _draw_arrow(ax, 0.365, 0.365, 0.365, 0.315)
    _draw_arrow(ax, 0.465, 0.465, 0.535, 0.65, "Validated", "#38bdf8", lx=0.50, ly=0.585)
    _draw_arrow(ax, 0.63, 0.555, 0.63, 0.385, "Token OK", "#a78bfa", lx=0.63, ly=0.47)
    _draw_arrow(ax, 0.725, 0.67, 0.795, 0.67, "SQL (?)", "#34d399", lx=0.76, ly=0.715)
    _draw_arrow(ax, 0.725, 0.27, 0.795, 0.27, "Log", "#fbbf24", lx=0.76, ly=0.315)

    out = OUT_DIR / "diagram_architecture.png"
    plt.tight_layout()
    plt.savefig(out, facecolor=fig.get_facecolor(), dpi=200)
    plt.close(fig)
    return out


def create_auth_rbac_flow_diagram() -> Path:
    fig, ax = plt.subplots(figsize=(13.5, 5.6), dpi=200)
    fig.patch.set_facecolor("#0b1120")
    ax.set_facecolor("#0b1120")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.91, "Authentication & Role-Based Access Control (RBAC) Flow", ha="center", va="center",
            fontsize=15.5, fontweight="bold", color="#f8fafc")
    ax.text(0.5, 0.84, "User  ->  Login  ->  Authentication  ->  Role Check  ->  Protected Dashboard",
            ha="center", va="center", fontsize=10.5, color="#60a5fa")

    # 4 primary sequential stages with generous 0.045 open gaps
    _draw_box(ax, 0.02, 0.38, 0.145, 0.25, "1. User", "Submits Credentials\n/login or /register", "#172554", "#60a5fa")
    _draw_box(ax, 0.21, 0.38, 0.155, 0.25, "2. Rate Limit &\nValidation", "5 req/60s Window\nPydantic Schema Check", "#1e293b", "#f59e0b")
    _draw_box(ax, 0.41, 0.38, 0.155, 0.25, "3. AuthN Check", "bcrypt.checkpw()\nIssue HS256 JWT Cookie", "#1e293b", "#a78bfa")
    _draw_box(ax, 0.61, 0.38, 0.140, 0.25, "4. Role Check", "Verify JWT + jti\nInspect user.role", "#1e293b", "#38bdf8")

    # 3 outcome boxes on the right (x: 0.825..0.985)
    _draw_box(ax, 0.825, 0.61, 0.16, 0.21, "5a. Admin Console", "role == 'admin'\n200 OK (/admin)", "#0f291e", "#34d399")
    _draw_box(ax, 0.825, 0.35, 0.16, 0.21, "5b. User Dashboard", "role == 'user'\n200 OK (/dashboard)", "#172554", "#60a5fa")
    _draw_box(ax, 0.825, 0.09, 0.16, 0.21, "5c. Denied (403)", "user -> /admin\nAudit Logged + 403", "#3b1116", "#f87171")

    # Clean horizontal arrows between stages 1..4
    _draw_arrow(ax, 0.17, 0.505, 0.205, 0.505)
    _draw_arrow(ax, 0.37, 0.505, 0.405, 0.505)
    _draw_arrow(ax, 0.57, 0.505, 0.605, 0.505)

    # Clean branching arrows from Stage 4 to Outcomes 5a/5b/5c
    _draw_arrow(ax, 0.755, 0.56, 0.82, 0.715, "admin", "#34d399", lx=0.786, ly=0.675)
    _draw_arrow(ax, 0.755, 0.49, 0.82, 0.455, "user", "#60a5fa", lx=0.786, ly=0.505)
    _draw_arrow(ax, 0.755, 0.41, 0.82, 0.195, "user->/admin", "#f87171", lx=0.785, ly=0.275)

    out = OUT_DIR / "diagram_auth_rbac_flow.png"
    plt.tight_layout()
    plt.savefig(out, facecolor=fig.get_facecolor(), dpi=200)
    plt.close(fig)
    return out


def create_stride_chart() -> Path:
    categories = [
        "Spoofing\n(Credential / Token Theft)",
        "Tampering\n(SQLi / Mass Assign / XSS)",
        "Repudiation\n(Untracked Admin Actions)",
        "Info Disclosure\n(Plaintext Passwords / Headers)",
        "Denial of Service\n(Login Brute-Force)",
        "Elevation of Privilege\n(Broken RBAC / IDOR)",
    ]
    pre_scores = [8.5, 9.0, 7.0, 8.0, 7.5, 9.2]
    post_scores = [1.5, 1.0, 1.5, 1.2, 2.0, 1.0]

    fig, ax = plt.subplots(figsize=(11.5, 5.5), dpi=200)
    fig.patch.set_facecolor("#0b1120")
    ax.set_facecolor("#111827")

    y = range(len(categories))
    height = 0.36
    bars1 = ax.barh([i + height / 2 for i in y], pre_scores, height=height, label="Pre-Hardening Residual Risk (0-10)", color="#ef4444", alpha=0.88)
    bars2 = ax.barh([i - height / 2 for i in y], post_scores, height=height, label="Post-Hardening Residual Risk (0-10)", color="#10b981", alpha=0.92)

    ax.set_yticks(list(y))
    ax.set_yticklabels(categories, color="#e2e8f0", fontsize=9.5)
    ax.invert_yaxis()
    ax.set_xlim(0, 10.5)
    ax.set_xlabel("Qualitative Risk Score (Likelihood x Impact, 0-10 Scale)", color="#cbd5e1", fontsize=10)
    ax.set_title("STRIDE Threat Model: Risk Reduction After Security Controls", color="#f8fafc", fontsize=13.5, fontweight="bold", pad=32)
    ax.tick_params(axis="x", colors="#94a3b8")
    ax.grid(axis="x", color="#334155", linestyle="--", alpha=0.5)
    for spine in ax.spines.values():
        spine.set_color("#334155")

    for b in bars1:
        ax.text(b.get_width() + 0.15, b.get_y() + b.get_height() / 2, f"{b.get_width():.1f}", va="center", color="#fca5a5", fontsize=8.5, fontweight="bold")
    for b in bars2:
        ax.text(b.get_width() + 0.15, b.get_y() + b.get_height() / 2, f"{b.get_width():.1f}", va="center", color="#6ee7b7", fontsize=8.5, fontweight="bold")

    ax.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#f8fafc", loc="upper center", bbox_to_anchor=(0.5, 1.09), ncol=2)
    out = OUT_DIR / "diagram_stride_risk.png"
    plt.tight_layout()
    plt.savefig(out, facecolor=fig.get_facecolor(), dpi=200)
    plt.close(fig)
    return out


if __name__ == "__main__":
    for fn in (create_architecture_diagram, create_auth_rbac_flow_diagram, create_stride_chart):
        print("Generated:", fn())
