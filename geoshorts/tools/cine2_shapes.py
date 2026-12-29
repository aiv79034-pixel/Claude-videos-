"""Export country / region outlines for a CineShorts v2 project (cine2.js fills, wipes, outlines).

usage: python3 tools/cine2_shapes.py projects/<p>      reads projects/<p>/shapes_spec.json -> projects/<p>/shapes.json

shapes_spec.json: {"NAME": spec, ...}; spec is one of / combines:
  {"country": "PRK"}                                   Natural Earth 10m admin-0 (ISO A3 as in engine/bake/geo.py)
  {"countries": ["RUS", "MNG"]}                        union
  {"admin1": ["CHN", ["Heilongjiang", "Jilin"]]}       admin-1 union (Natural Earth 'name' field)
  {"poly": [[lon, lat], ...]}                          hand-drawn ring (historic borders)
  {"union": ["A", "B"]}                                union of earlier entries (names starting with "_" are helpers, not exported)
  optional modifiers: "box": [lon0, lat0, lon1, lat1] (clip), "minus": "OTHERNAME" (subtract an earlier entry),
                      "tol": 0.006 (simplify deg), "min_area": 0.0015 (deg^2, drop tiny islets), "smooth": 0.02
Entries are processed in file order, so "minus" can refer to any earlier name.
"""
import sys, os, json
from shapely.geometry import shape, box, Polygon
from shapely.ops import unary_union
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from engine.bake import bake, geo


def build(spec, done):
    cs = geo.countries()
    parts = []
    for c in ([spec['country']] if 'country' in spec else []) + spec.get('countries', []):
        parts.append(unary_union([shape({'type': 'Polygon', 'coordinates': p}) for p in cs[c]['polys']]))
    if 'admin1' in spec:
        a0, names = spec['admin1']
        parts.append(unary_union([shape(f['geometry']) for f in bake._admin1()
                                  if f['properties'].get('adm0_a3') == a0 and f['properties'].get('name') in names]))
    for n in spec.get('union', []):
        parts.append(done[n])
    if 'poly' in spec:
        parts.append(Polygon(spec['poly']))
    g = unary_union(parts).buffer(0)
    if 'box' in spec:
        g = g.intersection(box(*spec['box']))
    if 'minus' in spec:
        g = g.difference(done[spec['minus']].buffer(0.01))
    if spec.get('smooth'):
        g = g.buffer(spec['smooth']).buffer(-spec['smooth'])
    return g


def rings(g, tol, min_area):
    out = []
    for p in (g.geoms if hasattr(g, 'geoms') else [g]):
        if p.is_empty or p.geom_type != 'Polygon':
            continue
        s = p.simplify(tol, preserve_topology=True)
        if s.area > min_area:
            out.append([[round(x, 4), round(y, 4)] for x, y in s.exterior.coords])
    return out


def main(pdir):
    spec = json.load(open(os.path.join(pdir, 'shapes_spec.json')))
    done, out = {}, {}
    for name, sp in spec.items():
        g = build(sp, done); done[name] = g
        if name.startswith('_'):
            continue
        out[name] = rings(g, sp.get('tol', 0.006), sp.get('min_area', 0.0015))
        print(f'{name}: {len(out[name])} rings, {sum(map(len, out[name]))} pts')
    json.dump(out, open(os.path.join(pdir, 'shapes.json'), 'w'), separators=(',', ':'))


if __name__ == '__main__':
    main(sys.argv[1])
