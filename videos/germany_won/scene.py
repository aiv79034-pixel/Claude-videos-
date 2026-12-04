"""What if Germany actually won World War Two?  -- "What if" series style (v17/v18):
satellite map + pastel story-country highlights (named -> stays), flag badges, 3D globe for world beats,
zoom-blur map<->globe transitions, fast blurred pans, slow push-ins.
python3 videos/germany_won/scene.py stills t1,t2 [dir] | render out.mp4 [f0 f1] | prefetch | frames | mix
"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from engine.render import *
from engine.layers import *
from engine.flags import FlagBadge
from engine.globe import GlobeCam, GlobeShot, GlobeRegion, GlobeView
from engine import geo, audio

D = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(D, '..', '..', 'assets')
T = json.load(open(os.path.join(D, 'timing.json')))
WORDS = [tuple(x) for x in T['words']]
LN = [l[0] for l in T['lines']]
LE = [l[1] for l in T['lines']]
DUR = round(LE[-1] + 1.2, 2)


def L(i):
    return LN[i]


def w(word, line=None, n=0):
    lo, hi = (LN[line] - 0.05, LE[line] + 0.05) if line is not None else (-1, 1e9)
    k = 0
    for (a, b, x) in WORDS:
        if lo <= a <= hi and x.strip('.,?!$').lower() == word.lower():
            if k == n:
                return a
            k += 1
    raise KeyError(word)


P = lambda n: os.path.join(A, 'props', n + '.png')
C = geo.country

DE, IT, JP, US, SU, UK = '#6f7fa0', '#3e8f70', '#c8655a', '#5a7ab8', '#c9a22c', '#c98a2a'
GERMAN_SPHERE = ['Germany', 'France', 'Belgium', 'Netherlands', 'Luxembourg', 'Denmark', 'Norway', 'Poland', 'Czechia',
                 'Austria', 'Slovakia', 'Hungary', 'Lithuania', 'Latvia', 'Estonia', 'Belarus', 'Ukraine', 'Slovenia',
                 'Croatia', 'Serbia', 'Bosnia and Herz.', 'Romania', 'Bulgaria', 'Moldova']
ITALIAN = ['Italy', 'Albania', 'Greece', 'Montenegro', 'Libya', 'Tunisia', 'Egypt', 'Kosovo']
JAPAN = ['Japan', 'South Korea', 'North Korea', 'China', 'Taiwan', 'Mongolia', 'Vietnam', 'Laos', 'Cambodia',
         'Thailand', 'Myanmar', 'Malaysia', 'Indonesia', 'Philippines']
USSR = ['Russia', 'Ukraine', 'Belarus', 'Lithuania', 'Latvia', 'Estonia', 'Moldova', 'Georgia', 'Armenia', 'Azerbaijan',
        'Kazakhstan', 'Uzbekistan', 'Turkmenistan', 'Kyrgyzstan', 'Tajikistan']

# ------------------------------------------------------------------ timeline of shots
tA1 = L(5) - 0.25            # map -> globe (America)
tB1 = L(6) - 0.15            # globe -> map (Germany dominates)
tC1 = L(9) - 0.2             # map -> globe (here's where it gets interesting)
tD1 = L(13) - 0.15           # globe -> map (America economy)
tE1 = L(16) - 0.2            # map -> globe (Cold War ... to the end)

# when each story country gets highlighted (and then stays)
HL = [('de', ['Germany'], DE, w('Germany', 0) + 0.05, 'fade', (10.4, 51.2)),
      ('uk', ['United Kingdom'], UK, w('Britain', 3) - 0.05, 'fade', (-1.5, 52.8)),
      ('su', USSR, SU, w('Soviet', 4) - 0.05, 'wipe', (37.6, 55.7)),
      ('us', ['United States of America'], US, w('America', 5), 'fade', (-98, 39)),
      ('desphere', GERMAN_SPHERE, DE, w('dominate', 6), 'wipe', (13.4, 52.5)),
      ('it', ITALIAN, IT, w('Italy', 7) + 0.05, 'wipe', (12.5, 41.9)),
      ('jp', JAPAN, JP, w('Japan', 8) + 0.1, 'wipe', (139.7, 35.7))]

camA = Camera([
    dict(t=0, lon=10.4, lat=50.4, z=6.25),
    dict(t=L(1) - 0.1, lon=8, lat=50.0, z=5.3, ease='glide', dur=1.1),            # Europe
    dict(t=L(3) - 0.05, lon=1.5, lat=53.0, z=5.9, ease='whip', dur=0.5),          # Britain
    dict(t=L(4) - 0.05, lon=45, lat=55, z=4.1, ease='whip', dur=0.6),             # USSR
    dict(t=tA1 - 0.35, lon=30, lat=50, z=3.5, ease='whip', dur=0.35),             # zoom out (to globe)
], drift=0.05)
camA.shake(w('lot', 2), 0.3, 14)

gcamB = GlobeCam([
    dict(t=tA1, lon=20, lat=40, R=430),
    dict(t=tA1 + 0.05, lon=-45, lat=38, R=520, ease='glide', dur=1.4),          # spin to America
    dict(t=tB1 - 0.45, lon=12, lat=48, R=1350, ease='whip', dur=0.45),         # dive toward Europe
], spin=1.5)

camC = Camera([
    dict(t=tB1, lon=14, lat=50, z=5.0),
    dict(t=L(7) - 0.05, lon=15, lat=40, z=5.4, ease='glide', dur=0.9),            # Mediterranean
    dict(t=L(8) - 0.05, lon=118, lat=30, z=4.1, ease='fly', dur=1.3),             # Asia (fast blurred pan)
    dict(t=tC1 - 0.35, lon=100, lat=35, z=3.4, ease='whip', dur=0.35),            # zoom out (to globe)
], drift=0.05)

gcamD = GlobeCam([
    dict(t=tC1, lon=100, lat=35, R=430),
    dict(t=tC1 + 0.05, lon=70, lat=35, R=520, ease='glide', dur=1.2),
    dict(t=L(11), lon=60, lat=45, R=500, ease='glide', dur=1.4),                  # the countries they hated
    dict(t=L(12), lon=75, lat=35, R=560, ease='glide', dur=1.2),
    dict(t=tD1 - 0.45, lon=-95, lat=38, R=1350, ease='whip', dur=0.45),          # dive toward America
], spin=1.5)

camE = Camera([
    dict(t=tD1, lon=-97, lat=38.5, z=5.0),
    dict(t=L(15) - 0.05, lon=-97, lat=33, z=4.45, ease='glide', dur=1.0),         # oceans
    dict(t=tE1 - 0.35, lon=-80, lat=38, z=3.6, ease='whip', dur=0.35),
], drift=0.04)

gcamF = GlobeCam([
    dict(t=tE1, lon=-40, lat=40, R=430),
    dict(t=tE1 + 0.05, lon=-30, lat=42, R=520, ease='glide', dur=1.2),           # US vs USSR
    dict(t=L(17), lon=10, lat=30, R=520, ease='glide', dur=1.2),                  # three-way
    dict(t=L(18), lon=22, lat=48, R=640, ease='glide', dur=2.0),                  # occupation (slow push)
    dict(t=L(20), lon=30, lat=30, R=400, ease='glide', dur=3.0),                  # pull back to the end
], spin=1.8)

S_A = Shot(0, tA1, camA, 'sat')
S_B = GlobeShot(tA1, tB1, gcamB, intro='zoomblur', intro_dur=0.35)
S_C = Shot(tB1, tC1, camC, 'sat', intro='zoomblur', intro_dur=0.35)
S_D = GlobeShot(tC1, tD1, gcamD, intro='zoomblur', intro_dur=0.35)
S_E = Shot(tD1, tE1, camE, 'sat', intro='zoomblur', intro_dur=0.35)
S_F = GlobeShot(tE1, DUR, gcamF, intro='zoomblur', intro_dur=0.35)
shots = [S_A, S_B, S_C, S_D, S_E, S_F]
MAPS, GLOBES = (S_A, S_C, S_E), (S_B, S_D, S_F)


def only(layer, shots_):
    layer.shot_ok = lambda shot, ss=shots_: shot in ss
    return layer


Lyr = []

# ------------------------------------------------------------------ story highlights (persist once named)
for key, names, col, t0, anim, origin in HL:
    first = True
    for n in names:
        try:
            g = C(n)
        except KeyError:
            continue
        Lyr.append(only(Region(g, col, t0, anim=anim, dur=0.5 if anim == 'fade' else 1.0, origin=origin,
                               style='pastel'), MAPS))
    Lyr.append(only(GlobeRegion(names, t0, color=col, opacity=0.82, dur=0.4), GLOBES))

# ------------------------------------------------------------------ flag characters + dialogue
B = FlagBadge
Lyr += [
    # 0-2  Germany + neighbours
    only(B('de', (10.4, 51.0), w('Germany', 0) + 0.15, L(3) - 0.1, w=210, z_ref=6.25, legs=True,
           exprs=[(0, 'smug'), (w('different', 1), 'happy'), (w('lot', 2), 'smug')], look=0.3), MAPS),
    only(B('fr', (5.0, 47.3), w('won', 0), L(1) + 0.6, w=140, z_ref=6.25, exprs='worried', look=0.5), MAPS),
    only(B('pl', (19.3, 52.1), w('won', 0) + 0.15, L(1) + 0.6, w=150, z_ref=6.25, exprs='suspicious', look=-0.6), MAPS),
    # 3  Britain surrenders (Germany watching)
    only(B('gb', (-1.7, 52.8), L(3) + 0.15, L(4) - 0.05, w=180, z_ref=5.9, arms=True,
           exprs=[(0, 'worried'), (w('surrenders', 3), 'sad')], look=0.4), MAPS),
    only(Speech('Fine. We give up.', (-1.7, 54.7), w('surrenders', 3), L(4) - 0.1, size=40), MAPS),
    only(B('de', (9.5, 51.3), L(3) + 0.3, L(4) - 0.05, w=150, z_ref=5.9, exprs='smug', look=-0.8), MAPS),
    # 4  USSR collapses
    only(B('su', (55, 58), L(4) + 0.15, tA1, w=200, z_ref=4.1, arms=True,
           exprs=[(0, 'worried'), (w('collapses', 4), 'shock')], shake=(w('collapses', 4), w('collapses', 4) + 0.6)), MAPS),
    only(B('de', (13.0, 51.0), L(4) + 0.3, tA1, w=130, z_ref=4.1, exprs='smug', look=0.8), MAPS),
    # 5  America: not our problem (globe)
    only(B('us', (-98, 39), w('America', 5) + 0.1, tB1, w=150, exprs=[(0, 'neutral'), (w('problem', 5) - 0.4, 'bored')],
           look=0.6), GLOBES),
    only(Speech('Not our problem.', (-98, 50), w('problem', 5) - 0.3, tB1 - 0.3, size=40), GLOBES),
    # 6  Germany dominates
    only(B('de', (13, 51.0), tB1 + 0.25, L(7) + 0.3, w=220, z_ref=5.0, legs=True, exprs='smug', look=0.2), MAPS),
    only(B('fr', (2.0, 46.4), w('dominate', 6) + 0.4, L(7) - 0.1, w=130, z_ref=5.0, exprs='sad', look=0.6), MAPS),
    only(B('pl', (21.0, 52.0), w('dominate', 6) + 0.55, L(7) - 0.1, w=130, z_ref=5.0, exprs='shock', look=-0.4), MAPS),
    # 7  Italy
    only(B('it', (12.6, 42.6), w('Italy', 7) + 0.2, L(8) - 0.1, w=180, z_ref=5.4, legs=True,
           exprs=[(0, 'neutral'), (w('demand', 7), 'happy')], look=0.4), MAPS),
    only(Speech('Mine too?', (12.6, 44.6), w('Mediterranean', 7) - 0.2, L(8) - 0.15, size=40), MAPS),
    # 8  Japan
    only(B('jp', (138.5, 36.5), w('Japan', 8) + 0.25, tC1, w=190, z_ref=4.1, legs=True,
           exprs=[(0, 'neutral'), (w('expand', 8), 'smug')], look=-0.6), MAPS),
    # 9-12  not exactly best friends (globe)
    only(B('de', (20, 51), L(10) - 0.1, tD1, w=130, look=0.8,
           exprs=[(0, 'neutral'), (w('friends', 10), 'suspicious'), (L(11), 'angry'), (w('friendship', 12), 'suspicious')]),
         GLOBES),
    only(B('jp', (112, 34), L(10) + 0.1, tD1, w=130, look=-0.8,
           exprs=[(0, 'neutral'), (w('friends', 10), 'suspicious'), (L(11), 'angry'), (w('friendship', 12), 'suspicious')]),
         GLOBES),
    only(Speech('Friends?', (20, 61), w('best', 10), L(11) - 0.1, size=40), GLOBES),
    only(Speech('...sure.', (112, 44), w('friends', 10) + 0.3, L(11) - 0.1, size=40), GLOBES),
    # 13-15  America: economy, military, ocean
    only(B('us', (-98, 39.5), tD1 + 0.25, tE1, w=200, z_ref=5.0, legs=True,
           exprs=[(0, 'happy'), (w('military', 14), 'smug')], look=0.3), MAPS),
    only(Label('$$$', (-98, 46.5), w('economy', 13), L(14), style='hand', size=96, color='#ffd84a', z_ref=5.0, rot=-6),
         MAPS),
    # 16  US vs USSR (globe)
    only(B('us', (-98, 39), L(16) + 0.1, L(17) - 0.05, w=140, exprs='suspicious', look=0.8), GLOBES),
    only(B('su', (40, 55), w('Soviet', 16), L(17) - 0.05, w=140, exprs='suspicious', look=-0.8), GLOBES),
    # 17  three-way Cold War: flags around the globe
    only(B('us', ('s', W * 0.22, H * 0.20), w('America', 17), L(18) - 0.1, w=190, exprs='angry', look=0.8), GLOBES),
    only(B('de', ('s', W * 0.78, H * 0.20), w('Germany', 17), L(18) - 0.1, w=190, exprs='angry', look=-0.8), GLOBES),
    only(B('jp', ('s', W * 0.50, H * 0.69), w('Japan', 17), L(18) - 0.1, w=190, exprs='angry', look='track'), GLOBES),
]

# military + ocean (2.5D vehicles over the US map)
Lyr += [
    only(Vehicle(P('p51'), [(-125, 31.5), (-100, 36.5), (-70, 35.5)], L(14) - 0.35, L(15) + 0.9, kind='plane', h=120,
                 z_ref=5.0, alt_z=7.0, props=[(0.5, 0.035, 0.17)], curve=0.08), MAPS),
    only(Vehicle(P('p51'), [(-127, 34.5), (-102, 39.5), (-72, 38.5)], L(14) - 0.25, L(15) + 0.9, kind='plane', h=120,
                 z_ref=5.0, alt_z=7.0, props=[(0.5, 0.035, 0.17)], curve=0.08), MAPS),
    only(Vehicle(P('b17'), [(-122, 44.0), (-98, 46.5), (-70, 43.5)], L(14) - 0.6, L(15) + 1.0, kind='plane', h=190,
                 z_ref=5.0, alt_z=6.5, props=[(0.245, 0.19, 0.075), (0.385, 0.17, 0.075), (0.615, 0.17, 0.075),
                                              (0.755, 0.19, 0.075)], curve=0.05), MAPS),
    only(Ship(P('battleship'), (-74, 29.5), L(15) - 0.3, tE1, h=150, z_ref=4.45, bow_angle=15.5, speed=20,
              stern=(0.02, 0.30), bow=(0.98, 0.72), flip=True, seed=1), MAPS),
    only(Ship(P('carrier'), (-128, 27), L(15) - 0.2, tE1, h=145, z_ref=4.45, bow_angle=23.0, speed=20,
              stern=(0.01, 0.13), bow=(0.99, 0.80), seed=2), MAPS),
]


class Dim(Layer):
    """Somber darkening for the occupation/genocide lines (no cartoon gags there)."""
    z = 55

    def __init__(self, t0, t1, amount=0.55):
        super().__init__(t0, t1)
        self.amount = amount

    def draw(self, c, view, t):
        a = self.amount * min(clamp((t - self.t0) / 0.8), clamp((self.t1 - t) / 0.8))
        c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Color4f=rgba('#0b0b0d', a)))


Lyr.append(only(Dim(L(18) - 0.2, L(20) + 0.4, 0.5), GLOBES))

caps = Captions.from_words(WORDS)
caps = [(a, b, t.replace('a lot.', 'a LOT.')) for (a, b, t) in caps]
Lyr.append(Captions(caps, y=0.80))
video = Video(DUR, shots, Lyr, grain=0.012)

# gentle sound effects (Mixkit): pops when flag characters appear, a few accents; NO transition sounds
SFX = []
for l in Lyr:
    if isinstance(l, FlagBadge) and l.t0 > 0.2:
        SFX.append((l.t0 + 0.02, 'bubble', -3))
SFX += [(w('lot', 2), 'impact', -2), (w('surrenders', 3) + 0.1, 'trombone', -6),
        (w('collapses', 4), 'impact', -4), (w('economy', 13), 'pencil', -2),
        (w('Mediterranean', 7) - 0.2, 'boing', -6), (w('interesting', 9), 'ding', -8),
        (L(14) - 0.6, 'plane', -6), (L(15) - 0.2, 'waves', -6)]
# de-duplicate pops that land within 0.12 s of each other
SFX.sort()
_ded = []
for e in SFX:
    if _ded and e[1] == 'bubble' and _ded[-1][1] == 'bubble' and e[0] - _ded[-1][0] < 0.12:
        continue
    _ded.append(e)
SFX = _ded

if __name__ == '__main__':
    if sys.argv[1:2] == ['frames']:
        print(int(DUR * FPS))
    elif sys.argv[1:2] == ['mix']:
        print(audio.mix(D, SFX, DUR, music_db=-21, sfx_db=-20, mute=[(L(18), L(20) - 0.3)],
                        beds=[(L(18) - 0.6, L(20) + 0.2, 'drone', -22)]))
    else:
        main(video)
