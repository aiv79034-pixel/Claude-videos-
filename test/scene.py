"""Test video: 1946 Greenland offer (style test of the engine).
python3 test/scene.py stills 1,3,... | render out.mp4 [f0 f1] | prefetch | mix
"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from engine.render import *
from engine.layers import *
from engine.dolls import Doll
from engine.clouds import CloudField, CloudFrame, CloudWipe
from engine import geo, audio

D = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(D, '..', 'assets')
T = json.load(open(os.path.join(D, 'timing.json')))
WORDS = [tuple(w) for w in T['words']]
LINES = [l[0] for l in T['lines']]


def w(word, n=0):
    """start time of the n-th occurrence of a word (case-insensitive, punctuation ignored)"""
    k = 0
    for (a, b, x) in WORDS:
        if x.strip('.,?!$').lower() == word.lower():
            if k == n:
                return a
            k += 1
    raise KeyError(word)


doll = lambda n: os.path.join(A, 'dolls', n + '.png')
DUR = round(WORDS[-1][1] + 0.9, 2)

USA = geo.country('United States of America')
GRL = geo.country('Greenland')
DNK = geo.country('Denmark')

# ------------------------------------------------------------------ shots
t_whip1 = w('biggest')
t_b = w('Washington') - 0.15                      # -> vintage map
t_c = w('So') - 0.05                               # -> airbase scene
t_d = w('And') - 0.1                              # -> satellite Greenland

camA = Camera([
    dict(t=0, lon=-55, lat=52, z=3.15),
    dict(t=w('America') - 0.1, lon=-90, lat=45, z=3.25, ease='glide', dur=0.8),
    dict(t=t_whip1, lon=-42, lat=71, z=3.45, ease='whip', dur=0.6),
    dict(t=w('offer') - 0.2, lon=-42, lat=69, z=3.3, ease='glide', dur=0.7),
    dict(t=t_b - 0.7, lon=-38, lat=66, z=3.9, ease='glide', dur=0.9),     # push down into the clouds
])
camA.shake(w('100') if any(x[2].startswith('$') for x in WORDS) else LINES[2] + 1, 0.35, 16)

camB = Camera([
    dict(t=t_b, lon=-74, lat=42, z=3.3),
    dict(t=w('sent'), lon=-25, lat=52, z=3.05, ease='fly', dur=1.25),
    dict(t=w('Denmark'), lon=10.5, lat=56, z=4.4, ease='glide', dur=1.0),
    dict(t=w("Denmark's") - 0.1, lon=11.0, lat=54.0, z=5.6, ease='glide', dur=0.8),
    dict(t=t_c - 0.45, lon=10.5, lat=55.6, z=7.2, ease='whip', dur=0.45),     # zoom-blur dive
], drift=0.05)
camB.shake(w('No'), 0.4, 22)

camD = Camera([
    dict(t=t_d, lon=-64, lat=75.5, z=5.4),
    dict(t=t_d + 0.05, lon=-58, lat=74, z=4.4, ease='glide', dur=1.5),
], drift=0.03)

shots = [
    Shot(0, t_b, camA, 'sat'),
    Shot(t_b, t_c, camB, 'vintage'),
    SceneShot(t_c, t_d, os.path.join(A, 'scenes', 'airbase.png'), push=0.05, intro='zoomblur', intro_dur=0.3),
    Shot(t_d, DUR, camD, 'sat', intro='zoomblur', intro_dur=0.3),
]


def in_shot(layer, s):
    layer.shot_ok = lambda shot, s=s: shot is s
    return layer

A_, B_, C_, D_ = shots
L = []
add = lambda s, *ls: [L.append(in_shot(l, s)) for l in ls]

# ---- A: 1946, America, Greenland, the offer
add(A_,
    Region(USA, '#c0392b', w('America'), t_b, anim='flash', style='sat'),
    Doll(doll('us_diplomat'), (-98, 37.5), w('America') + 0.1, w('offer') - 0.2, h=230, z_ref=3.25, exprs='happy', arms='wave'),
    Region(GRL, '#dd5a5b', w('island') - 0.05, t_b, anim='flash', style='sat'),
    Circle((-41, 73), 270, 360, w('Earth') - 0.1, w('island', 1) + 0.6, color='#ffffff', width=7, z_ref=3.45, rot=-8),
    Label('Greenland', (-41, 79.5), w('Greenland'), t_b, style='plate', size=50),
    Doll(doll('inuit'), (-49, 70), w('Greenland') - 0.25, t_b, h=250, z_ref=3.3,
         exprs=[(0, 'surprised'), (w('100'), 'shock')], arms=[(0, 'rest'), (w('100'), 'shock')]),
    Doll(doll('us_diplomat'), (-31, 69), w('offer') - 0.1, t_b, h=250, z_ref=3.3,
         exprs=[(0, 'smug')], arms=[(0, 'present')], talk=[(w('offer'), w('gold') + 0.3)]),
    Label('in GOLD', ('s', W / 2 + 60, H * 0.60), w('gold') - 0.05, t_b, style='hand', size=110, color='#ffd84a', rot=-6),
    Scribble(('s', W / 2 + 60, H * 0.60 + 28), 360, w('gold') + 0.25, t_b, color='#ffd84a'),
)
L.append(Year('1946', w('1946') if any(x[2].startswith('1946') for x in WORDS) else 0.5, w('America') - 0.05))
L.append(in_shot(Big('$100,000,000', w('100'), w('gold') - 0.1, size=118, glow='#e8b42a', rot=-5, pos=('s', W / 2, H * 0.22)), A_))

# ---- B: vintage map, the secret letter to Denmark, "No."
route = Route([(-77, 38.9), (-40, 52), (12.5, 55.7)], w('sent'), t_c, draw_dur=1.3, color='#1d1a18', width=5, curve=0.12)
add(B_,
    Region(USA, '#14a39a', t_b, t_c, anim='fade', dur=0.01, style='vintage'),
    Label('USA', (-98, 40), t_b, t_c, style='serif', size=56, z_ref=3.3),
    route,
    Region(DNK, '#c0262c', w('Denmark') + 0.1, t_c, anim='flash', style='vintage'),
    Label('Denmark', (8.6, 56.9), w('Denmark') + 0.35, t_c, style='ink', size=70, rot=-8),
    Label('TOP SECRET', ('s', W / 2 + 60, H * 0.31), w('total'), w("Denmark's") - 0.1, style='hand', size=104,
          color='#ff4a3d', rot=-9),
    Doll(doll('danish_official'), ('s', 790, 1330), w("Denmark's") - 0.15, t_c, h=520,
         exprs=[(0, 'suspicious'), (w('No') - 0.1, 'furious')], arms=[(0, 'hips'), (w('No') - 0.1, 'cross')],
         talk=[(w('No'), w('No') + 0.35)], fly_out=(t_c - 0.45, t_c)),
    Doll(doll('us_diplomat'), ('s', 290, 1345), w('answer') - 0.1, t_c, h=540,
         exprs=[(0, 'happy'), (w('No') + 0.1, 'shock')], arms=[(0, 'present'), (w('No') + 0.1, 'shock')],
         fly_out=(t_c - 0.45, t_c)),
    Big('NO.', w('No'), t_c, size=230, glow='#ff2030', rot=-6, pos=('s', W / 2, H * 0.20)),
)
# a little letter travelling along the route
L.append(in_shot(Icon(os.path.join(A, 'props', 'letter.png'), (-77, 38.9), w('sent'), w('Denmark') + 0.4, h=70,
                      path=(route, 0, 1, w('sent'), w('sent') + 1.3), bob=2), B_))

# ---- C: the air base scene
add(C_,
    Doll(doll('airman'), ('s', 320, 1460), t_c + 0.15, t_d, h=600, exprs=[(0, 'determined'), (w('instead') - 0.2, 'smug')],
         arms=[(0, 'hips'), (w('instead') - 0.2, 'present')], enter='slide', slide_from=(-500, 0)),
    Doll(doll('us_diplomat'), ('s', 770, 1470), t_c + 0.35, t_d, h=600, exprs=[(0, 'smug')], arms=[(0, 'wave')],
         enter='slide', slide_from=(500, 0)),
    Speech('Quietly...', ('s', 320, 800), w('quietly'), w('built') + 0.2, size=46),
    Label('Thule Air Base', ('s', W / 2, H * 0.20), w('airbase') if any(x[2] == 'airbase' for x in WORDS) else w('air'), t_d,
          style='hand', size=110, color='#ffffff', rot=-4, shadow=(3, 5, 6, 0.85)),
)

# ---- D: still there today
add(D_,
    Region(GRL, '#dd5a5b', t_d, DUR, anim='fade', dur=0.01, style='sat', opacity=0.55),
    Icon(os.path.join(A, 'props', 'pin.png'), (-68.7, 76.5), t_d + 0.2, DUR, h=90, bob=3),
    Label('Pituffik Space Base', (-68.7, 75.3), w('still'), DUR, style='plate', size=40),
    Doll(doll('airman'), (-52, 71.0), w('still') - 0.2, DUR, h=330, exprs='happy', arms='wave'),
    Label('still there!', ('s', W / 2, H * 0.22), w('today'), DUR, style='hand', size=96, color='#ffd84a', rot=-5),
)

# ---- 2.5D clouds and cloud transitions
L.append(in_shot(CloudField((-120, 0, 20, 75), 0, t_b, n=26, size=7, alt_z=(4.1, 5.2), kind='white', seed=2,
                            opacity=0.9, fade=0.01), A_))
L.append(in_shot(CloudField((-55, -25, 60, 78), 0, t_b, n=10, size=9, alt_z=(4.0, 4.6), kind='white', seed=7,
                            opacity=0.95, fade=0.01), A_))
L.append(CloudWipe(t_b, dur=1.0, kind='white', seed=4))
L.append(CloudFrame(w('sent') - 0.1, w('secret') + 0.35, kind='storm', roll=0.55))
L.append(in_shot(CloudField((-75, -55, 70, 80), t_d, DUR, n=9, size=5, alt_z=(5.6, 6.2), kind='white', seed=9,
                            opacity=0.95, fade=0.01, shadows=False), D_))
L.append(Captions(Captions.from_words(WORDS)))
video = Video(DUR, shots, L)

SFX = [(w('1946') if any(x[2].startswith('1946') for x in WORDS) else 0.5, 'ding'), (w('America'), 'pop'),
       (t_whip1, 'whoosh'), (w('island'), 'pop'), (w('Greenland'), 'pop'), (w('100'), 'slam'), (w('gold'), 'swish'),
       (t_b - 0.45, 'whoosh'), (t_b + 0.1, 'swish'), (w('sent'), 'whoosh'), (w('Denmark'), 'pop'), (w('total'), 'swish'),
       (w("Denmark's") - 0.15, 'pop'), (w('No'), 'slam'), (t_c - 0.45, 'whoosh'), (t_c + 0.15, 'swish'),
       (t_d - 0.1, 'whoosh'), (t_d + 0.2, 'pop'), (w('today'), 'swish')]

if __name__ == '__main__':
    if sys.argv[1:2] == ['frames']:
        print(int(DUR * FPS))
    elif sys.argv[1:2] == ['mix']:
        print(audio.mix(D, SFX, DUR))
    else:
        main(video)
