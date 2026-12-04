"""What if Germany actually won World War Two?
python3 videos/germany_won/scene.py stills t1,t2 [dir] | render out.mp4 [f0 f1] | prefetch | frames | mix
"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from engine.render import *
from engine.layers import *
from engine.dolls import Doll
from engine.clouds import CloudField, CloudWipe
from engine.flags import FlagChar
from engine.countryface import CountryFace
from engine import geo, audio

D = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(D, '..', '..', 'assets')
T = json.load(open(os.path.join(D, 'timing.json')))
WORDS = [tuple(x) for x in T['words']]
LN = [l[0] for l in T['lines']]
LE = [l[1] for l in T['lines']]


def L(i):
    return LN[i]


def w(word, line=None, n=0):
    """start of a word (optionally searched only inside script line `line`)"""
    lo, hi = (LN[line] - 0.05, LE[line] + 0.05) if line is not None else (-1, 1e9)
    k = 0
    for (a, b, x) in WORDS:
        if lo <= a <= hi and x.strip('.,?!$').lower() == word.lower():
            if k == n:
                return a
            k += 1
    raise KeyError(word)


doll = lambda n: os.path.join(A, 'dolls', n + '.png')
P = lambda n: os.path.join(A, 'props', n + '.png')
DUR = round(LE[-1] + 1.2, 2)

C = geo.countries_union
GERMANY = geo.country('Germany')
GERMAN_SPHERE = C('Germany', 'France', 'Belgium', 'Netherlands', 'Luxembourg', 'Denmark', 'Norway', 'Poland', 'Czechia',
                  'Austria', 'Slovakia', 'Hungary', 'Lithuania', 'Latvia', 'Estonia', 'Belarus', 'Ukraine', 'Slovenia',
                  'Croatia', 'Serbia', 'Bosnia and Herz.', 'Romania', 'Bulgaria', 'Moldova')
ITALY = geo.country('Italy')
ITALIAN_SPHERE = C('Italy', 'Albania', 'Greece', 'Montenegro', 'Libya', 'Tunisia', 'Egypt', 'Kosovo')
JAPAN = geo.country('Japan')
JAPAN_SPHERE = C('Japan', 'South Korea', 'North Korea', 'China', 'Taiwan', 'Mongolia', 'Vietnam', 'Laos', 'Cambodia',
                 'Thailand', 'Myanmar', 'Malaysia', 'Indonesia', 'Philippines')
UK = geo.country('United Kingdom')
USSR = C('Russia', 'Ukraine', 'Belarus', 'Lithuania', 'Latvia', 'Estonia', 'Moldova', 'Georgia', 'Armenia', 'Azerbaijan',
         'Kazakhstan', 'Uzbekistan', 'Turkmenistan', 'Kyrgyzstan', 'Tajikistan')
RUSSIA = geo.country('Russia')
USA = geo.country('United States of America')

GREY = '#5c6068'      # Germany
GREEN = '#3f8a4a'     # Italy
RED_JP = '#c0392b'    # Japan
TEAL = '#14a39a'      # USA
SOV = '#b3262b'       # USSR
BRIT = '#c0262c'

# ------------------------------------------------------------------ shots / cameras
tB = L(6) - 0.1        # satellite -> old map (cloud wipe)
camA = Camera([
    dict(t=0, lon=10.5, lat=50.5, z=5.0),
    dict(t=L(1) - 0.1, lon=12, lat=50, z=3.75, ease='glide', dur=1.0),                 # Europe a little different
    dict(t=L(3), lon=-2.5, lat=54.5, z=5.1, ease='whip', dur=0.55),                     # Britain
    dict(t=L(4) - 0.05, lon=55, lat=58, z=3.55, ease='whip', dur=0.6),                  # Soviet Union
    dict(t=L(5) + 0.3, lon=-97, lat=40, z=4.0, ease='fly', dur=1.2),                    # America
    dict(t=tB - 0.6, lon=-90, lat=42, z=4.4, ease='glide', dur=0.8),
])
camA.shake(w('lot', 2), 0.35, 18)

camB = Camera([
    dict(t=tB, lon=14, lat=50, z=3.95),
    dict(t=L(7), lon=17, lat=39, z=4.15, ease='glide', dur=0.9),                        # Mediterranean
    dict(t=L(8), lon=118, lat=28, z=3.35, ease='fly', dur=1.4),                         # Asia
    dict(t=L(9), lon=70, lat=36, z=3.3, ease='glide', dur=1.1),                        # interesting: world
    dict(t=L(12) + 0.2, lon=72, lat=38, z=3.5, ease='glide', dur=1.0),                  # friendship crack
    dict(t=L(13), lon=-97, lat=38, z=3.7, ease='fly', dur=1.3),                         # America
    dict(t=L(15), lon=-95, lat=32, z=3.3, ease='glide', dur=1.0),                      # oceans
    dict(t=L(16), lon=-25, lat=45, z=3.2, ease='glide', dur=1.0),                      # cold war US-USSR
    dict(t=L(17), lon=20, lat=38, z=2.95, ease='glide', dur=1.0),                       # three-way
    dict(t=L(18), lon=20, lat=50, z=4.2, ease='glide', dur=1.4),                        # occupation (somber)
    dict(t=L(20), lon=45, lat=36, z=3.25, ease='glide', dur=1.6),                        # pull back
], drift=0.03)
camB.shake(w('three-way'), 0.3, 10)

shots = [Shot(0, tB, camA, 'sat'), Shot(tB, DUR, camB, 'vintage')]
SA, SB = shots


def in_shot(layer, s):
    layer.shot_ok = lambda shot, s=s: shot is s
    return layer


Lyr = []
add = lambda s, *ls: [Lyr.append(in_shot(l, s)) for l in ls]

# ------------------------------------------------------------------ A: satellite intro
add(SA,
    Region(GERMANY, GREY, w('Germany', 0) - 0.05, tB, anim='flash', style='sat'),
    Label('Germany', (10.4, 55.6), w('Germany', 0) + 0.2, L(3), style='plate', size=46),
    Big('A LOT', w('lot', 2), L(3) - 0.05, size=190, glow='#ff2030', rot=-6, pos=('s', W / 2, H * 0.24)),
    # Britain surrenders
    Region(UK, BRIT, L(3) + 0.25, tB, anim='flash', style='sat'),
    # Soviet Union collapses
    Region(USSR, [(L(4), SOV), (w('collapses', 4) + 0.1, '#8d9096')], L(4) + 0.1, tB, anim='flash', style='sat'),
    Label('USSR', (48, 64), L(4) + 0.3, w('collapses', 4) + 0.6, style='bold', size=84, z_ref=3.55),
    # country characters: the country itself gets a face + arms (people get dolls)
    CountryFace((10.3, 50.6), w('Germany', 0) + 0.15, L(3), size=78, z_ref=5.0, color=GREY,
                exprs=[(0, 'smug'), (w('different', 1), 'happy'), (w('lot', 2), 'smug')], arms='hips', look=0.3),
    CountryFace((-1.8, 53.0), L(3) + 0.35, L(4) + 0.3, size=66, z_ref=5.1, color=BRIT,
                exprs=[(0, 'worried'), (w('surrenders', 3), 'sad')],
                arms=[(0, 'rest'), (w('surrenders', 3) - 0.1, 'raise')], props=[(w('surrenders', 3) - 0.1, 99, 'r', 'whiteflag')]),
    CountryFace((75, 60), L(4) + 0.15, w('collapses', 4) + 0.6, size=125, z_ref=3.55, color=SOV,
                exprs=[(0, 'worried'), (w('collapses', 4), 'shock')], arms=[(0, 'rest'), (w('collapses', 4), 'shock')]),
    CountryFace((-99, 40), L(5) + 0.4, tB, size=180, z_ref=4.0, color=TEAL,
                exprs=[(0, 'neutral'), (w('problem', 5) - 0.3, 'unimpressed')],
                arms=[(0, 'rest'), (w('problem', 5) - 0.4, 'shrug')], look=-0.4),
    # America shrugs
    Region(USA, TEAL, L(5) + 0.35, tB, anim='flash', style='sat'),
    Speech('Not our problem.', (-99, 49.5), w('problem', 5) - 0.2, tB - 0.2, size=48),
)
Lyr.append(in_shot(Label('What if...?', ('s', W / 2, H * 0.21), w('What', 0) + 0.1, L(1) + 0.4, style='hand',
                         size=120, color='#ffd84a', rot=-5), SA))
Lyr.append(in_shot(Scribble(('s', W / 2 + 10, H * 0.21 + 30), 430, w('What', 0) + 0.6, L(1) + 0.4, color='#ffd84a'), SA))
Lyr.append(CloudWipe(tB, dur=1.0, kind='white', seed=4))

# ------------------------------------------------------------------ B: old map, the new world order
add(SB,
    Region(GERMAN_SPHERE, GREY, tB + 0.15, DUR, anim='wipe', dur=1.1, origin=(13.4, 52.5), style='vintage'),
    Label('GERMANY', (16, 51), tB + 0.8, L(9), style='ink', size=64, z_ref=3.95, rot=-6),
    Region(ITALIAN_SPHERE, GREEN, w('Italy', 7) + 0.1, DUR, anim='wipe', dur=1.0, origin=(12.5, 41.9), style='vintage'),
    Label('ITALY', (13.5, 42.6), w('Italy', 7) + 0.6, L(9), style='ink', size=54, z_ref=4.15, rot=-35),
    Label('Mediterranean', (18.5, 35.2), w('Mediterranean', 7), L(8), style='ink', size=48, z_ref=4.15, rot=-4),
    Region(JAPAN_SPHERE, RED_JP, w('Japan', 8) + 0.2, DUR, anim='wipe', dur=1.3, origin=(139.7, 35.7), style='vintage'),
    Label('JAPAN', (104, 34), w('expand', 8), L(9), style='ink', size=60, z_ref=3.35, rot=-4),
    # "interesting": both dolls on the world map
    Label('best friends?', ('s', W / 2, H * 0.24), w('best', 10), L(11) - 0.1, style='hand', size=110, color='#ffd84a',
          rot=-5),
    Region(RUSSIA, [(L(11), '#8d9096'), (L(11) + 0.2, '#a8343a')], L(11), L(12) + 0.3, anim='fade', dur=0.3,
           style='vintage', pulse=True, opacity=0.85),
    Route([(75, 52), (78, 40), (88, 28)], w('friendship', 12), L(13) - 0.1, draw_dur=0.9, color='#d92a2a', width=8,
          dashed=False, head=False, curve=0.05),
    # America: economy, military, ocean
    Region(USA, TEAL, L(13) + 0.2, DUR, anim='flash', style='vintage'),
    Label('USA', (-99, 40), L(13) + 0.5, DUR, style='serif', size=60, z_ref=3.7),
    Label('$$$', (-100, 49.0), w('economy', 13), L(14) + 0.1, style='hand', size=96, color='#ffd84a', z_ref=3.7, rot=-6),
    Label('Atlantic', (-50, 41), w('ocean', 15), L(16) + 0.3, style='hand', size=76, color='#ffffff', z_ref=3.3, rot=-6),
    Label('Pacific', (-138, 36), w('ocean', 15) + 0.15, L(16) + 0.3, style='hand', size=76, color='#ffffff', z_ref=3.3,
          rot=6),
    # military: fighters in formation + a heavy bomber crossing America (2.5D: altitude parallax, shadows)
    Vehicle(P('p51'), [(-128, 31.5), (-104, 36.5), (-68, 35.5)], L(14) - 0.35, L(15) + 0.9, kind='plane', h=120,
            z_ref=3.7, alt_z=6.0, props=[(0.5, 0.035, 0.17)], curve=0.08),
    Vehicle(P('p51'), [(-130, 34.0), (-106, 39.0), (-70, 38.0)], L(14) - 0.25, L(15) + 0.9, kind='plane', h=120,
            z_ref=3.7, alt_z=6.0, props=[(0.5, 0.035, 0.17)], curve=0.08),
    Vehicle(P('p51'), [(-131, 29.0), (-107, 34.0), (-71, 33.0)], L(14) - 0.15, L(15) + 0.9, kind='plane', h=120,
            z_ref=3.7, alt_z=6.0, props=[(0.5, 0.035, 0.17)], curve=0.08),
    Vehicle(P('b17'), [(-125, 44.0), (-100, 46.5), (-72, 43.5)], L(14) - 0.6, L(15) + 1.0, kind='plane', h=190,
            z_ref=3.7, alt_z=5.4, props=[(0.245, 0.19, 0.075), (0.385, 0.17, 0.075), (0.615, 0.17, 0.075),
                                         (0.755, 0.19, 0.075)], curve=0.05),
    # ocean: a battleship in the Atlantic (facing America) and a carrier in the Pacific
    Ship(P('battleship'), (-50, 29), L(15) - 0.4, L(16) + 0.5, h=175, z_ref=3.3, bow_angle=15.5, speed=20,
         stern=(0.02, 0.30), bow=(0.98, 0.72), flip=True, seed=1),
    Ship(P('carrier'), (-140, 22), L(15) - 0.3, L(16) + 0.5, h=165, z_ref=3.3, bow_angle=23.0, speed=20,
         stern=(0.01, 0.13), bow=(0.99, 0.80), seed=2),
    # the Cold War that would NOT happen
    Region(USSR, SOV, L(16) + 0.1, L(17) + 0.1, anim='flash', style='vintage'),
    Route([(-95, 42), (-20, 65), (45, 58)], w('Cold', 16), L(17), draw_dur=0.8, color='#ff3b30', width=7, dashed=True,
          head=False, curve=0.1),
    Big('X', w('Union', 16), L(17) + 0.1, size=520, glow='#ff2030', color='#ff3b30', rot=0, pos=('s', W / 2, H * 0.47)),
    # three-way Cold War
)
# flag characters (like the references) for the country-level beats
add(SB,
    CountryFace((20, 51), tB + 0.6, L(7) + 0.3, size=120, z_ref=3.95, color=GREY, exprs='smug', arms='hips', look=0.3),
    CountryFace((104, 32), w('Japan', 8) + 0.3, L(9) + 0.4, size=120, z_ref=3.35, color=RED_JP,
                exprs=[(0, 'smug'), (w('expand', 8), 'determined')], arms=[(0, 'rest'), (w('expand', 8), 'point')],
                look=-0.5),
    CountryFace((-99, 40), L(13) + 0.4, L(16), size=160, z_ref=3.7, color=TEAL,
                exprs=[(0, 'happy'), (L(15), 'smug')], arms=[(0, 'present'), (L(15), 'hips')]),
    FlagChar('it', (12.8, 41.0), w('Italy', 7) + 0.25, L(8) + 0.2, h=120, z_ref=4.15,
             exprs=[(0, 'happy'), (w('demand', 7), 'determined')], look=-0.3),
    FlagChar('de', (13, 52), L(10) - 0.1, L(13) - 0.1, h=130, z_ref=3.3, look=0.7,
             exprs=[(0, 'neutral'), (L(11), 'angry'), (L(12) + 0.4, 'suspicious')]),
    FlagChar('jp', (124, 37), L(10) + 0.1, L(13) - 0.1, h=130, z_ref=3.3, look=-0.7,
             exprs=[(0, 'neutral'), (L(11), 'angry'), (L(12) + 0.4, 'suspicious')]),
    FlagChar('us', ('s', 250, H * 0.36), w('America', 17), L(18), h=170, exprs='suspicious', look=0.6),
    FlagChar('de', ('s', W - 250, H * 0.36), w('Germany', 17), L(18), h=170, exprs='suspicious', look=-0.6),
    FlagChar('jp', ('s', W / 2, H * 0.60), w('Japan', 17), L(18), h=170, exprs='suspicious', look='track'),
)
Lyr.append(in_shot(Big('3-WAY COLD WAR', w('three-way', 17), L(18) - 0.1, size=104, glow='#ff2030', rot=-5,
                       pos=('s', W / 2, H * 0.20)), SB))


class Dim(Layer):
    """Somber darkening for the occupation/genocide lines (no cartoon gags there)."""
    z = 55

    def __init__(self, t0, t1, amount=0.55):
        super().__init__(t0, t1)
        self.amount = amount

    def draw(self, c, view, t):
        a = self.amount * min(clamp((t - self.t0) / 0.8), clamp((self.t1 - t) / 0.8))
        c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Color4f=rgba('#0b0b0d', a)))


class ScreenLine(Layer):
    """glowing red tension line between two screen points (3-way Cold War)"""
    z = 58

    def __init__(self, a, b, t0, t1, dur=0.5):
        super().__init__(t0, t1)
        self.a, self.b, self.dur = a, b, dur

    def draw(self, c, view, t):
        k = smooth((t - self.t0) / self.dur)
        al = clamp((self.t1 - t) / 0.3)
        (ax, ay), (bx, by) = self.a, self.b
        ex, ey = ax + (bx - ax) * k, ay + (by - ay) * k
        for wdt, col, aa, blur in ((22, '#ff2030', 0.45, 10), (7, '#ff5a4a', 1.0, 0)):
            p = skia.Paint(AntiAlias=True, Color4f=rgba(col, aa * al), Style=skia.Paint.kStroke_Style, StrokeWidth=wdt,
                           StrokeCap=skia.Paint.kRound_Cap)
            if blur:
                p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
            p.setPathEffect(skia.DashPathEffect.Make([26, 18], -t * 60))
            path = skia.Path(); path.moveTo(ax, ay); path.lineTo(ex, ey)
            c.drawPath(path, p)


P_US, P_DE, P_JP = (250, H * 0.36 - 85), (W - 250, H * 0.36 - 85), (W / 2, H * 0.60 - 85)
for (a_, b_, tt_) in ((P_US, P_DE, w('Germany', 17)), (P_DE, P_JP, w('Japan', 17) + 0.1), (P_JP, P_US, w('Japan', 17) + 0.4)):
    Lyr.append(in_shot(ScreenLine(a_, b_, tt_, L(18) + 0.2), SB))

Lyr.append(in_shot(Dim(L(18) - 0.2, L(20) + 0.4, 0.6), SB))
Lyr.append(in_shot(Region(GERMAN_SPHERE, [(L(18), GREY), (L(18) + 0.5, '#5a2a2a')], L(18) - 0.1, L(20) + 0.6,
                          anim='fade', dur=0.6, style='vintage', opacity=0.9, pulse=True), SB))
Lyr.append(in_shot(Label('millions', ('s', W / 2, H * 0.30), w('millions', 18), L(20), style='serif', size=110,
                         color='#f1ece4', alpha=0.92), SB))

caps = Captions.from_words(WORDS)
caps = [(a, b, t.replace('a lot.', 'a LOT.').replace(' lot.', ' LOT.') if t.rstrip('.').endswith('lot') else t)
        for (a, b, t) in caps]
Lyr.append(Captions(caps))
video = Video(DUR, shots, Lyr)

SFX = []          # no sound effects: voice + very quiet music only

if __name__ == '__main__':
    if sys.argv[1:2] == ['frames']:
        print(int(DUR * FPS))
    elif sys.argv[1:2] == ['mix']:
        print(audio.mix(D, SFX, DUR, music_db=-31, mute=[(L(18), L(20) - 0.3)],
                        beds=[(L(18) - 0.6, L(20) + 0.2, 'drone', -22)]))
    else:
        main(video)
