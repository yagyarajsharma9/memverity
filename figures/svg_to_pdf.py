"""Dependency-free SVG -> PDF converter for the MemoryPatch-LM figures.

Only the small SVG subset used by make_figures.py is supported:
  <svg viewBox>, <rect>, <line>, <text> (with x/y/font-size/fill/text-anchor).
PDF coordinates are bottom-left origin, so Y is flipped from SVG (top-left).
Outputs one-page PDFs with the built-in Helvetica / Helvetica-Bold fonts.
"""
import os
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))


def _tag(e):
    return e.tag.split("}")[-1]


def _rgb(h):
    h = h.lstrip("#").strip()
    if len(h) == 3:
        h = "".join(c + c for c in h)
    if len(h) != 6:
        return (0, 0, 0)
    try:
        return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except ValueError:
        return (0, 0, 0)


def _text_width(s, fs):
    # Approximate Helvetica average advance (~0.5 em) for centering.
    return len(s) * 0.5 * fs


def _convert(svg_path, pdf_path):
    tree = ET.parse(svg_path)
    root = tree.getroot()
    vb = root.get("viewBox").split()
    W = float(vb[2])
    H = float(vb[3])
    ops = []
    for el in root.iter():
        t = _tag(el)
        if t == "rect":
            x = float(el.get("x", 0))
            y = float(el.get("y", 0))
            w = float(el.get("width", 0))
            h = float(el.get("height", 0))
            fill = el.get("fill", "black")
            if fill.startswith("#"):
                r, g, b = _rgb(fill)
                ops.append(f"{r} {g} {b} rg")
                ops.append(f"{x:.1f} {H - y - h:.1f} {w:.1f} {h:.1f} re f")
        elif t == "line":
            x1 = float(el.get("x1"))
            y1 = float(el.get("y1"))
            x2 = float(el.get("x2"))
            y2 = float(el.get("y2"))
            stroke = el.get("stroke", "black")
            if stroke.startswith("#"):
                r, g, b = _rgb(stroke)
                ops.append(f"{r} {g} {b} RG")
                ops.append("0.5 w")
                ops.append(f"{x1:.1f} {H - y1:.1f} m {x2:.1f} {H - y2:.1f} l S")
        elif t == "text":
            x = float(el.get("x", 0))
            y = float(el.get("y", 0))
            fs = float(el.get("font-size", 12))
            fill = el.get("fill", "black")
            anchor = el.get("text-anchor", "start")
            bold = el.get("font-weight") == "bold"
            txt = "".join(el.itertext()).strip()
            for a, b in (("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&#39;", "'")):
                txt = txt.replace(a, b)
            if not txt:
                continue
            tw = _text_width(txt, fs)
            tx = x - tw / 2 if anchor == "middle" else (x - tw if anchor == "end" else x)
            if fill.startswith("#"):
                r, g, b = _rgb(fill)
                ops.append(f"{r} {g} {b} rg")
            font = f"/F2 {fs:.1f} Tf" if bold else f"/F1 {fs:.1f} Tf"
            txt = txt.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")
            ops.append(f"BT {font} 1 0 0 1 {tx:.1f} {H - y:.1f} Tm ({txt}) Tj ET")
    _write_pdf(pdf_path, W, H, "\n".join(ops))


def _write_pdf(path, W, H, content):
    objs = [
        b"<</Type /Catalog /Pages 2 0 R>>",
        b"<</Type /Pages /Kids [3 0 R] /Count 1>>",
        (f"<</Type /Page /Parent 2 0 R /MediaBox [0 0 {W:.0f} {H:.0f}] "
         f"/Resources <</Font <</F1 4 0 R /F2 5 0 R>>>> /Contents 6 0 R>>").encode(),
        b"<</Type /Font /Subtype /Type1 /BaseFont /Helvetica>>",
        b"<</Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold>>",
    ]
    stream = content.encode()
    objs.append(b"<</Length " + str(len(stream)).encode() + b">>\nstream\n" + stream + b"\nendstream")
    out = b"%PDF-1.4\n"
    offsets = []
    for i, o in enumerate(objs, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref_pos = len(out)
    n = len(objs) + 1
    out += f"xref\n0 {n}\n".encode()
    out += b"0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<</Size {n}/Root 1 0 R>>\nstartxref\n{xref_pos}\n%%EOF".encode()
    with open(path, "wb") as f:
        f.write(out)


if __name__ == "__main__":
    for name in ("fig_task8", "fig_task7"):
        svg = os.path.join(HERE, name + ".svg")
        pdf = os.path.join(HERE, name + ".pdf")
        _convert(svg, pdf)
        print("wrote", pdf)
