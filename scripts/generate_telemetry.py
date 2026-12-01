#!/usr/bin/env python3
"""
GitHub Activity Pulse SVG Generator — Minimalist Editorial Edition
------------------------------------------------------------------
Fetches live engineering activity from the GitHub GraphQL API using only
the Python standard library and renders a single, gallery-grade 1200x148
velocity sparkline & ledger strip (zero KPI boxes, zero progress bars).
"""

from __future__ import annotations

import datetime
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
OUT_PATH = ROOT_DIR / "assets" / "activity-pulse.svg"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    repositories(ownerAffiliations: OWNER, isFork: false, first: 100) {
      totalCount
      nodes {
        isPrivate
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name }
          }
        }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
          }
        }
      }
    }
  }
}
"""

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
    raise RuntimeError("No GitHub token found.")


def fetch_github_telemetry(login: str, token: str) -> dict[str, Any]:
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": login}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{login}-activity-pulse/4.0",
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
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]

    recent_weeks = weeks[-26:] if len(weeks) >= 26 else weeks
    weekly_totals = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in recent_weeks]
    avg_weekly = (sum(weekly_totals) / len(weekly_totals)) if weekly_totals else 0.0
    peak_weekly = max(weekly_totals) if weekly_totals else 0
    peak_idx = weekly_totals.index(peak_weekly) if weekly_totals else 0

    lang_bytes: dict[str, int] = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            if name in EXCLUDED_LANGUAGES:
                continue
            lang_bytes[name] = lang_bytes.get(name, 0) + edge["size"]

    total_bytes = sum(lang_bytes.values()) or 1
    top3 = sorted(lang_bytes.items(), key=lambda kv: -kv[1])[:3]
    top3_str = " / ".join(f"{n} {sz * 100.0 / total_bytes:.0f}%" for n, sz in top3)

    utc_now = datetime.datetime.now(datetime.timezone.utc)
    local_now = utc_now - datetime.timedelta(hours=5)

    return {
        "total_contributions": cal["totalContributions"],
        "total_repos": repos_data["totalCount"],
        "private_repos": sum(1 for r in repos if r.get("isPrivate")),
        "total_bytes": total_bytes,
        "top3_str": top3_str,
        "weekly_totals": weekly_totals,
        "avg_weekly": avg_weekly,
        "peak_weekly": peak_weekly,
        "peak_idx": peak_idx,
        "sync_label": local_now.strftime("%Y-%m-%d %H:%M UTC-5"),
    }


def render_svg(m: dict[str, Any]) -> str:
    weekly = m["weekly_totals"]
    x0, w = 28.0, 1144.0
    y0, h = 48.0, 68.0
    base_y = y0 + h
    max_val = max(max(weekly), 1)
    step_x = w / max(len(weekly) - 1, 1)

    pts = [(x0 + i * step_x, base_y - (v / max_val) * (h - 8.0)) for i, v in enumerate(weekly)]
    line_d = build_smooth_path(pts)
    area_d = f"{line_d}L{pts[-1][0]:.1f},{base_y:.1f}L{pts[0][0]:.1f},{base_y:.1f}Z"

    avg_y = base_y - (m["avg_weekly"] / max_val) * (h - 8.0)
    peak_x, peak_y = pts[m["peak_idx"]]
    peak_lx = min(max(peak_x, x0 + 44.0), x0 + w - 44.0)

    priv_marker = f" ({m['private_repos']} privados)" if m["private_repos"] > 0 else ""

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 148" width="100%" height="100%">
  <defs>
    <linearGradient id="pulseFill" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FAFAFA" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#FAFAFA" stop-opacity="0.0"/>
    </linearGradient>
  </defs>

  <style>
    .mono {{ font-family: 'JetBrains Mono', 'SFMono-Regular', Menlo, Consolas, monospace; }}
  </style>

  <!-- Minimalist Seamless Strip -->
  <rect x="0" y="0" width="1200" height="148" fill="#0A0A0A"/>
  <line x1="0" y1="1" x2="1200" y2="1" stroke="#222222" stroke-width="1"/>
  <line x1="0" y1="147" x2="1200" y2="147" stroke="#222222" stroke-width="1"/>

  <!-- Single Editorial Ledger Header -->
  <rect x="28" y="18" width="5" height="5" fill="#FF4D00"/>
  <text x="41" y="24" class="mono" font-size="10" fill="#737373" letter-spacing="1.0">PULSO EN VIVO · GITHUB GRAPHQL</text>
  <text x="1172" y="24" text-anchor="end" class="mono" font-size="10" fill="#A3A3A3">
    <tspan fill="#FAFAFA" font-weight="600">{m["total_contributions"]:,}</tspan> contribuciones (12M)  ·  <tspan fill="#FAFAFA" font-weight="600">{m["total_repos"]}</tspan> repos{priv_marker}  ·  <tspan fill="#FAFAFA" font-weight="600">{format_bytes(m["total_bytes"])}</tspan> core  ·  {m["top3_str"]}
  </text>

  <!-- Full-Width 26-Week Velocity Sparkline -->
  <line x1="{x0:.0f}" y1="{base_y:.0f}" x2="{x0 + w:.0f}" y2="{base_y:.0f}" stroke="#1E1E1E" stroke-width="1"/>
  <line x1="{x0:.0f}" y1="{avg_y:.1f}" x2="{x0 + w:.0f}" y2="{avg_y:.1f}" stroke="#2E2E2E" stroke-width="1" stroke-dasharray="3 4"/>

  <path d="{area_d}" fill="url(#pulseFill)"/>
  <path d="{line_d}" fill="none" stroke="#FAFAFA" stroke-width="1.4" stroke-linecap="round"/>

  <!-- Single Surgical Accent Peak Marker -->
  <line x1="{peak_x:.1f}" y1="{peak_y:.1f}" x2="{peak_x:.1f}" y2="{base_y:.0f}" stroke="#FF4D00" stroke-width="1" stroke-dasharray="2 2"/>
  <circle cx="{peak_x:.1f}" cy="{peak_y:.1f}" r="3" fill="#FF4D00"/>
  <text x="{peak_lx:.1f}" y="{max(peak_y - 7.0, 42.0):.1f}" text-anchor="middle" class="mono" font-size="8.5" font-weight="600" fill="#FF4D00">PICO {m["peak_weekly"]}/SEM</text>

  <!-- Quiet Editorial Footer -->
  <text x="28" y="135" class="mono" font-size="8.5" fill="#4A4A4A">T-26 SEMANAS</text>
  <text x="600" y="135" text-anchor="middle" class="mono" font-size="8.5" fill="#4A4A4A">MEDIA {m["avg_weekly"]:.1f} OPS/SEM · SYNC {m["sync_label"]}</text>
  <text x="1172" y="135" text-anchor="end" class="mono" font-size="8.5" fill="#737373">HOY</text>
</svg>
'''


def main() -> int:
    in_ci = os.environ.get("GITHUB_ACTIONS", "").lower() == "true"
    has_profile_token = bool(os.environ.get("PROFILE_TOKEN", "").strip())

    if in_ci and not has_profile_token and OUT_PATH.exists():
        existing = OUT_PATH.read_text(encoding="utf-8")
        if "privados)" in existing:
            print("CI notice: PROFILE_TOKEN secret not set. Preserving full-scope activity-pulse.svg.")
            return 0

    token = resolve_token()
    user = fetch_github_telemetry(GITHUB_USER, token)
    metrics = compute_metrics(user)
    svg = render_svg(metrics)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(svg, encoding="utf-8")
    print(f"Generated {OUT_PATH} | 12M: {metrics['total_contributions']} | Core: {format_bytes(metrics['total_bytes'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
