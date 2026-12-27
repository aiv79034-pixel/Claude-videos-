"""Bake textures for the WebGL engine.

Outputs (build/<project>/tex/):
  globe.jpg            8192x4096 graded satellite (equirect)
  globe_ov.png         8192x4096 overlay: R,G = feature id (16 bit), B,A = distance to own boundary (km*10, 16 bit)
  <region>.jpg / <region>_ov.png  same for high-res regional patches
  manifest.json        ids, names, iso2, label points, regions (bbox + size)

Feature ids: 1..N = Natural Earth admin-0 countries (sorted ADM0_A3), 1000+ = marine polygons (seas/gulfs).
A distance of 0 is the border; the shader uses it for anti-aliased borders, shrinking and flooding fronts.
"""
import os, json, math, sys, functools
import numpy as np
from PIL import Image
from scipy import ndimage
from . import tiles, geo, grade

ROOT = tiles.ROOT
SEA_BASE = 1000
CUSTOM_BASE = 1900
CUSTOM = []          # [{'code','poly':[[lon,lat]...],'within':'ITA'}] set by bake_project


@functools.lru_cache(None)
def registry():
    cs = geo.countries()
    codes = sorted(cs)
    reg = {'countries': {}, 'seas': {}}
    for i, c in enumerate(codes, 1):
        d = cs[c]
        reg['countries'][c] = {'id': i, 'name': d['name'], 'iso2': d['iso2'], 'label': d['label']}
    for j, (n, d) in enumerate(sorted(geo.seas().items())):
        reg['seas'][n] = {'id': SEA_BASE + j}
    reg['custom'] = {}
    for j, c in enumerate(CUSTOM):
        reg['custom'][c['code']] = {'id': CUSTOM_BASE + j, 'within': c.get('within')}
    return reg


@functools.lru_cache(None)
def _admin1():
    return geo._load('ne_10m_admin_1_states_provinces')


def custom_polys(c):
    """polygons of a custom territory: inline 'poly' ring, a GeoJSON file ('geojson', path relative to geoshorts/),
    an admin-1 union ('admin1': {"adm0": "ITA", "field": "region", "values": [...]}) or a precomputed
    '_polys' (procedural fragments)."""
    if '_polys' in c:
        return c['_polys']
    if 'poly' in c:
        return [[c['poly']]]
    if 'admin1' in c:
        a = c['admin1']
        return [r for f in _admin1() if f['properties'].get('adm0_a3') == a['adm0'] and f['properties'].get(a['field']) in a['values']
                for r in geo._rings(f['geometry'])]
    d = json.load(open(os.path.join(ROOT, c['geojson'])))
    out = []
    for f in d.get('features', [d]):
        out += geo._rings(f['geometry'])
    return out


def export_borders(pairs, tol=0.02):
    """shared boundary lines between two countries ([[lon,lat]...] lists) for 2D line components (walls, fronts)."""
    from shapely.geometry import shape
    from shapely.ops import unary_union, linemerge
    cs = geo.countries(); out = {}
    for a, b in pairs:
        ga = unary_union([shape({'type': 'Polygon', 'coordinates': p}) for p in cs[a]['polys']]).buffer(0)
        gb = unary_union([shape({'type': 'Polygon', 'coordinates': p}) for p in cs[b]['polys']]).buffer(0)
        line = ga.buffer(0.01).intersection(gb.boundary)
        line = linemerge(line) if line.geom_type == 'MultiLineString' else line
        geoms = list(getattr(line, 'geoms', [line]))
        out[a + '|' + b] = [[[round(x, 4), round(y, 4)] for x, y in g.simplify(tol).coords] for g in geoms if g.geom_type == 'LineString' and g.length > 0.2]
    return out


def _overlay(grid, land):
    reg = registry()
    cs, ss = geo.countries(), geo.seas()
    # seas first, then countries on top (countries always win on land)
    polys = [ss[n]['polys'] for n in reg['seas']] + [cs[c]['polys'] for c in reg['countries']]
    vals = [v['id'] for v in reg['seas'].values()] + [v['id'] for v in reg['countries'].values()]
    ids = grid.raster(polys, vals)
    # sea polygons only where there is no land
    sea = (ids >= SEA_BASE) & (ids < CUSTOM_BASE)
    ids[sea & (land > 0.5)] = 0
    # custom territories (corridors, historical borders...) painted inside their host feature only
    for c in CUSTOM:
        cid = reg['custom'][c['code']]['id']
        m = grid.raster([custom_polys(c)], [1]) > 0
        if c.get('within'):
            host = reg['countries'].get(c['within']) or reg['custom'][c['within']]   # a custom host works too (declared earlier)
            m &= ids == host['id']
        if c.get('land_only'):
            m &= land > 0.5
        for ex in c.get('except', []):          # leave these countries to their own id
            m &= ids != reg['countries'][ex]['id']
        ids[m] = cid
    # boundaries: id differs from a 4-neighbour
    b = np.zeros(ids.shape, bool)
    b[:, 1:] |= ids[:, 1:] != ids[:, :-1]; b[:, :-1] |= ids[:, 1:] != ids[:, :-1]
    b[1:, :] |= ids[1:, :] != ids[:-1, :]; b[:-1, :] |= ids[1:, :] != ids[:-1, :]
    kx, ky = grid.km_per_px()
    dist = ndimage.distance_transform_edt(~b, sampling=(ky, kx))
    d16 = np.clip(dist * 10, 0, 65535).astype(np.uint32)
    out = np.stack([ids & 255, (ids >> 8) & 255, d16 & 255, d16 >> 8], -1).astype(np.uint8)
    _overlay.last = (ids, dist, grid)
    return out


def area_table(codes, step=0.5, maxkm=400):
    """area (km2) remaining when a feature is shrunk by d km from every border/coast (same field the shader uses)."""
    ids, dist, grid = _overlay.last
    reg = registry()
    lat = grid.lat1 - (np.arange(grid.h) + 0.5) / grid.h * (grid.lat1 - grid.lat0)
    kx = (grid.lon1 - grid.lon0) / grid.w * 111.32 * np.cos(np.radians(lat))
    ky = (grid.lat1 - grid.lat0) / grid.h * 110.57
    pa = (kx * ky)[:, None] * np.ones((1, grid.w))
    out = {}
    for c in codes:
        fid = (reg['countries'].get(c) or reg['custom'].get(c))['id']
        m = ids == fid
        d, a = dist[m], pa[m]
        ds = np.arange(0, maxkm, step)
        order = np.argsort(d); cum = np.cumsum(a[order][::-1])[::-1]
        idx = np.searchsorted(d[order], ds)
        out[c] = {'step': step, 'area': [float(cum[i]) if i < len(cum) else 0.0 for i in idx]}
    return out


def bake(outdir, name, lon0, lon1, lat0, lat1, z, maxpx=8192, source='gibs', match_gibs=False):
    os.makedirs(outdir, exist_ok=True)
    air = source.split('+')[0] in tiles.AERIAL
    rgb = tiles.equirect_aerial(source, lon0, lon1, lat0, lat1, z) if air else tiles.equirect_eox(lon0, lon1, lat0, lat1, z) if source == 'eox' else tiles.equirect(lon0, lon1, lat0, lat1, z)
    h, w = rgb.shape[:2]
    s = min(1.0, maxpx / max(w, h))
    W, H = int(round(w * s)), int(round(h * s))
    if s < 1:
        rgb = np.asarray(Image.fromarray(rgb).resize((W, H), Image.LANCZOS))
    grid = geo.Grid(lon0, lon1, lat0, lat1, W, H)
    lakes = [r for f in geo._load('ne_10m_lakes') for r in geo._rings(f['geometry'])]
    land = np.clip(grid.mask(geo.land_polys()) - grid.mask(lakes), 0, 1)
    kx, _ = grid.km_per_px()
    g = grade.grade_aerial(rgb) if air else grade.grade_natural(rgb) if source == 'eox' else grade.grade(rgb, land, px_scale=max(0.5, min(2.0, 1.0 / max(kx, 0.25))))
    if source == 'eox' and match_gibs:   # low-frequency colour transfer onto the GIBS grade, keeps EOX detail; seams vanish
        from PIL import ImageFilter
        ref = tiles.equirect(lon0, lon1, lat0, lat1, min(7, z))
        ref = grade.grade(ref, np.asarray(Image.fromarray((land * 255).astype(np.uint8)).resize((ref.shape[1], ref.shape[0]))) / 255.0, px_scale=1.0)
        ref = np.asarray(Image.fromarray(ref).resize((W, H), Image.BICUBIC)).astype(np.float32)
        if match_gibs == 'town':
            lm = land > 0.9; g = grade.grade_town(rgb, ref[lm].mean(0), (52, 116, 122), land, 1.1 / max(kx, 1e-3))
        rad = max(6, W // 60)
        blur = lambda a: np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(rad))).astype(np.float32)
        if match_gibs != 'town': g = np.clip(g.astype(np.float32) - blur(g.astype(np.float32)) + blur(ref), 0, 255).astype(np.uint8)
    Image.fromarray(g).save(os.path.join(outdir, name + '.jpg'), quality=94)
    ov = _overlay(grid, land)
    Image.fromarray(ov, 'RGBA').save(os.path.join(outdir, name + '_ov.png'), compress_level=3)
    print('baked', name, W, H, 'km/px %.2f' % kx)
    return {'name': name, 'bbox': [lon0, lon1, lat0, lat1], 'size': [W, H], 'source': source}


def export_shapes(codes, tol=0.01):
    """simplified outer rings [[lon,lat]...] for 2D components (true-size ghosts, outlines)."""
    from shapely.geometry import shape
    cs = geo.countries(); out = {}
    for c in codes:
        rings = []
        for poly in cs[c]['polys']:
            g = shape({'type': 'Polygon', 'coordinates': [poly[0]]}).simplify(tol, preserve_topology=True)
            if g.area > 0.002: rings.append([[round(x, 4), round(y, 4)] for x, y in g.exterior.coords])
        out[c] = rings
    return out


def expand_custom(custom):
    """'voronoi' entries -> n fragment territories (code_0..code_n-1) clipped to the host country: the
    'shatter into hundreds of states' device. Deterministic (seeded) so re-bakes are identical."""
    from shapely.geometry import shape, MultiPoint, Polygon, mapping
    from shapely.ops import voronoi_diagram, unary_union
    out = []
    for c in custom:
        if 'voronoi' not in c:
            out.append(c); continue
        v = c['voronoi']
        host = unary_union([shape({'type': 'Polygon', 'coordinates': p}) for p in geo.countries()[v['within']]['polys']]).buffer(0)
        rng = np.random.default_rng(v.get('seed', 1))
        x0, y0, x1, y1 = host.bounds; pts = []
        from shapely.geometry import Point
        while len(pts) < v['n']:
            q = Point(rng.uniform(x0, x1), rng.uniform(y0, y1))
            if host.contains(q): pts.append(q)
        cells = voronoi_diagram(MultiPoint(pts), envelope=host.envelope.buffer(1))
        for i, cell in enumerate(cells.geoms):
            g = cell.intersection(host)
            if g.is_empty: continue
            polys = [g] if g.geom_type == 'Polygon' else [p for p in getattr(g, 'geoms', []) if p.geom_type == 'Polygon']
            rings = [[[list(map(float, xy)) for xy in p.exterior.coords]] for p in polys]
            out.append({'code': f"{c['code']}_{i}", 'within': v['within'], '_polys': rings, 'fragment_of': c['code']})
    return out


def export_admin1_shapes(specs, tol=0.01):
    from shapely.geometry import shape
    out = {}
    for adm0, field, value in specs:
        rings = []
        for f in _admin1():
            p = f['properties']
            if p.get('adm0_a3') == adm0 and p.get(field) == value:
                for poly in geo._rings(f['geometry']):
                    g = shape({'type': 'Polygon', 'coordinates': [poly[0]]}).simplify(tol, preserve_topology=True)
                    if g.area > 0.002: rings.append([[round(x, 4), round(y, 4)] for x, y in g.exterior.coords])
        out[value] = rings
    return out


# Reusable high-detail world: every project can say  "shared": ["europe", "africa", ...]  and nothing is baked again.
WORLD = {'europe': (-26, 46, 33, 73, 6), 'africa': (-20, 54, -37, 39, 6), 'west_asia': (24, 80, 5, 57, 6), 'east_asia': (68, 150, -12, 56, 6),
         'north_america': (-170, -50, 5, 75, 6), 'south_america': (-85, -32, -57, 15, 6), 'oceania': (108, 180, -50, 2, 6)}


def world_piece(lut, name):
    key = os.path.splitext(os.path.basename(lut))[0]; d = os.path.join(ROOT, 'build', '_world_' + key); meta = os.path.join(d, name + '.json')
    if not os.path.exists(meta):
        grade.GRADE['lut'] = lut; CUSTOM[:] = []; registry.cache_clear()
        m = bake(d, 'globe', -180, 180, -90, 90, 4, 8192) if name == 'globe' else bake(d, name, *WORLD[name])
        json.dump(m, open(meta, 'w'))
    return dict(json.load(open(meta)), base=f'/build/_world_{key}/')


def bake_project(project, regions, custom=(), areas=(), shapes=(), borders=(), admin1_shapes=(), grade_over=None, shared=()):
    """regions: list of (name, lon0, lon1, lat0, lat1, z[, area_codes]). 'globe' is always baked.
    grade_over: dict of grade.GRADE overrides (e.g. the CineShorts look); forces a globe re-bake."""
    if grade_over: grade.GRADE.update({k: tuple(v) if isinstance(v, list) else v for k, v in grade_over.items()})
    custom = expand_custom(custom)
    CUSTOM[:] = list(custom); registry.cache_clear()
    outdir = os.path.join(ROOT, 'build', project, 'tex')
    man = {'registry': registry(), 'regions': [], 'areas': {}}
    gpath = os.path.join(outdir, 'globe_ov.png'); os.makedirs(outdir, exist_ok=True)
    lut = (grade_over or {}).get('lut'); lib = lut and not custom   # custom territories repaint the ids, so they need their own bake
    if shared and not lib: raise SystemExit('shared world pieces need grade.lut and no custom territories; list normal regions instead')
    if lib:
        man['globe'] = world_piece(lut, 'globe'); man['regions'] += [world_piece(lut, n) for n in shared]
    elif not os.path.exists(gpath) or custom or grade_over:
        man['globe'] = bake(outdir, 'globe', -180, 180, -90, 90, 4, 8192)
    else:
        man['globe'] = {'name': 'globe', 'bbox': [-180, 180, -90, 90], 'size': [8192, 4096]}
    for r in regions:
        if isinstance(r, dict):   # {"name","bbox":[lon0,lon1,lat0,lat1],"z","source":"gibs|eox","areas":[...]}
            codes = r.get('areas', [])
            man['regions'].append(bake(outdir, r['name'], *r['bbox'], r['z'], source=r.get('source', 'gibs'), match_gibs=r.get('match_gibs', False)))
        else:
            r = list(r); codes = r[6] if len(r) > 6 else []
            man['regions'].append(bake(outdir, *r[:6]))
        if codes: man['areas'].update(area_table(codes))
    man['shapes'] = export_shapes(shapes)
    man['borders'] = export_borders(borders)
    man['shapes'].update(export_admin1_shapes(admin1_shapes))
    man['fragments'] = {}
    for c in custom:
        if c.get('fragment_of'): man['fragments'].setdefault(c['fragment_of'], []).append(c['code'])
    for c in custom:
        if c.get('export'):
            man['shapes'][c['code']] = [[[round(x, 5), round(y, 5)] for x, y in p[0]] for p in custom_polys(c)]
    json.dump(man, open(os.path.join(outdir, 'manifest.json'), 'w'))
    return man


if __name__ == '__main__':
    spec = json.load(open(sys.argv[1]))
    bake_project(spec['project'], [r if isinstance(r, dict) else tuple(r) for r in spec['regions']], spec.get('custom', []), spec.get('areas', []), spec.get('shapes', []), spec.get('borders', []), spec.get('admin1_shapes', []), spec.get('grade'), spec.get('shared', []))
