"""Africa is way bigger than you think  (fact-series style, true-size moves on the Mercator map)
python3 videos/africa/scene.py stills t1,t2 [dir] | render out.mp4 [f0 f1] | prefetch | frames | mix
"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from engine.render import *
from engine.layers import *
from engine.clouds import CloudWipe
from engine.truesize import TrueSize, Graticule, Tissot, AreaBars, continent_ll, shape_ll
from engine import audio

D = os.path.dirname(os.path.abspath(__file__))
T = json.load(open(os.path.join(D, 'timing.json')))
WORDS = [tuple(x) for x in T['words']]
LN = [l[0] for l in T['lines']]
LE = [l[1] for l in T['lines']]
DUR = round(LE[-1] + 1.4, 2)
FIT = json.load(open(os.path.join(D, 'fit.json')))


def L(i):
    return LN[i]


def w(word, line, n=0, default=None):
    lo, hi = LN[line] - 0.05, LE[line] + 0.05
    k = 0
    for (a, b, x) in WORDS:
        if lo <= a <= hi and x.strip('.,?!$').lower().startswith(word.lower()):
            if k == n:
                return a
            k += 1
    if default is not None:
        return LN[line] + default * (LE[line] - LN[line])
    raise KeyError((word, line))


ZB = dict(intro='zoomblur', intro_dur=0.35)
AFR = continent_ll('Africa')
EU = ('France', 'Spain', 'Portugal', 'Germany', 'Italy', 'Poland', 'Belgium', 'Netherlands', 'Switzerland', 'Austria',
      'Czechia', 'Denmark', 'Hungary', 'Slovakia', 'Slovenia', 'Croatia', 'Luxembourg', 'United Kingdom')
ORANGE, ICEB, RED = '#f0a030', '#7fd3ff', '#e5483f'

# ------------------------------------------------------------------ times
t4 = L(4) - 0.15            # vintage 1569 map (cloud wipe)
t6 = L(6) - 0.1             # back to modern map: grid + stretched circles
t9 = L(9) - 0.1             # zoom into Africa for the stacking
t16 = L(16) - 0.1           # bars
t17 = L(17) - 0.1           # pull back to the world map
drops = [w('United', 10, default=0.6) - 0.05, w('China', 11, default=0.5) - 0.05, w('India', 12, default=0.5) - 0.05,
         w('Europe', 13, default=0.6) - 0.05, w('Japan', 14, default=0.3) - 0.05]

# ------------------------------------------------------------------ shots
S0 = Shot(0, t4, Camera([dict(t=0, lon=18, lat=3, z=4.05),
                         dict(t=0.05, lon=18, lat=4, z=4.15, ease='glide', dur=L(1) - 0.1),
                         dict(t=L(1) - 0.15, lon=-12, lat=40, z=2.62, ease='glide', dur=1.6),
                         dict(t=w('reality', 2, default=0.3) + 0.6, lon=17, lat=8, z=3.7, ease='glide', dur=2.0),
                         dict(t=L(3) - 0.1, lon=10, lat=25, z=2.75, ease='glide', dur=1.4)], drift=0.0), 'bm', intro='cut')
S1 = Shot(t4, t6, Camera([dict(t=t4, lon=-22, lat=30, z=3.25),
                          dict(t=t4 + 0.05, lon=-26, lat=26, z=3.10, ease='glide', dur=t6 - t4)], drift=0.0), 'vintage',
          intro='cut')
S2 = Shot(t6, t9, Camera([dict(t=t6, lon=10, lat=30, z=2.50),
                          dict(t=t6 + 0.05, lon=2, lat=32, z=2.40, ease='glide', dur=3.0),
                          dict(t=L(8) - 0.1, lon=12, lat=20, z=2.6, ease='glide', dur=1.8)], drift=0.0), 'bm', intro='cut')
S3 = Shot(t9, t17, Camera([dict(t=t9, lon=12, lat=20, z=2.6),
                           dict(t=t9 + 0.05, lon=17, lat=3, z=4.22, ease='glide', dur=1.6),
                           dict(t=L(15) - 0.1, lon=17, lat=3, z=4.32, ease='glide', dur=3.0)], drift=0.0), 'bm', intro='cut')
S4 = Shot(t17, DUR, Camera([dict(t=t17, lon=17, lat=3, z=4.3),
                            dict(t=t17 + 0.05, lon=5, lat=30, z=2.48, ease='glide', dur=2.6)], drift=0.0), 'bm', intro='cut')
shots = [S0, S1, S2, S3, S4]


def only(layer, *ss):
    layer.shot_ok = lambda shot, ss=ss: shot in ss
    return layer


def piece(names, t0, t1, color, label=None, keys=None, **kw):
    """TrueSize piece that starts where the country really is."""
    p = TrueSize(names, [(0, (0, 0), 0, 0)], t0, t1, color=color, label=label, **kw)
    p.keys = [(0, p.src, 0, 0)] + (keys or [])
    return p


class Scrim(Layer):
    """darkens the map under screen graphics."""
    screen = False
    z = 60

    def __init__(self, t0, t1, a=0.55):
        super().__init__(t0, t1)
        self.a = a

    def draw(self, c, view, t):
        k = smooth(clamp((t - self.t0) / 0.4)) * clamp((self.t1 - t) / 0.3)
        c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Color4f=rgba('#04121c', self.a * k)))


Lyr = []
# --- 0: Africa is way bigger
afr0 = piece('x', 0.25, t4, ORANGE, geom=AFR, opacity=0.62, label='Africa', label_size=90, label_t=0.6, label_t1=w('reality', 2, default=0.3) + 0.4)
Lyr += [only(afr0, S0),
        FlyText('WAY BIGGER', w('bigger', 0, default=0.6) - 0.1, L(1) - 0.1, pos=('s', W / 2, H * 0.17), size=150,
                glow='#ffb02a')]
# --- 1: looks the same size as Greenland
gl = piece('Greenland', w('Greenland', 1, default=0.85) - 0.1, t4, ICEB, label='Greenland', label_size=72,
           keys=[(w('reality', 2, default=0.3), (19, 2), 0, 2.0)])
Lyr += [only(gl, S0),
        only(Label('same size?', ('s', W / 2, H * 0.20), w('same', 1, default=0.6), w('reality', 2, default=0.3) + 0.2,
                   style='pencil', size=96, color='#ffd84a'), S0),
        FlyText('14×', w('fourteen', 2, default=0.6) - 0.1, L(3) - 0.1, pos=('s', W / 2, H * 0.17), size=230,
                glow='#5fd0ff')]
# --- 3: map lying
Lyr += [FlyText('LYING?', w('lying', 3, default=0.7) - 0.15, t4 - 0.05, pos=('s', W / 2, H * 0.17), size=190, glow='#ff2030'),
        CloudWipe(t4, dur=1.1)]
# --- 4-5: Mercator 1569, map for sailors, straight compass lines
LIS = (-9.1, 38.7)
Lyr += [only(Label('1569', ('s', W / 2, H * 0.17), t4 + 0.4, t6, style='era', size=200, alpha=0.75, color='#3a3128'), S1),
        only(Label('Gerardus Mercator', ('s', W / 2, H * 0.25), w('Gerardus', 4, default=0.6), t6, style='pencil', size=84,
                   color='#2a2118', shadow=None), S1),
        only(Route([LIS, (-66, 18.4)], w('directions', 5, default=0.3), t6, draw_dur=1.0, color='#7a2a1c', width=10,
                   curve=0.0), S1),
        only(Route([LIS, (-38, -6)], w('directions', 5, default=0.3) + 0.3, t6, draw_dur=1.0, color='#7a2a1c', width=10,
                   curve=0.0), S1),
        only(Route([LIS, (-74, 40.5)], w('directions', 5, default=0.3) + 0.6, t6, draw_dur=1.0, color='#7a2a1c', width=10,
                   curve=0.0), S1),
        only(Label('straight lines', ('s', W / 2, H * 0.62), w('perfect', 5, default=0.4), t6, style='pencil', size=80,
                   color='#2a2118', shadow=None), S1),
        CloudWipe(t6, dur=1.1)]
# --- 6: flattening stretches the poles
Lyr += [only(Graticule(t6 + 0.3, L(8) - 0.1), S2),
        only(Tissot(w('stretch', 6, default=0.5) - 0.2, L(7) + 0.4, radius_km=600), S2),
        FlyText('STRETCHED', w('poles', 6, default=0.9) - 0.15, L(7) - 0.05, pos=('s', W / 2, H * 0.40), size=140,
                glow='#ffb02a')]
# --- 7: Greenland, Russia, Canada look gigantic
Lyr += [only(piece('Greenland', w('Greenland', 7, default=0.2), L(8) + 0.4, ICEB, label='Greenland', label_size=62), S2),
        only(piece('Russia', w('Russia', 7, default=0.4), L(8) + 0.4, RED, label='Russia', label_size=80,
                   box=(25, 40, 180, 80), keep=0.05), S2),
        only(piece('Canada', w('Canada', 7, default=0.6), L(8) + 0.4, RED, label='Canada', label_size=80, keep=0.05), S2),
        FlyText('GIGANTIC?', w('gigantic', 7, default=0.8) - 0.15, L(8) - 0.05, pos=('s', W / 2, H * 0.16), size=160,
                glow='#ff2030')]
# --- 8: Africa looks tiny
Lyr += [only(piece('x', w('Africa', 8, default=0.7) - 0.2, t17, ORANGE, geom=AFR, opacity=0.55, label='tiny?', label_size=96, label_t1=t9 + 0.3,
                   colors=[(0, ORANGE), (t9 + 0.6, '#3b2a18')]), S2, S3)]
# --- 10-14: drop the countries in
names = [('USA', ('United States of America',), '#3d7bd9', dict(box=(-130, 20, -60, 52))),
         ('China', ('China',), '#e04040', {}), ('India', ('India',), '#ff9933', {}),
         ('Europe', EU, '#9b6fe0', dict(box=(-12, 34, 32, 62), keep=0.02)), ('Japan', ('Japan',), '#ff6fae', {})]
for (lab, nm, col, kw), td in zip(names, drops):
    lon, lat, sp = FIT[lab]
    p = TrueSize(nm, [(0, (lon, lat), sp, 0)], td, t16 + 0.2, color=col, label=lab, drop=True,
                 label_size=70 if lab != 'Japan' else 54, **kw)
    Lyr.append(only(p, S3))
Lyr += [only(Label('still fits!', ('s', W / 2, H * 0.14), w('fits', 14, default=0.8) - 0.1, t16, style='pencil', size=100,
                   color='#ffd84a'), S3),
        FlyText('30,000,000 km²', w('30', 15, default=0.3) - 0.1, t16 - 0.05, pos=('s', W / 2, H * 0.15), size=120,
                glow='#ffb02a')]
# --- 16: bigger than Russia + Canada combined
Lyr += [only(Scrim(t16, t17 + 0.2), S3),
        AreaBars([('Africa', [('', 30.4, ORANGE)]), ('Russia + Canada', [('Russia', 17.1, RED), ('Canada', 10.0, '#ff8a9a')])],
                 t16 + 0.15, t17 + 0.1, vmax=33, y=0.30, unit='M km²', step=0.6)]
# --- 17: the map we grew up with
Lyr += [only(piece('x', t17 + 0.2, DUR, ORANGE, geom=AFR, opacity=0.6, label='Africa', label_size=90), S4),
        only(piece('Greenland', t17 + 0.5, DUR, ICEB, label='Greenland', label_size=60), S4)]

Lyr.append(Captions(Captions.from_words(WORDS), y=0.712))
video = Video(DUR, shots, Lyr)

SFX = [(d + 0.5, 'pop', -16) for d in drops] + [(w('fourteen', 2, default=0.6), 'ding', -14),
                                                 (w('Gerardus', 4, default=0.6), 'pencil', -16)]

if __name__ == '__main__':
    if sys.argv[1:2] == ['frames']:
        print(int(DUR * FPS))
    elif sys.argv[1:2] == ['mix']:
        audio.MUSIC_FILE = 'music_discover.mp3'
        print(audio.mix(D, SFX, DUR, music_db=-24, sfx_db=-20))
    else:
        main(video)
