"""If you dug a hole through the Earth, where would you end up?  (fact-series style)
python3 videos/antipodes/scene.py stills t1,t2 [dir] | render out.mp4 [f0 f1] | prefetch | frames | mix
"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from engine.render import *
from engine.layers import *
from engine.dolls import Doll
from engine.flags import FlagBadge
from engine.globe import GlobeCam, GlobeShot, GlobeRegion
from engine.earthcut import EarthCutShot, Tunnel
from engine import geo, audio

D = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(D, '..', '..', 'assets')
T = json.load(open(os.path.join(D, 'timing.json')))
WORDS = [tuple(x) for x in T['words']]
LN = [l[0] for l in T['lines']]
LE = [l[1] for l in T['lines']]
DUR = round(LE[-1] + 1.3, 2)
C = geo.country
P = lambda n: os.path.join(A, 'props', n + '.png')
DIG = os.path.join(A, 'dolls', 'digger.png')


def L(i):
    return LN[i]


def w(word, line, n=0, default=None):
    """start of `word` inside script line `line` (falls back to a fraction of the line)."""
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


NYC, LON, MAD, BEJ = (-74.0, 40.71), (-0.13, 51.5), (-3.70, 40.42), (116.4, 39.9)
anti = lambda p: (p[0] + 180 if p[0] < 0 else p[0] - 180, -p[1])

# ------------------------------------------------------------------ shot boundaries
t1 = L(1) - 0.1                                   # -> globe (China)
t2 = L(2) - 0.1                                   # -> earth cut (let's find out)
t3 = L(3) - 0.1                                   # -> map New York
t3b = w('passed', 3, default=0.30) - 0.1          # -> tunnel
t3c = w('find', 3, default=0.68) - 0.35           # -> Indian Ocean map
t5 = L(5) - 0.1                                   # -> London
t6 = L(6) - 0.1                                   # -> New Zealand
t8 = L(8) - 0.1                                   # -> globe (most countries / 71%)
t11 = L(11) - 0.1                                 # -> NZ North Island (Madrid)
t12 = L(12) - 0.1                                 # -> cut (Beijing -> Argentina, antipodes)
t14 = L(14) - 0.1                                 # -> cut vertical (problem / 12,742 km / sun)
t16 = L(16) - 0.1                                 # -> cut zoom on the crust (12 km)
t18 = L(18) - 0.1                                 # -> map plane

ZB = dict(intro='zoomblur', intro_dur=0.3)
S0 = Shot(0, t1, Camera([dict(t=0, lon=-82, lat=39.5, z=5.05),
                         dict(t=0.05, lon=-76.5, lat=40.0, z=5.6, ease='glide', dur=2.2),
                         dict(t=t1 - 0.35, lon=-60, lat=40, z=4.6, ease='whip', dur=0.35)], drift=0.04), 'sat')
S1 = GlobeShot(t1, t2, GlobeCam([dict(t=t1, lon=40, lat=35, R=470),
                                 dict(t=t1 + 0.05, lon=104, lat=32, R=540, ease='glide', dur=1.0)], spin=2), **ZB)
S2 = EarthCutShot(t2, t3, R=380, cy=H * 0.43, keys=[dict(t=t2, zoom=0.92, fx=0, fy=0),
                                                     dict(t=t2 + 0.05, zoom=1.0, fx=0, fy=0, dur=1.2)], **ZB)
S3 = Shot(t3, t3b, Camera([dict(t=t3, lon=-74.4, lat=40.9, z=7.2),
                           dict(t=t3 + 0.05, lon=-74.1, lat=40.75, z=8.2, ease='glide', dur=1.4)], drift=0.05), 'sat', **ZB)
S3b = Tunnel(t3b, t3c)
p_nyc = anti(NYC)
S3c = Shot(t3c, t5, Camera([dict(t=t3c, lon=p_nyc[0] + 1.0, lat=p_nyc[1] + 0.5, z=7.4),
                            dict(t=t3c + 0.05, lon=p_nyc[0] + 1.5, lat=p_nyc[1] + 0.8, z=6.4, ease='glide', dur=2.0)],
                           drift=0.03), 'sat', intro='zoomblur', intro_dur=0.4)
S5 = Shot(t5, t6, Camera([dict(t=t5, lon=-2.3, lat=53.2, z=6.0),
                          dict(t=t5 + 0.05, lon=-1.2, lat=52.4, z=6.5, ease='glide', dur=1.4)], drift=0.04), 'sat',
          intro='whipblur', intro_dur=0.3, intro_dir=(-1, 0))
p_lon = anti(LON)
S6 = Shot(t6, t8, Camera([dict(t=t6, lon=174, lat=-42, z=5.3),
                          dict(t=t6 + 0.05, lon=176.5, lat=-46.0, z=5.7, ease='glide', dur=2.0)], drift=0.03), 'sat',
          intro='whipblur', intro_dur=0.3, intro_dir=(1, 0))
S8 = GlobeShot(t8, t11, GlobeCam([dict(t=t8, lon=-170, lat=5, R=470),
                                  dict(t=L(9) - 0.1, lon=-150, lat=0, R=520, ease='glide', dur=1.2),
                                  dict(t=L(10) - 0.1, lon=-10, lat=38, R=540, ease='glide', dur=1.6)], spin=3), **ZB)
p_mad = anti(MAD)
S11 = Shot(t11, t12, Camera([dict(t=t11, lon=174.0, lat=-39.8, z=6.2),
                             dict(t=t11 + 0.05, lon=175.6, lat=-39.4, z=6.7, ease='glide', dur=2.2)], drift=0.03), 'sat', **ZB)
S12 = EarthCutShot(t12, t14, R=380, cy=H * 0.45, half=False, keys=[dict(t=t12, zoom=0.9, fx=0, fy=0),
                                                                     dict(t=t12 + 0.05, zoom=1.0, fx=0, fy=0, dur=1.5)], **ZB)
S14 = EarthCutShot(t14, t16, R=380, cy=H * 0.46, keys=[dict(t=t14, zoom=1.0, fx=0, fy=0),
                                                        dict(t=L(15), zoom=1.06, fx=0, fy=0, dur=2.0)], **ZB)
S16 = EarthCutShot(t16, t18, R=380, cy=H * 0.46, keys=[dict(t=t16, zoom=1.0, fx=0, fy=0.0),
                                                        dict(t=t16 + 0.05, zoom=3.4, fx=0.0, fy=0.88, dur=1.2)], intro='cut')
S18 = Shot(t18, DUR, Camera([dict(t=t18, lon=140, lat=15, z=3.9),
                             dict(t=t18 + 0.05, lon=170, lat=0, z=3.35, ease='glide', dur=3.0)], drift=0.02), 'sat', **ZB)
shots = [S0, S1, S2, S3, S3b, S3c, S5, S6, S8, S11, S12, S14, S16, S18]


def only(layer, *ss):
    layer.shot_ok = lambda shot, ss=ss: shot in ss
    return layer


class CutLine(Layer):
    """Glowing dashed hole through the cut Earth, drawn on progressively; end labels in pencil font."""
    screen = True
    z = 60

    def __init__(self, shot, t0, t1, angle=90, dur=1.0, top=None, bottom=None, km=None, layers=False):
        super().__init__(t0, t1)
        self.shot, self.angle, self.dur, self.top, self.bottom, self.km, self.layers = shot, angle, dur, top, bottom, km, layers

    def draw(self, c, view, t):
        sh = self.shot
        a = math.radians(self.angle)
        ax, ay = sh.to_screen(math.cos(a), math.sin(a), t)
        bx, by = sh.to_screen(-math.cos(a), -math.sin(a), t)
        k = ease_io((t - self.t0) / self.dur, 2)
        al = clamp((self.t1 - t) / 0.25)
        if self.layers:
            for nm, (rx, ry) in (('Crust', (0.62, 0.84)), ('Mantle', (0.55, 0.42)), ('Outer core', (0.30, 0.20)),
                                 ('Inner core', (0.10, -0.03))):
                x, y = sh.to_screen(rx, ry, t)
                draw_text(c, nm, x, y, font('GochiHand', 44), '#ffffff', al * clamp((t - self.t0) / 0.4),
                          align='left', shadow=(2, 3, 5, 0.85))
        ex, ey = ax + (bx - ax) * k, ay + (by - ay) * k
        for wdt, col, aa, blur in ((26, '#ffffff', 0.35, 12), (9, '#ffffff', 1.0, 0)):
            p = skia.Paint(AntiAlias=True, Color4f=rgba(col, aa * al), Style=skia.Paint.kStroke_Style, StrokeWidth=wdt,
                           StrokeCap=skia.Paint.kRound_Cap)
            if blur:
                p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
            else:
                p.setPathEffect(skia.DashPathEffect.Make([30, 18], -t * 80))
            pth = skia.Path(); pth.moveTo(ax, ay); pth.lineTo(ex, ey)
            c.drawPath(pth, p)
        if self.top:
            draw_text(c, self.top, ax, ay - 34, font('GochiHand', 66), '#ffffff', al, shadow=(2, 4, 6, 0.85))
        if self.bottom and k > 0.98:
            draw_text(c, self.bottom, bx, by + 74, font('GochiHand', 66), '#ffffff', al * clamp((k - 0.98) * 50),
                      shadow=(2, 4, 6, 0.85))
        if self.km:
            mx, my = (ax + bx) / 2, (ay + by) / 2
            n = int(12742 * clamp((t - self.t0) / 1.6))
            draw_text(c, f'{n:,} km', mx + sh.R * 1.1, my, font('GochiHand', 74), '#ffd84a', al, rot=-90,
                      shadow=(2, 4, 6, 0.85))


class Borehole(Layer):
    """The deepest hole ever drilled: a tiny red scratch in the crust + arrow + label."""
    screen = True
    z = 61

    def __init__(self, shot, t0, t1):
        super().__init__(t0, t1)
        self.shot = shot

    def draw(self, c, view, t):
        sh = self.shot
        tx, ty = sh.to_screen(0.0, 1.0, t)
        tx2, ty2 = sh.to_screen(0.0, 1.0 - 12 / 6371, t)
        al = clamp((t - self.t0) / 0.3) * clamp((self.t1 - t) / 0.25)
        p = skia.Paint(AntiAlias=True, Color4f=rgba('#ff3b30', al), Style=skia.Paint.kStroke_Style, StrokeWidth=6,
                       StrokeCap=skia.Paint.kRound_Cap)
        pth = skia.Path(); pth.moveTo(tx, ty); pth.lineTo(tx2, ty2 + 0.5); c.drawPath(pth, p)
        draw_text(c, 'only 12 km!', tx + 210, ty - 130, font('GochiHand', 70), '#ffffff', al, shadow=(2, 4, 6, 0.85))
        ar = skia.Path(); ar.moveTo(tx + 130, ty - 118); ar.quadTo(tx + 50, ty - 100, tx + 10, ty - 16)
        c.drawPath(ar, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff', al), Style=skia.Paint.kStroke_Style,
                                  StrokeWidth=5, StrokeCap=skia.Paint.kRound_Cap))


Lyr = []
# --- 0: dig a hole in America
Lyr += [
    only(FlagRegion(C('United States of America'), 'us', 0.15), S0),
    only(Doll(DIG, (-74.6, 40.2), 0.35, t1, h=300, z_ref=5.6, exprs=[(0, 'determined'), (w('where', 0, default=0.75), 'confused')],
              arms='rest', arm_r='grip', props=[(0, 99, 'r', 'shovel')]), S0),
    only(Label('New York', (-69.0, 41.6), 0.6, t1, style='pencil', size=70, z_ref=5.6), S0),
]
# --- 1: China?
Lyr += [only(GlobeRegion(['China'], t1 + 0.2, flag='cn', opacity=1.0), S1),
        FlyText('CHINA?', w('China', 1, default=0.7) - 0.1, t2 - 0.05, pos=('s', W / 2, H * 0.17), size=170, glow='#ff2030')]
# --- 2: let's find out (half globe / half cut)
Lyr += [only(CutLine(S2, t2 + 0.3, t3, top='New York', bottom='?', dur=1.0, layers=True), S2)]
# --- 3: New York -> tunnel -> Indian Ocean
Lyr += [
    only(PinDrop(NYC, t3 + 0.1, t3b, h=110), S3),
    only(Doll(DIG, (-73.93, 40.68), t3 + 0.15, t3b, h=300, z_ref=8.2, exprs='determined', arms='rest', arm_r='grip',
              props=[(0, 99, 'r', 'shovel')]), S3),
    only(Label('New York', (-73.35, 40.45), t3 + 0.3, t3b, style='pencil', size=70, z_ref=8.2), S3),
    only(Label("Earth's core", ('s', W / 2, H * 0.20), w('core', 3, default=0.45), t3c, style='pencil', size=96), S3b),
    only(Ripples((p_nyc[0] + 1.3, p_nyc[1] - 0.25), t3c + 0.2, t5, size=150), S3c),
    only(Doll(DIG, (p_nyc[0] + 1.3, p_nyc[1] - 0.25), t3c + 0.25, t5, h=250, z_ref=6.4, enter='slide', slide_from=(0, 120),
              exprs=[(0, 'shock'), (L(4), 'sad')], arms=[(0, 'shock'), (L(4), 'rest')]), S3c),
    only(PinDrop(p_nyc, t3c + 0.15, t5, h=110), S3c),
    only(Label('Indian Ocean', (p_nyc[0] + 1.0, p_nyc[1] - 1.4), w('Indian', 3, default=0.85), t5, style='pencil', size=86,
               z_ref=6.4), S3c),
]
# --- 5-7: London -> New Zealand (ocean)
Lyr += [
    only(FlagRegion(C('United Kingdom'), 'gb', t5 + 0.15), S5),
    only(PinDrop(LON, t5 + 0.3, t6, h=100), S5),
    only(Label('London', (LON[0] + 3.4, LON[1] - 1.3), t5 + 0.45, t6, style='pencil', size=78, z_ref=6.5), S5),
    only(FlagRegion(C('New Zealand'), 'nz', t6 + 0.15), S6),
    only(PinDrop(p_lon, w('New', 6, default=0.6), t8, h=110), S6),
    only(Ripples(p_lon, w('New', 6, default=0.6) + 0.2, t8, size=110), S6),
    only(Label('still ocean...', (p_lon[0] - 3.0, p_lon[1] + 2.6), L(7) + 0.1, t8, style='pencil', size=76, z_ref=5.7), S6),
]
# --- 8-10: most countries need a boat / 71% water / some places work (globe)
Lyr += [
    FlyText('71%', w('71', 9, default=0.4) - 0.1, L(10) - 0.15, pos=('s', W / 2, H * 0.16), size=230, glow='#2aa8ff'),
    only(Label('of Earth is water', ('s', W / 2, H * 0.245), w('71', 9, default=0.4) + 0.25, L(10) - 0.15, style='pencil',
               size=80), S8),
    only(GlobeRegion(['Spain'], L(10) + 0.4, flag='es', opacity=1.0), S8),
]
# --- 11: Madrid -> North Island
Lyr += [
    only(FlagRegion(C('New Zealand'), 'nz', t11 + 0.1), S11),
    only(PinDrop(p_mad, w('come', 11, default=0.6), t12, h=110), S11),
    only(FlagBadge('es', ('s', W * 0.27, H * 0.20), t11 + 0.3, t12, w=200, exprs=[(0, 'neutral'), (w('North', 11, default=0.8), 'happy')],
                   look=0.5, arms=True), S11),
    only(Speech('Hola!', ('s', W * 0.27, H * 0.20 - 95), w('North', 11, default=0.8), t12, size=44), S11),
    only(Label('from Madrid', ('s', W * 0.27, H * 0.20 + 120), t11 + 0.4, t12, style='pencil', size=60), S11),
    only(Label('North Island', (p_mad[0] + 4.5, p_mad[1] + 1.5), w('North', 11, default=0.8), t12, style='pencil', size=76,
               z_ref=6.7), S11),
]
# --- 12-13: Beijing -> Argentina, antipodes
Lyr += [
    only(CutLine(S12, t12 + 0.3, t14, angle=62, top='Beijing', bottom='Argentina', dur=1.3), S12),
    only(FlagBadge('cn', ('s', W * 0.80, H * 0.24), t12 + 0.3, t14, w=160, exprs='surprised', look=-0.5), S12),
    only(FlagBadge('ar', ('s', W * 0.20, H * 0.64), w('Argentina', 12, default=0.85), t14, w=160, exprs='surprised', look=0.5), S12),
    FlyText('ANTIPODES', w('antipodes', 13, default=0.7) - 0.1, t14 - 0.05, pos=('s', W / 2, H * 0.13), size=150, glow='#c15cff'),
]
# --- 14-15: one tiny problem, 12,742 km, hot as the Sun
Lyr += [
    only(Doll(DIG, ('s', W * 0.78, H * 0.20), t14 + 0.2, t16, h=240, exprs=[(0, 'confused'), (L(15) + 1.0, 'worried')],
              arms=[(0, 'shrug'), (L(15), 'rest')]), S14),
    only(CutLine(S14, L(15), t16, km=True, dur=1.6), S14),
    only(Label('~5,200°C', ('s', W * 0.30, H * 0.57), w('hot', 15, default=0.75), t16, style='pencil', size=80,
               color='#fff2b0'), S14),
    FlyText('AS HOT AS THE SUN', w('Sun', 15, default=0.9) - 0.2, t16 - 0.05, pos=('s', W / 2, H * 0.12), size=96, glow='#ff7a00'),
]
# --- 16-17: only 12 km
Lyr += [only(Borehole(S16, t16 + 1.0, t18), S16),
        only(Label('barely scratched!', ('s', W / 2, H * 0.62), L(17) + 0.2, t18, style='pencil', size=80, color='#ffd84a'), S16)]
# --- 18: take a plane
Lyr += [
    only(FlagRegion(C('China'), 'cn', t18 + 0.1), S18),
    only(FlagRegion(C('Argentina'), 'ar', t18 + 0.1), S18),
    only(Vehicle(P('airliner'), [(116.4, 39.9), (160, 20), (205, -10), (296, -34.6)], t18 + 0.2, DUR, move=(t18 + 0.3, DUR + 1.5),
                 kind='plane', h=170, z_ref=3.35, alt_z=5.0, curve=0.06), S18),
    only(Label('to Argentina', ('s', W * 0.62, H * 0.62), w('plane', 18, default=0.85), DUR, style='pencil', size=80), S18),
]
Lyr.append(Captions(Captions.from_words(WORDS), y=0.712))
video = Video(DUR, shots, Lyr, grain=0.01)

# --- audio: low music + a few soft SFX (no pops spam)
SFX = [(0.5, 'dig', -4), (1.6, 'dig', -6), (t3 + 0.3, 'shovel', -4),
       (t3b, 'rumble', -2), (t3b + 0.6, 'lava', -10),
       (t3c + 0.25, 'splash', -6), (w('New', 6, default=0.6) + 0.15, 'splash', -12),
       (w('China', 1, default=0.7) - 0.1, 'click', -10), (w('71', 9, default=0.4) - 0.1, 'click', -10),
       (w('antipodes', 13, default=0.7) - 0.1, 'click', -10), (L(15), 'rumble', -8),
       (t18 + 0.3, 'plane', -12)]

if __name__ == '__main__':
    if sys.argv[1:2] == ['frames']:
        print(int(DUR * FPS))
    elif sys.argv[1:2] == ['mix']:
        audio.MUSIC_FILE = 'music_discover.mp3'
        print(audio.mix(D, SFX, DUR, music_db=-24, sfx_db=-20))
    else:
        main(video)
