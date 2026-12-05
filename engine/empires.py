"""Historical empire extents (approximations built from modern countries, clipped with lon/lat boxes) +
map layers for 'claims': overlapping territories drawn with diagonal two-colour stripes."""
import json, os, math, functools
import numpy as np
import skia
from shapely.geometry import shape, box, Polygon, MultiPolygon
from shapely.ops import unary_union
from .render import Layer, W, H, rgba, clamp, smooth, ease_io
from . import geo
from .layers import geom_path

ROOT = os.path.join(os.path.dirname(__file__), '..')


@functools.lru_cache(None)
def _cfeats():
    fc = json.load(open(os.path.join(geo.DATA, 'countries10.geojson')))
    out = {}
    for f in fc['features']:
        p = f['properties']
        g = shape(f['geometry'])
        for k in ('NAME', 'ADMIN', 'NAME_LONG', 'ISO_A3'):
            v = p.get(k)
            if v and v not in out:
                out[v] = g
    return out


@functools.lru_cache(None)
def _states():
    fc = json.load(open(os.path.join(geo.DATA, 'states50.geojson')))
    return {f['properties']['postal']: shape(f['geometry']) for f in fc['features']
            if f['properties'].get('adm0_a3') == 'USA'}


def C(*names, clip=None):
    gs = []
    for n in names:
        g = _cfeats()[n]
        gs.append(g)
    g = unary_union(gs)
    if clip:
        g = g.intersection(box(*clip))
    return g


def ST(*codes, clip=None):
    g = unary_union([_states()[c] for c in codes])
    if clip:
        g = g.intersection(box(*clip))
    return g


def _clean(g, tol=0.04):
    g = g.buffer(0.01).buffer(-0.01).simplify(tol, preserve_topology=True)
    parts = list(g.geoms) if isinstance(g, MultiPolygon) else [g]
    parts = [Polygon(p.exterior, [r for r in p.interiors if Polygon(r).area > 25]) for p in parts if p.area > 0.02]
    parts = [p.segmentize(1.0) for p in parts]
    return MultiPolygon(parts) if len(parts) > 1 else parts[0]


@functools.lru_cache(None)
def empire(name):
    """lon/lat geometry of an empire at (roughly) its peak."""
    if name == 'british':      # ~1920
        g = unary_union([C('Canada', 'Australia', 'New Zealand', 'India', 'Pakistan', 'Bangladesh', 'Myanmar', 'Sri Lanka',
                           'Egypt', 'Sudan', 'S. Sudan', 'Kenya', 'Uganda', 'Tanzania', 'Zambia', 'Zimbabwe', 'Malawi',
                           'Botswana', 'South Africa', 'Lesotho', 'eSwatini', 'Namibia', 'Nigeria', 'Ghana', 'Sierra Leone',
                           'Gambia', 'Iraq', 'Jordan', 'Israel', 'Palestine', 'Malaysia', 'Guyana', 'Belize', 'Ireland',
                           'United Kingdom', 'Kuwait', 'Qatar', 'United Arab Emirates', 'Somaliland', 'Brunei', 'Jamaica',
                           'Papua New Guinea', 'Cyprus'),
                         C('Yemen', clip=(43, 12, 46, 14)), C('Somalia', clip=(40, 8, 52, 12))])
    elif name == 'french':     # ~1920
        g = C('Algeria', 'Tunisia', 'Morocco', 'Mauritania', 'Mali', 'Niger', 'Chad', 'Senegal', 'Guinea', "Côte d'Ivoire",
              'Burkina Faso', 'Benin', 'Togo', 'Cameroon', 'Gabon', 'Congo', 'Central African Rep.', 'Madagascar', 'Djibouti',
              'Vietnam', 'Laos', 'Cambodia', 'Syria', 'Lebanon', 'France')
    elif name == 'spanish':    # ~1790
        g = unary_union([C('Mexico', 'Guatemala', 'Honduras', 'El Salvador', 'Nicaragua', 'Costa Rica', 'Panama', 'Cuba',
                           'Dominican Rep.', 'Puerto Rico', 'Colombia', 'Venezuela', 'Ecuador', 'Peru', 'Bolivia', 'Chile',
                           'Argentina', 'Paraguay', 'Uruguay', 'Philippines', 'Spain'),
                         ST('CA', 'NV', 'UT', 'AZ', 'NM', 'TX', 'FL'), ST('CO', 'WY', clip=(-112, 30, -104, 42))])
    elif name == 'portuguese':
        g = C('Brazil', 'Portugal', 'Angola', 'Mozambique', 'Guinea-Bissau')
    elif name == 'roman':      # 117 AD
        g = unary_union([C('Italy', 'France', 'Spain', 'Portugal', 'Belgium', 'Luxembourg', 'Switzerland', 'Slovenia', 'Croatia',
                           'Bosnia and Herz.', 'Serbia', 'Montenegro', 'Albania', 'North Macedonia', 'Kosovo', 'Greece',
                           'Bulgaria', 'Turkey', 'Cyprus', 'Syria', 'Lebanon', 'Israel', 'Palestine', 'Tunisia', 'Malta'),
                         C('United Kingdom', clip=(-6, 50, 2, 55)), C('Netherlands', clip=(3, 50, 7, 52)),
                         C('Germany', clip=(6, 47, 10, 50.5)), C('Austria', 'Hungary', clip=(9, 45.5, 19, 48.3)),
                         C('Romania', clip=(21, 43.5, 26, 47.5)), C('Jordan', clip=(34, 29, 38, 33)),
                         C('Egypt', clip=(25, 22, 35, 32)), C('Libya', clip=(9, 29.5, 26, 34)),
                         C('Algeria', clip=(-2, 34.5, 9, 38)), C('Morocco', clip=(-10, 33, -1, 36)),
                         C('Iraq', clip=(38, 29.5, 48, 37.5)), C('Armenia', 'Azerbaijan', 'Georgia', clip=(40, 38, 48, 42.5)),
                         C('Saudi Arabia', clip=(34, 26, 38, 30)), C('Ukraine', clip=(32, 44, 37, 45.6))])
    elif name == 'ottoman':    # ~1683
        g = unary_union([C('Turkey', 'Greece', 'Bulgaria', 'Serbia', 'Bosnia and Herz.', 'Montenegro', 'Albania',
                           'North Macedonia', 'Kosovo', 'Hungary', 'Moldova', 'Syria', 'Lebanon', 'Israel', 'Palestine', 'Jordan',
                           'Iraq', 'Cyprus', 'Tunisia', 'Kuwait', 'Romania', 'Georgia', 'Armenia'),
                         C('Egypt', clip=(24, 22, 37, 32)), C('Libya', clip=(9, 27, 26, 34)), C('Algeria', clip=(-2, 32, 9, 38)),
                         C('Saudi Arabia', clip=(34, 16, 41, 30)), C('Yemen', clip=(42, 12, 46, 17)),
                         C('Ukraine', clip=(29, 44, 38, 47.6)), C('Croatia', clip=(15, 44, 19.5, 46)),
                         C('Russia', clip=(36, 43, 40, 47)), C('Sudan', 'Eritrea', clip=(34, 15, 40, 22))])
    elif name == 'russian':    # ~1866
        g = unary_union([C('Russia', 'Finland', 'Estonia', 'Latvia', 'Lithuania', 'Belarus', 'Ukraine', 'Moldova', 'Georgia',
                           'Armenia', 'Azerbaijan', 'Kazakhstan', 'Uzbekistan', 'Turkmenistan', 'Kyrgyzstan', 'Tajikistan'),
                         C('Poland', clip=(17.5, 49.5, 24.5, 55)), ST('AK')])
    elif name == 'mexico':     # 1821
        g = unary_union([ST('CA', 'NV', 'UT', 'AZ', 'NM', 'TX'), ST('CO', 'WY', clip=(-112, 30, -104, 42.1)),
                         C('Mexico', 'Guatemala', 'Honduras', 'El Salvador', 'Nicaragua', 'Costa Rica')])
    elif name == 'mongol':     # ~1279
        g = unary_union([C('Mongolia', 'China', 'North Korea', 'South Korea', 'Kazakhstan', 'Kyrgyzstan', 'Uzbekistan',
                           'Turkmenistan', 'Tajikistan', 'Afghanistan', 'Iran', 'Iraq', 'Georgia', 'Armenia', 'Azerbaijan',
                           'Moldova', 'Ukraine', 'Belarus'),
                         C('Russia', clip=(28, 44, 135, 60)), C('Pakistan', clip=(60, 30, 78, 37.5)),
                         C('Turkey', clip=(36, 36, 45, 42)), C('Syria', clip=(38, 34, 43, 37.5)),
                         C('Romania', clip=(26, 44, 30, 48.3)), C('Bulgaria', clip=(25, 43, 29, 44.3)),
                         C('Myanmar', clip=(94, 22, 99, 27)), C('Vietnam', clip=(102, 21, 107, 23))])
    # --- colonial claims on the USA (for "who gets America?")
    elif name == 'us_britain':
        g = ST('ME', 'NH', 'VT', 'MA', 'RI', 'CT', 'NY', 'NJ', 'PA', 'DE', 'MD', 'VA', 'WV', 'NC', 'SC', 'GA', 'KY', 'TN', 'OH',
               'MI', 'IN', 'IL', 'WI', 'WA', 'OR', 'ID')
    elif name == 'us_france':
        g = unary_union([ST('LA', 'AR', 'MO', 'IA', 'MN', 'ND', 'SD', 'NE', 'KS', 'OK', 'MS', 'AL'),
                         ST('MT', 'WY', 'CO', clip=(-112, 37, -104, 49))])
    elif name == 'us_spain':
        g = ST('CA', 'NV', 'UT', 'AZ', 'NM', 'TX', 'FL')
    elif name == 'us_russia':
        g = ST('AK')
    elif name == 'usa':
        g = C('United States of America')
    else:
        raise KeyError(name)
    return _clean(g)


def W_(g):
    """lon/lat -> world (mercator 0..1)."""
    return geo._proj(g)


class Stripes(Layer):
    """Disputed land: diagonal stripes in two (or more) empire colours, clipped to the overlap, with a slow
    marching motion and a white dashed rim (flat map)."""
    z = 12

    def __init__(self, geom_ll, colors, t0, t1=1e9, dur=0.5, width=26, opacity=0.9, speed=18):
        super().__init__(t0, t1)
        self.g = W_(geom_ll) if not geom_ll.is_empty else geom_ll
        self.colors, self.dur, self.width, self.opacity, self.speed = colors, dur, width, opacity, speed
        self.key = id(self)

    def draw(self, c, view, t):
        if self.g.is_empty:
            return
        a = smooth(clamp((t - self.t0) / self.dur)) * (clamp((self.t1 - t) / 0.3) if self.t1 < 1e8 else 1)
        if a <= 0:
            return
        path = geom_path(self.g, view, self.key)
        b = path.computeTightBounds()
        c.save()
        c.clipPath(path, doAntiAlias=True)
        n = len(self.colors)
        wdt = self.width
        off = ((t - self.t0) * self.speed) % (wdt * n)
        span = b.width() + b.height()
        k = 0
        x = b.left() - b.height() - wdt * n + off
        while x < b.right() + wdt:
            col = self.colors[k % n]
            p = skia.Path()
            p.moveTo(x, b.bottom()); p.lineTo(x + wdt, b.bottom())
            p.lineTo(x + wdt + b.height(), b.top()); p.lineTo(x + b.height(), b.top()); p.close()
            c.drawPath(p, skia.Paint(AntiAlias=True, Color4f=rgba(col, self.opacity * a)))
            x += wdt
            k += 1
        c.restore()
        rim = skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.95 * a), Style=skia.Paint.kStroke_Style, StrokeWidth=3.0)
        rim.setPathEffect(skia.DashPathEffect.Make([14, 9], -(t * 30) % 23))
        c.drawPath(path, rim)


class ClaimBar(Layer):
    """HUD under the captions: a row of round flag chips (one per claimant) that pop in as each empire
    is introduced, with a counter 'CLAIMS: n'. items: [(t, flag_code, colour)]."""
    screen = True
    z = 88

    def __init__(self, items, t0, t1=1e9, y=0.835, title='CLAIMS'):
        super().__init__(t0, t1)
        self.items, self.y, self.title = items, y, title

    def draw(self, c, view, t):
        from .flags import flag_image
        from .render import font
        fa = smooth(clamp((t - self.t0) / 0.4)) * (clamp((self.t1 - t) / 0.4) if self.t1 < 1e8 else 1)
        if fa <= 0:
            return
        shown = [it for it in self.items if t >= it[0]]
        n = len(shown)
        r = 44
        gap = 18
        total = len(self.items) * (2 * r + gap) - gap
        x0 = W / 2 - total / 2 + r
        y = H * self.y
        # pill background
        bg = skia.RRect.MakeRectXY(skia.Rect(x0 - r - 22, y - r - 16, x0 - r + total + 22, y + r + 16), r + 16, r + 16)
        c.drawRRect(bg, skia.Paint(AntiAlias=True, Color4f=rgba('#06141d', 0.55 * fa)))
        for i, (ti, code, col) in enumerate(self.items):
            x = x0 + i * (2 * r + gap)
            k = clamp((t - ti) / 0.35)
            if k <= 0:
                c.drawCircle(x, y, r * 0.55, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.18 * fa)))
                continue
            s = (1 + 0.35 * math.sin(math.pi * k)) * smooth(k) if k < 1 else 1
            c.save(); c.translate(x, y); c.scale(s, s)
            im = flag_image(code)
            path = skia.Path().addCircle(0, 0, r)
            c.save(); c.clipPath(path, doAntiAlias=True)
            hh = 2 * r; ww = hh * im.width() / im.height()
            c.drawImageRect(im, skia.Rect(-ww / 2, -hh / 2, ww / 2, hh / 2), skia.SamplingOptions(skia.FilterMode.kLinear),
                            skia.Paint(AntiAlias=True, Alphaf=fa))
            c.restore()
            c.drawCircle(0, 0, r, skia.Paint(AntiAlias=True, Color4f=rgba(col, fa), Style=skia.Paint.kStroke_Style,
                                             StrokeWidth=7))
            c.restore()
        f = font('Roboto-Black', 34)
        txt = f'{self.title}: {n}'
        tw = f.measureText(txt)
        c.drawString(txt, W / 2 - tw / 2, y - r - 32, f, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', 0.92 * fa)))
