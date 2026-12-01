#!/usr/bin/env python3
"""
Swiss Editorial / Monochrome SVG Generator (bmontes93)
------------------------------------------------------
Generates high-craft, zero-cliche architectural SVGs inspired by Vercel,
Linear, and Swiss technical monographs:
  - True neutral obsidian canvas (#0A0A0A)
  - 1px structural hairlines (#222222) with '+' registration crosshairs
  - Stark monochrome ink hierarchy (#FAFAFA / #888888 / #4A4A4A)
  - Single surgical Signal Vermilion accent (#FF4D00, <5% surface area)
  - Real 3D perspective projections & stochastic math (zero hand-coded polygons)
"""

from __future__ import annotations

import math
import random
from pathlib import Path

random.seed(42)

ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT_DIR / "assets"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def rot_xyz(x: float, y: float, z: float, ax: float, ay: float, az: float) -> tuple[float, float, float]:
    ca, sa = math.cos(ax), math.sin(ax)
    y, z = y * ca - z * sa, y * sa + z * ca
    cb, sb = math.cos(ay), math.sin(ay)
    x, z = x * cb + z * sb, -x * sb + z * cb
    cc, sc = math.cos(az), math.sin(az)
    x, y = x * cc - y * sc, x * sc + y * cc
    return x, y, z


def project(x: float, y: float, z: float, cx: float, cy: float, fov: float = 260.0, dist: float = 4.2) -> tuple[float, float]:
    scale = fov / (dist - z)
    return cx + x * scale, cy + y * scale


def crosshair(x: float, y: float, size: float = 5.0, color: str = "#525252") -> str:
    return (
        f'<path d="M{x - size:.1f},{y:.1f}H{x + size:.1f}M{x:.1f},{y - size:.1f}V{y + size:.1f}" '
        f'stroke="{color}" stroke-width="1"/>'
    )


def generate_face_topology():
    """Parametric 3D anatomical face & cranium wireframe topology (99 vertices)."""
    verts = []
    edges = []
    u_steps = 9
    v_steps = 11
    grid_idx = {}

    for iv in range(v_steps):
        v = -1.05 + (2.1 * iv / (v_steps - 1))
        if v < 0.2:
            width = 0.88 * math.sqrt(max(0.15, 1.0 - (v / 1.25) ** 2))
        else:
            t = (v - 0.2) / 0.85
            width = 0.86 * (1.0 - 0.58 * (t ** 1.35))

        for iu in range(u_steps):
            u_norm = -1.0 + (2.0 * iu / (u_steps - 1))
            angle = u_norm * (math.pi * 0.42)
            x = width * math.sin(angle)
            z_base = 0.72 * width * math.cos(angle)

            eye_dist = math.hypot(abs(u_norm) - 0.42, (v + 0.18) * 1.4)
            eye_indent = -0.16 * math.exp(-(eye_dist ** 2) / 0.045)

            if -0.25 <= v <= 0.32:
                nose_v = (v + 0.22) / 0.50
                nose_protrude = (
                    0.26
                    * math.exp(-((u_norm / 0.18) ** 2))
                    * math.sin(max(0.0, min(1.0, nose_v)) * math.pi * 0.85)
                )
            else:
                nose_protrude = 0.0

            brow = 0.08 * math.exp(-(((v + 0.35) / 0.12) ** 2)) * math.exp(-((u_norm / 0.75) ** 2))
            lips = 0.11 * math.exp(-(((v - 0.52) / 0.11) ** 2)) * math.exp(-((u_norm / 0.38) ** 2))
            chin = 0.09 * math.exp(-(((v - 0.92) / 0.16) ** 2)) * math.exp(-((u_norm / 0.28) ** 2))

            z = z_base + eye_indent + nose_protrude + brow + lips + chin - 0.2
            y = v * 0.98

            idx = len(verts)
            verts.append((x, y, z))
            grid_idx[(iu, iv)] = idx

    for iv in range(v_steps):
        for iu in range(u_steps):
            if iu + 1 < u_steps:
                edges.append((grid_idx[(iu, iv)], grid_idx[(iu + 1, iv)]))
            if iv + 1 < v_steps:
                edges.append((grid_idx[(iu, iv)], grid_idx[(iu, iv + 1)]))
            if iu + 1 < u_steps and iv + 1 < v_steps:
                if iu < u_steps // 2:
                    edges.append((grid_idx[(iu, iv)], grid_idx[(iu + 1, iv + 1)]))
                else:
                    edges.append((grid_idx[(iu + 1, iv)], grid_idx[(iu, iv + 1)]))

    leye_pts = [(-0.48, -0.18, 0.38), (-0.34, -0.24, 0.42), (-0.18, -0.18, 0.40), (-0.34, -0.12, 0.41)]
    reye_pts = [(0.18, -0.18, 0.40), (0.34, -0.24, 0.42), (0.48, -0.18, 0.38), (0.34, -0.12, 0.41)]
    mouth_pts = [
        (-0.30, 0.52, 0.46), (-0.14, 0.45, 0.54), (0.0, 0.47, 0.56), (0.14, 0.45, 0.54),
        (0.30, 0.52, 0.46), (0.15, 0.61, 0.52), (0.0, 0.63, 0.54), (-0.15, 0.61, 0.52),
    ]
    return verts, edges, grid_idx, leye_pts, reye_pts, mouth_pts


# ==============================================================================
# 1. HERO-BANNER.SVG — Swiss Editorial Monochrome Header + 3D Depth-Cued Mesh
# ==============================================================================
def build_hero_banner() -> None:
    verts, edges, grid_idx, leye_pts, reye_pts, mouth_pts = generate_face_topology()

    num_frames = 36
    cx, cy = 190.0, 146.0
    fov = 290.0
    dist = 4.1

    back_mesh_frames = []
    front_mesh_frames = []
    semantic_frames = []
    focal_pt_frames = []

    focal_idx = grid_idx[(4, 5)]  # nose tip landmark

    for f in range(num_frames + 1):
        t = f / num_frames
        ay = 0.46 * math.sin(2 * math.pi * t)
        ax = 0.14 * math.sin(4 * math.pi * t) - 0.05
        az = 0.04 * math.cos(2 * math.pi * t)

        rot_v = [rot_xyz(x, y, z, ax, ay, az) for (x, y, z) in verts]
        proj_v = [project(x, y, z, cx, cy, fov, dist) for (x, y, z) in rot_v]

        # Depth-cued split: edges further back in Z render dimmer, foreground renders crisp white
        b_cmds = []
        f_cmds = []
        for i1, i2 in edges:
            z_avg = 0.5 * (rot_v[i1][2] + rot_v[i2][2])
            x1, y1 = proj_v[i1]
            x2, y2 = proj_v[i2]
            seg = f"M{x1:.1f},{y1:.1f}L{x2:.1f},{y2:.1f}"
            if z_avg >= 0.16:
                f_cmds.append(seg)
            else:
                b_cmds.append(seg)
        back_mesh_frames.append("".join(b_cmds) if b_cmds else "M0,0")
        front_mesh_frames.append("".join(f_cmds) if f_cmds else "M0,0")

        scmds = []
        for loop in (leye_pts, reye_pts, mouth_pts):
            ploop = [project(*rot_xyz(x, y, z, ax, ay, az), cx, cy, fov, dist) for (x, y, z) in loop]
            scmds.append("M" + "L".join(f"{px:.1f},{py:.1f}" for px, py in ploop) + "Z")
        semantic_frames.append("".join(scmds))

        fx, fy = proj_v[focal_idx]
        focal_pt_frames.append(f"M{fx - 5:.1f},{fy:.1f}H{fx + 5:.1f}M{fx:.1f},{fy - 5:.1f}V{fy + 5:.1f}")

    # Normalize frame counts for SMIL morphing by keeping uniform topology in one layer
    # Note: SMIL <animate attributeName="d"> requires identical command counts per frame!
    # So we use full edges in one clean path and separate foreground semantic + nose ridge paths.
    full_mesh_frames = []
    ridge_frames = []
    for f in range(num_frames + 1):
        t = f / num_frames
        ay = 0.46 * math.sin(2 * math.pi * t)
        ax = 0.14 * math.sin(4 * math.pi * t) - 0.05
        az = 0.04 * math.cos(2 * math.pi * t)
        proj_v = [project(*rot_xyz(x, y, z, ax, ay, az), cx, cy, fov, dist) for (x, y, z) in verts]

        cmds = [f"M{proj_v[i1][0]:.1f},{proj_v[i1][1]:.1f}L{proj_v[i2][0]:.1f},{proj_v[i2][1]:.1f}" for i1, i2 in edges]
        full_mesh_frames.append("".join(cmds))

        rcmds = []
        for iv_n in range(1, 9):
            p1 = proj_v[grid_idx[(4, iv_n)]]
            p2 = proj_v[grid_idx[(4, iv_n + 1)]]
            rcmds.append(f"M{p1[0]:.1f},{p1[1]:.1f}L{p2[0]:.1f},{p2[1]:.1f}")
        ridge_frames.append("".join(rcmds))

    mesh_vals = ";".join(full_mesh_frames)
    ridge_vals = ";".join(ridge_frames)
    sem_vals = ";".join(semantic_frames)
    focal_vals = ";".join(focal_pt_frames)

    crosshairs = "".join(
        [
            crosshair(1, 1),
            crosshair(1199, 1),
            crosshair(1, 319),
            crosshair(1199, 319),
            crosshair(820, 1),
            crosshair(820, 319),
            crosshair(820, 256),
            crosshair(1, 256),
            crosshair(1199, 256),
            crosshair(274, 256),
            crosshair(548, 256),
        ]
    )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 320" width="100%" height="100%">
  <defs>
    <pattern id="swissDots" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="1" cy="1" r="0.65" fill="#262626"/>
    </pattern>
    <clipPath id="meshViewport">
      <rect x="0" y="0" width="378" height="254"/>
    </clipPath>
  </defs>

  <style>
    .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', Helvetica, Arial, sans-serif; }}
    .mono {{ font-family: 'JetBrains Mono', 'SFMono-Regular', Menlo, Consolas, monospace; }}
  </style>

  <!-- Pure Obsidian Architectural Frame -->
  <rect x="1" y="1" width="1198" height="318" fill="#0A0A0A" stroke="#222222" stroke-width="1"/>
  <rect x="820" y="1" width="379" height="255" fill="url(#swissDots)"/>

  <!-- Structural 1px Hairline Grid -->
  <line x1="820" y1="1" x2="820" y2="319" stroke="#222222" stroke-width="1"/>
  <line x1="1" y1="256" x2="1199" y2="256" stroke="#222222" stroke-width="1"/>
  <line x1="274" y1="256" x2="274" y2="319" stroke="#222222" stroke-width="1"/>
  <line x1="548" y1="256" x2="548" y2="319" stroke="#222222" stroke-width="1"/>
  {crosshairs}

  <!-- ==================== LEFT EDITORIAL MASTHEAD ==================== -->
  <g transform="translate(48, 46)">
    <!-- Minimalist Index & Signal Dot -->
    <rect x="0" y="-9" width="6" height="6" fill="#FF4D00"/>
    <text x="16" y="-2" class="mono" font-size="10.5" font-weight="500" fill="#888888" letter-spacing="1.4">00 / DOSSIER DE INGENIERÍA · UTC-5</text>

    <!-- Primary Editorial Typography -->
    <text x="0" y="66" class="sans" font-size="52" font-weight="700" fill="#FAFAFA" letter-spacing="-2.0">Bryan Montes</text>
    <text x="348" y="66" class="mono" font-size="18" font-weight="400" fill="#525252" letter-spacing="-0.3">@bmontes93</text>

    <text x="0" y="106" class="sans" font-size="17" font-weight="400" fill="#A3A3A3" letter-spacing="-0.2">
      Senior Full Stack &amp; Systems Engineer. Diseño motores de inferencia IA,
    </text>
    <text x="0" y="130" class="sans" font-size="17" font-weight="400" fill="#A3A3A3" letter-spacing="-0.2">
      pipelines cuantitativos ML y arquitecturas distribuidas de baja latencia.
    </text>

    <!-- Clean Inline Focus Areas (No Puffy Pills) -->
    <text x="0" y="176" class="mono" font-size="11" fill="#525252" letter-spacing="0.4">
      <tspan fill="#FAFAFA">ONNX / CUDA FP16</tspan>  ·  <tspan fill="#FAFAFA">XGBoost / LightGBM</tspan>  ·  <tspan fill="#FAFAFA">Monte Carlo CSPRNG</tspan>  ·  <tspan fill="#FAFAFA">Next.js 15 &amp; WebGL</tspan>
    </text>
  </g>

  <!-- ==================== BOTTOM METRIC STRIP (SWISS TABLE) ==================== -->
  <g transform="translate(48, 282)">
    <text x="0" y="0" class="mono" font-size="9.5" fill="#525252" letter-spacing="0.9">INFERENCIA CUDA FP16</text>
    <text x="0" y="21" class="mono" font-size="15" font-weight="600" fill="#FAFAFA">11.42 ms <tspan font-size="10.5" font-weight="400" fill="#737373">/ frame (87.5 FPS)</tspan></text>
  </g>

  <g transform="translate(302, 282)">
    <text x="0" y="0" class="mono" font-size="9.5" fill="#525252" letter-spacing="0.9">MOTOR ESTOCÁSTICO</text>
    <text x="0" y="21" class="mono" font-size="15" font-weight="600" fill="#FAFAFA">1.42M <tspan font-size="10.5" font-weight="400" fill="#737373">giros / seg (GLI-19)</tspan></text>
  </g>

  <g transform="translate(576, 282)">
    <text x="0" y="0" class="mono" font-size="9.5" fill="#525252" letter-spacing="0.9">WEBGL &amp; CORE VITALS</text>
    <text x="0" y="21" class="mono" font-size="15" font-weight="600" fill="#FAFAFA">98 / 100 <tspan font-size="10.5" font-weight="400" fill="#737373">Lighthouse · 60 FPS</tspan></text>
  </g>

  <g transform="translate(844, 282)">
    <text x="0" y="0" class="mono" font-size="9.5" fill="#525252" letter-spacing="0.9">PROYECCIÓN 3D EN VIVO</text>
    <text x="0" y="21" class="mono" font-size="12" font-weight="500" fill="#A3A3A3">FIG. 01 — <tspan fill="#FAFAFA">99-VTX PERSPECTIVE MESH</tspan></text>
  </g>

  <!-- ==================== RIGHT PANEL: STARK MONOCHROME 3D MESH ==================== -->
  <g transform="translate(821, 1)" clip-path="url(#meshViewport)">
    <!-- Subtle Axis Reference Lines -->
    <line x1="190" y1="16" x2="190" y2="238" stroke="#1C1C1C" stroke-width="1" stroke-dasharray="2 3"/>
    <line x1="28" y1="146" x2="352" y2="146" stroke="#1C1C1C" stroke-width="1" stroke-dasharray="2 3"/>

    <!-- Full 99-Vertex 3D Perspective Mesh (Monochrome Hairline) -->
    <path d="{full_mesh_frames[0]}" fill="none" stroke="#525252" stroke-width="0.75">
      <animate attributeName="d" values="{mesh_vals}" dur="7.5s" repeatCount="indefinite"/>
    </path>

    <!-- Primary Facial Symmetry Meridian (Crisp White) -->
    <path d="{ridge_frames[0]}" fill="none" stroke="#FAFAFA" stroke-width="1.15">
      <animate attributeName="d" values="{ridge_vals}" dur="7.5s" repeatCount="indefinite"/>
    </path>

    <!-- Semantic Contours (Eyes & Mouth in Crisp White Hairline) -->
    <path d="{semantic_frames[0]}" fill="#FAFAFA" fill-opacity="0.06" stroke="#D4D4D4" stroke-width="1.1">
      <animate attributeName="d" values="{sem_vals}" dur="7.5s" repeatCount="indefinite"/>
    </path>

    <!-- Single Surgical Vermilion Focal Crosshair Tracking Nose Tip in 3D -->
    <path d="{focal_pt_frames[0]}" fill="none" stroke="#FF4D00" stroke-width="1.5">
      <animate attributeName="d" values="{focal_vals}" dur="7.5s" repeatCount="indefinite"/>
    </path>

    <!-- Minimalist Technical Specimen Labels -->
    <text x="16" y="24" class="mono" font-size="9.5" fill="#525252">EXON-FACE / TOPOLOGY</text>
    <text x="362" y="24" text-anchor="end" class="mono" font-size="9.5" fill="#737373">mIoU 0.992</text>
    <text x="16" y="240" class="mono" font-size="9" fill="#4A4A4A">PROJ: PERSP(FOV=290, Z=4.1)</text>
    <text x="362" y="240" text-anchor="end" class="mono" font-size="9" fill="#FF4D00">● 3D LOCK</text>
  </g>
</svg>
'''
    (OUT_DIR / "hero-banner.svg").write_text(svg, encoding="utf-8")


# ==============================================================================
# 2. PROJECTS-BENTO.SVG — Swiss 2x2 Architectural Spec Grid
# ==============================================================================
def build_projects_bento() -> None:
    # --- SPEC 01: EXON-FACE 3D Split-Pass ---
    verts, edges, _, leye_pts, reye_pts, mouth_pts = generate_face_topology()
    c1_cx, c1_cy = 96.0, 62.0
    proj_restored = [project(*rot_xyz(x, y, z, -0.05, 0.24, 0.0), c1_cx, c1_cy, 132.0, 4.0) for (x, y, z) in verts]
    rng_deg = random.Random(77)
    proj_degraded = [(px + rng_deg.uniform(-2.0, 2.0), py + rng_deg.uniform(-2.0, 2.0)) for (px, py) in proj_restored]

    c1_raw_cmds = []
    c1_res_cmds = []
    for idx_e, (i1, i2) in enumerate(edges):
        c1_res_cmds.append(f"M{proj_restored[i1][0]:.1f},{proj_restored[i1][1]:.1f}L{proj_restored[i2][0]:.1f},{proj_restored[i2][1]:.1f}")
        if idx_e % 2 == 0:
            c1_raw_cmds.append(f"M{proj_degraded[i1][0]:.1f},{proj_degraded[i1][1]:.1f}L{proj_degraded[i2][0]:.1f},{proj_degraded[i2][1]:.1f}")
    c1_sem_cmds = []
    for loop in (leye_pts, reye_pts, mouth_pts):
        ploop = [project(*rot_xyz(x, y, z, -0.05, 0.24, 0.0), c1_cx, c1_cy, 132.0, 4.0) for (x, y, z) in loop]
        c1_sem_cmds.append("M" + "L".join(f"{px:.1f},{py:.1f}" for px, py in ploop) + "Z")

    c1_raw_path = "".join(c1_raw_cmds)
    c1_res_path = "".join(c1_res_cmds)
    c1_sem_path = "".join(c1_sem_cmds)

    # --- SPEC 02: Bayesian 4-Stage Posterior Morphing Curve ---
    stages = [
        (114.0, 42.0, 38.0),
        (152.0, 34.0, 44.0),
        (190.0, 26.0, 50.0),
        (222.0, 19.0, 56.0),
    ]
    curve_paths, area_paths = [], []
    for mu, sigma, amp in stages:
        pts = [(ix * 5.2, 74.0 - amp * math.exp(-0.5 * ((ix * 5.2 - mu) / sigma) ** 2)) for ix in range(65)]
        c_str = "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        a_str = c_str + f"L{pts[-1][0]:.1f},74.0L0.0,74.0Z"
        curve_paths.append(c_str)
        area_paths.append(a_str)

    pdf_curve_vals = ";".join([
        curve_paths[0], curve_paths[0],
        curve_paths[1], curve_paths[1],
        curve_paths[2], curve_paths[2],
        curve_paths[3], curve_paths[3],
        curve_paths[0],
    ])
    pdf_area_vals = ";".join([
        area_paths[0], area_paths[0],
        area_paths[1], area_paths[1],
        area_paths[2], area_paths[2],
        area_paths[3], area_paths[3],
        area_paths[0],
    ])
    pdf_keytimes = "0; 0.18; 0.25; 0.43; 0.50; 0.68; 0.75; 0.94; 1"
    pdf_splines = "0 0 1 1; 0.16 1 0.3 1; 0 0 1 1; 0.16 1 0.3 1; 0 0 1 1; 0.16 1 0.3 1; 0 0 1 1; 0.16 1 0.3 1"

    # --- SPEC 03: Monte Carlo Stochastic Funnel ---
    upper_f, lower_f = [], []
    for ix in range(1, 68):
        x = ix * 5.0
        env = 34.0 / math.sqrt(ix * 0.75)
        upper_f.append((x, 52.0 - env))
        lower_f.append((x, 52.0 + env))
    funnel_path = (
        "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in upper_f)
        + "L" + "L".join(f"{x:.1f},{y:.1f}" for x, y in reversed(lower_f)) + "Z"
    )
    mc_paths = []
    for seed_offset in range(4):
        rng = random.Random(100 + seed_offset * 37)
        s = 0.0
        pts = []
        for ix in range(1, 68):
            s += rng.gauss(0.0, 1.0)
            dev = (s / (ix ** 0.68)) * 20.0
            y = max(14.0, min(90.0, 52.0 + dev))
            if ix > 58:
                y = 52.0 + (y - 52.0) * ((67 - ix) / 9.0)
            pts.append(f"{ix * 5.0:.1f},{y:.1f}")
        mc_paths.append("M" + "L".join(pts))

    # --- SPEC 04: 3D Geodesic Icosahedron + Counter-Rotating Core ---
    phi = (1.0 + math.sqrt(5.0)) / 2.0
    raw_ico = [
        (-1, phi, 0), (1, phi, 0), (-1, -phi, 0), (1, -phi, 0),
        (0, -1, phi), (0, 1, phi), (0, -1, -phi), (0, 1, -phi),
        (phi, 0, -1), (phi, 0, 1), (-phi, 0, -1), (-phi, 0, 1),
    ]
    ico_verts = [(x / math.sqrt(x * x + y * y + z * z), y / math.sqrt(x * x + y * y + z * z), z / math.sqrt(x * x + y * y + z * z)) for x, y, z in raw_ico]
    ico_edges = [(i, j) for i in range(len(ico_verts)) for j in range(i + 1, len(ico_verts)) if math.dist(ico_verts[i], ico_verts[j]) < 1.15]
    core_verts = [(0.55, 0, 0), (-0.55, 0, 0), (0, 0.55, 0), (0, -0.55, 0), (0, 0, 0.55), (0, 0, -0.55)]
    core_edges = [(0, 2), (0, 3), (0, 4), (0, 5), (1, 2), (1, 3), (1, 4), (1, 5), (2, 4), (4, 3), (3, 5), (5, 2)]

    ico_frames, core_frames = [], []
    for f in range(37):
        t = f / 36.0
        ax, ay, az = 2 * math.pi * t, 2 * math.pi * t, math.pi * 0.25 * math.sin(2 * math.pi * t)
        pi = [project(*rot_xyz(x, y, z, ax, ay, az), 84.0, 58.0, 130.0, 3.6) for (x, y, z) in ico_verts]
        ico_frames.append("".join(f"M{pi[a][0]:.1f},{pi[a][1]:.1f}L{pi[b][0]:.1f},{pi[b][1]:.1f}" for a, b in ico_edges))
        pc = [project(*rot_xyz(x, y, z, -ax, ay, -az), 84.0, 58.0, 130.0, 3.6) for (x, y, z) in core_verts]
        core_frames.append("".join(f"M{pc[a][0]:.1f},{pc[a][1]:.1f}L{pc[b][0]:.1f},{pc[b][1]:.1f}" for a, b in core_edges))

    crosshairs = "".join(
        [
            crosshair(1, 1),
            crosshair(600, 1),
            crosshair(1199, 1),
            crosshair(1, 250),
            crosshair(600, 250),
            crosshair(1199, 250),
            crosshair(1, 499),
            crosshair(600, 499),
            crosshair(1199, 499),
        ]
    )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 500" width="100%" height="100%">
  <defs>
    <linearGradient id="vermilionTail" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FF4D00" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#FF4D00" stop-opacity="0.02"/>
    </linearGradient>

    <clipPath id="splitWipe">
      <rect x="0" y="0" width="96" height="114">
        <animate attributeName="width" values="24; 168; 168; 24; 24" keyTimes="0; 0.35; 0.55; 0.90; 1"
          calcMode="spline" keySplines="0.16 1 0.3 1; 0 0 1 1; 0.16 1 0.3 1; 0 0 1 1" dur="5.2s" repeatCount="indefinite"/>
      </rect>
    </clipPath>

    <clipPath id="evLeft"><rect x="0" y="0" width="172" height="80"/></clipPath>
    <clipPath id="evRight"><rect x="172" y="0" width="180" height="80"/></clipPath>
  </defs>

  <style>
    .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', Helvetica, Arial, sans-serif; }}
    .mono {{ font-family: 'JetBrains Mono', 'SFMono-Regular', Menlo, Consolas, monospace; }}
  </style>

  <!-- Unified Swiss Grid Canvas (Zero Floating Puffy Cards) -->
  <rect x="1" y="1" width="1198" height="498" fill="#0A0A0A" stroke="#222222" stroke-width="1"/>
  <line x1="600" y1="1" x2="600" y2="499" stroke="#222222" stroke-width="1"/>
  <line x1="1" y1="250" x2="1199" y2="250" stroke="#222222" stroke-width="1"/>
  {crosshairs}

  <!-- ==================== 01 / EXON-FACE ==================== -->
  <g transform="translate(32, 32)">
    <text x="0" y="0" class="mono" font-size="10" fill="#525252" letter-spacing="1.0">01 / COMPUTER VISION</text>
    <text x="536" y="0" text-anchor="end" class="mono" font-size="10" fill="#A3A3A3">PUBLIC REPO</text>
    <text x="0" y="28" class="sans" font-size="22" font-weight="700" fill="#FAFAFA" letter-spacing="-0.6">EXON-FACE</text>
    <text x="0" y="48" class="sans" font-size="12.5" fill="#888888">Segmentación semántica BiSeNet + restauración generativa CodeFormer en CUDA FP16.</text>

    <!-- Visual Frame -->
    <g transform="translate(0, 64)">
      <rect width="192" height="114" fill="#0F0F0F" stroke="#222222" stroke-width="1"/>
      <path d="{c1_raw_path}" fill="none" stroke="#404040" stroke-width="0.7" stroke-dasharray="2 2"/>
      <g clip-path="url(#splitWipe)">
        <rect width="192" height="114" fill="#121212"/>
        <path d="{c1_res_path}" fill="none" stroke="#A3A3A3" stroke-width="0.7"/>
        <path d="{c1_sem_path}" fill="#FAFAFA" fill-opacity="0.12" stroke="#FAFAFA" stroke-width="1.1"/>
      </g>
      <!-- Single Accent Wipe Bar -->
      <g>
        <animateTransform attributeName="transform" type="translate" values="24,0; 168,0; 168,0; 24,0; 24,0"
          keyTimes="0; 0.35; 0.55; 0.90; 1" calcMode="spline" keySplines="0.16 1 0.3 1; 0 0 1 1; 0.16 1 0.3 1; 0 0 1 1"
          dur="5.2s" repeatCount="indefinite"/>
        <line x1="0" y1="0" x2="0" y2="114" stroke="#FF4D00" stroke-width="1.5"/>
      </g>
      <text x="8" y="14" class="mono" font-size="8" fill="#FAFAFA">FP16</text>
      <text x="184" y="14" text-anchor="end" class="mono" font-size="8" fill="#525252">RAW</text>

      <!-- Right: Minimalist Latency Waterfall -->
      <g transform="translate(216, 8)">
        <text x="0" y="8" class="mono" font-size="9.5" fill="#737373" letter-spacing="0.6">PIPELINE WATERFALL · 11.42 MS TOTAL</text>
        <text x="0" y="32" class="mono" font-size="10" fill="#A3A3A3">01 InsightFace 68-Pt</text>
        <text x="320" y="32" text-anchor="end" class="mono" font-size="10" fill="#FAFAFA">2.10 ms</text>
        <rect x="0" y="38" width="320" height="2" fill="#222222"/>
        <rect x="0" y="38" width="60" height="2" fill="#737373"/>

        <text x="0" y="64" class="mono" font-size="10" fill="#A3A3A3">02 BiSeNet Parse</text>
        <text x="320" y="64" text-anchor="end" class="mono" font-size="10" fill="#FAFAFA">3.22 ms</text>
        <rect x="0" y="70" width="320" height="2" fill="#222222"/>
        <rect x="60" y="70" width="92" height="2" fill="#A3A3A3"/>

        <text x="0" y="96" class="mono" font-size="10" fill="#FAFAFA">03 CodeFormer TensorRT</text>
        <text x="320" y="96" text-anchor="end" class="mono" font-size="10" fill="#FF4D00">6.10 ms</text>
        <rect x="0" y="102" width="320" height="2" fill="#222222"/>
        <rect x="152" y="102" width="168" height="2" fill="#FAFAFA"/>
      </g>
    </g>

    <text x="0" y="200" class="mono" font-size="10" fill="#525252">Python · ONNX Runtime · CUDA FP16 · OpenCV · Docker</text>
  </g>

  <!-- ==================== 02 / MOTOR PREDICTIVO ML ==================== -->
  <g transform="translate(632, 32)">
    <text x="0" y="0" class="mono" font-size="10" fill="#525252" letter-spacing="1.0">02 / QUANTITATIVE ML</text>
    <text x="536" y="0" text-anchor="end" class="mono" font-size="10" fill="#FF4D00">PRODUCCIÓN ACTIVA</text>
    <text x="0" y="28" class="sans" font-size="22" font-weight="700" fill="#FAFAFA" letter-spacing="-0.6">Motor Predictivo ML &amp; Value-Betting</text>
    <text x="0" y="48" class="sans" font-size="12.5" fill="#888888">Actualización Bayesiana por ventanas (T-24h a T-55m) con XGBoost y LightGBM.</text>

    <g transform="translate(0, 64)">
      <rect width="536" height="114" fill="#0F0F0F" stroke="#222222" stroke-width="1"/>

      <!-- Stage Indicator Strip -->
      <g transform="translate(16, 12)">
        <text x="0" y="10" class="mono" font-size="9" fill="#525252">T-24H</text>
        <text x="86" y="10" class="mono" font-size="9" fill="#525252">T-12H</text>
        <text x="172" y="10" class="mono" font-size="9" fill="#525252">T-60M</text>
        <text x="258" y="10" class="mono" font-size="9" fill="#FAFAFA">T-55M (+EV)</text>
        <rect x="0" y="15" width="44" height="1.5" fill="#FF4D00">
          <animate attributeName="x" values="0; 0; 86; 86; 172; 172; 258; 258; 0"
            keyTimes="{pdf_keytimes}" calcMode="spline" keySplines="{pdf_splines}" dur="7.2s" repeatCount="indefinite"/>
        </rect>
      </g>

      <!-- Posterior Density Morph -->
      <g transform="translate(16, 32)">
        <g clip-path="url(#evLeft)">
          <path d="{area_paths[0]}" fill="#FAFAFA" fill-opacity="0.04">
            <animate attributeName="d" values="{pdf_area_vals}" keyTimes="{pdf_keytimes}" calcMode="spline" keySplines="{pdf_splines}" dur="7.2s" repeatCount="indefinite"/>
          </path>
          <path d="{curve_paths[0]}" fill="none" stroke="#525252" stroke-width="1.4">
            <animate attributeName="d" values="{pdf_curve_vals}" keyTimes="{pdf_keytimes}" calcMode="spline" keySplines="{pdf_splines}" dur="7.2s" repeatCount="indefinite"/>
          </path>
        </g>
        <g clip-path="url(#evRight)">
          <path d="{area_paths[0]}" fill="url(#vermilionTail)">
            <animate attributeName="d" values="{pdf_area_vals}" keyTimes="{pdf_keytimes}" calcMode="spline" keySplines="{pdf_splines}" dur="7.2s" repeatCount="indefinite"/>
          </path>
          <path d="{curve_paths[0]}" fill="none" stroke="#FF4D00" stroke-width="2.0">
            <animate attributeName="d" values="{pdf_curve_vals}" keyTimes="{pdf_keytimes}" calcMode="spline" keySplines="{pdf_splines}" dur="7.2s" repeatCount="indefinite"/>
          </path>
        </g>
        <line x1="0" y1="74" x2="342" y2="74" stroke="#262626" stroke-width="1"/>
        <line x1="172" y1="6" x2="172" y2="74" stroke="#737373" stroke-width="1" stroke-dasharray="3 3"/>
        <text x="178" y="16" class="mono" font-size="8.5" fill="#FF4D00">EDGE +EV →</text>

        <!-- Clean Right Spec Column -->
        <line x1="360" y1="0" x2="360" y2="74" stroke="#222222" stroke-width="1"/>
        <text x="374" y="16" class="mono" font-size="8.5" fill="#525252">CRITERIO KELLY / EV</text>
        <text x="374" y="38" class="mono" font-size="10" fill="#FAFAFA">(1/P_bot)*(1+α) &lt; Q</text>
        <text x="374" y="58" class="mono" font-size="9.5" fill="#A3A3A3">P_bot 61.8% · <tspan fill="#FF4D00">+9.4%</tspan></text>
      </g>
    </g>

    <text x="0" y="200" class="mono" font-size="10" fill="#525252">Python · XGBoost · LightGBM · Celery · Redis · Playwright</text>
  </g>

  <!-- ==================== 03 / QUANTSLOT-SDK ==================== -->
  <g transform="translate(32, 282)">
    <text x="0" y="0" class="mono" font-size="10" fill="#525252" letter-spacing="1.0">03 / STOCHASTIC ENGINE</text>
    <text x="536" y="0" text-anchor="end" class="mono" font-size="10" fill="#A3A3A3">PUBLIC REPO</text>
    <text x="0" y="28" class="sans" font-size="22" font-weight="700" fill="#FAFAFA" letter-spacing="-0.6">quantslot-sdk</text>
    <text x="0" y="48" class="sans" font-size="12.5" fill="#888888">Convergencia Monte Carlo sobre 10⁷ tiradas (1.42M giros/s) con entropía CSPRNG.</text>

    <g transform="translate(0, 64)">
      <rect width="536" height="114" fill="#0F0F0F" stroke="#222222" stroke-width="1"/>

      <!-- Left: Convergence Funnel -->
      <g transform="translate(16, 10)">
        <text x="0" y="10" class="mono" font-size="9" fill="#737373">CONVERGENCIA ±2σ/√N (10,000,000 TIRADAS)</text>
        <text x="336" y="10" text-anchor="end" class="mono" font-size="9" fill="#FAFAFA">RTP 96.50%</text>

        <path d="{funnel_path}" fill="#FAFAFA" fill-opacity="0.04" stroke="#333333" stroke-width="0.7" stroke-dasharray="2 2"/>
        <path d="{mc_paths[1]}" fill="none" stroke="#404040" stroke-width="0.8"/>
        <path d="{mc_paths[2]}" fill="none" stroke="#525252" stroke-width="0.8"/>
        <path d="{mc_paths[3]}" fill="none" stroke="#333333" stroke-width="0.8"/>
        <line x1="0" y1="52" x2="336" y2="52" stroke="#FF4D00" stroke-width="1" stroke-dasharray="3 3"/>
        <path d="{mc_paths[0]}" fill="none" stroke="#FAFAFA" stroke-width="1.6" stroke-dasharray="420" stroke-dashoffset="420">
          <animate attributeName="stroke-dashoffset" values="420; 0; 0" keyTimes="0; 0.7; 1"
            calcMode="spline" keySplines="0.16 1 0.3 1; 0 0 1 1" dur="4.8s" repeatCount="indefinite"/>
        </path>
        <text x="0" y="96" class="mono" font-size="8.5" fill="#525252">σ = 0.0018 · Dieharder &amp; GLI-19: PASS</text>
      </g>

      <!-- Right: Minimalist Spec Column -->
      <line x1="372" y1="12" x2="372" y2="102" stroke="#222222" stroke-width="1"/>
      <g transform="translate(388, 22)">
        <text x="0" y="0" class="mono" font-size="8.5" fill="#525252">THROUGHPUT</text>
        <text x="0" y="18" class="mono" font-size="14" font-weight="600" fill="#FAFAFA">1.42M / s</text>
        <text x="0" y="44" class="mono" font-size="8.5" fill="#525252">MATRIZ</text>
        <text x="0" y="62" class="mono" font-size="12" fill="#A3A3A3">5×5 Cluster-Pay</text>
      </g>
    </g>

    <text x="0" y="200" class="mono" font-size="10" fill="#525252">Node.js · TypeScript · Monte Carlo Engine · CSPRNG · V8</text>
  </g>

  <!-- ==================== 04 / TAHUAGYM 3D ==================== -->
  <g transform="translate(632, 282)">
    <text x="0" y="0" class="mono" font-size="10" fill="#525252" letter-spacing="1.0">04 / WEBGL &amp; SSR ARCHITECTURE</text>
    <text x="536" y="0" text-anchor="end" class="mono" font-size="10" fill="#FF4D00">PRODUCCIÓN ACTIVA</text>
    <text x="0" y="28" class="sans" font-size="22" font-weight="700" fill="#FAFAFA" letter-spacing="-0.6">TAHUAGYM 3D</text>
    <text x="0" y="48" class="sans" font-size="12.5" fill="#888888">Arquitectura Next.js App Router (SSR/SSG) con escenas Three.js / R3F a 60 FPS.</text>

    <g transform="translate(0, 64)">
      <rect width="168" height="114" fill="#0F0F0F" stroke="#222222" stroke-width="1"/>
      <path d="{core_frames[0]}" fill="none" stroke="#FF4D00" stroke-width="0.9" stroke-opacity="0.85">
        <animate attributeName="d" values="{';'.join(core_frames)}" dur="6s" repeatCount="indefinite"/>
      </path>
      <path d="{ico_frames[0]}" fill="none" stroke="#E5E5E5" stroke-width="1.05" stroke-linejoin="round">
        <animate attributeName="d" values="{';'.join(ico_frames)}" dur="6s" repeatCount="indefinite"/>
      </path>
      <text x="10" y="104" class="mono" font-size="8" fill="#525252">R3F · 12 DRAW CALLS</text>

      <!-- Right: Stark Editorial Lighthouse Table (No Neon Rings) -->
      <g transform="translate(192, 8)">
        <text x="0" y="8" class="mono" font-size="9.5" fill="#737373" letter-spacing="0.6">CORE WEB VITALS · LIGHTHOUSE AUDIT</text>

        <text x="0" y="34" class="mono" font-size="10.5" fill="#A3A3A3">Performance (LCP &lt; 1.1s)</text>
        <text x="344" y="34" text-anchor="end" class="mono" font-size="12" font-weight="700" fill="#FAFAFA">98 / 100</text>
        <rect x="0" y="40" width="344" height="2" fill="#222222"/>
        <rect x="0" y="40" width="337" height="2" fill="#FAFAFA"/>

        <text x="0" y="66" class="mono" font-size="10.5" fill="#A3A3A3">Accessibility (WCAG AA)</text>
        <text x="344" y="66" text-anchor="end" class="mono" font-size="12" font-weight="700" fill="#FAFAFA">100 / 100</text>
        <rect x="0" y="72" width="344" height="2" fill="#222222"/>
        <rect x="0" y="72" width="344" height="2" fill="#FAFAFA"/>

        <text x="0" y="98" class="mono" font-size="10.5" fill="#A3A3A3">SEO &amp; Structured Schema</text>
        <text x="344" y="98" text-anchor="end" class="mono" font-size="12" font-weight="700" fill="#FF4D00">100 / 100</text>
        <rect x="0" y="104" width="344" height="2" fill="#222222"/>
        <rect x="0" y="104" width="344" height="2" fill="#FF4D00"/>
      </g>
    </g>

    <text x="0" y="200" class="mono" font-size="10" fill="#525252">Next.js 15 · React 19 · Three.js · React Three Fiber · Tailwind v4</text>
  </g>
</svg>
'''
    (OUT_DIR / "projects-bento.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    build_hero_banner()
    build_projects_bento()
    print("Generated Swiss Editorial monochrome SVGs (hero-banner.svg, projects-bento.svg).")
