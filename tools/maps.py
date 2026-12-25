#!/usr/bin/env python3
"""Draws the battle maps (original artwork, laid out from the adventure's descriptions) and works out their walls.
Everything is in metres. Needs Playwright (Chromium) and Pillow. Writes assets/maps/*.webp and tools/geometry.json."""
import io, json, math, pathlib, random
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
K = "#15161a"
FL = dict(plate=("#b9bcb4", "#a3a69e"), carpet=("#8d3440", "#7c2a36"), dark=("#5a5f66", "#4c5157"), tile=("#c7b7dc", "#b3a1cb"), lux=("#a57f58", "#94704b"), kitchen=("#d8dedd", "#bfc8c8"), bath=("#a9d3da", "#92c2ca"), grate=("#6b6f70", "#5b5f60"),
          stage=("#6d4a78", "#5d3d68"), wood=("#a3764a", "#8e653d"), blue=("#8fa3b8", "#7d92a8"), green=("#93ac8c", "#809a7a"), concrete=("#a8a69c", "#98968c"), upper=("#d3cfae", "#bfbb99"))
class Map:
    def __init__(s, name, w, h, p, bg="#1b1d22"):
        s.name, s.w, s.h, s.p, s.bg = name, w, h, p, bg
        s.floor, s.under, s.props, s.top, s.rects, s.gaps, s.doors, s.extra, s.lights = [], [], [], [], [], [], [], [], []
        s.rnd = random.Random(name)
    # ---- structure
    def room(s, x, y, w, h, f="plate", walls=True, t=1):
        a, b = FL[f]; s.floor.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{a}"/>')
        pat = {"grate": .5, "wood": .6, "lux": 0, "carpet": 0}.get(f, t)
        if pat:
            d = "".join(f"M{x+i*pat:.2f} {y}v{h}" for i in range(1, math.ceil(w / pat))) if f != "wood" else ""
            d += "".join(f"M{x} {y+i*pat:.2f}h{w}" for i in range(1, math.ceil(h / pat)))
            s.floor.append(f'<path d="{d}" stroke="{b}" stroke-width=".05" fill="none"/>')
        if walls: s.rects.append((x, y, w, h))
        return s
    def gap(s, x1, y1, x2, y2): s.gaps.append((x1, y1, x2, y2)); return s
    def door(s, x1, y1, x2, y2, kind="door", secret=False, locked=False): s.gaps.append((x1, y1, x2, y2)); s.doors.append((x1, y1, x2, y2, kind, secret, locked)); return s
    def wall(s, *pts, kind="wall"): 
        for a, b in zip(pts, pts[1:]): s.extra.append((*a, *b, kind))
        return s
    def segs(s):
        lines = {}
        for x, y, w, h in s.rects:
            for key, a, b in ((("h", y), x, x + w), (("h", y + h), x, x + w), (("v", x), y, y + h), (("v", x + w), y, y + h)): lines.setdefault((key[0], round(key[1], 3)), []).append((a, b))
        out = []
        for (o, c), iv in lines.items():
            iv.sort(); m = []
            for a, b in iv:
                if m and a <= m[-1][1] + 1e-6: m[-1][1] = max(m[-1][1], b)
                else: m.append([a, b])
            cuts = [(min(g[0], g[2]), max(g[0], g[2])) if o == "h" else (min(g[1], g[3]), max(g[1], g[3])) for g in s.gaps if (o == "h" and abs(g[1] - c) < 1e-6 and abs(g[3] - c) < 1e-6) or (o == "v" and abs(g[0] - c) < 1e-6 and abs(g[2] - c) < 1e-6)]
            for a, b in m:
                parts = [(a, b)]
                for ca, cb in cuts: parts = [q for pa, pb in parts for q in ((pa, min(pb, ca)), (max(pa, cb), pb)) if q[1] - q[0] > 1e-6]
                out += [(pa, c, pb, c, "wall") if o == "h" else (c, pa, c, pb, "wall") for pa, pb in parts]
        return out + s.extra
    # ---- drawing helpers (props sit above the floor with a soft shadow)
    def raw(s, t, layer="props"): getattr(s, layer).append(t); return s
    def box(s, x, y, w, h, f, r=.12, a=0, sw=.07, detail=""): return s.raw(f'<g transform="translate({x+w/2} {y+h/2}) rotate({a})"><rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" rx="{r}" fill="{f}" stroke="{K}" stroke-width="{sw}"/>{detail}</g>')
    def circ(s, x, y, r, f, sw=.07, layer="props"): return s.raw(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" stroke="{K}" stroke-width="{sw}"/>', layer)
    def line(s, d, c, w=.12, layer="props", dash="", op=1): return s.raw(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="{dash}" opacity="{op}"/>', layer)
    def poly(s, d, f, sw=.07, layer="props", op=1): return s.raw(f'<path d="{d}" fill="{f}" stroke="{K}" stroke-width="{sw}" stroke-linejoin="round" opacity="{op}"/>', layer)
    def desk(s, x, y, w, h, f="#7b6a4d", a=0): return s.box(x, y, w, h, f, .1, a, detail=f'<rect x="{-w/2+.12}" y="{-h/2+.12}" width="{max(.1,w-.24)}" height="{max(.1,h-.24)}" rx=".06" fill="#fff" opacity=".13"/>')
    def console(s, x, y, w, h, a=0, f="#4b5661"):
        d = "".join(f'<rect x="{-w/2+.18+i*.32:.2f}" y="{-h/2+.18+j*.3:.2f}" width=".18" height=".14" rx=".03" fill="{s.rnd.choice(["#5dff7a","#ffd23f","#ff5a4a","#6fd8ff","#23282e","#23282e"])}"/>' for i in range(int((w - .3) / .32)) for j in range(max(1, int((h - .25) / .3))))
        return s.box(x, y, w, h, f, .1, a, detail=d)
    def chair(s, x, y, f="#2f3a45"): return s.circ(x, y, .3, f, .06)
    def crate(s, x, y, w=1, h=1, f="#a8844f", a=0): return s.box(x, y, w, h, f, .05, a, detail=f'<path d="M{-w/2} {-h/2}L{w/2} {h/2}M{w/2} {-h/2}L{-w/2} {h/2}" stroke="{K}" stroke-width=".05" opacity=".55"/><rect x="{-w/2+.1}" y="{-h/2+.1}" width="{w-.2}" height="{h-.2}" fill="none" stroke="{K}" stroke-width=".04" opacity=".55"/>')
    def bed(s, x, y, w=1, h=2, f="#6d88a8"): return s.box(x, y, w, h, f, .1, detail=f'<rect x="{-w/2+.12}" y="{-h/2+.12}" width="{w-.24}" height=".42" rx=".1" fill="#f3efe2"/><path d="M{-w/2} {-h/2+.75}h{w}" stroke="{K}" stroke-width=".05"/>')
    def plant(s, x, y, r=.45, f="#4c7a3a"):
        return s.raw(f'<g transform="translate({x} {y})">' + "".join(f'<ellipse cx="{r*.62*math.cos(i*1.05):.2f}" cy="{r*.62*math.sin(i*1.05):.2f}" rx="{r*.55:.2f}" ry="{r*.28:.2f}" transform="rotate({i*60} {r*.62*math.cos(i*1.05):.2f} {r*.62*math.sin(i*1.05):.2f})" fill="{f}" stroke="{K}" stroke-width=".04"/>' for i in range(6)) + f'<circle r="{r*.25:.2f}" fill="#6b4a2c"/></g>')
    def stairs(s, x, y, w, h, vertical=False, up="+"):
        n = int((h if vertical else w) / .35); t = []
        for i in range(n):
            k = (i if up == "+" else n - i) / n; g = int(95 + 110 * k); q = (h if vertical else w) / n
            t.append(f'<rect x="{x if vertical else x+i*q:.3f}" y="{y+i*q if vertical else y:.3f}" width="{w if vertical else q:.3f}" height="{q if vertical else h:.3f}" fill="rgb({g},{g},{g-8})" stroke="{K}" stroke-width=".04"/>')
        return s.raw("".join(t), "under")
    def rug(s, x, y, w, h, f, g): return s.raw(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx=".2" fill="{f}" stroke="{g}" stroke-width=".18"/><rect x="{x+.35}" y="{y+.35}" width="{w-.7}" height="{h-.7}" rx=".1" fill="none" stroke="{g}" stroke-width=".06"/>', "under")
    def stain(s, x, y, r, f, op=.5):
        pts = [(x + math.cos(t) * r * s.rnd.uniform(.6, 1.1), y + math.sin(t) * r * s.rnd.uniform(.6, 1.1)) for t in [i * math.tau / 9 for i in range(9)]]
        d = "M" + " ".join(f"{(a[0]+b[0])/2:.2f} {(a[1]+b[1])/2:.2f}Q{b[0]:.2f} {b[1]:.2f}" if not i else f"{(a[0]+b[0])/2:.2f} {(a[1]+b[1])/2:.2f}Q{b[0]:.2f} {b[1]:.2f}" for i, (a, b) in enumerate(zip(pts, pts[1:] + pts[:1])))
        a, b = pts[0], pts[1]; d += f" {(a[0]+b[0])/2:.2f} {(a[1]+b[1])/2:.2f}"
        return s.raw(f'<path d="{d}" fill="{f}" opacity="{op}"/>', "under")
    def water(s, x, y, w, h, f="#2f5f63", hi="#4d8a86", rx=.3):
        s.raw(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{f}"/>', "under")
        for _ in range(int(w * h / 2.2)):
            a, b = x + s.rnd.uniform(.2, max(.3, w - 1.1)), y + s.rnd.uniform(.25, max(.3, h - .25)); s.line(f"M{a:.2f} {b:.2f}q.2 -.14 .4 0t.4 0", hi, .06, "under", op=.7)
        return s
    def pipe(s, d, f="#7c868d", w=.34, layer="top"): s.line(d, K, w + .12, layer); s.line(d, f, w, layer); return s.line(d, "#ffffff", w * .22, layer, op=.35)
    def light(s, x, y, dim, bright=0, color=None, alpha=.35, anim=None): s.lights.append(dict(x=x, y=y, dim=dim, bright=bright, color=color, alpha=alpha, anim=anim)); return s
    def arrow(s, x, y, a, f="#e8c313"): return s.raw(f'<path transform="translate({x} {y}) rotate({a})" d="M-.9-.25h1v-.4L.9 0 .1.65v-.4h-1z" fill="{f}" stroke="{K}" stroke-width=".06" opacity=".85"/>', "under")
    # ---- output
    def svg(s):
        sg = s.segs(); T = .3; W, H = s.w * s.p, s.h * s.p
        seg = lambda q, c, w: f'<path d="M{q[0]} {q[1]}L{q[2]} {q[3]}" stroke="{c}" stroke-width="{w}" stroke-linecap="square"/>'
        solid = [q for q in sg if q[4] == "wall"]; rail = [q for q in sg if q[4] == "rail"]; glass = [q for q in sg if q[4] == "window"]
        dr = ""
        for x1, y1, x2, y2, kind, secret, locked in s.doors:
            if secret: dr += seg((x1, y1, x2, y2), K, T) + seg((x1, y1, x2, y2), "#3a3e45", T * .5); continue
            col = dict(door="#c98f2e", double="#c98f2e", armoured="#c2362b", glass="#9fd6e4", blue="#2b62c9", hatch="#7e8d5a", weak="#7a7a74")[kind]
            dr += f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{K}" stroke-width="{T+.12}"/><path d="M{x1} {y1}L{x2} {y2}" stroke="{col}" stroke-width="{T-.06}"/>'
            if kind in ("double", "armoured", "glass"): mx, my = (x1 + x2) / 2, (y1 + y2) / 2; dr += f'<circle cx="{mx}" cy="{my}" r=".09" fill="{K}"/>'
        base = "".join(f'<rect x="{x-.5}" y="{y-.5}" width="{w+1}" height="{h+1}" rx=".3" fill="#2a2d33"/>' for x, y, w, h in s.rects)
        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {s.w} {s.h}"><defs>
<pattern id="h" width="1" height="1" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="1" height="1" fill="{s.bg}"/><path d="M0 0v1" stroke="#fff" stroke-width=".12" opacity=".045"/></pattern>
<filter id="n" x="0" y="0" width="1" height="1"><feTurbulence type="fractalNoise" baseFrequency=".011" numOctaves="4" seed="{len(s.name)}"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.5 0 0 0 -.62"/></filter>
<filter id="n2" x="0" y="0" width="1" height="1"><feTurbulence type="fractalNoise" baseFrequency=".6" numOctaves="2" seed="4"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1 0 0 0 -.42"/></filter>
<filter id="s" x="-.05" y="-.05" width="1.1" height="1.1"><feDropShadow dx="{.12*s.p}" dy="{.16*s.p}" stdDeviation="{.07*s.p}" flood-opacity=".5"/></filter>
<filter id="w" x="-.05" y="-.05" width="1.1" height="1.1"><feDropShadow dx="{.14*s.p}" dy="{.2*s.p}" stdDeviation="{.12*s.p}" flood-opacity=".6"/></filter></defs>
<rect width="{s.w}" height="{s.h}" fill="url(#h)"/>{base if not getattr(s, 'outdoor', False) else ''}{"".join(s.floor)}{"".join(s.under)}
<rect width="{s.w}" height="{s.h}" filter="url(#n)" opacity=".38"/><rect width="{s.w}" height="{s.h}" filter="url(#n2)" opacity=".22"/>
<g style="filter:url(#s)">{"".join(s.props)}</g><g style="filter:url(#w)">{"".join(seg(q, K, T + .1) for q in solid)}{"".join(seg(q, "#4a4f57", T - .06) for q in solid)}{"".join(seg(q, K, .2) + seg(q, "#9fd6e4", .1) for q in glass)}{"".join(seg(q, K, .16) + seg(q, "#e0b93a", .07) for q in rail)}{dr}</g><g style="filter:url(#s)">{"".join(s.top)}</g></svg>'''

M = {}
def new(*a, **k): m = Map(*a, **k); M[m.name] = m; return m

# ------------------------------------------------------------------ Troubleshooter HQ
m = new("hq", 60, 38, 50)
m.room(3, 4, 30, 30, "carpet").room(33, 4, 5, 8, "dark", False); m.rects.append((33, 4, 5, 8))
m.room(38, 6, 14, 3, "tile").room(49, 9, 3, 7, "tile").room(46.5, 16, 8, 20, "carpet"); m.gap(49, 9, 52, 9)
m.door(33, 6.5, 33, 9.5, "blue"); m.gap(33, 6.5, 33, 9.5); m.doors.pop(); m.door(38, 6.8, 38, 8.2, "blue"); m.door(49, 16, 52, 16, "armoured")
m.door(16, 4, 20, 4, "glass", locked=True); m.door(16, 34, 20, 34, "glass"); m.door(54.5, 30, 54.5, 32)
for x, y, r in ((9, 12, 1.2), (24, 26, 1.6), (13, 28, .9), (28, 15, .8), (50, 24, 1), (52, 28, .7), (48.5, 31, .9)): m.stain(x, y, r, "#3b0f14")
for x, y in ((8, 24), (21, 14), (27, 30)): m.box(x, y, 2.2, 1.5, "#6f6a4a", .02, m.rnd.randint(-20, 20), .03)
m.console(21.5, 5, 5, 1.6); m.chair(24, 7.2); [m.console(27.6 + i * 1.35, 4.4, 1.1, .9) or m.chair(28.1 + i * 1.35, 5.8) for i in range(4)]
m.box(35, 9.4, 1.8, 1.8, "#2f3d55", detail='<rect x="-.65" y="-.65" width="1.3" height=".8" rx=".1" fill="#9fe0ea" opacity=".8"/><circle cx="-.35" cy=".45" r=".18" fill="#111"/><circle cx=".35" cy=".45" r=".18" fill="#111"/>')
for x in (6, 30):
    for y in (18, 24, 30): m.circ(x, y, .55, "#6d7178")
m.rug(11, 15, 14, 8, "#5c1f2a", "#d9b23c"); m.raw('<circle cx="18" cy="19" r="2.6" fill="#d9b23c" opacity=".9"/><circle cx="18" cy="19" r="1.9" fill="#5c1f2a"/><circle cx="18" cy="19" r=".8" fill="#d9b23c"/>', "under")
m.box(46.9, 33.2, 7.2, 2.2, "#2b2622", .05); [m.box(47.2 + i * 1.4, 33.4, 1.15, 1.7, "#a9d3da", .1, detail='<circle r=".33" fill="#2b2622" opacity=".6"/>') for i in range(5)]
m.line("M47 27.5h7", "#2a2a2a", .35, "under"); m.line("M47 27.5h7", "#777", .35, "under", ".08 .2")
m.box(44.6, 6.6, 1.1, .7, "#444", 0)
m.light(50.5, 32, 14, 7, "#fff4d0", .3)

# ------------------------------------------------------------------ Rasterman's studio
m = new("tv-studio", 34, 20, 100)
m.room(3, 1, 4, 18, "upper").room(1, 8, 2, 4, "upper", False); m.rects.append((-1, 8, 4, 4)); m.gaps.append((3, 8, 3, 12)); m.doors.append((3, 8, 3, 12, "double", False, False))
m.room(7, 4, 24, 12, "dark"); m.gap(7, 8.5, 7, 11.5); m.gap(3, 1, 7, 1)
m.wall((7, 8.5), (7, 11.5), kind="none"); m.extra.pop()
m.stairs(7.15, 8.5, 3.6, 3, up="-"); m.wall((7, 8.5), (10.75, 8.5), kind="rail").wall((7, 11.5), (10.75, 11.5), kind="rail")
m.door(18, 16, 20, 16, "double"); m.door(24, 4, 25.4, 4); m.door(31, 9.3, 31, 10.7); m.door(4.2, 19, 5.8, 19)
m.raw('<rect x="7.4" y="4.4" width="3.2" height="2.6" fill="#e9a5c4"/><rect x="7.4" y="13" width="3.6" height="2.6" fill="#7fc7d9"/>', "under")
m.box(7.5, 4.3, 3.2, .35, "#d9427e", 0).box(8, 5.4, 1.6, .7, "#f2e3c2").crate(10.9, 4.4, 1.1, 1.1).crate(11.2, 5.7, .8, .8, a=14).box(7.5, 15.4, 3.6, .3, "#2b8fb0", 0).box(8.2, 13.4, 1.4, 1.4, "#ece8da", .7).crate(11.4, 14.2, 1.3, 1.3, a=-9).crate(11.6, 13, .9, .9)
[m.console(14.8 + i * 1.25, 4.25, 1.15, .9, f="#39424b") for i in range(6)]
[m.console(26 + i * 1, 4.25, .92, 1.2, f="#565b3f") for i in range(5)]
m.crate(13.2, 11.6, 1.2, 1.2).crate(14.5, 11.8, 1.1, 1.1, a=6).crate(13.6, 12.9, 1.4, .9, a=-4).crate(15.4, 12.9, 1, 1, a=20)
m.raw('<path d="M18 7l6-.6.6 5.4-6 .8z" fill="#e7e2cf" stroke="#15161a" stroke-width=".05"/><path d="M18 7l6-.6-.2-.5-6 .6z" fill="#c23b6b" stroke="#15161a" stroke-width=".05"/>', "under")
for x, y, a in ((17.2, 13.6, -60), (20.6, 13.9, -95), (25.2, 8.4, 170)): m.raw(f'<g transform="translate({x} {y}) rotate({a})"><path d="M0 0l-.8.7M0 0l-.8-.7M0 0L.2.9" stroke="{K}" stroke-width=".09"/><rect x="-.5" y="-.28" width=".95" height=".56" rx=".1" fill="#303842" stroke="{K}" stroke-width=".06"/><circle cx=".6" cy="0" r=".22" fill="#7fd4ff" stroke="{K}" stroke-width=".05"/></g>')
for x, y in ((17.4, 5.9), (25.3, 6.2), (25.4, 12.7)): m.circ(x, y, .32, "#fff3b0"); m.light(x, y, 6, 3, "#fff0c0", .3)
m.console(26.6, 11.2, 3.4, 1, 0).console(26, 12.3, 1, 2.2, 0).console(29.4, 12.3, 1, 2.2, 0); [m.chair(x, 12.8) for x in (27.5, 28.6)]
for d, c in (("M16 5.2q2 3 1.4 5t2 4.4", "#c33"), ("M20 5.1q-1 4 3 5t3.6 1.8", "#3a8df0"), ("M27.5 5.5q-3 1-2.4 3t2.6 2.6", "#e8c313"), ("M13 14.2q6 2 13-.4", "#2a8a3e"), ("M28.5 5.5q2 3 0 5.6", "#c33"), ("M15 5.2q-3 2 0 6", "#222"), ("M10.8 9q4-1 6 1t8 3", "#222")): m.line(d, c, .07, "under")
for x, y in ((23, 14.4), (16.4, 15.3), (12.4, 7.6)): m.circ(x, y, .2, "#d22")
m.arrow(2, 10, 0).arrow(5, 2.2, 90, "#ef4fa0")

# ------------------------------------------------------------------ Food vats
m = new("food-vats", 72, 28, 50)
m.room(4, 4, 64, 20, "grate")
for i, (c, hi) in enumerate((("#c9b27a", "#e4d3a2"), ("#5f9a4e", "#8bc276"), ("#4a78b0", "#7ba6d6"), ("#a8483f", "#d2776c"), ("#8f918c", "#b9bbb5"))):
    x = 11 + i * 12.5
    m.circ(x, 14, 5.4, "#646c72", .1); m.circ(x, 14, 4.9, c, .1)
    for _ in range(26):
        t, r = m.rnd.uniform(0, math.tau), 4.5 * math.sqrt(m.rnd.random()); q = m.rnd.uniform(.12, .55)
        if r + q < 4.6: m.raw(f'<circle cx="{x+r*math.cos(t):.2f}" cy="{14+r*math.sin(t):.2f}" r="{q:.2f}" fill="{hi}" opacity=".65"/><circle cx="{x+r*math.cos(t)-q*.3:.2f}" cy="{14+r*math.sin(t)-q*.3:.2f}" r="{q*.25:.2f}" fill="#fff" opacity=".7"/>')
def walkway(m, x, y, w, h):
    v = h > w; ln = "".join((f"M{x} {y+j*.4:.2f}h{w}" if v else f"M{x+j*.4:.2f} {y}v{h}") for j in range(1, int((h if v else w) / .4)))
    m.raw(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#3a3f45" fill-opacity=".82" stroke="#e0b93a" stroke-width=".12"/><path d="{ln}" stroke="#8b949b" stroke-width=".05" opacity=".8"/>', "top")
walkway(m, 5, 7.2, 62, 1.4); walkway(m, 5, 19.4, 62, 1.4)
for x in (17.25, 29.75, 42.25, 54.75): walkway(m, x - .7, 8.6, 1.4, 10.8)
for x in (11, 61): walkway(m, x - .5, 8.6, 1, 4)
m.raw(f'<path d="M30 4.2h12l-1 3.4H31z" fill="#9fd6e4" fill-opacity=".85" stroke="{K}" stroke-width=".16"/><path d="M31 5h10M32 6h8" stroke="#2f6f80" stroke-width=".1"/>', "top")
for x in (4.6, 20, 27, 45, 52, 66.6): m.raw("".join(f'<path d="M{x-.4} {4.5+j*.35:.2f}h.8" stroke="#ddd" stroke-width=".09"/>' for j in range(8)), "top")
[m.console(6.5 + i * 3.1, 22.7, 2.3, .9) for i in range(20) if not 26 < 6.5 + i * 3.1 < 46 and i % 5 != 3]; [m.console(8 + i * 3.6, 4.35, 2.2, .8) for i in range(6)]; [m.console(46 + i * 3.6, 4.35, 2.2, .8) for i in range(6)]
m.pipe("M4.5 10.4h8V4.5", "#b0653a", .5); m.pipe("M23.5 23.6v-9.6h5", "#7c868d", .45); m.pipe("M48.5 4.4v12h4", "#5a8a5c", .5); m.pipe("M67.6 17h-6v6.6", "#a8483f", .45)
for x in (12, 24, 36, 48, 60): m.door(x, 24, x + 2.4, 24, "double")
m.door(4, 12.8, 4, 15.2, "double"); m.door(68, 12.8, 68, 15.2, "double"); m.door(15.6, 4, 17.2, 4); m.door(57, 4, 58.6, 4)

# ------------------------------------------------------------------ Safe house
m = new("safe-house", 40, 30, 80)
m.room(0, 23, 11, 3, "dark").room(8, 18, 3, 5, "dark").room(8, 15, 6, 3, "dark"); m.gap(0, 23, 0, 26); m.gap(8, 23, 11, 23); m.gap(8, 18, 11, 18)
m.door(8, 22.2, 11, 22.2, "armoured"); m.door(8, 18.4, 11, 18.4, "armoured"); m.door(14, 15, 14, 18, "armoured", locked=True)
m.room(14, 11.5, 10, 10, "concrete"); m.gap(14, 15, 14, 18)
m.room(24, 15, 7, 3, "dark"); m.stairs(24.2, 15.05, 6, 2.9, up="+"); m.door(24, 15, 24, 18, "door", secret=True)
m.room(31, 13, 3, 5, "dark"); m.gap(31, 15, 31, 18); m.door(31.6, 13, 33.4, 13)
m.room(25, 3, 10, 10, "lux").room(17, 3, 8, 5, "kitchen").room(17, 8, 8, 3.5, "lux") if 0 else None
m.room(25, 4, 10, 9, "lux"); m.room(25, 0.6, 5, 3.4, "kitchen"); m.room(30, 0.6, 6.5, 3.4, "lux"); m.room(35, 6, 4, 4, "bath")
m.door(26.6, 4, 28, 4); m.door(31.6, 4, 33, 4); m.door(35, 7.2, 35, 8.6, "armoured")
m.rug(27, 6, 6, 5, "#7a2d3b", "#e0b93a"); m.box(27.6, 9.4, 2.4, 1.1, "#c9743a", .3).box(31.2, 7, 1.3, 1.3, "#c9743a", .35).box(29, 7.6, 1.3, .8, "#6b4a2c")
m.box(25.3, 5, .3, 2.6, "#7fd4ff", .02).box(25.3, 8.6, .3, 2.6, "#8fd08a", .02); m.box(33.6, 11.5, .9, .9, "#6b4a2c")
m.box(25.2, .8, .95, .9, "#f1f3f3", .1, detail='<circle r=".28" fill="#9fd6e4" stroke="#15161a" stroke-width=".05"/>').box(26.3, .8, .95, .9, "#f1f3f3", .1, detail='<path d="M-.3-.2h.6M-.3 0h.6" stroke="#15161a" stroke-width=".05"/>').box(27.4, .8, .95, .9, "#d7dadb", .1, detail='<circle cx="-.2" cy="-.15" r=".13" fill="#333"/><circle cx=".2" cy="-.15" r=".13" fill="#333"/>').box(28.5, .8, 1.2, .9, "#e9e2d2", .1)
m.bed(33.2, .8, 1.9, 2.1, "#8a45a8"); m.box(36.05, 1.1, .3, 1.8, "#7fd4ff", .02); m.door(36.5, 1, 36.5, 3, "weak", secret=True); m.door(26, .6, 26.01, .6) if 0 else None
m.box(36.9, 6.3, 1.9, .9, "#fff", .35).circ(38.3, 9.2, .4, "#fff")
m.desk(15.2, 12.6, 1.2, 2.6).desk(15.2, 18.2, 1.2, 2.6); m.chair(16.9, 13.9).chair(16.9, 19.5); m.box(15.5, 13, .5, .3, "#222").box(15.5, 14.2, .7, .25, "#a33").box(15.5, 18.8, .7, .25, "#333").box(15.4, 19.8, .8, .3, "#4f5d33")
m.crate(22.3, 11.9, 1.3, 1.3).crate(22.5, 13.4, 1, 1).box(20, 20.4, 2.6, .8, "#777"); m.pipe("M0 25.5h10.4V15.6", "#7c868d", .3); m.pipe("M0 23.5h8.6V15.4h5.2", "#b0653a", .22)
for y in (19.2, 20.2, 21.2): m.circ(8.3, y, .13, "#111", .04).circ(10.7, y, .13, "#111", .04)
m.line("M8 22.2h3M8 18.4h3", "#e8c313", .12, "under", ".2 .2"); m.arrow(2, 24.5, 180); m.chair(32.5, 16.6, "#8a45a8")
m.light(19, 16.5, 10, 5, "#fff0d0", .3).light(30, 8.5, 9, 5, "#ffe2b0", .35).light(5, 24.5, 5, 1, "#ffb05a", .3).light(9.5, 20, 4, 2, "#ff5a4a", .3).light(28, 2.2, 4, 2, "#fff0d0", .3).light(33, 2.2, 4, 2, "#ffcadf", .3).light(37, 8, 4, 2, "#e0f8ff", .3).light(28, 16.5, 5, 2, "#ffe2b0", .3)

# ------------------------------------------------------------------ The tunnel
m = new("tunnel", 72, 44, 50, "#17191c")
R = [(4, 4, 6, 6), (10, 5, 12, 4), (22, 4, 12, 10), (34, 7, 10, 4), (44, 5, 6, 10), (50, 7, 12, 4), (62, 4, 6, 7), (45, 15, 4, 9), (34, 20, 11, 4), (24, 17, 10, 10), (12, 20, 12, 4), (4, 18, 8, 9), (6, 27, 4, 9), (10, 32, 14, 4), (24, 29, 13, 11), (37, 33, 10, 4), (47, 31, 9, 8), (56, 33, 12, 4)]
for q in R: m.room(*q, "grate" if q[2] > 5 and q[3] > 5 else "dark")
for g in ((10, 5, 10, 9), (22, 5, 22, 9), (34, 7, 34, 11), (44, 7, 44, 11), (50, 7, 50, 11), (62, 7, 62, 11), (45, 15, 49, 15), (45, 20, 45, 24), (34, 20, 34, 24), (24, 20, 24, 24), (12, 20, 12, 24), (6, 27, 10, 27), (10, 32, 10, 36), (24, 32, 24, 36), (37, 33, 37, 37), (47, 33, 47, 37), (56, 33, 56, 37)): m.gap(*g)
m.door(10, 5.4, 10, 8.6, "hatch"); m.door(68, 33.6, 68, 36.4, "hatch")
m.circ(7, 7, 2.6, "#2b2e31", .12); m.raw("".join(f'<circle cx="7" cy="7" r="{r}" fill="none" stroke="#6b7278" stroke-width=".1"/>' for r in (.6, 1.2, 1.8, 2.3)) + '<path d="M4.4 7h5.2M7 4.4v5.2" stroke="#6b7278" stroke-width=".1"/>'); m.light(7, 7, 6, 2, "#ff4a30", .35)
m.water(22.3, 4.3, 11.4, 9.4); m.box(22, 6.3, 12.2, 1.4, "#6d7378", .02, detail='<path d="' + "".join(f"M{-6+i*.5} -.7v1.4" for i in range(1, 24)) + '" stroke="#15161a" stroke-width=".05" opacity=".5"/>')
m.circ(65, 6.2, 2, "#3b4046", .14); m.raw("".join(f'<path transform="translate(65 6.2) rotate({a})" d="M0 0Q.9-.6 1.8-.2 1.2.6 0 0z" fill="#b9c4cc" stroke="{K}" stroke-width=".07"/>' for a in range(0, 360, 60))).circ(65, 6.2, .35, "#a33"); m.box(60.6, 7.1, .9, .5, "#8a8f3a").line("M52 9h9", "#e8c313", .1, "under", ".3 .3")
m.raw("".join(f'<circle cx="29" cy="22" r="{r}" fill="none" stroke="#7f858b" stroke-width=".9"/><circle cx="29" cy="22" r="{r}" fill="none" stroke="#2b2e31" stroke-width=".08" stroke-dasharray=".4 .3"/>' for r in (4.3, 3.1, 1.9)), "under"); m.box(28.3, 21.3, 1.4, 1.4, "#22262a", .05, detail='<path d="M-.4-.4h.8v.8h-.8z" fill="none" stroke="#e0b93a" stroke-width=".08"/>'); [m.box(x, y, 1.1, .5, c, .24, a) for x, y, c, a in ((31.6, 19, "#3a8df0", 40), (26, 24.6, "#c33", -30), (32, 24, "#d9a22a", 100))]
m.water(4.4, 18.4, 7.2, 8.2, "#51612f", "#8a9a4c"); m.pipe("M8 17.6v9.8", "#7c868d", .4)
for x, y, w, h, a in ((13.5, 32.4, 2.4, 1, 20), (15.2, 33.6, 2, 1.4, -14), (17, 32.6, 1.6, 1.8, 35), (18.4, 34.2, 1.9, 1, 5), (14.4, 34.8, 1.3, .8, 60)): m.box(x, y, w, h, "#7d7466", .1, a)
m.poly("M24 29h13v3.4l-3 .6-2-1.6-3 1.2-2.4-1.4L24 33z", "#4a463d", .08, "under", .8)
m.water(48, 32, 7, 6, "#5b4a7a", "#8a78b8"); 
for a, b, c, d in ((38, 33.4, 8, .25), (57, 36.3, 10, .3), (13, 20.4, 10, .25), (35, 23.4, 9, .3), (11, 5.4, 10, .25), (35, 10.4, 8, .3)): m.pipe(f"M{a} {b}h{c}", m.rnd.choice(["#7c868d", "#b0653a", "#5a8a5c"]), d)
for x, y, r in ((16, 7, 1.2), (39, 9, 1), (46.5, 11, 1.4), (47, 19, 1), (38, 22, 1.3), (18, 22, 1), (30, 35, 1.8), (62, 35, 1.2), (41, 35, 1)): m.stain(x, y, r, "#1f3b2a", .55)
m.crate(45, 5.6, 1, 1, "#6b5a3a").box(47.6, 13, 1.4, .8, "#8a5a2b", .1).plant(26, 38, .6, "#6a8a3a").plant(34, 30.4, .5, "#6a8a3a").plant(48, 14, .4, "#6a8a3a"); m.arrow(66, 35, 0)

# ------------------------------------------------------------------ Reactor lower level
m = new("nuke-plant", 52, 38, 70)
m.room(18, 24, 8, 7, "blue").room(20, 31, 4, 7, "dark"); m.door(20.8, 31, 23.2, 31, "hatch"); m.gap(20, 38, 24, 38)
m.room(4, 20.5, 40, 3.5, "concrete"); m.gap(4, 20.5, 4, 24)
m.raw("".join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#6f6a60" stroke="{K}" stroke-width=".07" transform="rotate({a} {x} {y})"/>' for x, y, w, h, a in ((3.6, 20.8, 2, 1.4, 12), (4.4, 22.4, 1.8, 1.2, -18), (5.6, 21.2, 1.2, 1, 30), (3.8, 23, 1.4, .8, 6))))
m.room(4, 13, 7, 7.5, "lux").room(4, 6, 7, 7, "wood").room(11, 13, 7, 7.5, "wood"); m.room(18, 6, 12, 14.5, "green").room(30, 6, 14, 14.5, "stage").room(11, 6, 7, 7, "kitchen")
m.door(7, 20.5, 8.4, 20.5); m.door(4 + 7, 9, 11, 10.4) ; m.door(14, 20.5, 15.4, 20.5); m.door(13.5, 13, 14.9, 13); m.door(23, 20.5, 25, 20.5, "double"); m.door(36, 20.5, 38, 20.5, "double"); m.door(20.8, 24, 23.2, 24, "double"); m.door(18, 9, 18, 10.4)
m.room(30, 24, 8, 6, "bath").room(30, 30, 3, 4, "dark").room(24.5, 30.8 + 1.2, 0, 0, "dark", False); m.door(33, 24, 35, 24); m.door(30.6, 30, 32.4, 30); m.room(33, 30, 9, 7, "dark"); m.door(33, 31.4, 33, 33, "armoured", locked=True)
m.room(44, 13, 4, 14, "concrete"); m.gap(44, 20.5, 44, 24); m.room(44, 7, 4, 6, "dark"); m.stairs(44.2, 7.2, 3.6, 5.6, True, "-"); m.door(44.8, 13, 47.2, 13); m.room(44, 27, 4, 4, "blue"); m.door(44.8, 27, 47.2, 27, "armoured")
m.bed(4.4, 13.4, 1.4, 2.2, "#4f7a43").box(8.2, 13.3, 2.4, 1, "#8fd4e8", .1, detail='<circle cx="-.6" cy="0" r=".12" fill="#f63"/><circle cx=".3" cy=".2" r=".12" fill="#36f"/><path d="M.7 0q.3-.2.5 0" stroke="#282" stroke-width=".08" fill="none"/>').desk(4.6, 18.4, 2.4, 1.2)
m.bed(4.4, 6.4, 1.2, 2.1, "#8a5a2b").bed(6.6, 6.4, 1.2, 2.1, "#8a5a2b").crate(9.4, 6.4, 1.2, 1.2).bed(11.4, 13.4, 1.2, 2.1, "#8a5a2b").bed(16.4, 13.4, 1.2, 2.1, "#8a5a2b").crate(16.6, 19, 1, 1)
m.console(11.4, 6.3, 5, 1, f="#c3c8c8").desk(13, 9.2, 3, 1.4, "#c7b08a")
for i in range(5): m.bed(18.6 + i * 2.2, 6.5, 1.1, 2.1, "#7f8f6a"); m.bed(18.6 + i * 2.2, 15.8, 1.1, 2.1, "#7f8f6a")
[m.box(32 + i * 2, 12 + j * 1.9, 1.5, .5, "#5a4632", .1) for i in range(5) for j in range(4) if (i, j) not in ((2, 3),)]; m.box(32, 6.6, 10, 2.8, "#8e653d", .05).box(36, 7.2, 2, .9, "#4f7a43")
m.desk(19.5, 28, 5, 1.3, "#6d757c").console(20, 28.2, 4, .9); m.chair(22, 27.2); [m.plant(x, y, .5, "#8a8a3a") for x, y in ((18.8, 24.8), (25.2, 24.8), (25.2, 30.2), (28.6, 19.6), (30.8, 19.8), (43.2, 6.8), (10.3, 19.8))]
[m.box(30.4, 24.6 + i * .9, .6, .8, "#cfe3e6") for i in range(6)]; m.circ(36.8, 25, .35, "#9aa3aa").circ(36.8, 27, .35, "#9aa3aa").circ(36.8, 29, .35, "#9aa3aa")
[m.crate(37.6 + (i % 3) * 1.3, 30.5 + (i // 3) * 1.4, 1.1, 1.1, ["#a8844f", "#7f8f6a", "#8a6a8a"][i % 3], m.rnd.randint(-8, 8)) for i in range(6)]; m.box(33.6, 34.9, 3, 1.4, "#3a3a3a", .1); m.box(39, 34.6, .7, .7, "#0d0d10", .02)
for x, y in ((9, 21.2), (27, 20.8), (41, 23.4)): m.box(x, y, 1, .14, "#e8c313", 0)
for x, y, r in ((14, 22.4, 1), (29, 22, 1.3), (39, 21.8, .9)): m.stain(x, y, r, "#4a5a2a", .4)
m.light(22, 27.5, 8, 3, "#e8f0c0", .3).light(12, 22.2, 7, 2, "#e8e0b0", .25).light(27, 22.2, 7, 2, "#e8e0b0", .25).light(40, 22.2, 7, 2, "#e8e0b0", .25).light(24, 12, 9, 3, "#e8f0c0", .25).light(37, 12, 9, 4, "#ffd9a0", .3).light(7.5, 16.5, 5, 2, "#bfe8f0", .3).light(14.5, 9, 5, 2, "#fff0d0", .3).light(34, 27, 6, 2, "#d0f0f0", .3).light(37.5, 33.5, 6, 2, "#ffb05a", .25).light(46, 17, 6, 2, "#e8e0b0", .25)

# ------------------------------------------------------------------ Reactor dome
m = new("reactor-dome", 40, 40, 70)
m.raw('<circle cx="20" cy="20" r="16.4" fill="#2a2d33"/><circle cx="20" cy="20" r="15.6" fill="#8f949a"/><circle cx="20" cy="20" r="14" fill="none" stroke="#787d83" stroke-width="2.6" stroke-dasharray=".08 .9"/><circle cx="20" cy="20" r="12" fill="#0c2b36"/>', "floor")
m.raw('<defs><radialGradient id="pool"><stop offset="0" stop-color="#56d6ff" stop-opacity=".95"/><stop offset=".45" stop-color="#1f7da8" stop-opacity=".7"/><stop offset="1" stop-color="#0c2b36" stop-opacity="0"/></radialGradient></defs><circle cx="20" cy="20" r="11.9" fill="url(#pool)"/><circle cx="20" cy="20" r="12" fill="none" stroke="#15161a" stroke-width=".25"/>', "under")
for i in range(70):
    t, r = m.rnd.uniform(0, math.tau), 11 * math.sqrt(m.rnd.random()); m.line(f"M{20+r*math.cos(t)-.4:.2f} {20+r*math.sin(t):.2f}q.2-.14.4 0t.4 0", "#a8ecff", .06, "under", op=.5)
for a in (25, 80, 130, 200, 250, 310): t = math.radians(a); m.pipe(f"M{20+11.6*math.cos(t):.2f} {20+11.6*math.sin(t):.2f}L{20+7.6*math.cos(t+.2):.2f} {20+7.6*math.sin(t+.2):.2f}", "#5f7b80", .4, "under")
for i in range(26):
    a = i * 360 / 26 + 6
    if min(abs((a - q + 180) % 360 - 180) for q in (0, 180)) < 9: continue
    t = math.radians(a); m.console(20 + 14.9 * math.cos(t) - 1.1, 20 + 14.9 * math.sin(t) - .4, 2.2, .8, a + 90)
m.raw(f'<g stroke="{K}" stroke-width=".07" fill="#9aa0a6">' + "".join(f'<rect x="{x+i*.42:.2f}" y="18.9" width=".42" height="2.2" fill="rgb({g},{g},{g})"/>' for x, rev in ((8.2, 0), (25, 1)) for i in range(16) for g in [int(110 + 100 * ((15 - i) if rev else i) / 16)]) + '</g>', "props")
m.box(15, 15, 10, 10, "#8d949a", .05, detail='<path d="' + "".join(f"M{-5+i*.5} -5v10M-5 {-5+i*.5}h10" for i in range(1, 20)) + '" stroke="#4e555b" stroke-width=".05"/><rect x="-5" y="-5" width="10" height="10" fill="none" stroke="#fff2b0" stroke-width=".22"/>')
m.desk(15.6, 15.6, 3, 1.1, "#6d757c").console(21.4, 15.5, 3, 1).console(15.5, 23.4, 2.6, 1).box(22.6, 22.8, 1.6, 1.6, "#6d757c")
m.raw(f'<rect x="19.2" y="19.2" width="1.6" height="1.6" rx=".1" fill="#dfe9b8" stroke="{K}" stroke-width=".1"/><path d="M19.55 19.2v1.6M20.45 19.2v1.6M19.55 19.5h.9M19.55 19.85h.9M19.55 20.2h.9M19.55 20.55h.9" stroke="{K}" stroke-width=".09"/>', "props")
m.box(1.2, 18, 3.4, 4, "#5a6168", .1, detail='<path d="M0-2v4" stroke="#15161a" stroke-width=".1"/><path d="M-.9-.5l.4-.6.4.6M.4.5l.4.6.4-.6" fill="none" stroke="#e8c313" stroke-width=".15"/>'); m.stairs(35.4, 18, 3.6, 4, up="-")
n = 40; ring = lambda r, i: (round(20 + r * math.cos(i * math.tau / n), 3), round(20 + r * math.sin(i * math.tau / n), 3))
for i in range(n):
    if i in (39, 0): continue
    if i in (19, 20): continue
    m.wall(ring(15.6, i), ring(15.6, i + 1))
    if i % 4 != 1 and i not in (1, 18, 21, 38): m.raw(f'<path d="M{ring(12,i)[0]} {ring(12,i)[1]}L{ring(12,i+1)[0]} {ring(12,i+1)[1]}" stroke="#e0b93a" stroke-width=".12"/>') if i % 3 else None
for i in (19, 39): a, b = ring(15.6, i), ring(15.6, (i + 2) % n); m.doors.append((a[0], a[1], b[0], b[1], "door", False, False))
m.light(20, 20, 9, 6, "#fff2c0", .25).light(20, 20, 16, 0, "#39b8ff", .4, "pulse")

# ------------------------------------------------------------------ PACE Studio
m = new("pace-studio", 56, 40, 70)
m.room(3, 22, 11, 8, "carpet"); m.door(3, 25, 3, 27.4, "glass"); m.room(14, 22, 8, 8, "blue").room(14, 13.5, 8, 6, "kitchen").room(3, 13.5, 4, 6, "dark").room(7, 13.5, 7, 6, "lux")
m.room(3, 19.5, 33, 2.5, "carpet"); m.door(6.5, 22, 8.9, 22); m.door(17, 22, 18.4, 22); m.door(17, 19.5, 18.4, 19.5); m.door(4.3, 19.5, 5.7, 19.5); m.door(9.5, 19.5, 10.9, 19.5); m.door(14, 25.3, 14, 26.7)
m.room(3, 11, 22, 2.5, "carpet"); m.gap(22, 19.5, 25, 19.5) if 0 else None
m.room(22, 13.5, 3, 6, "carpet"); m.gap(22, 13.5, 25, 13.5); m.gap(22, 19.5, 25, 19.5)
for i in range(4): m.room(3 + i * 4.5, 5.5, 4.5, 5.5, "lux"); m.door(4.5 + i * 4.5, 11, 5.9 + i * 4.5, 11); m.bed(3.3 + i * 4.5, 5.8, 1.2, 2.1, ["#3a8df0", "#ef4fa0", "#46c24a", "#e8c313"][i]); m.desk(5.6 + i * 4.5, 5.8, 1.5, .8); m.box(3.4 + i * 4.5, 10.3, 1, .15, "#d33")
m.room(21, 3, 10, 8, "wood"); m.door(22.8, 11, 24.2, 11); m.bed(21.6, 3.5, 2.4, 2.2, "#c9a227").console(27.4, 3.4, 3.2, 1, f="#6b4a2c").rug(24, 6.4, 5, 3.4, "#e9e2d2", "#a33").box(25, 7, 3, 1.4, "#f4efe2", .4).box(21.4, 7.6, .8, 2.4, "#222"); m.circ(29.8, 9.8, .5, "#c9a227")
m.room(25, 11, 17, 8.5, "stage"); m.door(25, 15, 25, 17.4, "double"); m.door(30, 19.5, 32.4, 19.5, "double"); [m.box(27 + i * 1.5, 11.7 + j * 1.05, .7, .7, "#a33b52", .15) for i in range(6) for j in range(7)]; m.box(37.5, 11.4, 4, 7.7, "#2b2438", .1, detail='<circle r="1.5" fill="none" stroke="#6fe8ff" stroke-width=".12"/><circle r=".9" fill="#6fe8ff" opacity=".35"/>')
m.room(42, 11, 6, 8.5, "dark"); m.door(42, 17.6, 42, 19)
m.room(22, 22, 14, 13, "dark"); m.door(24, 22, 26.4, 22, "double"); m.room(36, 19.5, 12, 9, "stage"); m.wall((36, 22.5), (36, 27.5), kind="window"); m.gap(36, 22.5, 36, 27.5); m.door(43.5, 19.5, 45, 19.5); m.door(36, 20.2, 36, 21.6)
m.console(33.6, 22.6, 1.8, 4.9, f="#3c3540").console(32.6, 28, 2.8, 1.2, -20, "#3c3540"); [m.chair(32.7, y, "#8a2a3a") for y in (23.7, 25.2, 26.7)]; [m.console(22.5 + i * 1.6, 33.6, 1.4, 1, f="#4a4f57") for i in range(8)]; [m.console(22.3, 26 + i * 1.5, 1, 1.3, f="#4a4f57") for i in range(5)]
m.box(41, 21, 2, 1, "#1d1d22").circ(40, 23.5, .7, "#c33").circ(41.3, 24.1, .55, "#c33").circ(39.1, 24.3, .5, "#c33").circ(40.2, 22.4, .45, "#e0c04a").box(44, 24.5, .3, 1.5, "#b06a2a", .1, 30).box(45.4, 23.6, .3, 1.5, "#2a62b0", .1, -20); [m.box(37 + i * 2.7, 27.9, 2, .35, "#cfd6db", 0) for i in range(4)]
m.room(36, 28.5, 12, 2.5, "carpet"); m.door(36, 29, 36, 30.5); m.room(48, 24, 5, 7, "concrete"); m.door(48, 29, 48, 30.5, "armoured"); m.circ(50.5, 26.6, 1.1, "#8a8f3a").raw('<path d="M50.5 26.6L49.9 25.6a1.2 1.2 0 0 1 1.2 0zM50.5 26.6L51.7 26.6a1.2 1.2 0 0 1-.6 1zM50.5 26.6L49.9 27.6a1.2 1.2 0 0 1-.6-1z" fill="#15161a"/>')
m.room(36, 31, 8, 7, "concrete").room(44, 31, 9, 7, "wood"); m.door(39, 31, 40.4, 31); m.door(46, 31, 47.4, 31, "armoured", locked=True)
[m.box(37 + i * 1.3, 36.2, .5, 1.5, c, .2, 8) for i, c in enumerate(["#c33", "#2a62b0", "#e0b93a", "#2a8a3e", "#8a45d8"])]; m.box(36.5, 32, 3, .9, "#1d1d22", .05, detail='<rect x="-1.4" y="0" width="2.8" height=".35" fill="#fff"/>').circ(42.6, 32.4, .6, "#c9a227").circ(42.6, 34, .5, "#c33").circ(42.8, 35.4, .6, "#eee")
for y in (32.6, 34.1, 35.6): [m.box(44.7 + i * .62, y, .5, .85, "#0f0f13", .02, detail='<path d="M-.15-.3h.3" stroke="#555" stroke-width=".05"/>') for i in range(12)]
m.desk(9.5, 24, 1.4, 4, "#d9427e").chair(11.7, 26).box(4, 23, 2.4, 1, "#3ac0c0", .3).box(4, 28.4, 2.4, 1, "#e8c313", .3).plant(13.2, 22.9, .55, "#3fae5a").plant(3.8, 27.9 + 1.6, .45, "#3fae5a").box(7.4, 28.7, 1.8, .9, "#8fd4e8", .1)
[m.box(14.5 + i * 1.6, 28.2, 1.2, 1.5, c, .1, detail='<rect x="-.4" y="-.55" width=".8" height=".6" fill="#aef"/>') for i, c in enumerate(["#2a2a30", "#8a2a3a", "#1f4a8a", "#2a6a3a"])]; m.box(20.6, 24, 1, 2.2, "#c33", .2, detail='<circle r=".2" fill="#fd3"/><circle cy=".6" r=".15" fill="#3cf"/>')
[m.circ(16 + i * 3.4, 16.6, .8, "#f0ead8") for i in range(2)]; [m.chair(x, y, "#c33") for x, y in ((15, 16.6), (17, 16.6), (18.4, 16.6), (20.5, 16.6))]; m.console(14.4, 13.9, 5, .9, f="#cfd6db"); m.box(3.5, 14, .3, 2, "#a3764a").box(4.6, 14, 1.4, .8, "#777"); m.bed(7.4, 13.9, 1.2, 2.1).bed(9.4, 13.9, 1.2, 2.1, "#8a45a8").bed(11.4, 13.9, 1.2, 2.1, "#2a8a3e")

# ------------------------------------------------------------------ Outdoors
def outdoors(m, base="#7f8a4c", dirt="#8f7f56"):
    m.outdoor = True; m.floor.append(f'<rect width="{m.w}" height="{m.h}" fill="{base}"/>')
    for _ in range(int(m.w * m.h / 34)): m.stain(m.rnd.uniform(0, m.w), m.rnd.uniform(0, m.h), m.rnd.uniform(1, 3.4), m.rnd.choice([dirt, "#6d7a3e", "#929a5a"]), .35)
    for _ in range(int(m.w * m.h / 3)):
        x, y = m.rnd.uniform(0, m.w), m.rnd.uniform(0, m.h); m.floor.append(f'<path d="M{x:.2f} {y:.2f}l-.12-.3M{x:.2f} {y:.2f}l.02-.36M{x:.2f} {y:.2f}l.14-.28" stroke="#4f5c2a" stroke-width=".05" opacity=".7"/>')
def rock(m, x, y, r): 
    pts = [(x + math.cos(t) * r * m.rnd.uniform(.75, 1.1), y + math.sin(t) * r * m.rnd.uniform(.7, 1)) for t in [i * math.tau / 8 for i in range(8)]]; m.poly("M" + "L".join(f"{a:.2f} {b:.2f}" for a, b in pts) + "z", "#8f8c82"); m.line(f"M{x-r*.4:.2f} {y-r*.2:.2f}l{r*.5:.2f} {-r*.25:.2f}", "#c5c2b6", .1)
def tree(m, x, y, r):
    for k, c in ((1, "#38522a"), (.78, "#48683a"), (.5, "#5d804a")):
        n = 11; pts = "".join(f'<circle cx="{x+math.cos(i*math.tau/n)*r*k*.62:.2f}" cy="{y+math.sin(i*math.tau/n)*r*k*.62:.2f}" r="{r*k*.42:.2f}"/>' for i in range(n)); m.raw(f'<g fill="{c}" stroke="{K if k==1 else "none"}" stroke-width=".12">{pts}</g><circle cx="{x}" cy="{y}" r="{r*k*.7:.2f}" fill="{c}"/>', "top")
def car(m, x, y, a, f, l=4.2, w=1.8, top=True): m.box(x - l / 2, y - w / 2, l, w, f, .45, a, .09, detail=f'<rect x="{-l*.2}" y="{-w*.42}" width="{l*.42}" height="{w*.84}" rx=".25" fill="{"#a9d3da" if top else "#5a3a2a"}" stroke="{K}" stroke-width=".06"/><path d="M{l*.3} {-w*.4}v{w*.8}M{-l*.32} {-w*.4}v{w*.8}" stroke="{K}" stroke-width=".05" opacity=".6"/><circle cx="{l*.46}" cy="{-w*.32}" r=".14" fill="#fff6c0"/><circle cx="{l*.46}" cy="{w*.32}" r=".14" fill="#fff6c0"/>')
m = new("service-station", 60, 44, 60); outdoors(m)
m.floor.append(f'<path d="M12 10h38v26H12z" fill="#9c988c"/><path d="M12 18h38M12 27h38M24 10v26M37 10v26" stroke="#86827a" stroke-width=".1"/>'); m.poly("M16 36l4 0 2 8-8 0z", "#8f7f56", 0, "under", .5)
m.room(28, 11, 10, 8, "concrete").room(38, 11, 8, 8, "tile"); m.door(30, 19, 36, 19, "double"); m.door(41, 19, 43, 19, "glass"); m.door(38, 14, 38, 15.4); m.door(28, 13, 28, 14.4)
car(m, 32.6, 15, 90, "#2d8f9e", 4.8, 1.9, False); m.line("M32.6 12.7q-1 -1 -3.4-.9M32.8 12.6q2-1.2 4.4-.8", "#222", .14); m.box(28.4, 11.4, .8, 2, "#c33").box(36.6, 11.4, 1, 2.6, "#777").box(36.4, 16.6, 1.2, 1.8, "#6b5a3a"); m.desk(40, 12.2, 3.6, 1, "#a3764a").box(44.6, 12, .9, 3, "#c33").crate(44.2, 16.6, 1.2, 1.2)
m.box(20, 21.6, 11, 4.4, "#e8e4d6", .15, detail='<path d="M-5.3-2h10.6v4H-5.3z" fill="none" stroke="#c33" stroke-width=".25"/>'); [m.box(22 + i * 3.2, 23.2, .8, 1.2, "#c33", .1, detail='<rect x="-.25" y="-.4" width=".5" height=".35" fill="#fff"/>') for i in range(3)]
for x, y, a, f in ((15.5, 13, 80, "#7a4a8a"), (18.5, 13.2, 92, "#8a8a80"), (21.5, 13, 88, "#3a6a4a"), (24.6, 13.3, 95, "#a8683a"), (41, 31, 8, "#c21f1f"), (46.5, 25, 60, "#3a5a8a"), (46, 31.4, -12, "#8a7a3a"), (15.5, 31.5, 20, "#7a7a7a")): car(m, x, y, a, f, top=f != "#c21f1f")
m.raw(f'<g transform="translate(37 14.4) rotate(-14)"><rect x="-3.6" y="-1.5" width="7.2" height="3" rx="1.1" fill="#f0c22a" stroke="{K}" stroke-width=".14"/><rect x="-1.4" y="-1.1" width="2.9" height="2.2" rx=".5" fill="#bfe3ea" stroke="{K}" stroke-width=".1"/><circle cx=".1" cy="-.2" r=".45" fill="#f2c9a1" stroke="{K}" stroke-width=".08"/><path d="M.4-.4l1-1" stroke="#f2c9a1" stroke-width=".25" stroke-linecap="round"/></g>', "top") if 0 else None
for i in range(40):
    t = i * math.tau / 40; x, y = 30 + 26.5 * math.cos(t), 23 + 18.5 * math.sin(t); m.stain(x, y, .55, "#6b5d3c", .6)
[rock(m, *q) for q in ((4, 6, 1.4), (55, 8, 1.7), (6, 36, 1.2), (53, 38, 1.5), (30, 41, 1))]; [tree(m, *q) for q in ((3, 14, 2.4), (7, 22, 1.8), (4, 29, 2.6), (56, 16, 2.3), (57, 27, 2.6), (44, 41, 2.2), (10, 42, 2), (22, 3, 2.2), (47, 3, 2.4), (33, 2.4, 1.7))]
m = new("the-road", 72, 48, 50); outdoors(m)
m.floor.append('<path d="M0 30C14 27 22 30 32 26S52 14 72 13" fill="none" stroke="#5f5a4a" stroke-width="8.4"/><path d="M0 30C14 27 22 30 32 26S52 14 72 13" fill="none" stroke="#77756e" stroke-width="7"/><path d="M0 30C14 27 22 30 32 26S52 14 72 13" fill="none" stroke="#d8cf9a" stroke-width=".22" stroke-dasharray="1.6 1.7" opacity=".75"/>')
for _ in range(46):
    x = m.rnd.uniform(1, 71); y = 30 - (x > 10) * 1.2 - max(0, x - 26) * .38 + m.rnd.uniform(-3, 3); m.line(f"M{x:.2f} {y:.2f}l{m.rnd.uniform(-.8,.8):.2f} {m.rnd.uniform(-.8,.8):.2f}l{m.rnd.uniform(-.8,.8):.2f} {m.rnd.uniform(-.8,.8):.2f}", "#4a4841", .09, "under", op=.8)
m.poly("M40 25l5-3.4 3 3-4 4.4-4.6-.6z", "#6b5d3c", .08, "under"); m.raw('<path d="M0 6C16 8 26 4 36 7S58 6 64 0" fill="none" stroke="#6b5d3c" stroke-width="4.6" opacity=".7"/><path d="M0 6C16 8 26 4 36 7S58 6 64 0" fill="none" stroke="#4f8a94" stroke-width="3.4"/><path d="M0 5.6C16 7.6 26 3.6 36 6.6S58 5.6 63.4 0" fill="none" stroke="#a5d6da" stroke-width=".1" stroke-dasharray=".8 2.6" opacity=".6"/>', "under")
car(m, 17, 25.6, 160, "#8a5a3a"); car(m, 20.4, 32, 40, "#6a7a7a"); m.crate(14, 30, 1.4, 1.4, a=20).crate(22.6, 27.6, 1.2, 1.2, a=-10).box(18.6, 28.4, 2.6, .6, "#777", .05, 70).crate(16, 33, 1, 1, a=30)
for x, y in ((56, 34), (61, 37), (55, 40)): m.raw(f'<g transform="translate({x} {y})"><path d="M-2.4 1.8L0-2.4 2.4 1.8z" fill="#b99a66" stroke="{K}" stroke-width=".1"/><path d="M0-2.4L-.5 1.8M0-2.4L.9 1.8" stroke="{K}" stroke-width=".07"/></g>')
m.circ(58, 37.6, .7, "#4a463d").poly("M57.6 37.9q0-1 .4-1.4.5.5.5 1.4z", "#f28a22", .05)
[rock(m, *q) for q in ((6, 15, 1.8), (9, 17.4, 1.1), (44, 33, 2.1), (47, 35.5, 1.2), (30, 12, 1.4), (68, 25, 1.7), (26, 42, 1.6))]; [tree(m, *q) for q in ((3, 41, 3), (9, 45, 2.6), (15, 41, 2.4), (34, 40, 2.6), (39, 45, 2.8), (12, 11, 2.4), (22, 14, 2.2), (45, 10.6, 2.4), (52, 6, 2.6), (69, 34, 2.6), (67, 44, 3), (50, 45, 2.2), (62, 22, 2.4))]

def main():
    from playwright.sync_api import sync_playwright
    out = ROOT / "assets" / "maps"; out.mkdir(parents=True, exist_ok=True); geo = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        for n, m in M.items():
            W, H = int(m.w * m.p), int(m.h * m.p); pg = b.new_page(viewport=dict(width=W, height=H)); pg.set_content(f'<body style="margin:0">{m.svg()}</body>')
            Image.open(io.BytesIO(pg.screenshot())).convert("RGB").save(out / f"{n}.webp", quality=84, method=5); pg.close()
            geo[n] = dict(w=m.w, h=m.h, p=m.p, walls=[list(q) for q in m.segs()], doors=[list(d) for d in m.doors], lights=m.lights); print(n, W, H, len(geo[n]["walls"]), "walls", len(m.doors), "doors")
        b.close()
    (ROOT / "tools" / "geometry.json").write_text(json.dumps(geo))
if __name__ == "__main__": main()
