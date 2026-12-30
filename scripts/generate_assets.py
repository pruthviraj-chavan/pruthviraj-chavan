"""Generates animated 3D SVG assets for the GitHub profile README."""
import math, os, random, sys

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
random.seed(7)

SANS = "'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
MONO = "Consolas, 'SF Mono', Menlo, 'Courier New', monospace"


def f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


# ─────────────────────────── 3D helpers ───────────────────────────
def rot(p, ax, ay, az):
    x, y, z = p
    # X
    y, z = y * math.cos(ax) - z * math.sin(ax), y * math.sin(ax) + z * math.cos(ax)
    # Y
    x, z = x * math.cos(ay) + z * math.sin(ay), -x * math.sin(ay) + z * math.cos(ay)
    # Z
    x, y = x * math.cos(az) - y * math.sin(az), x * math.sin(az) + y * math.cos(az)
    return x, y, z


def proj(p, cx, cy, scale, dist=4.0):
    x, y, z = p
    k = dist / (dist + z)
    return cx + x * scale * k, cy + y * scale * k, z


def wire_frames(verts, edges, cx, cy, scale, frames, tilt=(0.45, 0, 0.2), spin=(0, 1, 0)):
    """Return list of path-d strings (one per frame) for a rotating wireframe."""
    out = []
    for i in range(frames):
        t = 2 * math.pi * i / frames
        ax = tilt[0] + spin[0] * t
        ay = tilt[1] + spin[1] * t
        az = tilt[2] + spin[2] * t
        pts = [proj(rot(v, ax, ay, az), cx, cy, scale) for v in verts]
        d = "".join(f"M{f(pts[a][0])} {f(pts[a][1])}L{f(pts[b][0])} {f(pts[b][1])}" for a, b in edges)
        out.append(d)
    out.append(out[0])
    return out


def animated_path(frames, dur, stroke, width, extra=""):
    vals = ";".join(frames)
    return (f'<path d="{frames[0]}" fill="none" stroke="{stroke}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round" {extra}>'
            f'<animate attributeName="d" dur="{dur}s" repeatCount="indefinite" values="{vals}"/></path>')


def cube():
    v = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    e = [(a, b) for a in range(8) for b in range(a + 1, 8)
         if sum(1 for i in range(3) if v[a][i] != v[b][i]) == 1]
    return v, e


def icosahedron():
    p = (1 + 5 ** 0.5) / 2
    v = [(-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p),
         (0, -1, -p), (0, 1, -p), (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1)]
    n = math.sqrt(1 + p * p)
    v = [(a / n, b / n, c / n) for a, b, c in v]
    e = [(a, b) for a in range(12) for b in range(a + 1, 12)
         if abs(math.dist(v[a], v[b]) - 2 / n) < 1e-6]
    return v, e


def octahedron():
    v = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    e = [(a, b) for a in range(6) for b in range(a + 1, 6) if abs(math.dist(v[a], v[b]) - 2 ** 0.5) < 1e-6]
    return v, e


def globe(lat=7, lon=10, seg=28):
    """Wireframe sphere as polylines; returns verts + edges."""
    v, e = [], []
    for i in range(1, lat):
        th = math.pi * i / lat
        start = len(v)
        for j in range(seg):
            ph = 2 * math.pi * j / seg
            v.append((math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph)))
        e += [(start + j, start + (j + 1) % seg) for j in range(seg)]
    for j in range(lon):
        ph = math.pi * j / lon
        start = len(v)
        for i in range(seg):
            th = 2 * math.pi * i / seg
            v.append((math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph)))
        e += [(start + i, start + (i + 1) % seg) for i in range(seg)]
    return v, e


def stars(w, h, n, maxy=None):
    s = []
    for _ in range(n):
        x, y = random.uniform(0, w), random.uniform(0, maxy or h)
        r = random.choice([0.6, 0.8, 1, 1.2, 1.6])
        d = random.uniform(2, 5)
        b = random.uniform(0, 4)
        s.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{r}" fill="#fff">'
                 f'<animate attributeName="opacity" values="0.1;1;0.1" dur="{f(d)}s" begin="{f(b)}s" repeatCount="indefinite"/></circle>')
    return "".join(s)


def extruded_text(x, y, text, size, layers, grad_id, extra_attrs="", spacing=6, weight=900):
    """Fake-3D extruded text: stacked dark layers + gradient face."""
    parts = []
    for i in range(layers, 0, -1):
        shade = 30 + int(60 * (layers - i) / layers)
        parts.append(f'<text x="{x + i * 0.9}" y="{y + i * 1.1}" fill="rgb({shade // 2},{shade // 3},{shade})" '
                     f'font-family="{SANS}" font-size="{size}" font-weight="{weight}" letter-spacing="{spacing}" '
                     f'text-anchor="middle">{text}</text>')
    parts.append(f'<text x="{x}" y="{y}" fill="url(#{grad_id})" font-family="{SANS}" font-size="{size}" '
                 f'font-weight="{weight}" letter-spacing="{spacing}" text-anchor="middle" filter="url(#glow)" {extra_attrs}>{text}</text>')
    return "".join(parts)


GLOW = ('<filter id="glow" x="-30%" y="-30%" width="160%" height="160%">'
        '<feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        '<filter id="softglow" x="-50%" y="-50%" width="200%" height="200%">'
        '<feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')

SHIMMER = ('<linearGradient id="shimmer" x1="0" y1="0" x2="1" y2="0" gradientUnits="objectBoundingBox">'
           '<stop offset="0" stop-color="#e9d5ff"/><stop offset="0.35" stop-color="#a78bfa"/>'
           '<stop offset="0.5" stop-color="#ffffff"/><stop offset="0.65" stop-color="#22d3ee"/>'
           '<stop offset="1" stop-color="#e9d5ff"/>'
           '<animateTransform attributeName="gradientTransform" type="translate" values="-1 0;1 0" dur="4s" repeatCount="indefinite"/>'
           '</linearGradient>')
SHIMMER_SPREAD = SHIMMER.replace('gradientUnits="objectBoundingBox">', 'gradientUnits="objectBoundingBox" spreadMethod="reflect">')

NEON = ('<linearGradient id="neon" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#22d3ee"/><stop offset="0.5" stop-color="#a78bfa"/><stop offset="1" stop-color="#f472b6"/></linearGradient>')


# ─────────────────────────── HERO ───────────────────────────
def hero():
    W, H, HZ = 1200, 460, 300
    vpx = W / 2
    # perspective grid floor (frames for moving horizontal lines)
    frames_n, nlines = 30, 12
    floor_frames = []
    for i in range(frames_n):
        off = i / frames_n
        d = ""
        for k in range(nlines):
            z = k + 1 - off
            if z <= 0.05:
                continue
            y = HZ + 260 / z * 0.55
            if y > H + 5:
                continue
            d += f"M0 {f(y)}L{W} {f(y)}"
        floor_frames.append(d)
    floor_frames.append(floor_frames[0])
    verticals = "".join(
        f'<line x1="{f(vpx + (x - vpx) * 0.04)}" y1="{HZ}" x2="{f(x)}" y2="{H}" />'
        for x in [vpx + k * 140 for k in range(-14, 15)]
    )
    floor = (f'<g stroke="url(#gridfade)" stroke-width="1.3" opacity="0.9">{verticals}'
             f'<path d="{floor_frames[0]}"><animate attributeName="d" dur="1.6s" repeatCount="indefinite" values="{";".join(floor_frames)}"/></path></g>')

    # synthwave sun with stripes
    sun = (f'<g clip-path="url(#sunclip)" filter="url(#softglow)"><circle cx="{vpx}" cy="{HZ - 10}" r="88" fill="url(#sungrad)"/>'
           + "".join(f'<rect x="{vpx - 100}" y="{HZ - 56 + k * 13}" width="200" height="{2 + k * 1.3}" fill="#0b0720">'
                     f'<animate attributeName="y" values="{HZ - 56 + k * 13};{HZ - 43 + k * 13}" dur="2s" repeatCount="indefinite"/></rect>'
                     for k in range(6))
           + '</g>')

    cv, ce = cube()
    ico_v, ico_e = icosahedron()
    oct_v, oct_e = octahedron()
    cube_f = wire_frames(cv, ce, 1075, 150, 48, 90, tilt=(0.5, 0, 0.3), spin=(1, 1, 0))
    ico_f = wire_frames(ico_v, ico_e, 125, 150, 72, 90, tilt=(0.3, 0, 0), spin=(0, 1, 1))
    oct_f = wire_frames(oct_v, oct_e, 1110, 330, 30, 60, tilt=(0.4, 0, 0), spin=(0, 1, 0))
    oct2_f = wire_frames(oct_v, oct_e, 90, 340, 26, 60, tilt=(0.4, 0, 0), spin=(1, 1, 0))

    def float_group(inner, amp, dur, begin=0):
        return (f'<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -{amp};0 0" '
                f'dur="{dur}s" begin="{begin}s" repeatCount="indefinite" calcMode="spline" keySplines="0.45 0 0.55 1;0.45 0 0.55 1"/>{inner}</g>')

    shapes = (
        float_group(animated_path(cube_f, 12, "url(#neon)", 2.2, 'filter="url(#glow)"'), 14, 5)
        + float_group(animated_path(ico_f, 16, "url(#neon)", 1.6, 'filter="url(#glow)" opacity="0.9"'), 12, 6, 1)
        + float_group(animated_path(oct_f, 6, "#22d3ee", 1.4, 'filter="url(#glow)"'), 8, 4, 2)
        + float_group(animated_path(oct2_f, 7, "#f472b6", 1.4, 'filter="url(#glow)"'), 8, 4.5, 0.5)
    )

    name = float_group(extruded_text(W / 2, 118, "PRUTHVIRAJ CHAVAN", 60, 9, "shimmer"), 6, 4)

    roles = ["PYTHON DEVELOPER", "AI ENGINEER", "DATA SCIENTIST", "AGENTIC AI BUILDER"]
    n = len(roles)
    dur = n * 2.5
    role_txt = ""
    for i, r in enumerate(roles):
        a, b = i / n, (i + 1) / n
        eps = 0.04
        kt = sorted({0, max(a - 0.0001, 0), a, a + eps, b - eps, b, min(b + 0.0001, 1), 1})
        def op(t):
            return 1 if a + eps <= t <= b - eps else 0
        role_txt += (f'<text x="{W / 2}" y="168" fill="#e9d5ff" font-family="{MONO}" font-size="22" font-weight="700" '
                     f'letter-spacing="6" text-anchor="middle" opacity="0">{r}'
                     f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" '
                     f'keyTimes="{";".join(f(k * 1) if k in (0, 1) else f"{k:.4f}" for k in kt)}" '
                     f'values="{";".join(str(op(k)) for k in kt)}"/></text>')
    role_box = (f'<text x="{W / 2 - 215}" y="168" fill="#22d3ee" font-family="{MONO}" font-size="22" font-weight="700" text-anchor="middle">⟨</text>'
                f'<text x="{W / 2 + 215}" y="168" fill="#22d3ee" font-family="{MONO}" font-size="22" font-weight="700" text-anchor="middle">⟩</text>')

    tag = (f'<text x="{W / 2}" y="204" fill="#c9b8f0" font-family="{MONO}" font-size="14" letter-spacing="3" text-anchor="middle">'
           f'KOLHAPUR · INDIA  ✦  BUILDING INTELLIGENT SYSTEMS THAT MATTER</text>')

    scan = (f'<rect x="0" y="0" width="{W}" height="3" fill="#a78bfa" opacity="0.08">'
            f'<animate attributeName="y" values="0;{H}" dur="5s" repeatCount="indefinite"/></rect>')

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<defs>{GLOW}{SHIMMER_SPREAD}{NEON}
<radialGradient id="bg" cx="50%" cy="60%" r="75%"><stop offset="0" stop-color="#2a1458"/><stop offset="0.55" stop-color="#0f0a26"/><stop offset="1" stop-color="#05040d"/></radialGradient>
<linearGradient id="sungrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fde68a"/><stop offset="0.45" stop-color="#f472b6"/><stop offset="1" stop-color="#7c3aed"/></linearGradient>
<linearGradient id="gridfade" x1="0" y1="{HZ}" x2="0" y2="{H}" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#a78bfa" stop-opacity="0"/><stop offset="0.35" stop-color="#a78bfa" stop-opacity="0.55"/><stop offset="1" stop-color="#22d3ee" stop-opacity="0.95"/></linearGradient>
<linearGradient id="floorbg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a0b3d"/><stop offset="1" stop-color="#07050f"/></linearGradient>
<clipPath id="sunclip"><rect x="0" y="0" width="{W}" height="{HZ}"/></clipPath>
<clipPath id="round"><rect width="{W}" height="{H}" rx="22"/></clipPath>
</defs>
<g clip-path="url(#round)">
<rect width="{W}" height="{H}" fill="url(#bg)"/>
{stars(W, H, 90, HZ - 20)}
{sun}
<rect x="0" y="{HZ}" width="{W}" height="{H - HZ}" fill="url(#floorbg)" opacity="0.92"/>
<line x1="0" y1="{HZ}" x2="{W}" y2="{HZ}" stroke="#f472b6" stroke-width="2" filter="url(#glow)"/>
{floor}
{shapes}
{name}
{role_box}{role_txt}
{tag}
{scan}
</g>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="22" fill="none" stroke="url(#neon)" stroke-width="2" opacity="0.7"/>
</svg>'''
    open(f"{OUT}/hero.svg", "w").write(svg)


# ─────────────────────────── SECTION HEADERS ───────────────────────────
def header(slug, title, icon):
    W, H = 900, 90
    cv, ce = cube()
    lf = wire_frames(cv, ce, 60, 45, 17, 48, tilt=(0.5, 0, 0.3), spin=(1, 1, 0))
    rf = wire_frames(cv, ce, W - 60, 45, 17, 48, tilt=(0.5, 0, 0.3), spin=(1, -1, 0))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<defs>{GLOW}{SHIMMER_SPREAD}{NEON}
<linearGradient id="line" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#a78bfa" stop-opacity="0"/><stop offset="0.5" stop-color="#a78bfa"/><stop offset="1" stop-color="#a78bfa" stop-opacity="0"/></linearGradient>
</defs>
{animated_path(lf, 8, "url(#neon)", 1.6, 'filter="url(#glow)"')}
{animated_path(rf, 8, "url(#neon)", 1.6, 'filter="url(#glow)"')}
<text x="{W / 2}" y="40" font-size="26" text-anchor="middle">{icon}</text>
{extruded_text(W / 2, 75, title, 30, 6, "shimmer", spacing=8)}
<rect x="130" y="86" width="0" height="2" fill="url(#line)">
<animate attributeName="width" values="0;640;640;0" keyTimes="0;0.3;0.8;1" dur="5s" repeatCount="indefinite"/>
<animate attributeName="x" values="450;130;130;450" keyTimes="0;0.3;0.8;1" dur="5s" repeatCount="indefinite"/>
</rect>
</svg>'''
    open(f"{OUT}/h-{slug}.svg", "w").write(svg)


# ─────────────────────────── TERMINAL ───────────────────────────
def terminal():
    W = 900
    lines = [
        ("cmd", "whoami"),
        ("out", "Pruthviraj Chavan  —  Python Developer · AI Engineer · Data Scientist"),
        ("cmd", "cat about.json"),
        ("kv", ("location", "Kolhapur, India 🇮🇳")),
        ("kv", ("college", "Dr. D.Y. Patil Pratishthan's COE, Salokhenagar")),
        ("kv", ("degree", "B.E. Computer Science Engineering")),
        ("kv", ("focus", "Agentic AI · LLM Systems · Scalable Python · Data")),
        ("kv", ("currently", "Building intelligent systems that matter 🚀")),
        ("kv", ("fun_fact", "I debug with print() — and I'm proud of it 😄")),
        ("cmd", "python -c \"import me; me.say_hi()\""),
        ("out2", "Thanks for dropping by! Let's build something amazing together. ✨"),
    ]
    top, lh = 70, 30
    H = top + lh * len(lines) + 40
    body = ""
    t = 0.4
    for i, (kind, val) in enumerate(lines):
        y = top + i * lh
        if kind == "cmd":
            content = (f'<tspan fill="#22d3ee">pruthviraj</tspan><tspan fill="#8b949e">@</tspan>'
                       f'<tspan fill="#a78bfa">ai-lab</tspan><tspan fill="#8b949e"> ~ $ </tspan><tspan fill="#e6edf3">{val}</tspan>')
            n_chars = len(val) + 22
            dur = max(0.5, len(val) * 0.045)
        elif kind == "kv":
            k, v = val
            content = (f'<tspan fill="#8b949e">  "</tspan><tspan fill="#f472b6">{k}</tspan><tspan fill="#8b949e">": </tspan>'
                       f'<tspan fill="#fde68a">"{v}"</tspan>')
            n_chars = len(k) + len(v) + 10
            dur = 0.25
        elif kind == "out2":
            content = f'<tspan fill="#a78bfa" font-weight="700">{val}</tspan>'
            n_chars = len(val)
            dur = 0.8
        else:
            content = f'<tspan fill="#e6edf3" font-weight="700">{val}</tspan>'
            n_chars = len(val)
            dur = 0.3
        width = 40 + n_chars * 9.6
        body += (f'<clipPath id="c{i}"><rect x="30" y="{y - 22}" width="0" height="30">'
                 f'<animate attributeName="width" from="0" to="{f(width)}" begin="{f(t)}s" dur="{f(dur)}s" fill="freeze"/></rect></clipPath>'
                 f'<text x="40" y="{y}" font-family="{MONO}" font-size="16" xml:space="preserve" clip-path="url(#c{i})">{content}</text>')
        t += dur + (0.35 if kind == "cmd" else 0.12)
    cy = top + len(lines) * lh
    body += (f'<text x="40" y="{cy}" font-family="{MONO}" font-size="16" opacity="0">'
             f'<tspan fill="#22d3ee">pruthviraj</tspan><tspan fill="#8b949e">@</tspan><tspan fill="#a78bfa">ai-lab</tspan><tspan fill="#8b949e"> ~ $ </tspan>'
             f'<animate attributeName="opacity" to="1" begin="{f(t)}s" dur="0.01s" fill="freeze"/></text>'
             f'<rect x="{40 + 22 * 9.6}" y="{cy - 15}" width="10" height="19" fill="#a78bfa" opacity="0">'
             f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.01;0.5;0.51" dur="1s" begin="{f(t)}s" repeatCount="indefinite"/></rect>')

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W + 40} {H + 40}" width="{W + 40}" height="{H + 40}">
<defs>{GLOW}{NEON}
<linearGradient id="win" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#161b2e"/><stop offset="1" stop-color="#0b0e1a"/></linearGradient>
<filter id="shadow" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="14" stdDeviation="12" flood-color="#6a5acd" flood-opacity="0.45"/></filter>
</defs>
<g transform="translate(20 14)">
<animateTransform attributeName="transform" type="translate" values="20 14;20 6;20 14" dur="6s" repeatCount="indefinite"/>
<rect x="8" y="10" width="{W}" height="{H}" rx="16" fill="#2a1458" opacity="0.7"/>
<rect x="4" y="5" width="{W}" height="{H}" rx="16" fill="#1c1240" opacity="0.8"/>
<rect width="{W}" height="{H}" rx="16" fill="url(#win)" stroke="url(#neon)" stroke-width="1.5" filter="url(#shadow)"/>
<path d="M0 16a16 16 0 0 1 16-16h{W - 32}a16 16 0 0 1 16 16v24H0z" fill="#1f2440"/>
<circle cx="26" cy="20" r="7" fill="#ff5f56"/><circle cx="50" cy="20" r="7" fill="#ffbd2e"/><circle cx="74" cy="20" r="7" fill="#27c93f"/>
<text x="{W / 2}" y="25" fill="#8b949e" font-family="{MONO}" font-size="13" text-anchor="middle">pruthviraj@ai-lab: ~/profile — zsh</text>
{body}
</g>
</svg>'''
    open(f"{OUT}/terminal.svg", "w").write(svg)


# ─────────────────────────── FOOTER ───────────────────────────
def footer():
    W, H = 1200, 300
    CX, CY, SC = W / 2, 150, 110
    TILT = (0.35, 0, 0.18)
    seg, lon = 36, 6

    def poly(points):
        return "M" + "L".join(f"{f(x)} {f(y)}" for x, y, _ in points) + "Z"

    # static latitude rings (invariant under Y spin)
    lat_d = ""
    for i in range(1, 6):
        th = math.pi * i / 6
        pts = [proj(rot((math.sin(th) * math.cos(2 * math.pi * j / seg), math.cos(th), math.sin(th) * math.sin(2 * math.pi * j / seg)), *TILT), CX, CY, SC) for j in range(seg)]
        lat_d += poly(pts)
    # meridians: spacing pi/lon, so one period = pi/lon of spin
    nfr = 16
    gf = []
    for k in range(nfr + 1):
        off = (math.pi / lon) * k / nfr
        d = ""
        for j in range(lon):
            ph = math.pi * j / lon + off
            pts = []
            for i in range(seg):
                th = 2 * math.pi * i / seg
                p = (math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph))
                # tilt only (spin is folded into ph)
                pts.append(proj(rot(p, *TILT), CX, CY, SC))
            d += poly(pts)
        gf.append(d)
    rv = [(math.cos(2 * math.pi * k / 64) * 1.55, 0, math.sin(2 * math.pi * k / 64) * 1.55) for k in range(64)]
    ring_d = poly([proj(rot(p, 0.32, 0, 0.25), CX, CY, SC) for p in rv])
    # orbiting dot
    orbit = []
    for i in range(61):
        t = 2 * math.pi * i / 60
        p = proj(rot((1.55 * math.cos(-t), 0, 1.55 * math.sin(-t)), 0.32, 0, 0.25), W / 2, 150, 110)
        orbit.append(f"{f(p[0])} {f(p[1])}")
    sat = (f'<circle r="6" fill="#22d3ee" filter="url(#softglow)"><animateMotion dur="6s" repeatCount="indefinite" path="M{"L".join(orbit)}"/></circle>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<defs>{GLOW}{SHIMMER_SPREAD}{NEON}
<radialGradient id="bg" cx="50%" cy="50%" r="70%"><stop offset="0" stop-color="#2a1458"/><stop offset="0.6" stop-color="#0f0a26"/><stop offset="1" stop-color="#05040d"/></radialGradient>
<radialGradient id="core" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#a78bfa" stop-opacity="0.45"/><stop offset="1" stop-color="#a78bfa" stop-opacity="0"/></radialGradient>
<clipPath id="round"><rect width="{W}" height="{H}" rx="22"/></clipPath>
</defs>
<g clip-path="url(#round)">
<rect width="{W}" height="{H}" fill="url(#bg)"/>
{stars(W, H, 70)}
<circle cx="{W / 2}" cy="150" r="150" fill="url(#core)"/>
<path d="{lat_d}" fill="none" stroke="url(#neon)" stroke-width="1.2" opacity="0.6"/>
{animated_path(gf, 2.5, "url(#neon)", 1.2, 'opacity="0.9"')}
<path d="{ring_d}" fill="none" stroke="#f472b6" stroke-width="1.6" filter="url(#glow)" opacity="0.8"/>
{sat}
{extruded_text(200, 140, "THANKS FOR", 34, 6, "shimmer", spacing=5)}
{extruded_text(200, 185, "VISITING", 34, 6, "shimmer", spacing=5)}
{extruded_text(W - 200, 140, "LET'S BUILD", 34, 6, "shimmer", spacing=5)}
{extruded_text(W - 200, 185, "TOGETHER", 34, 6, "shimmer", spacing=5)}
<text x="{W / 2}" y="282" fill="#8b949e" font-family="{MONO}" font-size="14" letter-spacing="3" text-anchor="middle">"Code is like humor. When you have to explain it, it's bad." — Cory House</text>
</g>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="22" fill="none" stroke="url(#neon)" stroke-width="2" opacity="0.7"/>
</svg>'''
    open(f"{OUT}/footer.svg", "w").write(svg)


hero()
terminal()
footer()
for slug, title, icon in [
    ("about", "WHO AM I", "🧑‍💻"), ("stack", "TECH ARSENAL", "🛠️"), ("city", "3D CONTRIBUTION CITY", "🏙️"),
    ("stats", "GITHUB ANALYTICS", "📊"), ("trophy", "TROPHY CABINET", "🏆"), ("projects", "FEATURED PROJECTS", "🚀"),
    ("snake", "CONTRIBUTION SNAKE", "🐍"), ("connect", "LET'S CONNECT", "💬"),
]:
    header(slug, title, icon)
for fn in sorted(os.listdir(OUT)):
    print(fn, os.path.getsize(f"{OUT}/{fn}") // 1024, "KB")
