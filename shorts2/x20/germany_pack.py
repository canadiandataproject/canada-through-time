"""X23 YouTube: how many Germanys fit inside Canada? Same engine as texas_pack.py (upright, 8 km grid, greedy snuggest gap),
with a wider sweep of placement biases. Germany = whole country incl. its small coastal islands, Natural Earth 1:50m, own
equal-area projection. Writes packed_up.json (render: germany_render.py)."""
import json, numpy as np, cv2
from shapely.geometry import shape, mapping
from shapely import transform as stf
from pyproj import Transformer
NE = '/home/claude/canada-through-time/data/raw/naturalearth/'
d = json.load(open(NE + 'ne_50m_admin_0_countries.geojson'))
F = {f['properties']['NAME']: f for f in d['features']}
CA = "+proj=laea +lat_0=62 +lon_0=-96 +units=km"
def proj(g, crs):
    t = Transformer.from_crs(4326, crs, always_xy=True); return stf(g, lambda c: np.column_stack(t.transform(c[:, 0], c[:, 1])))
can = proj(shape(F['Canada']['geometry']).segmentize(0.25), CA)
gg = shape(F['Germany']['geometry']); c = gg.centroid
T = proj(gg, f"+proj=laea +lat_0={c.y} +lon_0={c.x} +units=km")
print('canada', round(can.area), 'germany', round(T.area), 'ratio', can.area / T.area)
R = 8.0; x0, y0, x1, y1 = can.bounds; W = int((x1 - x0) / R) + 2; H = int((y1 - y0) / R) + 2
def raster(g, ox, oy, w, h):
    m = np.zeros((h, w), np.uint8)
    for q in (g.geoms if g.geom_type == 'MultiPolygon' else [g]):
        for k, ring in enumerate([q.exterior, *q.interiors]):
            p = (np.array(ring.coords) - [ox, oy]) / R; p[:, 1] = h - p[:, 1]
            cv2.fillPoly(m, [np.round(p * 16).astype(np.int32)], 0 if k else 1, cv2.LINE_8, shift=4)
    return m
base = cv2.dilate((1 - raster(can, x0, y0, W, H)).astype(np.float32), np.ones((3, 3), np.uint8))   # 1 = sea/outside (8 km buffer)
gx0, gy0, gx1, gy1 = T.bounds; w = int((gx1 - gx0) / R) + 3; h = int((gy1 - gy0) / R) + 3
m = raster(T, gx0 - R, gy0 - R, w, h).astype(np.float32); ring = cv2.dilate(m, np.ones((7, 7), np.uint8)) - m
def run(wy, wx, bl=None, out=None):
    bl = base.copy() if bl is None else bl; out = [] if out is None else out
    while True:
        ok = cv2.matchTemplate(bl, m, cv2.TM_CCORR) < 0.5
        if not ok.any(): return out
        touch = cv2.matchTemplate(bl, ring, cv2.TM_CCORR) / ring.sum(); yy, xx = np.mgrid[0:ok.shape[0], 0:ok.shape[1]]
        y, x = np.unravel_index(np.argmax(np.where(ok, touch + wy * yy / ok.shape[0] + wx * xx / ok.shape[1], -9)), ok.shape)
        bl[y:y + h, x:x + w] = np.maximum(bl[y:y + h, x:x + w], m); out.append((x, y))
best = []
for wy in np.linspace(-0.6, 1.0, 9):
    for wx in np.linspace(-0.8, 0.8, 9):
        o = run(wy, wx)
        if len(o) > len(best): best = o; print(f'wy {wy:.2f} wx {wx:.2f}: {len(o)}', flush=True)
print('BEST', len(best))
pos = [(x0 + x * R - (gx0 - R), y0 + (H - y - h) * R - (gy0 - R)) for x, y in best]
cs = [dict(name=f'Germany {i + 1}', area=T.area, geom=mapping(stf(T, lambda c, dx=dx, dy=dy: c + [dx, dy]))) for i, (dx, dy) in enumerate(pos)]
json.dump(dict(canada=mapping(can), germany=mapping(T), pieces=cs, ratio=can.area / T.area, can_area=can.area, de_area=T.area), open('packed_up.json', 'w'))
