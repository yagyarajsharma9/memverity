"""Generate report figures for MemoryPatch-LM as standalone SVG (no deps).

Numbers come from PAPER.md reported results:
  - Fig 1: Task 8 (50-user, Levels 1-5) -- verified vs naive memory.
  - Fig 2: Task 7 open-world 8-cell honesty matrix (open_world_llm).
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def make_svg(w, h, body, title):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'font-family="Helvetica, Arial, sans-serif">\n'
        f'<rect width="{w}" height="{h}" fill="white"/>\n'
        f'<text x="{w/2}" y="22" text-anchor="middle" font-size="15" font-weight="bold">{title}</text>\n'
        + body
        + "</svg>\n"
    )


def panel(x, y, pw, ph, ptitle, labels, values, ymax, colors, fmt="{:.3f}", na="n/a"):
    pad = 45
    left = x + pad
    right = x + pw - 10
    top = y + 30
    bottom = y + ph - 25
    span = bottom - top
    s = [f'<text x="{x+pw/2}" y="{y+18}" text-anchor="middle" font-size="13" font-weight="bold">{ptitle}</text>']
    for g in range(0, 5):
        val = ymax * g / 4
        gy = bottom - span * g / 4
        s.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{right}" y2="{gy:.1f}" stroke="#e0e0e0"/>')
        s.append(f'<text x="{left-6}" y="{gy+4:.1f}" text-anchor="end" font-size="10" fill="#555">{val:.2f}</text>')
    s.append(f'<line x1="{left}" y1="{bottom}" x2="{right}" y2="{bottom}" stroke="#333"/>')
    n = len(labels)
    slot = (right - left) / n
    bw = slot * 0.6
    for i, (lab, v, c) in enumerate(zip(labels, values, colors)):
        cx = left + slot * (i + 0.5)
        bx = cx - bw / 2
        if v is None:
            s.append(f'<text x="{cx:.1f}" y="{bottom-6:.1f}" text-anchor="middle" font-size="11" fill="#999">{na}</text>')
        else:
            bh = span * (v / ymax)
            by = bottom - bh
            s.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{c}"/>')
            s.append(f'<text x="{cx:.1f}" y="{by-5:.1f}" text-anchor="middle" font-size="11" fill="#222">{fmt.format(v)}</text>')
        s.append(f'<text x="{cx:.1f}" y="{bottom+14:.1f}" text-anchor="middle" font-size="9" fill="#333">{lab}</text>')
    return "\n".join(s)


def panel_grouped(x, y, pw, ph, ptitle, labels, v1, v2, ymax, colors, fmt="{:.3f}"):
    pad = 45
    left = x + pad
    right = x + pw - 10
    bottom = y + ph - 25
    span = bottom - (y + 30)
    s = [f'<text x="{x+pw/2}" y="{y+18}" text-anchor="middle" font-size="13" font-weight="bold">{ptitle}</text>']
    for g in range(0, 5):
        val = ymax * g / 4
        gy = bottom - span * g / 4
        s.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{right}" y2="{gy:.1f}" stroke="#e0e0e0"/>')
        s.append(f'<text x="{left-6}" y="{gy+4:.1f}" text-anchor="end" font-size="10" fill="#555">{val:.2f}</text>')
    s.append(f'<line x1="{left}" y1="{bottom}" x2="{right}" y2="{bottom}" stroke="#333"/>')
    n = len(labels)
    slot = (right - left) / n
    bw = slot * 0.32
    for i in range(n):
        cx = left + slot * (i + 0.5)
        for j, v in enumerate([v1[i], v2[i]]):
            c = colors[j]
            bx = cx - bw / 2 + j * (bw + 2)
            bh = span * (v / ymax)
            by = bottom - bh
            s.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{c}"/>')
        s.append(f'<text x="{cx:.1f}" y="{bottom+13:.1f}" text-anchor="middle" font-size="8" fill="#333">{labels[i]}</text>')
    return "\n".join(s)


# ---- Figure 1: Task 8 ----
body1 = panel(10, 30, 370, 330, "Answer accuracy (templated)",
              ["memorypatch", "simple_memory", "vector_memory"],
              [1.000, 0.455, 0.455], 1.0,
              ["#2e7d32", "#c62828", "#ef6c00"])
body1 += panel(400, 30, 370, 330, "Outdated leakage (stale active values)",
              ["memorypatch", "simple_memory", "vector_memory"],
              [0, 150, None], 150,
              ["#2e7d32", "#c62828", "#ef6c00"], fmt="{:.0f}", na="n/a")
svg1 = make_svg(780, 380, body1, "Figure 1. Verified memorypatch vs naive memory (50-user, Levels 1-5)")
with open(os.path.join(HERE, "fig_task8.svg"), "w") as f:
    f.write(svg1)

# ---- Figure 2: Task 7 honesty matrix ----
cells = [
    ("200 adv on", 0.701, 0.538), ("200 adv off", 0.584, 0.333),
    ("200 tmp on", 0.824, 0.500), ("200 tmp off", 0.588, 0.333),
    ("50 adv on", 0.694, 0.527), ("50 adv off", 0.576, 0.333),
    ("50 tmp on", 0.824, 0.500), ("50 tmp off", 0.588, 0.333),
]
labels = [c[0] for c in cells]
route = [c[1] for c in cells]
ans = [c[2] for c in cells]
body2 = panel_grouped(10, 30, 760, 330, "Route (blue) vs answer (orange) accuracy",
                      labels, route, ans, 1.0, ["#1565c0", "#ef6c00"])
body2 += '<rect x="20" y="345" width="12" height="12" fill="#1565c0"/><text x="36" y="355" font-size="10">route_acc</text>'
body2 += '<rect x="120" y="345" width="12" height="12" fill="#ef6c00"/><text x="136" y="355" font-size="10">answer_acc</text>'
svg2 = make_svg(780, 370, body2, "Figure 2. Open-world routing - honest 8-cell matrix (open_world_llm)")
with open(os.path.join(HERE, "fig_task7.svg"), "w") as f:
    f.write(svg2)

print("wrote fig_task8.svg and fig_task7.svg")
