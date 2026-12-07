"""Video 1: "Imagine every country belonged to whoever it's named after" (GeoBerry-style series).
Everything is timed from timing.json (line starts + Whisper word times of the final voice-over)."""
import os, sys, json, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from core import basemap, geo
from core.stage import Cam, MapLayers, Video, W, H
from core.globe import GlobeCam
from core.fx import Fleet, FlagFill, Region, Label, Prop, Route, Stamp, Headline, Captions, Bubble, Backdrop
from core.flagchar import FlagChar
from core.portrait import Portrait
from core.doll import Doll, DollArt

TM = json.load(open(os.path.join(HERE, 'timing.json')))
L = [l['t0'] for l in TM['lines']]
E = [l['t1'] for l in TM['lines']]


def w(i, word, nth=0):
    """start time of the nth word in line i containing `word`"""
    hits = [x['t0'] for x in TM['words'] if x['line'] == i and word.lower() in x['w'].lower()]
    return hits[min(nth, len(hits) - 1)] if hits else L[i]


def lay(n, a, b, c, d, z):
    return basemap.layer('sat', geo.wx(a), geo.wy(b), geo.wx(a) + (c - a) / 360, geo.wy(d), z, n)


WORLD = basemap.layer('sat', 0, geo.wy(80), 1, geo.wy(-60), 5, 'world')
LAYERS = MapLayers([WORLD, lay('europe', -12, 62, 32, 34, 6), lay('philippines', 112, 22, 130, 3, 7),
                    lay('nsa', -84, 14, -56, -25, 6), lay('mauritius_w', 52, -14, 64, -26, 8),
                    lay('mauritius', 57.2, -19.85, 57.95, -20.6, 11), lay('camerica', -94, 18, -82, 9, 8),
                    lay('elsal', -90.4, 14.6, -87.4, 12.9, 10), lay('rome', 12.30, 42.0, 12.60, 41.80, 14)])

C = geo.country
PASTEL = ['#f4a6a6', '#a6c8f4', '#f6d37a', '#a8e6b8', '#d7b4f3', '#f7b98b', '#9fe3e0', '#f2a7d0', '#c9e58f', '#b8c4f7']
SWE, ESP, ITA, VEN, NLD, VAT = '#8fbaf0', '#f7d36b', '#9fe0a8', '#f4a3a0', '#ffb36b', '#fff1a0'
VATICAN = geo.lonlat_poly([(12.4458, 41.9031), (12.4497, 41.9068), (12.4532, 41.9075), (12.4566, 41.9058),
                           (12.4580, 41.9036), (12.4588, 41.9022), (12.4566, 41.9013), (12.4537, 41.9004),
                           (12.4500, 41.9002), (12.4466, 41.9012)])
AMERICAS = ['Canada', 'United States of America', 'Mexico', 'Guatemala', 'Belize', 'Honduras', 'El Salvador',
            'Nicaragua', 'Costa Rica', 'Panama', 'Cuba', 'Haiti', 'Dominican Rep.', 'Jamaica', 'Colombia', 'Venezuela',
            'Guyana', 'Suriname', 'Ecuador', 'Peru', 'Brazil', 'Bolivia', 'Paraguay', 'Chile', 'Argentina', 'Uruguay',
            'Greenland']


def opener_fills(t0, t1, keep=()):
    """every country pops in as a pastel fill, in a wave from the camera centre (refs' opening)"""
    out = []
    rnd = random.Random(7)
    names = sorted({ft['properties']['NAME'] for ft in geo._fc('countries10.geojson')})
    for n in names:
        if n in keep or n == 'Antarctica':
            continue
        g = C(n)
        if g is None or g.area < 2e-7:
            continue
        c = g.centroid
        d = abs(c.x - geo.wx(60)) + abs(c.y - geo.wy(45))
        ts = t0 + 0.15 + min(1.6, d * 4.5) + rnd.random() * 0.25
        out.append(Region(g.simplify(0.00004), rnd.choice(PASTEL), ts, t1, flash=False, alpha=0.72))
    return out


def build(with_captions=True):
    O = []
    T_END = E[13] + 0.35          # punchline ends -> doll scene
    DUR = T_END + 4.8

    # ---------------- 0-1  premise + Russia
    O += opener_fills(0.0, L[1] + 0.35, keep=('Russia', 'Sweden'))
    for code, at in [('us', (-100, 40)), ('br', (-52, -9)), ('cn', (103, 34)), ('in', (79, 22)), ('au', (134, -25)),
                     ('ca', (-105, 58)), ('eg', (30, 26)), ('de', (10, 51))]:
        O.append(FlagChar(code, at, 0.6 + random.Random(code).random() * 1.4, L[1] + 0.3, w=156,
                          expr=[(0, 'neutral'), (L[0] + 2.0, 'confused')], arms=[(0, 'down'), (L[0] + 2.2, 'shrug')]))
    RU = C('Russia'); SE = C('Sweden')
    O.append(Region(RU, '#f4a6a6', 0.4, E[3] + 1.25, to=(L[1], '#f08c8c'), flash=False))
    O.append(Region(SE, SWE, 0.5, E[3] + 1.2, flash=False))
    O.append(FlagChar('ru', (96, 63), 0.7, E[3] + 1.1, w=221,
                      expr=[(0, 'neutral'), (L[1], 'happy'), (L[2], 'neutral'), (w(3, 'Sweden') + 0.1, 'shock')],
                      arms=[(0, 'down'), (L[1], 'hips'), (w(3, 'Sweden') + 0.1, 'up')],
                      lines=[(E[3] + 0.05, E[3] + 1.05, 'Wait, what?')], shake=(w(3, 'Sweden') + 0.1,), z=31))
    # ---------------- 2  the Rus came from Sweden
    O.append(FlagChar('se', (16.5, 62.5), w(2, 'Sweden') - 0.15, E[3] + 1.1, w=156,
                      expr=[(0, 'smug'), (w(3, 'Sweden'), 'excited')], arms=[(0, 'hips'), (w(3, 'Sweden'), 'up')],
                      move=[(w(3, 'belongs'), (60, 60))], grow=(w(3, 'Sweden'), 1.5), z=32))
    rus = Route([(17.2, 59.4), (24.5, 59.8), (30.5, 59.9)], w(2, 'Rus'), E[3] + 0.3, draw_dur=L[3] - w(2, 'Rus') + 0.6,
                color='#ffffff', width=4, bend=0.06, head=False)
    O += [rus, Fleet(rus, 'longship.png', w(2, 'Rus') - 0.1, E[3] + 0.3, size=125, span_ref=46),
          Label('THE RUS', (33, 55.5), w(2, 'Rus') + 0.1, L[3], kind='plate', size=40, flag='🪓'),
          Label('Vikings', (33, 53.3), w(2, 'Vikings'), L[3], kind='tag', size=34)]
    # ---------------- 3  Russia turns Swedish (flood from the west)
    O.append(FlagFill(RU, 'se', w(2, 'Sweden') - 0.1, w(3, 'Sweden') + 0.05, E[3] + 1.25, seed=(33, 59)))
    # ---------------- 4  globe hop -> Philippines
    g1 = (L[4] - 0.35, L[4] + 1.45)
    PH = C('Philippines')
    O.append(Region(PH, '#a8e6b8', g1[1] - 0.1, E[4] + 1.0))
    O.append(FlagFill(PH, 'es', max(g1[1], w(4, 'Spain')), w(4, 'back') + 0.1, E[4] + 1.0, seed=(121, 15.5)))
    O.append(FlagChar('ph', (125.2, 12.2), g1[1], E[4] + 1.0, w=156,
                      expr=[(0, 'worried'), (E[4], 'sad')], arms=[(0, 'down'), (E[4], 'cover')],
                      lines=[(E[4] + 0.05, E[4] + 0.95, 'Not again...')]))
    O.append(FlagChar('es', (118.3, 16.6), w(4, 'Spain') if w(4, 'Spain') > g1[1] else g1[1] + 0.05, E[4] + 1.0, w=156,
                      expr=[(0, 'smug')], arms=[(0, 'hips'), (w(4, 'back'), 'point_r')]))
    O.append(Portrait('philip2', 'KING PHILIP II', 'Spain · 1527–1598', w(4, 'Philip') - 0.1, E[4] + 0.95,
                      x=0.70, y=0.25, w=300, tilt=4, point=(121.0, 14.6)))
    # ---------------- 5  globe hop -> Italy wakes up
    g2 = (L[5] - 0.3, L[5] + 1.35)
    IT = C('Italy')
    O.append(Region(IT, ITA, g2[1] - 0.1, L[6] + 0.6))
    O.append(FlagChar('it', (13.0, 43.4), g2[1], L[6] + 0.5, w=195,
                      expr=[(0, 'sleepy'), (w(5, 'continent') - 0.2, 'excited')], arms=[(0, 'down'), (w(5, 'continent'), 'up')]))
    # ---------------- 6  America -> Vespucci (Italy owns the Americas)
    SOUTH = {'Colombia', 'Venezuela', 'Guyana', 'Suriname', 'Ecuador', 'Peru', 'Brazil', 'Bolivia', 'Paraguay', 'Chile',
             'Argentina', 'Uruguay'}
    na = geo.union(*[C(n).simplify(0.00003) for n in AMERICAS if C(n) is not None and n not in SOUTH and n != 'Greenland'])
    sa = geo.union(*[C(n).simplify(0.00003) for n in SOUTH if C(n) is not None])
    O.append(FlagFill(na, 'it', w(6, 'America') - 0.2, w(6, 'named') + 0.3, L[8] + 0.2, seed=(-95, 38)))
    O.append(FlagFill(sa, 'it', w(6, 'Amerigo'), w(6, 'Italian') + 0.1, L[8] + 0.2, seed=(-62, -10)))
    O.append(Portrait('vespucci', 'AMERIGO VESPUCCI', 'Florence, Italy · 1454–1512', w(6, 'Amerigo') - 0.1, L[7] + 0.1,
                      x=0.70, y=0.24, w=300, tilt=4))
    O.append(FlagChar('it', (-58, -8), w(6, 'Italian') - 0.1, E[7] + 1.2, w=195,
                      expr=[(0, 'excited'), (E[7], 'smug')], arms=[(0, 'up'), (E[7], 'hips')],
                      move=[(L[7] + 0.1, (-70.0, -3.5))], lines=[(E[7] + 0.05, E[7] + 1.15, 'We need a bigger map.')], z=33))
    # ---------------- 7  Colombia -> Columbus
    O.append(Region(C('Colombia'), '#ffffff', w(7, 'Colombia'), L[8] + 0.2, alpha=0.0, outline='#ffe14d', z=8))
    O.append(FlagChar('co', (-75.6, 5.2), w(7, 'Colombia') + 0.05, E[7] + 1.2, w=143,
                      expr=[(0, 'confused'), (w(7, 'Italian'), 'shock')], arms=[(0, 'shrug')]))
    O.append(Portrait('columbus', 'CHRISTOPHER COLUMBUS', 'Genoa, Italy · 1451–1506', w(7, 'Columbus') - 0.1, E[7] + 0.2,
                      x=0.30, y=0.25, w=300, tilt=-4))
    # ---------------- 8  Bolivia -> Venezuela
    BO, VE = C('Bolivia'), C('Venezuela')
    O.append(Region(VE, VEN, L[8] + 0.2, E[8] + 0.6))
    O.append(Region(BO, '#f6d37a', L[8] + 0.2, E[8] + 0.6))
    O.append(FlagFill(BO, 've', w(8, 'belongs') - 0.2, w(8, 'Venezuela') + 0.1, E[8] + 0.6, seed=(-63, -16)))
    O.append(Portrait('bolivar', 'SIMÓN BOLÍVAR', 'born in Caracas · 1783–1830', w(8, 'Simon') - 0.1, E[8] + 0.4,
                      x=0.72, y=0.22, w=280, tilt=4, point=(-66.9, 10.5)))
    cb = Route([(-66.9, 10.5), (-63.5, -4.0), (-64.8, -16.5)], w(8, 'belongs'), E[8] + 0.6, draw_dur=1.0, color='#ffffff', width=7)
    O.append(cb)
    O.append(FlagChar('ve', (-66.2, 7.0), w(8, 'Venezuela') - 0.1, E[8] + 0.6, w=149, expr=[(0, 'happy')], arms=[(0, 'up')]))
    O.append(FlagChar('bo', (-64.5, -17.5), L[8] + 0.3, E[8] + 0.6, w=149,
                      expr=[(0, 'neutral'), (w(8, 'Venezuela'), 'shock')], arms=[(0, 'down'), (w(8, 'Venezuela'), 'up')],
                      shake=(w(8, 'Venezuela'),)))
    # ---------------- 9  globe hop -> Mauritius -> Netherlands
    g3 = (L[9] - 0.3, L[9] + 1.35)
    MU = C('Mauritius')
    O.append(Region(MU, '#f2a7d0', g3[1] - 0.1, E[9] + 0.5))
    O.append(FlagFill(MU, 'nl', max(g3[1] + 0.2, w(9, 'goes') - 0.2), w(9, 'Netherlands') + 0.1, E[9] + 0.5, seed=(57.5, -20.1)))
    O.append(FlagChar('mu', (57.58, -20.12), g3[1] + 0.2, E[9] + 0.5, w=123,
                      expr=[(0, 'neutral'), (w(9, 'Netherlands'), 'shock')], arms=[(0, 'down'), (w(9, 'Netherlands'), 'up')]))
    O.append(FlagChar('nl', (57.85, -19.75), w(9, 'Netherlands'), E[9] + 0.5, w=149, expr=[(0, 'excited')], arms=[(0, 'wave')]))
    O.append(Portrait('maurice', 'MAURICE OF NASSAU', 'Dutch prince · 1567–1625', w(9, 'Dutch') - 0.15, E[9] + 0.45,
                      x=0.30, y=0.24, w=290, tilt=-4))
    # ---------------- 10  globe hop -> the Vatican
    g4 = (L[10] - 0.3, L[10] + 1.35)
    g5 = (L[11] + 0.15, L[11] + 1.6)
    O.append(Region(VATICAN, VAT, g4[1], L[11] + 0.4, alpha=0.85))
    O.append(FlagChar('va', (12.4535, 41.9095), w(10, 'smallest'), L[11] + 0.4, w=104, expr=[(0, 'excited')], arms=[(0, 'wave')]))
    O.append(Label('0.49 km²', (12.4525, 41.8985), w(10, 'smallest') + 0.3, L[11] + 0.4, kind='tag', size=36))
    # ---------------- 11-13  El Salvador -> Vatican, 43,000x
    SV = C('El Salvador')
    O.append(Region(SV, '#9cc7f2', g5[1] - 0.15, T_END + 0.05))
    O.append(FlagFill(SV, 'va', w(12, 'belongs') - 0.2, w(12, 'Vatican') + 0.1, T_END + 0.05, seed=(-89.6, 13.8)))
    O.append(FlagChar('sv', (-89.3, 13.85), g5[1] + 0.05, T_END, w=156,
                      expr=[(0, 'happy'), (w(12, 'Vatican'), 'shock')], arms=[(0, 'down'), (w(12, 'Vatican'), 'up')],
                      move=[(w(12, 'Vatican') + 0.2, (-89.9, 13.4))], shake=(w(12, 'Vatican'),)))
    O.append(Headline('“THE SAVIOUR”', w(11, 'Savio') - 0.05, E[11] + 0.15, y=0.24, size=64, glow='#ffd23a', tilt=-4))
    O.append(FlagChar('va', (-88.6, 13.75), w(12, 'Vatican') - 0.05, T_END, w=169,
                      expr=[(0, 'excited')], arms=[(0, 'up')], grow=(w(13, '43') + 0.3, 1.8), z=34))
    O.append(Stamp('43,000× BIGGER', w(13, '43'), T_END, y=0.25, size=92, rot=-8))
    # ---------------- ending: peg-doll scene (ChatGPT art)
    pope, farmer = DollArt('pope', {}), DollArt('salvadoran', {})
    t = T_END
    O.append(Backdrop('salvador_hills', t - 0.5, DUR, dissolve=0.55))
    O.append(Doll(pope, t, DUR, ('screen', W * 0.33, H * 0.88), h=760, z=40,
                  expr=[(t, 'happy'), (t + 2.3, 'smug')], pose=[(t, 'present'), (t + 2.3, 'hips')], talk=[(t + 0.3, t + 1.9)]))
    O.append(Doll(farmer, t, DUR, ('screen', W * 0.70, H * 0.88), h=720, z=41, flip=True,
                  expr=[(t, 'worried'), (t + 2.2, 'thinking')], pose=[(t, 'rest'), (t + 2.2, 'shrug')], talk=[(t + 2.3, t + 4.2)]))
    O.append(Bubble('Finally...\nroom for a garden.', ('screen', W * 0.33, H * 0.88), t + 0.3, t + 2.2, dy=-850, size=50))
    O.append(Bubble('Do I still get\nSundays off?', ('screen', W * 0.70, H * 0.88), t + 2.3, DUR, dy=-905, size=50))
    for o in O[-5:]:
        o.screen = True

    # ---------------- camera (map) + globe hops
    K = [dict(t=0, at=(45, 38), span=140),
         dict(t=L[1] + 0.9, at=(88, 60), span=100, dur=L[1] + 0.9),
         dict(t=L[2] + 0.9, at=(26, 58), span=46, dur=0.9),
         dict(t=w(3, 'belongs') + 0.4, at=(70, 60), span=120, dur=1.0),
         dict(t=g1[0] + 0.3, at=(80, 48), span=175, dur=0.55, kind='whip'),
         dict(t=g1[1] - 0.32, at=(122, 12.5), span=42, dur=0.01),
         dict(t=g1[1] + 1.1, at=(121.5, 12.5), span=24, dur=1.1),
         dict(t=g2[0] + 0.3, at=(115, 20), span=150, dur=0.5, kind='whip'),
         dict(t=g2[1] - 0.32, at=(12.5, 42.0), span=40, dur=0.01),
         dict(t=g2[1] + 0.6, at=(12.5, 42.5), span=24, dur=0.75),
         dict(t=L[6] + 0.9, at=(-72, 6), span=118, dur=1.2, kind='fly'),
         dict(t=L[7] + 0.7, at=(-73, 3), span=34, dur=0.8),
         dict(t=L[8] + 0.8, at=(-66, -4), span=50, dur=0.9),
         dict(t=g3[0] + 0.3, at=(-66, -4), span=160, dur=0.5, kind='whip'),
         dict(t=g3[1] - 0.32, at=(57.6, -20.0), span=14, dur=0.01),
         dict(t=g3[1] + 1.2, at=(57.65, -20.0), span=2.6, dur=1.2),
         dict(t=g4[0] + 0.3, at=(57.6, -20.0), span=160, dur=0.5, kind='whip'),
         dict(t=g4[1] - 0.32, at=(12.453, 41.903), span=3.0, dur=0.01),
         dict(t=g4[1] + 0.8, at=(12.4535, 41.9035), span=0.05, dur=0.8),
         dict(t=L[11] - 0.05, at=(12.45, 41.9), span=12, dur=0.5),
         dict(t=g5[0] + 0.3, at=(5, 35), span=160, dur=0.45, kind='whip'),
         dict(t=g5[1] - 0.32, at=(-89.0, 13.6), span=12, dur=0.01),
         dict(t=g5[1] + 0.9, at=(-89.0, 13.6), span=4.6, dur=0.9),
         dict(t=w(13, '43') + 0.4, at=(-89.0, 13.6), span=6.5, dur=1.0),
         dict(t=T_END + 0.1, at=(-88.95, 13.7), span=2.2, dur=0.6, kind='whip')]   # dive into the doll scene
    cam = Cam(K)
    gk = []
    for (a, b), frm, to in [(g1, (80, 48), (122, 12.5)), (g2, (115, 20), (12.5, 42)), (g3, (-66, -4), (57.6, -20)),
                            (g4, (57.6, -20), (12.45, 41.9)), (g5, (5, 35), (-89.0, 13.6))]:
        gk += [dict(t=a, at=frm, r=360, dur=0.01), dict(t=a + 0.25, at=frm, r=400, dur=0.25),
               dict(t=b - 0.4, at=to, r=440, dur=b - a - 0.65), dict(t=b, at=to, r=1700, dur=0.4)]
    globe = dict(cam=GlobeCam(gk), spans=[g1, g2, g3, g4, g5], world=WORLD)

    caps = None
    if with_captions:
        caps = Captions([x for x in TM['words'] if x['t0'] < T_END], chunk=3)
    return Video(cam, {'sat': LAYERS}, O, captions=caps, dur=DUR, globe=globe), DUR


def sfx_cues(v):
    """SFX from the timeline itself: pops for flags/fills, sparkle for portraits, whooshes for moves and globe hops"""
    from core.fx import Stamp as _S, Headline as _H, Backdrop as _B
    cues = []
    for o in v.objs:
        n = type(o).__name__
        if n == 'FlagChar':
            cues.append((o.t0, 'pop_bubble.mp3', -15 if o.t0 > 3 else -20))
            for ts in o.shake:
                cues.append((ts, 'boing.mp3', -14))
        elif n == 'Region' and o.t0 > 3 and o.flash:
            cues.append((o.t0, 'pop_long.mp3', -17))
            if o.to and o.to[1] != o.c:
                cues.append((o.to[0], 'pop_hard.mp3', -13))
        elif n == 'Portrait':
            cues += [(o.t0 - 0.05, 'whoosh_air.mp3', -19), (o.t0, 'sparkle.mp3', -20)]
        elif isinstance(o, _S):
            cues.append((o.t0, 'punch.mp3', -8))
        elif isinstance(o, _H):
            cues.append((o.t0, 'whoosh_cine.mp3', -15))
        elif isinstance(o, _B):
            cues.append((o.t0 - 0.15, 'whoosh_fast.mp3', -12))
    for a, b in v.globe['spans']:
        cues += [(a - 0.25, 'whoosh_swirl.mp3', -12), (b - 0.45, 'whoosh_fast.mp3', -12)]
    for k in v.cam.keys[1:]:
        if k['kind'] in ('fly',) or (k['kind'] == 'ease' and k['dur'] >= 0.8):
            cues.append((k['t'] - k['dur'], 'whoosh_air.mp3', -21))
    cues.sort()
    out = []
    for c in cues:
        if not any(c[1] == d[1] and abs(c[0] - d[0]) < 0.15 for d in out):
            out.append(c)
    return out


if __name__ == '__main__':
    v, d = build()
    print('duration', round(d, 2))
