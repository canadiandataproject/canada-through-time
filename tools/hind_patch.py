"""Add arrows (← ↑ → ↓) and triangles (▲ ▼) to Hind, drawn to match each weight. OFL permits modified versions."""
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
STROKE = {"Regular": 80, "Medium": 92, "SemiBold": 106, "Bold": 120}
def poly(pen, pts):
    pen.moveTo(pts[0]); [pen.lineTo(p) for p in pts[1:]]; pen.closePath()
def arrow(t, rot):
    # right-pointing arrow in a 700-wide box on the maths axis (y = 300), then rotated
    cx, cy, L, H = 350, 300, 580, 330
    x0, x1 = cx - L / 2, cx + L / 2; hx = x1 - H * 0.95
    pts = [(x0, cy - t / 2), (hx, cy - t / 2), (hx, cy - H / 2), (x1, cy), (hx, cy + H / 2), (hx, cy + t / 2), (x0, cy + t / 2)]
    R = {0: lambda x, y: (x, y), 180: lambda x, y: (2 * cx - x, 2 * cy - y), 90: lambda x, y: (cx - (y - cy), cy + (x - cx)), 270: lambda x, y: (cx + (y - cy), cy - (x - cx))}[rot]
    return [tuple(round(v) for v in R(*p)) for p in pts]
def tri(up):
    return [(110, 40), (590, 40), (350, 520)] if up else [(110, 520), (590, 520), (350, 40)]
def add(path, out, weight):
    f = TTFont(path); t = STROKE[weight]
    new = {0x2192: ("arrowright", arrow(t, 0)), 0x2190: ("arrowleft", arrow(t, 180)), 0x2191: ("arrowup", arrow(t, 90)), 0x2193: ("arrowdown", arrow(t, 270)),
           0x25B2: ("triagup", tri(True)), 0x25BC: ("triagdn", tri(False))}
    order = f.getGlyphOrder()
    for u, (name, pts) in new.items():
        pen = TTGlyphPen(None); poly(pen, pts); g = pen.glyph()
        if name not in order: order.append(name)
        f["glyf"][name] = g; g.recalcBounds(f["glyf"])
        f["hmtx"][name] = (700, g.xMin)
        for tb in f["cmap"].tables:
            if tb.isUnicode(): tb.cmap[u] = name
    f.setGlyphOrder(order); f["maxp"].numGlyphs = len(order)
    if "post" in f and hasattr(f["post"], "extraNames"): f["post"].formatType = 2.0
    f.save(out)
if __name__ == "__main__":
    add(sys.argv[1], sys.argv[2], sys.argv[3])
