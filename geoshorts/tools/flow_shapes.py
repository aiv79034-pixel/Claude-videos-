"""Shapes for GeoFlow projects (engine/web/flow.js): simplified lon/lat rings per key.
usage: python3 tools/flow_shapes.py projects/<p>      reads <p>/flow_shapes.json, writes <p>/shapes.json
spec: {"key": {"states": ["US-AK", ...]} | {"country": "USA", "mainland": true} | {"lakes": ["Lake Erie", ...]},
       "tol": 0.02 (deg simplify), "minArea": 0.01 (deg^2, drop tiny islands)}"""
import sys, json, os
from shapely.geometry import shape, mapping, MultiPolygon, Polygon
from shapely.ops import unary_union
P = sys.argv[1]; NE = os.path.join(os.path.dirname(__file__), '..', 'data', 'ne')
spec = json.load(open(os.path.join(P, 'flow_shapes.json')))
load = lambda f: json.load(open(os.path.join(NE, f)))['features']
ST, CO, LK = load('ne_10m_admin_1_states_provinces.geojson'), load('ne_10m_admin_0_countries.geojson'), load('ne_10m_lakes.geojson')
out = {}
for key, s in spec.items():
    if 'states' in s: geoms = [shape(f['geometry']) for f in ST if f['properties']['iso_3166_2'] in s['states']]
    elif 'geonunit' in s: geoms = [shape(f['geometry']) for f in ST if f['properties'].get('adm0_a3') == s.get('adm0', 'GBR') and f['properties'].get('geonunit') in s['geonunit']]
    elif 'countries' in s: geoms = [shape(f['geometry']).buffer(0.003) for f in CO if f['properties']['ADM0_A3'] in s['countries']]   # merged outline
    elif 'country' in s: geoms = [shape(f['geometry']) for f in CO if f['properties']['ADM0_A3'] == s['country']]
    else: geoms = [shape(f['geometry']) for f in LK if f['properties'].get('name') in s['lakes']]
    g = unary_union(geoms).buffer(0)
    if 'clip' in s:   # [lon0, lat0, lon1, lat1]
        from shapely.geometry import box; g = g.intersection(box(*s['clip']))
    polys = list(g.geoms) if isinstance(g, MultiPolygon) else [g]
    rings = []
    for p in sorted(polys, key=lambda p: -p.area):
        if p.area < s.get('minArea', 0.01): continue
        q = p.simplify(s.get('tol', 0.02), preserve_topology=True)
        if q.is_empty: continue
        rings.append([[round(x, 4), round(y, 4)] for x, y in q.exterior.coords])
    out[key] = rings
    print(key, len(rings), 'rings', sum(len(r) for r in rings), 'pts')
json.dump(out, open(os.path.join(P, 'shapes.json'), 'w'), separators=(',', ':'))
