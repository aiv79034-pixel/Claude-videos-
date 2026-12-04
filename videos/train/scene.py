"""Longest train journey: Lagos (Portugal) -> Singapore.  Fact-series style.
python3 videos/train/scene.py stills t1,t2 [dir] | render out.mp4 [f0 f1] | prefetch | frames | mix
"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from engine.render import *
from engine.layers import *
from engine.layers import _route_world
from engine.dolls import Doll
from engine import geo, audio
from route import ROUTE

D = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(D, '..', '..', 'assets')
T = json.load(open(os.path.join(D, 'timing.json')))
WORDS = [tuple(x) for x in T['words']]
LN = [l[0] for l in T['lines']]
LE = [l[1] for l in T['lines']]
DUR = round(LE[-1] + 1.3, 2)
C = geo.country
P = lambda n: os.path.join(A, 'props', n + '.png')
TRAV = os.path.join(A, 'dolls', 'traveller.png')
LOCO, CAR = P('loco'), P('carriage')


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


# route fraction helpers ---------------------------------------------------------------
RX, RY = _route_world(ROUTE)
_cum = np.concatenate([[0], np.cumsum(np.hypot(np.diff(RX), np.diff(RY)))])
RLEN = _cum[-1]


def ufrac(lon, lat):
    wx, wy = geo.W(lon, lat)
    i = int(np.argmin((RX - wx) ** 2 + (RY - wy) ** 2))
    return _cum[i] / RLEN


def upos(u):
    i = int(np.clip(np.searchsorted(_cum, u * RLEN), 0, len(RX) - 1))
    return geo.world_to_lonlat(RX[i], RY[i])


LAGOS, LISBON, MOSCOW, BEIJING, SING = (-8.67, 37.10), (-9.14, 38.72), (37.62, 55.75), (116.4, 39.9), (103.82, 1.35)
U_MOS, U_BEJ = ufrac(*MOSCOW), ufrac(*BEIJING)
U0 = 0.0012                                  # train sitting at the start
DROP_DUR = 1.4 / (ufrac(*LISBON) * 0.35)     # track drop pace near Lagos

# ------------------------------------------------------------------ timeline
tQ = w('where', 0, default=0.8) - 0.15       # zoom out to the whole route ("where would you end up?")
t1 = L(1) - 0.1                              # back to Lagos
t2 = L(2) - 0.1                              # journey through Europe
t3 = L(3) - 0.1                              # ridiculously long (wide Russia)
t4 = L(4) - 0.1                              # across Russia
t7 = L(7) - 0.1                              # south to Singapore
t8 = L(8) - 0.1                              # 18,000 km (whole route)
t10 = L(10) - 0.1                            # inside the train (B-roll)
t11 = L(11) - 0.1                            # the problem (wide map)
t15 = L(15) - 0.1                            # return flight

trainB = (t2 + 0.2, t3 - 0.1, U0, U_MOS)     # Europe leg
trainC = (t4 + 0.1, t7 - 0.2, U_MOS, U_BEJ)  # Russia + Mongolia -> Beijing
trainD = (t7 + 0.1, t8 - 0.2, U_BEJ, 1.0)    # south to Singapore


def follow_keys(t0, t1_, u0, u1, z, step=0.35, lead=0.012):
    """camera keys that track the train head (slightly ahead of it)."""
    ks = []
    n = max(2, int((t1_ - t0) / step))
    for i in range(n + 1):
        tt = t0 + (t1_ - t0) * i / n
        k = ease_io((tt - t0) / (t1_ - t0), 2)
        lon, lat = upos(min(1, u0 + (u1 - u0) * k + lead))
        ks.append(dict(t=tt, lon=float(lon), lat=float(lat) - 1.0, z=z, ease='linear', dur=(t1_ - t0) / n))
    return ks


S0 = Shot(0, tQ, Camera([dict(t=0, lon=-8.70, lat=37.35, z=11.0),
                         dict(t=0.05, lon=-8.66, lat=37.30, z=11.25, ease='glide', dur=2.0)], drift=0.03), 'sat')
S0b = Shot(tQ, t1, Camera([dict(t=tQ, lon=60, lat=32, z=3.4),
                           dict(t=tQ + 0.05, lon=60, lat=32, z=3.25, ease='glide', dur=1.0)], drift=0.02), 'sat',
           intro='zoomblur', intro_dur=0.35)
S1 = Shot(t1, t2, Camera([dict(t=t1, lon=-8.1, lat=39.2, z=7.0),
                          dict(t=t1 + 0.05, lon=-8.3, lat=38.6, z=7.4, ease='glide', dur=1.6)], drift=0.03), 'sat',
          intro='zoomblur', intro_dur=0.35)
S2 = Shot(t2, t3, Camera([dict(t=t2, lon=-6, lat=38.5, z=5.4)] + follow_keys(*trainB, z=5.0)[1:], drift=0.0), 'sat',
          intro='whipblur', intro_dur=0.3, intro_dir=(1, 0))
S3 = Shot(t3, t4, Camera([dict(t=t3, lon=75, lat=55, z=3.55),
                          dict(t=t3 + 0.05, lon=78, lat=54, z=3.7, ease='glide', dur=1.8)], drift=0.02), 'sat',
          intro='zoomblur', intro_dur=0.35)
S4 = Shot(t4, t7, Camera([dict(t=t4, lon=40, lat=52, z=4.5)] + follow_keys(*trainC, z=4.25)[1:], drift=0.0), 'sat',
          intro='whipblur', intro_dur=0.3, intro_dir=(1, 0))
S7 = Shot(t7, t8, Camera([dict(t=t7, lon=114, lat=36, z=4.6)] + follow_keys(*trainD, z=4.5)[1:], drift=0.0), 'sat',
          intro='whipblur', intro_dur=0.3, intro_dir=(0, 1))
S8 = Shot(t8, t10, Camera([dict(t=t8, lon=48, lat=33, z=3.25),
                           dict(t=t8 + 0.05, lon=50, lat=31, z=3.05, ease='glide', dur=2.5)], drift=0.01), 'sat',
          intro='zoomblur', intro_dur=0.35)
S10 = SceneShot(t10, t11, os.path.join(A, 'scenes', 'train_interior.png'), push=0.05, intro='zoomblur', intro_dur=0.35)
S11 = Shot(t11, t15, Camera([dict(t=t11, lon=50, lat=33, z=3.2),
                             dict(t=L(13) - 0.1, lon=22, lat=52, z=4.2, ease='glide', dur=1.4),
                             dict(t=L(14) - 0.1, lon=50, lat=33, z=3.15, ease='glide', dur=1.4)], drift=0.01), 'sat',
           intro='zoomblur', intro_dur=0.35)
S15 = Shot(t15, DUR, Camera([dict(t=t15, lon=50, lat=30, z=3.2),
                             dict(t=t15 + 0.05, lon=48, lat=28, z=3.05, ease='glide', dur=3.0)], drift=0.01), 'sat',
           intro='zoomblur', intro_dur=0.35)
shots = [S0, S0b, S1, S2, S3, S4, S7, S8, S10, S11, S15]
MAPS = [s for s in shots if s is not S10]


def only(layer, *ss):
    layer.shot_ok = lambda shot, ss=ss: shot in ss
    return layer


class Counter(Layer):
    """Big glowing kilometre counter that counts up (fact-video style)."""
    screen = True
    z = 89

    def __init__(self, t0, t1, a, b, pos=('s', W / 2, H * 0.17), size=120, suffix=' km', dur=2.0, glow='#ffb02a'):
        super().__init__(t0, t1)
        self.a, self.b, self.pos, self.size, self.suffix, self.dur, self.glow = a, b, pos, size, suffix, dur, glow

    def draw(self, c, view, t):
        k = ease_out(clamp((t - self.t0) / self.dur), 2)
        al = clamp((t - self.t0) / 0.2) * clamp((self.t1 - t) / 0.25)
        x, y = pos_screen(view, self.pos)
        v = int(self.a + (self.b - self.a) * k)
        draw_text(c, f'{v:,}{self.suffix}', x, y, font('Roboto-Black', self.size), '#ffffff', al,
                  glow=(16, self.glow, 0.9), shadow=(0, 5, 8, 0.45), rot=-3)


class BorderX(Layer):
    """Red 'X' marks popping at railway breaks (borders / gauge changes)."""
    z = 70

    def __init__(self, pts, t0, t1, size=46, stagger=0.18):
        super().__init__(t0, t1)
        self.pts, self.size, self.stagger = pts, size, stagger

    def draw(self, c, view, t):
        for i, p in enumerate(self.pts):
            s = pop((t - self.t0 - i * self.stagger) / 0.25) * clamp((self.t1 - t) / 0.2)
            if s <= 0:
                continue
            x, y = view.ll2s(*p)
            r = self.size * s
            for wdt, col in ((r * 0.42, '#000000'), (r * 0.28, '#ff3b30')):
                pp = skia.Paint(AntiAlias=True, Color4f=rgba(col, 0.9 if col == '#000000' else 1),
                                Style=skia.Paint.kStroke_Style, StrokeWidth=wdt, StrokeCap=skia.Paint.kRound_Cap)
                if col == '#000000':
                    pp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 4))
                for sg in (-1, 1):
                    pth = skia.Path(); pth.moveTo(x - r, y - sg * r); pth.lineTo(x + r, y + sg * r); c.drawPath(pth, pp)


Lyr = []
# --- persistent railway (drops in at the start) + glow when shown whole
Lyr.append(only(Track(ROUTE, 0.0, draw_dur=DROP_DUR, drop=True, gauge=30), S0, S1))
Lyr.append(only(Track(ROUTE, 0.0, draw_dur=0.01, gauge=9), S0b, S2, S3, S4, S7, S11, S15))
Lyr.append(only(Track(ROUTE, t8 + 0.1, draw_dur=2.2, gauge=10, glow='#ffd84a', ease='io'), S8))
# --- trains
Lyr += [only(Train(ROUTE, 1.25, t1, (1.25, 3.0, 0.0, U0 * 3, 'lin'), LOCO, CAR, n_cars=3, car_len=260), S0),
        only(Train(ROUTE, t1, t2, (t1, t2, U0 * 3, U0 * 3), LOCO, CAR, n_cars=3, car_len=120), S1),
        only(Train(ROUTE, t2, t3, trainB, LOCO, CAR, n_cars=4, car_len=110), S2),
        only(Train(ROUTE, t4, t7, trainC, LOCO, CAR, n_cars=4, car_len=105), S4),
        only(Train(ROUTE, t7, t8, trainD, LOCO, CAR, n_cars=4, car_len=105), S7),
        only(Train(ROUTE, t8, t10, (t8, t10, 1.0, 1.0), LOCO, CAR, n_cars=4, car_len=70), S8)]
# --- 0: question
Lyr += [FlyText('?', tQ + 0.05, t1 - 0.05, pos=('s', W / 2, H * 0.22), size=260, glow='#ffd84a', rot=0)]
# --- 1: Lagos, Portugal
Lyr += [only(FlagRegion(C('Portugal'), 'pt', t1 + 0.15), S1, S2),
        only(PinDrop(LAGOS, w('Lagos', 1, default=0.6), t2, h=100), S1),
        only(Label('Lagos', (LAGOS[0] + 1.3, LAGOS[1] - 0.5), w('Lagos', 1, default=0.6) + 0.1, t2, style='pencil', size=76,
                   z_ref=7.4), S1),
        only(Doll(TRAV, (-6.6, 38.3), t1 + 0.3, t2, h=280, z_ref=7.4, exprs='happy', arms='wave'), S1)]
# --- 2: Spain, France, Germany, Russia flags appear as the train enters
for code, name, word in (('es', 'Spain', 'Spain'), ('fr', 'France', 'France'), ('de', 'Germany', 'Germany'),
                         ('ru', 'Russia', 'Russia')):
    t0 = w(word, 2, default=0.5)
    Lyr.append(only(FlagRegion(C(name), code, t0), S2, S3, S4, S11, S15) if code == 'ru' else
               only(FlagRegion(C(name), code, t0), S2))
# --- 3: ridiculously long
Lyr += [FlyText('RIDICULOUSLY LONG', w('ridiculously', 3, default=0.5) - 0.1, t4 - 0.05, pos=('s', W / 2, H * 0.16),
                size=104, glow='#ff2030')]
# --- 4: across Russia
Lyr += [only(Counter(t4 + 0.2, t7 - 0.1, 3500, 9000, dur=t7 - t4 - 0.5), S4),
        only(Label('forests', ('s', W * 0.28, H * 0.33), w('forests', 4, default=0.45), t7, style='pencil', size=72), S4),
        only(Label('mountains', ('s', W * 0.70, H * 0.40), w('mountains', 4, default=0.6), t7, style='pencil', size=72), S4),
        only(Label('frozen', ('s', W * 0.40, H * 0.60), w('frozen', 4, default=0.75), t7, style='pencil', size=72,
                   color='#cfeeff'), S4),
        only(FlagRegion(C('China'), 'cn', w('China', 4, default=0.9)), S4, S7, S11, S15),
        only(Doll(TRAV, ('s', W * 0.78, H * 0.56), L(5) - 0.05, t7, h=260, exprs=[(0, 'happy'), (L(6), 'shock')],
                  arms=[(0, 'cheer'), (L(6), 'shock')]), S4),
        FlyText('NOPE.', L(6) - 0.05, t7 - 0.05, pos=('s', W / 2, H * 0.24), size=200, glow='#ff2030', rot=-6)]
# --- 7: south to Singapore
for code, name, word in (('la', 'Laos', 'Laos'), ('th', 'Thailand', 'Thailand'), ('my', 'Malaysia', 'Malaysia'),
                         ('sg', 'Singapore', 'Singapore')):
    Lyr.append(only(FlagRegion(C(name), code, w(word, 7, default=0.6)), S7, S8, S11, S15))
Lyr += [only(PinDrop(SING, w('Singapore', 7, default=0.85) + 0.1, t8, h=110), S7),
        only(Label('Singapore', (SING[0] + 4.2, SING[1] - 1.0), w('Singapore', 7, default=0.85) + 0.2, t8, style='pencil',
                   size=76, z_ref=4.5), S7)]
# --- 8-9: 18,000 km, halfway around the planet
Lyr += [only(Counter(t8 + 0.2, t10 - 0.1, 0, 18000, dur=2.0, size=140), S8),
        only(Label('almost halfway around the planet!', ('s', W / 2, H * 0.25), L(9) + 0.6, t10, style='pencil', size=62),
             S8),
        only(PinDrop(LAGOS, t8 + 0.3, t10, h=70), S8), only(PinDrop(SING, t8 + 1.9, t10, h=70), S8)]
# --- 10: inside the train
Lyr += [only(Doll(TRAV, ('s', W * 0.62, H * 0.80), t10 + 0.2, t11, h=520, exprs=[(0, 'happy'), (w('climates', 10, default=0.5), 'neutral'),
                                                                                (w('tired', 10, default=0.75), 'sleepy')],
                  arms='rest', look=-0.6), S10),
        only(Clock(('s', W * 0.24, H * 0.20), w('time', 10, default=0.2), w('climates', 10, default=0.5), r=90, speed=8), S10),
        only(Label('zzz', ('s', W * 0.82, H * 0.48), w('tired', 10, default=0.75) + 0.3, t11, style='pencil', size=90), S10)]
# --- 11-14: the problem
BORDERS = [(-7.0, 38.9), (2.9, 42.7), (6.2, 50.9), (14.5, 52.4), (23.7, 52.1), (31.0, 54.8), (111.98, 43.65),
           (101.6, 21.4), (102.6, 17.9), (100.45, 6.4), (103.7, 1.5)]
Lyr += [FlyText('NOT ONE TRAIN', L(12) + 0.1, L(13) - 0.1, pos=('s', W / 2, H * 0.15), size=110, glow='#ff2030'),
        only(BorderX(BORDERS, L(12) + 0.4, t15), S11),
        only(Label('change trains!', ('s', W / 2, H * 0.25), w('change', 13, default=0.15), L(14) - 0.1, style='pencil',
                   size=80, color='#ffd84a'), S11),
        only(Label('on paper: possible', ('s', W / 2, H * 0.22), L(14) + 0.2, t15, style='pencil', size=70), S11),
        only(Label('in real life: complicated', ('s', W / 2, H * 0.28), w('complicated', 14, default=0.8), t15,
                   style='pencil', size=70, color='#ff8a7a'), S11)]
# --- 15: return flight
Lyr += [only(Vehicle(P('airliner'), [SING, (80, 20), (40, 35), (10, 40), LAGOS], t15 + 0.2, DUR,
                     move=(t15 + 0.3, LE[15] - 0.3), kind='plane', h=150, z_ref=3.05, alt_z=4.6, curve=0.08), S15),
        FlyText('15 HOURS', w('fifteen', 15, default=0.85) - 0.1, DUR, pos=('s', W / 2, H * 0.16), size=150, glow='#2aa8ff'),
        only(Doll(TRAV, ('s', W * 0.78, H * 0.58), w('imagine', 15, default=0.45), DUR, h=250,
                  exprs=[(0, 'neutral'), (w('fifteen', 15, default=0.85), 'shock')], arms=[(0, 'rest'), (w('fifteen', 15, default=0.85), 'shock')]),
             S15)]

Lyr.append(Captions(Captions.from_words(WORDS), y=0.712))
video = Video(DUR, shots, Lyr, grain=0.01)

SFX = [(0.35, 'click', -14), (1.3, 'train_horn', -14), (t2 + 0.3, 'train_run', -16), (t4 + 0.2, 'train_run', -16),
       (t7 + 0.2, 'train_run', -16), (tQ, 'click', -12), (L(6), 'click', -10), (w('fifteen', 15, default=0.85), 'click', -10),
       (t15 + 0.3, 'plane', -14), (L(12) + 0.4, 'click', -14)]

if __name__ == '__main__':
    if sys.argv[1:2] == ['frames']:
        print(int(DUR * FPS))
    elif sys.argv[1:2] == ['mix']:
        audio.MUSIC_FILE = 'music_discover.mp3'
        print(audio.mix(D, SFX, DUR, music_db=-24, sfx_db=-20))
    else:
        main(video)
