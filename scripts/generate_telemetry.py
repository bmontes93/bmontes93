#!/usr/bin/env python3
"""
GitHub Live Telemetry SVG Generator — Swiss Editorial Monochrome Edition
------------------------------------------------------------------------
Fetches real-time engineering metrics from the GitHub GraphQL API using only
the Python standard library and renders a Swiss Editorial / Vercel-Linear
monochrome ledger (#0A0A0A, 1px #222222 hairlines, single #FF4D00 accent).
"""

from __future__ import annotations

import datetime
import html
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

GITHUB_USER = os.environ.get("GITHUB_USER", "bmontes93")
ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT_DIR / "assets" / "live-telemetry.svg"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, first: 100) {
      totalCount
      nodes {
        name
        isPrivate
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoryContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            weekday
          }
        }
      }
    }
  }
}
"""

# Exclude pure markup / generated static assets so language telemetry reflects core engineering code
EXCLUDED_LANGUAGES = {
    "HTML",
    "CSS",
    "SCSS",
    "Sass",
    "Less",
    "EJS",
    "Jupyter Notebook",
    "TeX",
    "Rich Text Format",
}

# Strict Swiss Editorial Monochrome Ramp (#FF4D00 only for #1 primary language, then neutral silver-grays)
EDITORIAL_LANG_RAMP = ["#FF4D00", "#FAFAFA", "#A3A3A3", "#737373", "#525252", "#3A3A3A"]

WEEKDAY_LABELS = ["D", "L", "M", "X", "J", "V", "S"]
WEEKDAY_ORDER = [1, 2, 3, 4, 5, 6, 0]  # Mon -> Sun


def crosshair(x: float, y: float, size: float = 5.0, color: str = "#525252") -> str:
    return (
        f'<path d="M{x - size:.1f},{y:.1f}H{x + size:.1f}M{x:.1f},{y - size:.1f}V{y + size:.1f}" '
        f'stroke="{color}" stroke-width="1"/>'
    )


def resolve_token() -> str:
    for var in ("PROFILE_TOKEN", "GITHUB_TOKEN", "GH_TOKEN"):
        val = os.environ.get(var, "").strip()
        if val:
            return val
    try:
        out = subprocess.check_output(["gh", "auth", "token"], stderr=subprocess.DEVNULL)
        token = out.decode("utf-8").strip()
        if token:
            return token
    except Exception:
        pass
    raise RuntimeError(
        "No GitHub token found. Set PROFILE_TOKEN or GITHUB_TOKEN, or authenticate with `gh auth login`."
    )


def fetch_github_telemetry(login: str, token: str) -> dict[str, Any]:
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": login}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{login}-telemetry-engine/3.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub GraphQL HTTP {exc.code}: {detail}") from exc

    if "errors" in body:
        raise RuntimeError(f"GitHub GraphQL errors: {body['errors']}")
    return body["data"]["user"]


def format_bytes(num_bytes: int) -> str:
    if num_bytes >= 1_000_000:
        return f"{num_bytes / 1_000_000:.2f} MB"
    if num_bytes >= 1_000:
        return f"{num_bytes / 1_000:.1f} KB"
    return f"{num_bytes} B"


def build_smooth_path(points: list[tuple[float, float]]) -> str:
    if not points:
        return ""
    if len(points) == 1:
        return f"M{points[0][0]:.1f},{points[0][1]:.1f}"
    cmds = [f"M{points[0][0]:.1f},{points[0][1]:.1f}"]
    for i in range(len(points) - 1):
        x0, y0 = points[i]
        x1, y1 = points[i + 1]
        cx = (x0 + x1) / 2.0
        cmds.append(f"C{cx:.1f},{y0:.1f} {cx:.1f},{y1:.1f} {x1:.1f},{y1:.1f}")
    return "".join(cmds)


def compute_metrics(user: dict[str, Any]) -> dict[str, Any]:
    repos_data = user["repositories"]
    repos = repos_data["nodes"]
    contrib = user["contributionsCollection"]
    cal = contrib["contributionCalendar"]
    weeks = cal["weeks"]

    days = [d for w in weeks for d in w["contributionDays"]]
    total_contributions = cal["totalContributions"]
    total_commits = contrib["totalCommitContributions"] + contrib["restrictedContributionsCount"]
    total_prs = contrib["totalPullRequestContributions"]
    total_issues = contrib["totalIssueContributions"]
    total_repos = repos_data["totalCount"]
    private_repos = sum(1 for r in repos if r.get("isPrivate"))
    total_stars = sum(r.get("stargazerCount", 0) for r in repos)

    active_days = sum(1 for d in days if d["contributionCount"] > 0)
    longest_streak = 0
    curr_streak = 0
    for d in days:
        if d["contributionCount"] > 0:
            curr_streak += 1
            if curr_streak > longest_streak:
                longest_streak = curr_streak
        else:
            curr_streak = 0

    live_streak = 0
    for d in reversed(days):
        if d["contributionCount"] > 0:
            live_streak += 1
        elif live_streak == 0:
            continue
        else:
            break

    recent_weeks = weeks[-26:] if len(weeks) >= 26 else weeks
    weekly_totals = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in recent_weeks]
    avg_weekly = (sum(weekly_totals) / len(weekly_totals)) if weekly_totals else 0.0
    peak_weekly = max(weekly_totals) if weekly_totals else 0
    peak_week_idx = weekly_totals.index(peak_weekly) if weekly_totals else 0

    weekday_counts = {i: 0 for i in range(7)}
    for d in days:
        weekday_counts[d["weekday"]] += d["contributionCount"]
    ordered_weekdays = [(WEEKDAY_LABELS[wd], weekday_counts[wd]) for wd in WEEKDAY_ORDER]

    lang_bytes: dict[str, int] = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            if name in EXCLUDED_LANGUAGES:
                continue
            lang_bytes[name] = lang_bytes.get(name, 0) + edge["size"]

    total_bytes = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda kv: -kv[1])
    top_langs = []
    for idx, (name, size) in enumerate(sorted_langs[:6]):
        top_langs.append(
            {
                "name": name,
                "bytes": size,
                "pct": (size * 100.0) / total_bytes,
                "color": EDITORIAL_LANG_RAMP[min(idx, len(EDITORIAL_LANG_RAMP) - 1)],
            }
        )

    utc_now = datetime.datetime.now(datetime.timezone.utc)
    local_now = utc_now - datetime.timedelta(hours=5)
    sync_label = local_now.strftime("%Y-%m-%d %H:%M UTC-5")

    return {
        "total_contributions": total_contributions,
        "total_commits": total_commits,
        "total_prs": total_prs,
        "total_issues": total_issues,
        "total_repos": total_repos,
        "private_repos": private_repos,
        "total_stars": total_stars,
        "active_days": active_days,
        "longest_streak": longest_streak,
        "live_streak": live_streak,
        "weekly_totals": weekly_totals,
        "avg_weekly": avg_weekly,
        "peak_weekly": peak_weekly,
        "peak_week_idx": peak_week_idx,
        "ordered_weekdays": ordered_weekdays,
        "top_langs": top_langs,
        "total_bytes": total_bytes,
        "sync_label": sync_label,
    }


def render_svg(m: dict[str, Any]) -> str:
    # --- 1. Weekly Velocity Curve (Left Bottom Panel: x=32..486) ---
    weekly = m["weekly_totals"]
    chart_x0, chart_w = 0.0, 444.0
    chart_y0, chart_h = 34.0, 96.0
    baseline_y = chart_y0 + chart_h
    max_val = max(max(weekly), 1)
    step_x = chart_w / max(len(weekly) - 1, 1)

    pts: list[tuple[float, float]] = []
    for idx, val in enumerate(weekly):
        px = chart_x0 + idx * step_x
        py = baseline_y - ((val / max_val) * (chart_h - 10.0))
        pts.append((px, py))

    line_d = build_smooth_path(pts)
    area_d = f"{line_d}L{pts[-1][0]:.1f},{baseline_y:.1f}L{pts[0][0]:.1f},{baseline_y:.1f}Z"

    avg_y = baseline_y - ((m["avg_weekly"] / max_val) * (chart_h - 10.0))
    peak_x, peak_y = pts[m["peak_week_idx"]]
    peak_label_x = min(max(peak_x, 28.0), chart_w - 40.0)

    # --- 2. Weekday Cadence Histogram (Middle Bottom Panel: x=508..700) ---
    wd_max = max((cnt for _, cnt in m["ordered_weekdays"]), default=1) or 1
    cadence_bars = []
    for idx, (lbl, cnt) in enumerate(m["ordered_weekdays"]):
        bx = idx * 28
        bar_h = max(4.0, (cnt / wd_max) * 80.0)
        by = baseline_y - bar_h
        is_peak_day = cnt == wd_max and cnt > 0
        fill = "#FF4D00" if is_peak_day else "#525252"
        txt_fill = "#FAFAFA" if is_peak_day else "#737373"
        cadence_bars.append(
            f'''      <rect x="{bx}" y="{chart_y0 + 16:.0f}" width="16" height="80" fill="#141414"/>
      <rect x="{bx}" y="{by:.1f}" width="16" height="{bar_h:.1f}" fill="{fill}"/>
      <text x="{bx + 8}" y="{baseline_y + 15:.0f}" text-anchor="middle" class="mono" font-size="9" fill="{txt_fill}">{lbl}</text>'''
        )
    cadence_svg = "\n".join(cadence_bars)

    # --- 3. Monochrome Stacked Language Bar & Tabular Breakdown (Right Panel: x=756..1168) ---
    bar_total_w = 412.0
    seg_x = 0.0
    stacked_segments = []
    lang_rows = []
    top_sum_pct = sum(l["pct"] for l in m["top_langs"]) or 100.0

    for idx, lang in enumerate(m["top_langs"]):
        seg_w = (lang["pct"] / top_sum_pct) * bar_total_w
        stacked_segments.append(
            f'        <rect x="{seg_x:.1f}" y="0" width="{max(seg_w - 1.5, 2.0):.1f}" height="6" fill="{lang["color"]}"/>'
        )
        seg_x += seg_w

        col = idx % 2
        row = idx // 2
        rx = col * 212
        ry = 56 + row * 32
        safe_name = html.escape(lang["name"])
        vol_str = format_bytes(lang["bytes"])
        val_color = "#FF4D00" if idx == 0 else "#FAFAFA"
        lang_rows.append(
            f'''      <g transform="translate({rx}, {ry})">
        <rect x="0" y="3" width="6" height="6" fill="{lang["color"]}"/>
        <text x="13" y="10" class="mono" font-size="10.5" font-weight="600" fill="#E5E5E5">{safe_name}</text>
        <text x="196" y="10" text-anchor="end" class="mono" font-size="10.5" font-weight="600" fill="{val_color}">{lang["pct"]:.1f}%</text>
        <line x1="0" y1="18" x2="196" y2="18" stroke="#1C1C1C" stroke-width="1"/>
        <text x="196" y="28" text-anchor="end" class="mono" font-size="8" fill="#525252">{vol_str}</text>
      </g>'''
        )

    stacked_svg = "\n".join(stacked_segments)
    lang_rows_svg = "\n".join(lang_rows)

    scope_note = (
        f"{m['total_repos']} repos ({m['private_repos']} privados)"
        if m["private_repos"] > 0
        else f"{m['total_repos']} repos públicos"
    )

    crosshairs = "".join(
        [
            crosshair(1, 1),
            crosshair(1199, 1),
            crosshair(1, 42),
            crosshair(1199, 42),
            crosshair(1, 134),
            crosshair(300, 134),
            crosshair(600, 134),
            crosshair(900, 134),
            crosshair(1199, 134),
            crosshair(300, 42),
            crosshair(600, 42),
            crosshair(900, 42),
            crosshair(732, 134),
            crosshair(732, 339),
            crosshair(1, 339),
            crosshair(1199, 339),
        ]
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 340" width="100%" height="100%">
  <defs>
    <linearGradient id="monoArea" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FAFAFA" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#FAFAFA" stop-opacity="0.0"/>
    </linearGradient>
  </defs>

  <style>
    .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', Helvetica, Arial, sans-serif; }}
    .mono {{ font-family: 'JetBrains Mono', 'SFMono-Regular', Menlo, Consolas, monospace; }}
  </style>

  <!-- Pure Obsidian Swiss Ledger Canvas -->
  <rect x="1" y="1" width="1198" height="338" fill="#0A0A0A" stroke="#222222" stroke-width="1"/>

  <!-- Structural Hairline Grid -->
  <line x1="1" y1="42" x2="1199" y2="42" stroke="#222222" stroke-width="1"/>
  <line x1="1" y1="134" x2="1199" y2="134" stroke="#222222" stroke-width="1"/>
  <line x1="300" y1="42" x2="300" y2="134" stroke="#222222" stroke-width="1"/>
  <line x1="600" y1="42" x2="600" y2="134" stroke="#222222" stroke-width="1"/>
  <line x1="900" y1="42" x2="900" y2="134" stroke="#222222" stroke-width="1"/>
  <line x1="732" y1="134" x2="732" y2="339" stroke="#222222" stroke-width="1"/>
  {crosshairs}

  <!-- ==================== HEADER STRIP ==================== -->
  <rect x="28" y="18" width="6" height="6" fill="#FF4D00"/>
  <text x="44" y="25" class="mono" font-size="10.5" font-weight="500" fill="#FAFAFA" letter-spacing="1.2">TELEMETRÍA EN VIVO · GITHUB GRAPHQL LEDGER</text>
  <text x="1172" y="25" text-anchor="end" class="mono" font-size="9.5" fill="#737373">SYNC: {m["sync_label"]} · CI AUTO-BUILD</text>

  <!-- ==================== TOP ROW: 4 SWISS EDITORIAL METRIC CELLS ==================== -->
  <g transform="translate(28, 68)">
    <text x="0" y="0" class="mono" font-size="9" fill="#525252" letter-spacing="0.8">CONTRIBUCIONES (12M)</text>
    <text x="0" y="32" class="mono" font-size="26" font-weight="700" fill="#FAFAFA">{m["total_contributions"]:,}</text>
    <text x="0" y="50" class="mono" font-size="9" fill="#737373">{m["total_commits"]:,} commits · {m["total_prs"]} PRs · {m["total_issues"]} issues</text>
  </g>

  <g transform="translate(328, 68)">
    <text x="0" y="0" class="mono" font-size="9" fill="#525252" letter-spacing="0.8">VELOCIDAD SEMANAL (26W)</text>
    <text x="0" y="32" class="mono" font-size="26" font-weight="700" fill="#FAFAFA">{m["avg_weekly"]:.1f}<tspan font-size="12" font-weight="400" fill="#525252"> / sem</tspan></text>
    <text x="0" y="50" class="mono" font-size="9" fill="#737373">Pico máximo: <tspan fill="#FF4D00">{m["peak_weekly"]} ops/sem</tspan></text>
  </g>

  <g transform="translate(628, 68)">
    <text x="0" y="0" class="mono" font-size="9" fill="#525252" letter-spacing="0.8">CONSTANCIA &amp; RACHA</text>
    <text x="0" y="32" class="mono" font-size="26" font-weight="700" fill="#FAFAFA">{m["longest_streak"]}<tspan font-size="12" font-weight="400" fill="#525252"> días máx</tspan></text>
    <text x="0" y="50" class="mono" font-size="9" fill="#737373">{m["active_days"]} días activos · Actual: {m["live_streak"]}d</text>
  </g>

  <g transform="translate(928, 68)">
    <text x="0" y="0" class="mono" font-size="9" fill="#525252" letter-spacing="0.8">CÓDIGO CORE INDEXADO</text>
    <text x="0" y="32" class="mono" font-size="26" font-weight="700" fill="#FAFAFA">{format_bytes(m["total_bytes"])}</text>
    <text x="0" y="50" class="mono" font-size="9" fill="#737373">{scope_note} · {m["total_stars"]} stars</text>
  </g>

  <!-- ==================== BOTTOM LEFT: VELOCITY CURVE + CADENCE ==================== -->
  <g transform="translate(28, 158)">
    <text x="0" y="10" class="mono" font-size="9.5" fill="#737373" letter-spacing="0.8">CURVA DE VELOCIDAD (26 SEMANAS)</text>
    <text x="444" y="10" text-anchor="end" class="mono" font-size="9" fill="#525252">MEDIA {m["avg_weekly"]:.1f}/SEM</text>

    <line x1="0" y1="130" x2="444" y2="130" stroke="#222222" stroke-width="1"/>
    <line x1="0" y1="{avg_y:.1f}" x2="444" y2="{avg_y:.1f}" stroke="#333333" stroke-width="1" stroke-dasharray="3 3"/>

    <path d="{area_d}" fill="url(#monoArea)"/>
    <path d="{line_d}" fill="none" stroke="#FAFAFA" stroke-width="1.6" stroke-linecap="round" stroke-dasharray="900" stroke-dashoffset="0">
      <animate attributeName="stroke-dashoffset" values="900; 0; 0" keyTimes="0; 0.35; 1" calcMode="spline" keySplines="0.16 1 0.3 1; 0 0 1 1" dur="7s" repeatCount="indefinite"/>
    </path>

    <!-- Peak Callout (Single Surgical Accent) -->
    <line x1="{peak_x:.1f}" y1="{peak_y:.1f}" x2="{peak_x:.1f}" y2="130" stroke="#FF4D00" stroke-width="1" stroke-dasharray="2 2"/>
    <circle cx="{peak_x:.1f}" cy="{peak_y:.1f}" r="3.2" fill="#FF4D00"/>
    <text x="{peak_label_x:.1f}" y="{max(peak_y - 8.0, 24.0):.1f}" text-anchor="middle" class="mono" font-size="8.5" font-weight="600" fill="#FF4D00">PICO {m["peak_weekly"]}</text>

    <text x="0" y="148" class="mono" font-size="8.5" fill="#4A4A4A">T-26 SEMANAS</text>
    <text x="444" y="148" text-anchor="end" class="mono" font-size="8.5" fill="#737373">HOY</text>
    <text x="0" y="166" class="mono" font-size="8.5" fill="#4A4A4A">Fuente directa: api.github.com/graphql · Sin widgets externos</text>

    <!-- Weekday Cadence -->
    <g transform="translate(480, 0)">
      <text x="0" y="10" class="mono" font-size="9.5" fill="#737373" letter-spacing="0.8">CADENCIA LUN → DOM</text>
{cadence_svg}
      <text x="0" y="166" class="mono" font-size="8.5" fill="#525252"><tspan fill="#FF4D00">■</tspan> Día pico</text>
    </g>
  </g>

  <!-- ==================== BOTTOM RIGHT: CORE LANGUAGES ==================== -->
  <g transform="translate(760, 158)">
    <text x="0" y="10" class="mono" font-size="9.5" fill="#737373" letter-spacing="0.8">LENGUAJES CORE (BYTES REALES)</text>
    <text x="412" y="10" text-anchor="end" class="mono" font-size="9" fill="#525252">TOP 6</text>

    <!-- Crisp 6px Rectangular Stacked Bar -->
    <g transform="translate(0, 26)">
      <rect x="0" y="0" width="412" height="6" fill="#1C1C1C"/>
{stacked_svg}
    </g>

    <!-- 2x3 Tabular Grid -->
{lang_rows_svg}

    <text x="0" y="166" class="mono" font-size="8.5" fill="#4A4A4A">Excluye markup (HTML/CSS) y forks externos</text>
  </g>
</svg>
'''


def main() -> int:
    in_ci = os.environ.get("GITHUB_ACTIONS", "").lower() == "true"
    has_profile_token = bool(os.environ.get("PROFILE_TOKEN", "").strip())

    if in_ci and not has_profile_token and OUT_PATH.exists():
        existing = OUT_PATH.read_text(encoding="utf-8")
        if "privados)" in existing:
            print(
                "CI notice: PROFILE_TOKEN secret not set. Preserving existing full-scope "
                "(public + private) live-telemetry.svg instead of downgrading to public-only."
            )
            return 0

    token = resolve_token()
    user = fetch_github_telemetry(GITHUB_USER, token)
    metrics = compute_metrics(user)
    svg = render_svg(metrics)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(svg, encoding="utf-8")

    top_str = ", ".join(f"{l['name']} ({l['pct']:.1f}%)" for l in metrics["top_langs"][:4])
    print(
        f"Generated Swiss Editorial {OUT_PATH} | Contributions(12M): {metrics['total_contributions']} | "
        f"Repos: {metrics['total_repos']} ({metrics['private_repos']} private) | "
        f"Core Code: {format_bytes(metrics['total_bytes'])} | Top: {top_str}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
