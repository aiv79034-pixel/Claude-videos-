"""Bite plan for timeline.js: every bite is a circle with tooth marks; rings = the land piece that comes off with it."""
import json, math, sys, os
sys.path.insert(0, '.')
from engine.bake import geo
from shapely.geometry import shape, Polygon, box
from shapely.ops import unary_union
from shapely.affinity import translate
def geom(c):
    g = unary_union([shape({'type': 'Polygon', 'coordinates': p}).buffer(0) for p in geo.countries()[c]['polys']])
    if c == 'USA': g = g.intersection(box(-126, 24, -60, 50))
    if c == 'RUS': g = unary_union([translate(p, 360) if p.bounds[0] < 0 else p for p in g.geoms])
    return g
def circ(lon, lat, km, i):   # same formula as the shader
    o = []
    for k in range(180):
        a = k / 180 * 2 * math.pi; q = km * (.93 + .07 * abs(math.sin(a * 6 + i * 1.7))) / 6371; la = math.radians(lat); b = math.pi / 2 - a
        l2 = math.asin(math.sin(la) * math.cos(q) + math.cos(la) * math.sin(q) * math.cos(b)); lo = math.radians(lon) + math.atan2(math.sin(b) * math.sin(q) * math.cos(la), math.cos(q) - math.sin(la) * math.sin(l2)); o.append((math.degrees(lo), math.degrees(l2)))
    return Polygon(o).buffer(0)
PLAN = {'LUX': (['DEU'], [[7.3, 50.6, 240], [11.8, 51, 430]]),
        'MEX': (['USA'], [[-103, 30.5, 1010], [-116, 40.5, 1180], [-96, 43, 1000], [-78, 38, 1450]]),
        'EST': (['RUS'], [[42, 56, 1550], [66, 62, 1650], [94, 62, 1800], [121, 60, 1800], [158, 62, 2300]]),
        'BTN': (['IND', 'CHN'], [[84, 24.5, 850], [77, 16, 1300], [84, 38, 1350], [103, 30, 1300], [119, 41, 1950]]),
        'PRK': (['CHN'], [[124.5, 44.5, 620]])}
out = {}
for own, (vs, B) in PLAN.items():
    left = {v: geom(v) for v in vs}; a0 = sum(g.area for g in left.values()); L = []
    for i, (lo, la, km) in enumerate(B):
        q = circ(lo, la, km, i); parts = []
        for v in vs:
            ch = left[v].intersection(q); left[v] = left[v].difference(q)
            R = [[[round(x, 3), round(y, 3)] for x, y in g.simplify(.03).exterior.coords] for g in getattr(ch, 'geoms', [ch]) if g.geom_type == 'Polygon' and g.area > .05]
            if R: parts.append({'c': v, 'rings': R})
        L.append({'lon': lo, 'lat': la, 'km': km, 'parts': parts})
    out[own] = L; print(own, 'left %.4f' % (sum(g.area for g in left.values()) / a0), [[(p['c'], len(p['rings'])) for p in b['parts']] for b in L])
json.dump(out, open('projects/tinyeats/bites.json', 'w'))
