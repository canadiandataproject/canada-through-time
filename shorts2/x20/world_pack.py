"""X25: how many of the world's countries fit inside Canada at the same time? Same rules as europe_pack.py: true size, each country in
its own equal-area projection, upright, 8 km grid, parts over 400 km from the main body left out. Countries = 193 UN
members + Vatican City + Palestine, minus Canada = 194. To fit the most, take the N smallest and look for the largest N that all fit.
    python3 world_pack.py list            # check the country list
    python3 world_pack.py N seeds         # try to place the N smallest; writes packed_N.json if all fit"""
import sys, json, random, numpy as np, cv2
from shapely.geometry import shape, mapping
from shapely import transform as stf
from shapely.ops import unary_union
from pyproj import Transformer
d = json.load(open('/home/claude/canada-through-time/data/raw/naturalearth/ne_50m_admin_0_countries.geojson'))
CA = "+proj=laea +lat_0=62 +lon_0=-96 +units=km"
def proj(g, crs):
    t = Transformer.from_crs(4326, crs, always_xy=True); return stf(g, lambda c: np.column_stack(t.transform(c[:, 0], c[:, 1])))
UN = set("""AF AL DZ AD AO AG AR AM AU AT AZ BS BH BD BB BY BE BZ BJ BT BO BA BW BR BN BG BF BI CV KH CM CA CF TD CL CN CO KM CG CD CR CI HR CU CY CZ DK DJ DM DO EC EG SV GQ ER EE SZ ET FJ FI FR GA GM GE DE GH GR GD GT GN GW GY HT HN HU IS IN ID IR IQ IE IL IT JM JP JO KZ KE KI KP KR KW KG LA LV LB LS LR LY LI LT LU MG MW MY MV ML MT MH MR MU MX FM MD MC MN ME MA MZ MM NA NR NP NL NZ NI NE NG MK NO OM PK PW PA PG PY PE PH PL PT QA RO RU RW KN LC VC WS SM ST SA SN RS SC SL SG SK SI SB SO ZA SS ES LK SD SR SE CH SY TJ TZ TH TL TG TO TT TN TR TM TV UG UA AE GB US UY UZ VU VE VN YE ZM ZW""".split())
assert len(UN) == 193
W195 = UN | {'VA', 'PS'}
F = {}
for f in d['features']:
    p = f['properties']; iso = p['ISO_A2_EH']
    if iso in W195 and (iso not in F or shape(f['geometry']).area > shape(F[iso]['geometry']).area): F[iso] = f   # a code can repeat for small dependencies: keep the country itself
can = proj(shape(F['CA']['geometry']).segmentize(0.25), CA)
cs = []
for iso, f in F.items():
    if iso == 'CA': continue
    g = shape(f['geometry']); parts = list(g.geoms) if g.geom_type == 'MultiPolygon' else [g]
    big = max(parts, key=lambda q: q.area); c = big.centroid; loc = f"+proj=laea +lat_0={c.y} +lon_0={c.x} +units=km"
    pb = proj(big, loc); g2 = unary_union([q for q in (proj(q, loc) for q in parts) if q.distance(pb) < 400])
    cs.append(dict(name=f['properties']['NAME_LONG'], iso=iso.lower(), geom=g2, area=g2.area, full=proj(g, loc).area))
cs.sort(key=lambda e: e['area'])
R = 8.0; x0, y0, x1, y1 = can.bounds; W = int((x1 - x0) / R) + 2; H = int((y1 - y0) / R) + 2
def raster(g, ox, oy, w, h):
    m = np.zeros((h, w), np.uint8)
    for q in (g.geoms if g.geom_type == 'MultiPolygon' else [g]):
        for k, r in enumerate([q.exterior, *q.interiors]):
            p = (np.array(r.coords) - [ox, oy]) / R; p[:, 1] = h - p[:, 1]; cv2.fillPoly(m, [np.round(p * 16).astype(np.int32)], 0 if k else 1, cv2.LINE_8, shift=4)
    return m
base = cv2.dilate((1 - raster(can, x0, y0, W, H)).astype(np.float32), np.ones((3, 3), np.uint8))
for e in cs:
    a, b, c, f_ = e['geom'].bounds; w = int((c - a) / R) + 3; h = int((f_ - b) / R) + 3; m = raster(e['geom'], a - R, b - R, w, h)
    assert m.any(), e['name']; e.update(m=m.astype(np.float32), ring=cv2.dilate(m, np.ones((5, 5), np.uint8)).astype(np.float32) - m, o=(a - R, b - R), w=w, h=h, box=(c - a) * (f_ - b))
def run(sub, seed):
    r = random.Random(seed); order = sorted(sub, key=lambda e: -(e['box'] ** .5 * e['area'] ** .5) * r.uniform(.75, 1.3)); wb, wy = r.uniform(0, .5), r.uniform(-.5, .5)
    bl = base.copy(); out = []; missed = 0
    for e in order:
        m, w, h = e['m'], e['w'], e['h']; ok = cv2.matchTemplate(bl, m, cv2.TM_CCORR) < .5
        if not ok.any(): missed += 1; continue
        t = cv2.matchTemplate(bl, e['ring'], cv2.TM_CCORR) / max(e['ring'].sum(), 1); yy, xx = np.mgrid[0:ok.shape[0], 0:ok.shape[1]]
        y, x = np.unravel_index(np.argmax(np.where(ok, t + wb * yy / ok.shape[0] + wy * xx / ok.shape[1], -9)), ok.shape)
        bl[y:y + h, x:x + w] = np.maximum(bl[y:y + h, x:x + w], m); out.append((e, x0 + x * R - e['o'][0], y0 + (H - y - h) * R - e['o'][1]))
    return out, missed
if __name__ == '__main__':
    if sys.argv[1] == 'list':
        print(len(cs), 'countries; not in file:', sorted(W195 - set(F)), 'canada', round(can.area)); cum = 0
        for i, e in enumerate(cs, 1):
            cum += e['area']
            if i > 85 and i < 160: print(i, e['name'], round(e['area']), f"cum {cum / can.area:.0%}")
        print('trimmed:', [(e['name'], round(e['full'] - e['area'])) for e in cs[:150] if e['full'] - e['area'] > .02 * e['full']]); sys.exit()
    N, S = int(sys.argv[1]), int(sys.argv[2]); s0 = int(sys.argv[3]) if len(sys.argv) > 3 else 0; best = (0, None)
    for s in range(s0, s0 + S):
        out, miss = run(cs[:N], s)
        if len(out) > best[0]:
            best = (len(out), out); print(N, 'seed', s, 'placed', len(out), flush=True)
            json.dump(dict(canada=mapping(can), can_area=can.area, total=len(W195) - 1, tried=S, pieces=[dict(name=e['name'], iso=e['iso'], area=e['area'], geom=mapping(stf(e['geom'], lambda c, dx=dx, dy=dy: c + [dx, dy]))) for e, dx, dy in out]), open(f'packed_{N}.json', 'w'))
        if not miss: break
