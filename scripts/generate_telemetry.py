#!/usr/bin/env python3
"""
GitHub Live Telemetry SVG Generator (bmontes93)
-----------------------------------------------
Fetches real-time engineering metrics from the GitHub GraphQL API using only
the Python standard library and renders a high-craft dark-mode telemetry HUD
SVG matching the profile's Obsidian / High-Craft design system.

Usage:
  GITHUB_TOKEN=... python scripts/generate_telemetry.py
"""

from __future__ import annotations

import datetime
import html
import json
import math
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

# Curated high-contrast palette overrides for dark Obsidian background
LANG_COLOR_OVERRIDES = {
    "Python": "#38BDF8",
    "TypeScript": "#818CF8",
    "JavaScript": "#FBBF24",
    "CSS": "#A78BFA",
    "HTML": "#F472B6",
    "PowerShell": "#34D399",
    "Shell": "#10B981",
    "Dockerfile": "#0EA5E9",
    "C++": "#F43F5E",
    "C": "#94A3B8",
    "Rust": "#FB923C",
    "Go": "#22D3EE",
    "SQL": "#E879F9",
    "PLpgSQL": "#C084FC",
}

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

WEEKDAY_LABELS = ["Dom", "Lun", "Mar", "Mié", "Jue", "Vie", "Sáb"]
WEEKDAY_ORDER = [1, 2, 3, 4, 5, 6, 0]  # Mon -> Sun


def resolve_token() -> str:
    for var in ("PROFILE_TOKEN", "GITHUB_TOKEN", "GH_TOKEN"):
        val = os.environ.get(var, "").strip()
        if val:
            return val
    # Local fallback via GitHub CLI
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
            "User-Agent": f"{login}-telemetry-engine/2.0",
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
    """Builds a smooth monotone-like cubic Bezier SVG path through (x, y) points."""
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

    # Flatten daily contributions
    days = [d for w in weeks for d in w["contributionDays"]]
    total_contributions = cal["totalContributions"]
    total_commits = contrib["totalCommitContributions"] + contrib["restrictedContributionsCount"]
    total_prs = contrib["totalPullRequestContributions"]
    total_issues = contrib["totalIssueContributions"]
    total_repos = repos_data["totalCount"]
    private_repos = sum(1 for r in repos if r.get("isPrivate"))
    total_stars = sum(r.get("stargazerCount", 0) for r in repos)

    # Streaks & active days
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

    # Current active streak ending today or yesterday
    live_streak = 0
    for d in reversed(days):
        if d["contributionCount"] > 0:
            live_streak += 1
        elif live_streak == 0:
            # Allow today to still be 0 if user hasn't pushed yet today
            continue
        else:
            break

    # Weekly velocity (last 26 weeks)
    recent_weeks = weeks[-26:] if len(weeks) >= 26 else weeks
    weekly_totals = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in recent_weeks]
    avg_weekly = (sum(weekly_totals) / len(weekly_totals)) if weekly_totals else 0.0
    peak_weekly = max(weekly_totals) if weekly_totals else 0
    peak_week_idx = weekly_totals.index(peak_weekly) if weekly_totals else 0

    # Weekday cadence (Mon..Sun)
    weekday_counts = {i: 0 for i in range(7)}
    for d in days:
        weekday_counts[d["weekday"]] += d["contributionCount"]
    ordered_weekdays = [(WEEKDAY_LABELS[wd], weekday_counts[wd]) for wd in WEEKDAY_ORDER]

    # Languages aggregation across owned non-fork repos (core programming languages)
    lang_bytes: dict[str, int] = {}
    lang_colors: dict[str, str] = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            if name in EXCLUDED_LANGUAGES:
                continue
            size = edge["size"]
            lang_bytes[name] = lang_bytes.get(name, 0) + size
            if name not in lang_colors:
                lang_colors[name] = LANG_COLOR_OVERRIDES.get(
                    name, edge["node"].get("color") or "#94A3B8"
                )

    total_bytes = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda kv: -kv[1])
    top_langs = []
    for name, size in sorted_langs[:6]:
        top_langs.append(
            {
                "name": name,
                "bytes": size,
                "pct": (size * 100.0) / total_bytes,
                "color": lang_colors[name],
            }
        )

    # Timestamp in UTC-5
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
    # --- 1. Weekly Velocity Sparkline Coordinates (inside left panel: x=16..420, y=38..134) ---
    weekly = m["weekly_totals"]
    chart_x0, chart_w = 16.0, 412.0
    chart_y0, chart_h = 38.0, 92.0  # y=38 (top) to y=130 (baseline)
    baseline_y = chart_y0 + chart_h
    max_val = max(max(weekly), 1)
    step_x = chart_w / max(len(weekly) - 1, 1)

    pts: list[tuple[float, float]] = []
    for idx, val in enumerate(weekly):
        px = chart_x0 + idx * step_x
        norm = val / max_val
        py = baseline_y - (norm * (chart_h - 10.0))
        pts.append((px, py))

    line_d = build_smooth_path(pts)
    area_d = f"{line_d}L{pts[-1][0]:.1f},{baseline_y:.1f}L{pts[0][0]:.1f},{baseline_y:.1f}Z"

    avg_y = baseline_y - ((m["avg_weekly"] / max_val) * (chart_h - 10.0))
    peak_x, peak_y = pts[m["peak_week_idx"]]
    peak_label_x = min(max(peak_x - 36.0, chart_x0), chart_x0 + chart_w - 76.0)

    # --- 2. Weekday Cadence Histogram (right sub-section of left panel: x=452..648) ---
    wd_max = max((cnt for _, cnt in m["ordered_weekdays"]), default=1) or 1
    cadence_bars = []
    for idx, (lbl, cnt) in enumerate(m["ordered_weekdays"]):
        bx = 458 + idx * 27
        bar_h = max(6.0, (cnt / wd_max) * 76.0)
        by = baseline_y - bar_h
        is_peak_day = cnt == wd_max and cnt > 0
        fill = "#10B981" if is_peak_day else "#38BDF8"
        fill_op = "0.95" if is_peak_day else "0.62"
        delay = f"{0.06 * idx:.2f}s"
        cadence_bars.append(
            f'''      <rect x="{bx}" y="{chart_y0 + 14:.0f}" width="16" height="78" rx="3" fill="#0B111E"/>
      <rect x="{bx}" y="{by:.1f}" width="16" height="{bar_h:.1f}" rx="3" fill="{fill}" fill-opacity="{fill_op}">
        <animate attributeName="height" from="0" to="{bar_h:.1f}" dur="0.9s" begin="{delay}" fill="freeze" calcMode="spline" keySplines="0.16 1 0.3 1"/>
        <animate attributeName="y" from="{baseline_y:.1f}" to="{by:.1f}" dur="0.9s" begin="{delay}" fill="freeze" calcMode="spline" keySplines="0.16 1 0.3 1"/>
      </rect>
      <text x="{bx + 8}" y="{baseline_y + 15:.0f}" text-anchor="middle" class="font-mono" font-size="8.5" fill="#94A3B8">{lbl}</text>'''
        )
    cadence_svg = "\n".join(cadence_bars)

    # --- 3. Stacked Language Bar & Tabular Breakdown (Right Panel: width 456) ---
    bar_total_w = 420.0
    seg_x = 0.0
    stacked_segments = []
    lang_rows = []
    top_sum_pct = sum(l["pct"] for l in m["top_langs"]) or 100.0

    for idx, lang in enumerate(m["top_langs"]):
        seg_w = (lang["pct"] / top_sum_pct) * bar_total_w
        stacked_segments.append(
            f'        <rect x="{seg_x:.1f}" y="0" width="{max(seg_w - 1.5, 2.0):.1f}" height="10" fill="{lang["color"]}"/>'
        )
        seg_x += seg_w

        col = idx % 2
        row = idx // 2
        rx = 18 + col * 214
        ry = 68 + row * 32
        micro_w = max(8.0, (lang["pct"] / 100.0) * 184.0)
        safe_name = html.escape(lang["name"])
        vol_str = format_bytes(lang["bytes"])
        lang_rows.append(
            f'''      <g transform="translate({rx}, {ry})">
        <rect x="0" y="2" width="8" height="8" rx="2" fill="{lang["color"]}"/>
        <text x="14" y="10" class="font-mono" font-size="10.5" font-weight="700" fill="#F8FAFC">{safe_name}</text>
        <text x="190" y="10" text-anchor="end" class="font-mono" font-size="10.5" font-weight="700" fill="{lang["color"]}">{lang["pct"]:.1f}%</text>
        <rect x="0" y="17" width="190" height="3.5" rx="1.75" fill="#1E293B"/>
        <rect x="0" y="17" width="{micro_w:.1f}" height="3.5" rx="1.75" fill="{lang["color"]}"/>
        <text x="190" y="28" text-anchor="end" class="font-mono" font-size="8" fill="#64748B">{vol_str}</text>
      </g>'''
        )

    stacked_svg = "\n".join(stacked_segments)
    lang_rows_svg = "\n".join(lang_rows)

    scope_note = (
        f"{m['total_repos']} repos ({m['private_repos']} privados)"
        if m["private_repos"] > 0
        else f"{m['total_repos']} repos públicos"
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 356" width="100%" height="100%">
  <defs>
    <linearGradient id="telBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#06090F"/>
      <stop offset="55%" stop-color="#0A0F1A"/>
      <stop offset="100%" stop-color="#070B12"/>
    </linearGradient>

    <linearGradient id="cardGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#111827" stop-opacity="0.92"/>
      <stop offset="100%" stop-color="#090D16" stop-opacity="0.98"/>
    </linearGradient>

    <linearGradient id="velAreaGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#38BDF8" stop-opacity="0.01"/>
    </linearGradient>

    <linearGradient id="telTopGlow" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#10B981" stop-opacity="0.9"/>
      <stop offset="50%" stop-color="#38BDF8" stop-opacity="0.7"/>
      <stop offset="100%" stop-color="#818CF8" stop-opacity="0"/>
    </linearGradient>

    <pattern id="telGrid" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#1E293B" stroke-width="0.5" stroke-opacity="0.36"/>
    </pattern>

    <clipPath id="langBarClip">
      <rect x="0" y="0" width="420" height="10" rx="5">
        <animate attributeName="width" from="0" to="420" dur="1.1s" fill="freeze" calcMode="spline" keySplines="0.16 1 0.3 1"/>
      </rect>
    </clipPath>
  </defs>

  <style>
    .font-sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Roboto, Helvetica, sans-serif; }}
    .font-mono {{ font-family: 'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Consolas, monospace; }}
  </style>

  <!-- Main Canvas -->
  <rect width="1200" height="356" rx="12" fill="url(#telBg)" stroke="#1E293B" stroke-width="1.5"/>
  <rect width="1200" height="356" rx="12" fill="url(#telGrid)"/>
  <rect x="32" y="1" width="520" height="2" fill="url(#telTopGlow)"/>

  <!-- ==================== HEADER BAR ==================== -->
  <circle cx="42" cy="27" r="4.5" fill="#10B981">
    <animate attributeName="r" values="3.5;6;3.5" dur="2.2s" repeatCount="indefinite"/>
    <animate attributeName="opacity" values="1;0.3;1" dur="2.2s" repeatCount="indefinite"/>
  </circle>
  <circle cx="42" cy="27" r="3" fill="#10B981"/>
  <text x="56" y="31" class="font-mono" font-size="11" font-weight="700" fill="#F8FAFC" letter-spacing="1.0">TELEMETRÍA DE INGENIERÍA EN VIVO · GITHUB GRAPHQL ENGINE</text>
  <text x="1168" y="31" text-anchor="end" class="font-mono" font-size="10" font-weight="600" fill="#38BDF8">SYNC: {m["sync_label"]} · CI AUTO-BUILD</text>
  <line x1="32" y1="44" x2="1168" y2="44" stroke="#1E293B" stroke-width="1"/>

  <!-- ==================== TOP ROW: 4 REAL-TIME KPI CARDS ==================== -->
  <!-- KPI 1: Total Contributions 12M -->
  <g transform="translate(32, 58)">
    <rect width="272" height="78" rx="10" fill="url(#cardGrad)" stroke="#1E293B" stroke-width="1"/>
    <rect x="16" y="0" width="72" height="2" fill="#38BDF8"/>
    <text x="16" y="22" class="font-mono" font-size="9.5" font-weight="700" fill="#94A3B8" letter-spacing="0.6">CONTRIBUCIONES (12M)</text>
    <text x="16" y="52" class="font-mono" font-size="25" font-weight="800" fill="#F8FAFC">{m["total_contributions"]:,}</text>
    <text x="16" y="68" class="font-mono" font-size="9.2" fill="#38BDF8">{m["total_commits"]:,} commits · {m["total_prs"]} PRs · {m["total_issues"]} issues</text>
  </g>

  <!-- KPI 2: Weekly Velocity -->
  <g transform="translate(320, 58)">
    <rect width="272" height="78" rx="10" fill="url(#cardGrad)" stroke="#1E293B" stroke-width="1"/>
    <rect x="16" y="0" width="72" height="2" fill="#10B981"/>
    <text x="16" y="22" class="font-mono" font-size="9.5" font-weight="700" fill="#94A3B8" letter-spacing="0.6">VELOCIDAD SEMANAL (26W)</text>
    <text x="16" y="52" class="font-mono" font-size="25" font-weight="800" fill="#34D399">{m["avg_weekly"]:.1f} <tspan font-size="12" font-weight="600" fill="#64748B">/ sem</tspan></text>
    <text x="16" y="68" class="font-mono" font-size="9.2" fill="#94A3B8">Pico máximo registrado: <tspan fill="#F8FAFC" font-weight="700">{m["peak_weekly"]} ops/sem</tspan></text>
  </g>

  <!-- KPI 3: Streak & Consistency -->
  <g transform="translate(608, 58)">
    <rect width="272" height="78" rx="10" fill="url(#cardGrad)" stroke="#1E293B" stroke-width="1"/>
    <rect x="16" y="0" width="72" height="2" fill="#818CF8"/>
    <text x="16" y="22" class="font-mono" font-size="9.5" font-weight="700" fill="#94A3B8" letter-spacing="0.6">CONSTANCIA &amp; RACHA</text>
    <text x="16" y="52" class="font-mono" font-size="25" font-weight="800" fill="#818CF8">{m["longest_streak"]} <tspan font-size="12" font-weight="600" fill="#64748B">días máx</tspan></text>
    <text x="16" y="68" class="font-mono" font-size="9.2" fill="#94A3B8">{m["active_days"]} días activos · Racha actual: <tspan fill="#34D399" font-weight="700">{m["live_streak"]}d</tspan></text>
  </g>

  <!-- KPI 4: Codebase & Repos -->
  <g transform="translate(896, 58)">
    <rect width="272" height="78" rx="10" fill="url(#cardGrad)" stroke="#1E293B" stroke-width="1"/>
    <rect x="16" y="0" width="72" height="2" fill="#F59E0B"/>
    <text x="16" y="22" class="font-mono" font-size="9.5" font-weight="700" fill="#94A3B8" letter-spacing="0.6">BASE DE CÓDIGO INDEXADA</text>
    <text x="16" y="52" class="font-mono" font-size="25" font-weight="800" fill="#FBBF24">{format_bytes(m["total_bytes"])}</text>
    <text x="16" y="68" class="font-mono" font-size="9.2" fill="#94A3B8">{scope_note} · {m["total_stars"]} stars</text>
  </g>

  <!-- ==================== BOTTOM LEFT: VELOCITY CURVE + WEEKDAY CADENCE ==================== -->
  <g transform="translate(32, 152)">
    <rect width="664" height="184" rx="10" fill="url(#cardGrad)" stroke="#1E293B" stroke-width="1"/>
    <text x="16" y="22" class="font-mono" font-size="10" font-weight="700" fill="#E2E8F0">CURVA DE VELOCIDAD (26 SEMANAS)</text>
    <text x="428" y="22" text-anchor="end" class="font-mono" font-size="9" fill="#64748B">MEDIA: {m["avg_weekly"]:.1f} / SEM</text>

    <!-- Chart Frame -->
    <line x1="16" y1="130" x2="428" y2="130" stroke="#1E293B" stroke-width="1"/>
    <line x1="16" y1="{avg_y:.1f}" x2="428" y2="{avg_y:.1f}" stroke="#64748B" stroke-width="1" stroke-dasharray="3 3"/>

    <!-- Area Fill -->
    <path d="{area_d}" fill="url(#velAreaGrad)"/>

    <!-- Velocity Spline Curve -->
    <path d="{line_d}" fill="none" stroke="#38BDF8" stroke-width="2.2" stroke-linecap="round" stroke-dasharray="900" stroke-dashoffset="0">
      <animate attributeName="stroke-dashoffset" values="900; 0; 0" keyTimes="0; 0.35; 1" calcMode="spline" keySplines="0.16 1 0.3 1; 0 0 1 1" dur="6.5s" repeatCount="indefinite"/>
    </path>

    <!-- Peak Callout Marker -->
    <line x1="{peak_x:.1f}" y1="{peak_y:.1f}" x2="{peak_x:.1f}" y2="130" stroke="#10B981" stroke-width="1" stroke-dasharray="2 2"/>
    <circle cx="{peak_x:.1f}" cy="{peak_y:.1f}" r="5.5" fill="#10B981" fill-opacity="0.28"/>
    <circle cx="{peak_x:.1f}" cy="{peak_y:.1f}" r="2.8" fill="#34D399"/>
    <rect x="{peak_label_x:.1f}" y="{max(peak_y - 22.0, 28.0):.1f}" width="74" height="16" rx="4" fill="#064E3B" stroke="#10B981" stroke-width="0.8"/>
    <text x="{peak_label_x + 37.0:.1f}" y="{max(peak_y - 11.0, 39.0):.1f}" text-anchor="middle" class="font-mono" font-size="8.5" font-weight="700" fill="#34D399">PICO: {m["peak_weekly"]}</text>

    <text x="16" y="150" class="font-mono" font-size="8.5" fill="#64748B">T-26 SEMANAS</text>
    <text x="428" y="150" text-anchor="end" class="font-mono" font-size="8.5" fill="#38BDF8">ACTUAL (HOY)</text>
    <text x="16" y="170" class="font-mono" font-size="9" fill="#64748B">Fuente directa: api.github.com/graphql · Cero servicios de terceros</text>

    <!-- Vertical Divider -->
    <line x1="444" y1="16" x2="444" y2="168" stroke="#1E293B" stroke-width="1"/>

    <!-- Weekday Cadence Mini Histogram -->
    <text x="458" y="22" class="font-mono" font-size="10" font-weight="700" fill="#E2E8F0">CADENCIA SEMANAL</text>
    <text x="458" y="36" class="font-mono" font-size="8.5" fill="#64748B">Distribución Lun → Dom</text>
{cadence_svg}
    <text x="458" y="170" class="font-mono" font-size="8.5" fill="#10B981">● Día de mayor intensidad</text>
  </g>

  <!-- ==================== BOTTOM RIGHT: REAL LANGUAGE TELEMETRY ==================== -->
  <g transform="translate(712, 152)">
    <rect width="456" height="184" rx="10" fill="url(#cardGrad)" stroke="#1E293B" stroke-width="1"/>
    <text x="18" y="22" class="font-mono" font-size="10" font-weight="700" fill="#E2E8F0">LENGUAJES DE PROGRAMACIÓN CORE (BYTES)</text>
    <text x="438" y="22" text-anchor="end" class="font-mono" font-size="9" fill="#64748B">TOP 6 REPOS PROPIOS</text>

    <!-- Unified Stacked Bar -->
    <g transform="translate(18, 36)">
      <rect x="0" y="0" width="420" height="10" rx="5" fill="#1E293B"/>
      <g clip-path="url(#langBarClip)">
{stacked_svg}
      </g>
    </g>

    <!-- 2x3 Tabular Language Grid -->
{lang_rows_svg}

    <text x="18" y="170" class="font-mono" font-size="8.8" fill="#64748B">Cálculo exacto en bytes · Excluye markup (HTML/CSS) y forks</text>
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
        f"Generated {OUT_PATH} | Contributions(12M): {metrics['total_contributions']} | "
        f"Repos: {metrics['total_repos']} ({metrics['private_repos']} private) | "
        f"Core Code: {format_bytes(metrics['total_bytes'])} | Top: {top_str}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
