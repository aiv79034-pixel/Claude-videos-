"""What if all the ice in Antarctica melted?  (fact-series style, real-elevation flooding)
python3 videos/antarctica/scene.py stills t1,t2 [dir] | render out.mp4 [f0 f1] | prefetch | frames | mix
"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from engine.render import *
from engine.layers import *
from engine.dolls import Doll
from engine.globe import GlobeCam, GlobeShot, GlobeRegion, GlobePoly
from engine.terrain import Flood
from engine import geo, audio

D = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(D, '..', '..', 'assets')
T = json.load(open(os.path.join(D, 'timing.json')))
WORDS = [tuple(x) for x in T['words']]
LN = [l[0] for l in T['lines']]
LE = [l[1] for l in T['lines']]
DUR = round(LE[-1] + 1.4, 2)
C = geo.country
MIAMI_DOLL = os.path.join(A, 'dolls', 'miami_owner.png')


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


def rise(t0, dur=2.2, top=58.0):
    return lambda t: top * ease_io(clamp((t - t0) / dur), 2)


MIAMI, NYC, LONDON = (-80.19, 25.77), (-74.0, 40.71), (-0.13, 51.5)
SHANGHAI, BANGKOK, MUMBAI, MALE = (121.47, 31.23), (100.50, 13.75), (72.88, 19.07), (73.51, 4.17)
ICE, ROCK, MELT = '#f4fbff', '#6d5d4e', '#2f86a6'
# approximate sub-sea-level basins under the ice (Byrd/West Antarctic, Wilkes, Aurora)
BASIN_W = [(-150, -76), (-130, -74.5), (-105, -74), (-90, -75.5), (-80, -78), (-85, -82), (-110, -84), (-140, -82), (-158, -79)]
BASIN_WILKES = [(110, -70), (135, -69.5), (155, -71), (160, -75), (150, -79), (125, -78), (108, -73.5)]
BASIN_AURORA = [(95, -68.5), (112, -67.5), (120, -70), (118, -74), (100, -74.5)]
MOUNT_LABEL = (175, -84)

# ------------------------------------------------------------------ shots
t1 = L(1) - 0.1                          # Miami map
t1b = w('have', 1, default=0.55) - 0.15     # balcony B-roll
t2 = L(2) - 0.1                          # 90% (globe south)
t3 = L(3) - 0.1                          # 58 m (world map + gauge)
t5 = L(5) - 0.1                          # Florida
t6 = L(6) - 0.1                          # New York / Atlantic
t7 = L(7) - 0.1                          # Netherlands
t8 = L(8) - 0.1                          # London / Mediterranean
t9 = L(9) - 0.1                          # Asia wide
t10 = L(10) - 0.1                        # Bangladesh -> cities
t10b = w('Shanghai', 10, default=0.55) - 0.15
t11 = L(11) - 0.1                        # Maldives
t13 = L(13) - 0.1                        # Antarctica globe
t16 = L(16) - 0.1                        # migration (world)
t17 = L(17) - 0.1                        # thousands of years
t18 = L(18) - 0.1                        # small fraction (Bangladesh +2 m)
t19 = L(19) - 0.1                        # favour (globe)
ZB = dict(intro='zoomblur', intro_dur=0.35)
WB = lambda d: dict(intro='whipblur', intro_dur=0.3, intro_dir=d)

S0 = GlobeShot(0, t1, GlobeCam([dict(t=0, lon=20, lat=-50, R=470),
                                dict(t=0.05, lon=40, lat=-62, R=560, ease='glide', dur=t1)], spin=2), intro='cut')
S1 = Shot(t1, t1b, Camera([dict(t=t1, lon=-80.25, lat=25.85, z=8.6),
                           dict(t=t1 + 0.05, lon=-80.2, lat=25.8, z=9.1, ease='glide', dur=t1b - t1)], drift=0.0), 'bm', **ZB)
S1b = SceneShot(t1b, t2, os.path.join(A, 'scenes', 'miami_balcony.png'), push=0.05, intro='zoomblur', intro_dur=0.35)
S2 = GlobeShot(t2, t3, GlobeCam([dict(t=t2, lon=60, lat=-75, R=520),
                                 dict(t=t2 + 0.05, lon=80, lat=-80, R=560, ease='glide', dur=2.5)], spin=4), **ZB)
S3 = Shot(t3, t5, Camera([dict(t=t3, lon=-40, lat=30, z=3.25),
                          dict(t=t3 + 0.05, lon=-45, lat=32, z=3.05, ease='glide', dur=3.5)], drift=0.0), 'bm', **ZB)
S5 = Shot(t5, t6, Camera([dict(t=t5, lon=-81.8, lat=27.8, z=6.0),
                          dict(t=t5 + 0.05, lon=-81.6, lat=27.5, z=6.35, ease='glide', dur=2.5)], drift=0.0), 'bm', **ZB)
S6 = Shot(t6, t7, Camera([dict(t=t6, lon=-74.2, lat=40.6, z=7.2),
                          dict(t=w('Atlantic', 6, default=0.55), lon=-79.5, lat=36.5, z=5.4, ease='glide', dur=1.6)],
                         drift=0.0), 'bm', **WB((0, -1)))
S7 = Shot(t7, t8, Camera([dict(t=t7, lon=5.3, lat=52.3, z=7.4),
                          dict(t=t7 + 0.05, lon=5.2, lat=52.2, z=7.7, ease='glide', dur=2.5)], drift=0.0), 'bm', **WB((1, 0)))
S8 = Shot(t8, t9, Camera([dict(t=t8, lon=0.2, lat=51.5, z=8.4),
                          dict(t=w('Mediterranean', 8, default=0.55) - 0.35, lon=15, lat=39, z=5.0, ease='glide', dur=1.1)],
                         drift=0.02), 'bm', **WB((-1, 0)))
S9 = Shot(t9, t10, Camera([dict(t=t9, lon=95, lat=22, z=4.0),
                           dict(t=t9 + 0.05, lon=95, lat=22, z=4.2, ease='glide', dur=1.8)], drift=0.0), 'bm', **WB((1, 0)))
S10 = Shot(t10, t10b, Camera([dict(t=t10, lon=90.3, lat=23.6, z=6.6),
                              dict(t=t10 + 0.05, lon=90.3, lat=23.4, z=6.9, ease='glide', dur=2.0)], drift=0.0), 'bm', **ZB)
S10b = Shot(t10b, t11, Camera([dict(t=t10b, lon=97, lat=21, z=3.95),
                               dict(t=t10b + 0.05, lon=98, lat=21, z=4.05, ease='glide', dur=2.0)], drift=0.0), 'bm', **ZB)
S11 = Shot(t11, t13, Camera([dict(t=t11, lon=73.52, lat=4.22, z=12.2),
                             dict(t=t11 + 0.05, lon=73.52, lat=4.21, z=12.5, ease='glide', dur=3.5)], drift=0.0), 'sat', **ZB)
S13 = GlobeShot(t13, t16, GlobeCam([dict(t=t13, lon=100, lat=-70, R=560),
                                    dict(t=t13 + 0.05, lon=150, lat=-82, R=640, ease='glide', dur=2.5),
                                    dict(t=L(15) - 0.1, lon=-140, lat=-80, R=680, ease='glide', dur=3.0)], spin=3), **ZB)
S16 = Shot(t16, t17, Camera([dict(t=t16, lon=40, lat=25, z=3.05),
                             dict(t=t16 + 0.05, lon=50, lat=25, z=3.0, ease='glide', dur=4.0)], drift=0.0), 'bm', **ZB)
S17 = GlobeShot(t17, t18, GlobeCam([dict(t=t17, lon=0, lat=-65, R=520)], spin=6), **ZB)
S18 = Shot(t18, t19, Camera([dict(t=t18, lon=90.3, lat=23.0, z=6.9),
                             dict(t=t18 + 0.05, lon=90.3, lat=22.9, z=7.1, ease='glide', dur=2.5)], drift=0.0), 'bm', **ZB)
S19 = GlobeShot(t19, DUR, GlobeCam([dict(t=t19, lon=60, lat=-62, R=500),
                                    dict(t=t19 + 0.05, lon=90, lat=-70, R=430, ease='glide', dur=4.0)], spin=3), **ZB)
shots = [S0, S1, S1b, S2, S3, S5, S6, S7, S8, S9, S10, S10b, S11, S13, S16, S17, S18, S19]
MAPS = [s for s in shots if isinstance(s, Shot)]


def only(layer, *ss):
    layer.shot_ok = lambda shot, ss=ss: shot in ss
    return layer


Lyr = []
ANT = ['Antarctica']
# --- 0: Antarctica glowing ice
Lyr += [only(GlobeRegion(ANT, 0.2, color=ICE, opacity=0.92, outline='#bfefff'), S0, S2, S17, S19),
        FlyText('MELTED?', w('melted', 0, default=0.8) - 0.15, t1 - 0.05, pos=('s', W / 2, H * 0.17), size=170, glow='#5fd0ff')]
# --- 1: Miami floods, then the balcony
Lyr += [only(PinDrop(MIAMI, t1 + 0.1, t1b, h=110), S1),
        only(Label('Miami', (MIAMI[0] + 0.32, MIAMI[1] - 0.06), t1 + 0.25, t1b, style='pencil', size=80, z_ref=9.1), S1),
        only(Flood(rise(t1 + 0.6, 1.6), t1), S1),
        only(Doll(MIAMI_DOLL, ('s', W * 0.50, H * 0.80), t1b + 0.1, t2, h=620,
                  exprs=[(0, 'happy'), (t1b + 1.1, 'shock')], arms=[(0, 'wave'), (t1b + 1.1, 'shock')]), S1b),
        only(WaterRise(t1b + 0.6, t2, y_from=H * 1.05, y_to=H * 0.70, dur=1.4), S1b),
        FlyText('BAD NEWS', t1b + 0.2, t2 - 0.05, pos=('s', W / 2, H * 0.14), size=150, glow='#ff2030')]
# --- 2: 90 % of the world's ice
Lyr += [FlyText('90%', w('90', 2, default=0.6) - 0.1, t3 - 0.05, pos=('s', W / 2, H * 0.15), size=230, glow='#5fd0ff'),
        only(Label("of the world's ice", ('s', W / 2, H * 0.235), w('90', 2, default=0.6) + 0.2, t3, style='pencil', size=80), S2)]
# --- 3-4: +58 m, whole world floods
Lyr += [only(Gauge(t3 + 0.1, t5, top=58, dur=w('58', 3, default=0.7) - t3), S3),
        only(Flood(rise(t3 + 0.3, w('58', 3, default=0.7) - t3), t3), S3)]
# --- 5: Florida
Lyr += [only(Flood(rise(t5 + 0.2, 2.0), t5), S5),
        only(Label('Florida', ('s', W * 0.30, H * 0.30), t5 + 0.3, t6, style='pencil', size=86), S5)]
# --- 6: New York, Atlantic moves inland
Lyr += [only(Flood(rise(t6 + 0.1, 1.6), t6), S6),
        only(PinDrop(NYC, t6 + 0.15, t7, h=100), S6),
        only(Label('New York', (NYC[0] + 0.5, NYC[1] + 0.35), t6 + 0.3, t7, style='pencil', size=76, z_ref=7.2), S6),
        only(Arrow(('s', W * 0.85, H * 0.42), ('s', W * 0.45, H * 0.40), w('Atlantic', 6, default=0.55) + 0.5, t7, width=8,
                   bulge=0.15), S6)]
# --- 7: Netherlands
Lyr += [only(FlagRegion(C('Netherlands'), 'nl', t7 + 0.15, t8), S7),
        only(Flood(rise(w('disappear', 7, default=0.6) - 0.2, 1.6), t7), S7),
        only(Label('Netherlands', ('s', W * 0.55, H * 0.25), t7 + 0.3, t8, style='pencil', size=80), S7)]
# --- 8: London + Mediterranean
Lyr += [only(Flood(rise(t8 + 0.2, 1.5), t8), S8),
        only(PinDrop(LONDON, t8 + 0.15, t9, h=100), S8),
        only(Label('London', (LONDON[0] + 0.55, LONDON[1] - 0.12), t8 + 0.3, w('Mediterranean', 8, default=0.55) - 0.2,
                   style='pencil', size=76, z_ref=8.4), S8),
        only(Label('Mediterranean', ('s', W / 2, H * 0.52), w('Mediterranean', 8, default=0.55) + 0.4, t9, style='pencil',
                   size=80), S8)]
# --- 9-10: Asia, Bangladesh, cities devastated
Lyr += [only(Flood(rise(t9 + 0.3, 2.0), t9), S9), only(Flood(lambda t: 58, t10b), S10b),
        only(FlagRegion(C('Bangladesh'), 'bd', t10 + 0.15, w('lose', 10, default=0.25) + 0.6), S10),
        only(Flood(rise(w('lose', 10, default=0.25), 1.6), t10), S10),
        only(Label('Bangladesh', ('s', W * 0.50, H * 0.26), t10 + 0.3, t10b, style='pencil', size=84), S10)]
for i, (p, nm) in enumerate(((SHANGHAI, 'Shanghai'), (BANGKOK, 'Bangkok'), (MUMBAI, 'Mumbai'))):
    tt = w(nm, 10, default=0.55 + 0.12 * i)
    Lyr += [only(PinDrop(p, tt, t11, h=90), S10b),
            only(Label(nm, (p[0], p[1] - 2.6), tt + 0.1, t11, style='pencil', size=60, z_ref=4.05), S10b)]
Lyr.append(FlyText('DEVASTATED', w('devastated', 10, default=0.9) - 0.15, t11 - 0.05, pos=('s', W / 2, H * 0.15), size=130,
                   glow='#ff2030'))
# --- 11-12: the Maldives disappear
Lyr += [only(Label('Maldives?', ('s', W / 2, H * 0.24), t11 + 0.3, t13, style='pencil', size=96), S11),
        only(SinkBase(L(12) + 0.2, t13, dur=1.8, style=None), S11),
        only(Ripples(('s', W * 0.555, H * 0.525), L(12) + 0.5, t13, size=150), S11),
        only(Ripples(('s', W * 0.32, H * 0.565), L(12) + 0.7, t13, size=120), S11),
        only(Label('...gone.', ('s', W / 2, H * 0.31), L(12) + 1.6, t13, style='pencil', size=86, color='#ffd84a'), S11)]
# --- 13-15: Antarctica under the ice
Lyr += [only(GlobeRegion(ANT, t13, color=ROCK, opacity=0.95, outline='#cfc2b0'), S13),
        only(GlobeRegion(ANT, t13 - 1, w('Beneath', 14, default=0.1) + 1.6, color=ICE, opacity=0.95, outline='#bfefff', dur=0.01), S13),
        only(Label('mountains', ('s', W * 0.36, H * 0.40), w('mountains', 14, default=0.55), t16, style='pencil', size=72), S13),
        only(Label('valleys', ('s', W * 0.66, H * 0.46), w('valleys', 14, default=0.7), t16, style='pencil', size=72), S13),
        only(Label('basins', ('s', W * 0.48, H * 0.54), w('basins', 14, default=0.9), t16, style='pencil', size=72), S13)]
for k, poly in enumerate((BASIN_W, BASIN_WILKES, BASIN_AURORA)):
    Lyr.append(only(GlobePoly(poly, w('flooded', 15, default=0.3) + 0.3 * k, t16, color=MELT, dur=1.4), S13))
# --- 16: migration inland
for (a, b) in ((('s', W * 0.18, H * 0.43), ('s', W * 0.30, H * 0.36)), (('s', W * 0.55, H * 0.30), ('s', W * 0.58, H * 0.22)),
               (('s', W * 0.82, H * 0.44), ('s', W * 0.72, H * 0.36)), (('s', W * 0.68, H * 0.56), ('s', W * 0.64, H * 0.47))):
    Lyr.append(only(Arrow(a, b, w('move', 16, default=0.3), t17, width=9, bulge=0.2, color='#ffd84a'), S16))
Lyr += [only(Flood(lambda t: 58, t16), S16),
        FlyText('HUNDREDS OF MILLIONS', w('hundreds', 16, default=0.1) - 0.1, w('inland', 16, default=0.45) + 0.6,
                pos=('s', W / 2, H * 0.13), size=92, glow='#ffb02a')]
# --- 17: thousands of years
Lyr += [only(Clock(('s', W / 2, H * 0.30), t17 + 0.2, t18, r=150, speed=30), S17),
        FlyText('THOUSANDS OF YEARS', w('thousands', 17, default=0.6) - 0.1, t18 - 0.05, pos=('s', W / 2, H * 0.13), size=100,
                glow='#5fd0ff')]
# --- 18: even a small fraction
Lyr += [only(Flood(rise(t18 + 0.3, 1.6, top=2.0), t18), S18),
        only(Label('just +2 m', ('s', W / 2, H * 0.25), t18 + 0.4, t19, style='pencil', size=90, color='#ffd84a'), S18)]
# --- 19: thank you, Antarctica
Lyr += [only(Label('thanks, Antarctica', ('s', W / 2, H * 0.22), w('favour', 19, default=0.85) - 0.2, DUR, style='pencil',
                   size=86), S19)]

Lyr.append(Captions(Captions.from_words(WORDS), y=0.712))
video = Video(DUR, shots, Lyr)

SFX = [(t1 + 0.6, 'waves', -14), (t1b + 0.6, 'splash', -10), (t3 + 0.3, 'waves', -16), (w('devastated', 10, default=0.9), 'click', -12),
       (L(12) + 0.3, 'waves', -16), (w('flooded', 15, default=0.3), 'waves', -16), (t17 + 0.2, 'click', -14)]

if __name__ == '__main__':
    if sys.argv[1:2] == ['frames']:
        print(int(DUR * FPS))
    elif sys.argv[1:2] == ['mix']:
        audio.MUSIC_FILE = 'music_discover.mp3'
        print(audio.mix(D, SFX, DUR, music_db=-24, sfx_db=-20))
    else:
        main(video)
