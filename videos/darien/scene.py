"""The Pan-American Highway's missing piece: the Darien Gap   (style v2: one continuous tilted-plane camera)
python3 videos/darien/scene.py stills t1,t2 [dir] | render out.mp4 [f0 f1] | prefetch | frames | mix
"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from engine.render import *
from engine.layers import *
from engine.dolls import Doll
from engine.flags import FlagBadge
from engine.fx2 import (GlowZone, GlowRoute, PopIcon, Stamp, Odometer, BobGlyph, BlobWipe, Ring, Captions2, Rain, Walkers)
from engine import geo, audio

D = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(D, '..', '..', 'assets')
T = json.load(open(os.path.join(D, 'timing.json')))
WORDS = [tuple(x) for x in T['words']]
LN = [l[0] for l in T['lines']]
LE = [l[1] for l in T['lines']]
DUR = round(LE[-1] + 0.6, 2)
C = geo.country
P = lambda n: os.path.join(A, 'props', n + '.png')
DL = lambda n: os.path.join(A, 'dolls', n + '.png')


def L(i):
    return LN[i]


def w(word, line, n=0, default=None):
    lo, hi = LN[line] - 0.05, LE[line] + 0.05
    k = 0
    for (a, b, x) in WORDS:
        if lo <= a <= hi and x.strip('.,?!$\'"').lower().startswith(word.lower()):
            if k == n:
                return a
            k += 1
    if default is not None:
        return LN[line] + default * (LE[line] - LN[line])
    raise KeyError((word, line))


# ------------------------------------------------------------------ geography
NORTH = [(-148.4, 70.25), (-147.7, 64.8), (-141.0, 62.6), (-135.1, 60.7), (-128.7, 59.0), (-122.7, 58.8),
         (-120.2, 55.8), (-114.1, 51.0), (-111.9, 46.6), (-105.0, 39.7), (-106.5, 31.8), (-102.5, 27.0),
         (-99.1, 19.4), (-96.7, 17.1), (-93.1, 16.75), (-90.5, 14.6), (-89.2, 13.7), (-86.3, 12.1), (-84.1, 9.93),
         (-82.4, 8.45), (-79.5, 8.98), (-77.69, 8.16)]
SOUTH = [(-76.68, 7.67), (-75.57, 6.25), (-76.5, 3.45), (-77.3, 1.2), (-78.5, -0.2), (-79.9, -2.2), (-80.6, -5.2),
         (-79.0, -8.1), (-77.04, -12.05), (-74.0, -15.6), (-70.3, -18.5), (-70.4, -23.6), (-70.65, -33.45),
         (-68.8, -32.9), (-64.2, -33.1), (-58.4, -34.6), (-62.3, -38.7), (-65.0, -42.8), (-67.5, -45.9),
         (-69.2, -51.6), (-68.3, -54.8)]
GAP = [(-77.69, 8.16), (-77.3, 7.95), (-76.98, 7.8), (-76.68, 7.67)]
YAVIZA, TURBO = (-77.69, 8.16), (-76.68, 7.67)
DARIEN_PTS = [(-78.25, 8.45), (-77.65, 8.95), (-77.2, 8.65), (-76.75, 8.05), (-76.55, 7.45), (-76.95, 7.15),
              (-77.55, 7.35), (-78.1, 7.85)]
COLON, CARTAGENA = (-79.9, 9.36), (-75.5, 10.4)
SEA_ROUTE = [COLON, (-78.5, 10.2), (-76.8, 10.6), CARTAGENA]
SOUTH_AM = ['Colombia', 'Venezuela', 'Ecuador', 'Peru', 'Bolivia', 'Brazil', 'Paraguay', 'Uruguay', 'Argentina', 'Chile',
            'Guyana', 'Suriname']

# ------------------------------------------------------------------ times
t4 = L(4) - 0.15                 # B-roll: where's the road?
t5 = L(5) - 0.1                  # back to the map at the gap
t7 = L(7) - 0.05                 # blob wipe -> parchment 1970s
t9 = L(9) - 0.05                 # blob wipe -> satellite (disease)
t12 = L(12) - 0.1                # B-roll: expedition
t14 = L(14) - 0.1                # back to the map: people on foot
ZB = dict(intro='zoomblur', intro_dur=0.3)
yrs = w('1970s', 7, default=0.1)

# ------------------------------------------------------------------ shots (map shots continue each other's framing)
S_A = Shot(0, t4, Camera([
    dict(t=0, lon=-146, lat=65, z=4.7, pitch=36, roll=-6),
    dict(t=0.02, lon=-118, lat=50, z=3.8, pitch=30, roll=-3, ease='glide', dur=1.6),
    dict(t=1.55, lon=-98, lat=24, z=3.6, pitch=26, roll=0, ease='glide', dur=1.4),
    dict(t=2.9, lon=-68, lat=-20, z=3.4, pitch=24, roll=2, ease='glide', dur=1.4),
    dict(t=L(1) - 0.05, lon=-80, lat=6, z=3.45, pitch=12, roll=0, ease='glide', dur=1.4),
    dict(t=L(2) + 1.2, lon=-82, lat=4, z=3.5, pitch=16, roll=-2, ease='glide', dur=3.5),
    dict(t=L(3) - 0.05, lon=-77.6, lat=8.2, z=7.0, pitch=30, roll=2, ease='glide', dur=1.6)], drift=0.0), 'ref',
    intro='cut')
S_B = SceneShot(t4, t5, os.path.join(A, 'scenes', 'darien_jungle.png'), push=0.06, **ZB)
S_C = Shot(t5, t7, Camera([
    dict(t=t5, lon=-77.2, lat=7.95, z=8.9, pitch=36, roll=-5),
    dict(t=t5 + 0.02, lon=-77.15, lat=7.95, z=8.4, pitch=30, roll=-2, ease='glide', dur=1.4),
    dict(t=L(6) - 0.05, lon=-77.2, lat=8.0, z=8.75, pitch=44, roll=4, ease='glide', dur=2.6)], drift=0.0), 'ref', **ZB)
S_D = Shot(t7, t9, Camera([
    dict(t=t7, lon=-80, lat=10, z=5.6, pitch=24, roll=-3),
    dict(t=t7 + 0.02, lon=-78.6, lat=8.8, z=6.0, pitch=20, roll=0, ease='glide', dur=2.2),
    dict(t=L(8) - 0.05, lon=-77.4, lat=8.1, z=6.8, pitch=14, roll=2, ease='glide', dur=1.4)], drift=0.0), 'vintage',
    intro='cut')
S_E = Shot(t9, t12, Camera([
    dict(t=t9, lon=-77, lat=8, z=6.0, pitch=24, roll=2),
    dict(t=t9 + 0.02, lon=-80, lat=6, z=3.45, pitch=12, roll=-2, ease='glide', dur=1.8),
    dict(t=L(10) - 0.05, lon=-77.2, lat=7.95, z=8.3, pitch=38, roll=3, ease='glide', dur=1.6),
    dict(t=L(11) - 0.05, lon=-77.8, lat=9.4, z=6.25, pitch=24, roll=-2, ease='glide', dur=1.4)], drift=0.0), 'ref',
    intro='cut')
S_F = SceneShot(t12, t14, os.path.join(A, 'scenes', 'darien_jungle.png'), push=0.07, **ZB)
S_G = Shot(t14, DUR, Camera([
    dict(t=t14, lon=-77.2, lat=7.95, z=8.6, pitch=34, roll=-4),
    dict(t=t14 + 0.02, lon=-77.15, lat=7.9, z=8.2, pitch=30, roll=-1, ease='glide', dur=1.8),
    dict(t=L(15) - 0.05, lon=-80, lat=5, z=3.45, pitch=14, roll=-2, ease='glide', dur=2.4)], drift=0.0), 'ref', **ZB)
shots = [S_A, S_B, S_C, S_D, S_E, S_F, S_G]
MAPS = [S_A, S_C, S_E, S_G]


def only(layer, *ss):
    layer.shot_ok = lambda shot, ss=ss: shot in ss
    return layer


def pencil(text, pos, t0, t1, size=64, color='#ffffff', z_ref=None, **kw):
    return Label(text, pos, t0, t1, style='pencil', size=size, color=color, z_ref=z_ref, **kw)


Lyr = []
# --- the highway (drawn once, then persistent on every satellite shot)
draw_t0, draw_dur = 0.05, 4.2
north = GlowRoute(NORTH, draw_t0, DUR, dur=draw_dur * 0.45, width=9)
south = GlowRoute(SOUTH, draw_t0 + draw_dur * 0.5, DUR, dur=draw_dur * 0.5, width=9)
Lyr += [only(north, *MAPS), only(south, *MAPS),
        only(GlowRoute(GAP, L(1) + 0.4, DUR, dur=0.5, color='#ff3b30', width=16, blink=(L(1) + 0.9, DUR)), *MAPS),
        only(BobGlyph((-77.2, 9.6), w('tiny', 1, default=0.5), L(2), n=3, size=90, spread=70), S_A),
        only(pencil('Alaska', (-150, 66), 0.2, 1.4, size=70, z_ref=4.7), S_A),
        only(pencil('Argentina', (-64, -36), 3.0, L(1) + 0.1, size=64, z_ref=3.4), S_A)]
# pins at both ends of the road + Panama City (pulsing rings keep the wide holds alive)
Lyr += [only(Ring(NORTH[0], 0.15, L(1) + 0.4, color='#ffd23a'), S_A),
        only(Ring(SOUTH[-1], draw_t0 + draw_dur, L(3), color='#ffd23a'), S_A),
        only(Ring(YAVIZA, L(1) + 0.4, t4, color='#ff3b30', r=90), S_A),
        only(Ring(TURBO, L(1) + 0.5, t4, color='#ff3b30', r=90), S_A)]
# --- 2: the Pan-American Highway, ~30,000 km
Lyr += [Title3D('PAN-AMERICAN', w('Pan', 2, default=0.1) - 0.1, L(3) - 0.05, pos=('s', W / 2, H * 0.24), size=118,
                glow='#ff9a1f', sub='HIGHWAY  ·  30,000 km', sub_size=86),
        only(pencil('North America', (-98, 36), w('North', 2, default=0.7), L(3), size=60, z_ref=3.5), S_A),
        only(pencil('Central America', (-87, 15.5), w('Central', 2, default=0.8), L(3), size=52, z_ref=3.5), S_A),
        only(pencil('South America', (-60, -12), w('South', 2, default=0.9), L(3), size=60, z_ref=3.5), S_A)]
# ocean / region labels (yellow heavy sans like the references), keep wide shots busy
for txt, pos, a0, a1, zr in (('Pacific Ocean', (-102, -4), L(1) + 0.3, L(3) - 0.1, 3.45), ('Atlantic Ocean', (-55, 20), L(1) + 0.5, L(3) - 0.1, 3.45),
                             ('Caribbean Sea', (-76.5, 13.2), L(3) + 0.6, t4, 7.0), ('Pacific Ocean', (-79.6, 6.2), L(3) + 0.8, t4, 7.0)):
    Lyr.append(only(Label(txt, pos, a0, a1, style='bold', size=44, color='#ffd23a', z_ref=zr), S_A))
# --- 3: here the road just stops
Lyr += [only(Region(C('Panama'), '#2f7de1', w('Panama', 3, default=0.6), t4, anim='flash', dur=0.55, style='sat',
                    opacity=0.82), S_A),
        only(Region(C('Colombia'), '#ff9a1f', w('Colombia', 3, default=0.7), t4, anim='flash', dur=0.55, style='sat',
                    opacity=0.78), S_A),
        only(pencil('Panama', (-80.6, 8.05), w('Panama', 3, default=0.6) + 0.1, t4, size=58, z_ref=7.0), S_A),
        only(pencil('Colombia', (-75.3, 6.6), w('Colombia', 3, default=0.7) + 0.1, t4, size=58, z_ref=7.0), S_A),
        only(Ring(YAVIZA, w('stops', 3, default=0.9) - 0.1, t4, color='#ff3b30'), S_A),
        only(BobGlyph((-77.2, 8.75), w('stops', 3, default=0.9), t4, n=3, size=120, spread=110), S_A)]
# --- 4: B-roll: where's the road?
Lyr += [only(Doll(DL('traveller'), ('s', W * 0.42, H * 0.80), t4 + 0.15, t5, h=470, enter='slide', slide_from=(-520, 0),
                  exprs=[(0, 'confused'), (L(4) + 0.6, 'shock')], arms=[(0, 'shrug')], talk=[(L(4), LE[4])]),
             S_B),
        only(PopIcon(P('car'), ('s', W * 0.75, H * 0.77), t4 + 0.3, t5, h=190), S_B)]
# --- 5-6: the Darien Gap
Lyr += [only(GlowZone(DARIEN_PTS, w('nothing', 5, default=0.4), t7, fill=0.62, color='#2ee87a'), S_C),
        Title3D('DARIÉN GAP', w('Dari', 5, default=0.75) - 0.15, L(6) + 0.6, pos=('s', W / 2, H * 0.24), size=140,
                glow='#38e07b', sub='~100 km of jungle', sub_size=66),
        only(pencil('Yaviza', (YAVIZA[0] - 0.32, YAVIZA[1] + 0.18), t5 + 0.2, t7, size=56, z_ref=8.4), S_C),
        only(pencil('Turbo', (TURBO[0] + 0.42, TURBO[1] + 0.05), t5 + 0.3, t7, size=56, z_ref=8.4), S_C),
        only(Rain(w('rains', 6, default=0.8) - 0.2, t7 - 0.1), S_C)]
for word, pos, txt in (('rainforest', (-77.35, 8.85), 'rainforest'), ('swamps', (-76.55, 7.2), 'swamps'),
                       ('mountains', (-77.45, 7.55), 'mountains')):
    Lyr.append(only(pencil(txt, pos, w(word, 6, default=0.5) - 0.05, t7, size=58, color='#ffe9a8', z_ref=8.6), S_C))
# --- 7-8: 1970s on the old map, the court, the cows
Lyr += [BlobWipe(t7, dur=0.7),
        only(Label('1970s', ('s', W / 2, H * 0.20), t7 + 0.3, t9, style='era', size=230, alpha=0.95, color='#5a2412'), S_D),
        only(PopIcon(P('bulldozer'), (-78.6, 8.75), w('engineers', 7, default=0.3), t9, h=210, z_ref=6.0,
                     move=(w('engineers', 7, default=0.3) + 0.3, L(8), [(-78.9, 8.9), (-78.0, 8.45), (-77.75, 8.2)])),
             S_D),
        only(FlagBadge('us', ('s', W * 0.24, H * 0.34), w('United', 7, default=0.6), t9, w=230, exprs='happy'), S_D),
        only(pencil('$$$', ('s', W * 0.24, H * 0.43), w('paying', 7, default=0.8), t9, size=120, color='#2a6b2a',
                    shadow=None), S_D),
        Stamp('STOPPED', ('s', W / 2, H * 0.31), w('stopped', 8, default=0.3), t9 - 0.05, size=120),
        only(PopIcon(P('cow'), ('s', W / 2, H * 0.60), w('cows', 8, default=0.9) - 0.05, t9, h=330, bob=6), S_D),
        BlobWipe(t9, dur=0.7)]
# --- 9: foot-and-mouth could travel north
Lyr += [only(Region(geo.countries_union(*SOUTH_AM), '#e5483f', w('South', 9, default=0.2), L(10) - 0.1, anim='flash',
                    dur=0.55, style='sat', opacity=0.72), S_E),
        only(pencil('foot-and-mouth disease', (-60, -15), w('foot', 9, default=0.4), L(10) - 0.1, size=58, z_ref=3.45,
                    color='#ffd0c8'), S_E),
        only(PopIcon(P('cow'), (-75, 5), w('road', 9, default=0.6), L(10) - 0.1, h=110, z_ref=3.45, flip=True,
                     move=(w('road', 9, default=0.6) + 0.2, L(10) - 0.15,
                           [(-75.6, 6.3), (-79.5, 9.0), (-86.3, 12.1), (-90.5, 14.6), (-99.1, 19.4), (-104, 32)])), S_E),
        only(BobGlyph((-100, 38), w('North', 9, default=0.85), L(10) - 0.1, text='!', n=1, size=100, glow='#ff3b30'), S_E)]
# --- 10: indigenous peoples & rainforest
Lyr += [only(GlowZone(DARIEN_PTS, L(10), L(11) - 0.1, fill=0.62, color='#2ee87a'), S_E),
        only(pencil('indigenous peoples', (-77.45, 8.55), w('indigenous', 10, default=0.4), L(11) - 0.1, size=56,
                    z_ref=8.3, color='#ffe9a8'), S_E),
        only(pencil('rainforest', (-76.95, 7.45), w('rainforests', 10, default=0.85), L(11) - 0.1, size=56, z_ref=8.3,
                    color='#ffe9a8'), S_E)]
# --- 11: car on a ship around the gap
Lyr += [only(Route(SEA_ROUTE, w('ship', 11, default=0.5) - 0.2, t12, draw_dur=1.0, color='#ffffff', width=7, curve=0.0),
             S_E),
        only(PopIcon(P('car'), COLON, w('car', 11, default=0.45) - 0.05, w('ship', 11, default=0.5) + 0.1, h=100,
                     z_ref=6.25), S_E),
        only(PopIcon(P('ship'), COLON, w('ship', 11, default=0.5), t12, h=120, z_ref=6.25,
                     move=(w('ship', 11, default=0.5) + 0.2, t12 - 0.1, SEA_ROUTE)), S_E),
        only(pencil('Colón', (COLON[0] - 0.2, COLON[1] - 0.35), w('car', 11, default=0.45), t12, size=50, z_ref=6.25), S_E),
        only(pencil('Cartagena', (CARTAGENA[0], CARTAGENA[1] - 0.4), w('around', 11, default=0.8), t12, size=50,
                    z_ref=6.25), S_E)]
# --- 12-13: the 1959-60 expedition, 136 days
Lyr += [only(PopIcon(P('landrover'), ('s', W * 0.55, H * 0.71), t12 + 0.15, t14, h=270, bob=4), S_F),
        only(Doll(DL('explorer_1'), ('s', W * 0.20, H * 0.80), t12 + 0.3, t14, h=440,
                  exprs=[(0, 'determined'), (L(13), 'sad')], arms=[(0, 'hips'), (L(13), 'facepalm')]), S_F),
        only(Doll(DL('explorer_2'), ('s', W * 0.84, H * 0.81), t12 + 0.45, t14, h=420, enter='slide', slide_from=(420, 0),
                  exprs=[(0, 'worried'), (L(13), 'furious')], arms=[(0, 'grip'), (L(13), 'shrug')],
                  talk=[(L(13), LE[13])]), S_F),
        Odometer(0, 136, ('s', W / 2, H * 0.22), w('136', 12, default=0.7) - 0.3, t14 - 0.05, dur=1.2,
                 fmt='{:,.0f}', size=190, sub='DAYS'),
        only(Rain(t12, t14), S_F)]
# --- 14: people crossing on foot
FOOT = [[(-77.9, 8.3), (-77.5, 8.05), (-77.1, 7.8), (-76.7, 7.55)], [(-77.8, 8.5), (-77.3, 8.2), (-76.9, 7.9), (-76.6, 7.6)],
        [(-78.0, 8.1), (-77.6, 7.9), (-77.2, 7.65), (-76.8, 7.4)]]
Lyr += [only(Walkers([list(reversed(p)) for p in FOOT], t14, DUR, n=45, speed=0.10, r=11), S_G),
        only(GlowZone(DARIEN_PTS, t14, L(15) + 0.4, fill=0.25), S_G),
        Odometer(0, 500000, ('s', W / 2, H * 0.22), w('hundreds', 14, default=0.3) - 0.2, L(15) - 0.05, dur=1.4,
                 fmt='{:,.0f}+', size=150, sub='PEOPLE A YEAR'),
        ]
# --- 15: the most dangerous road that doesn't exist
Lyr += [Title3D("DOESN'T EXIST", w('exist', 15, default=0.9) - 0.4, DUR, pos=('s', W / 2, H * 0.46), size=124,
                glow='#ff3b30', out='past')]

Lyr.append(Captions2(Captions.from_words(WORDS, max_words=4, max_chars=24), y=0.712,
                     italic=[(L(4) - 0.05, LE[4] + 0.1), (L(13) - 0.05, LE[13] + 0.1)],
                     low=[(t4, t5), (t12, t14)]))
video = Video(DUR, shots, Lyr, grain=0.0, vignette=0.0)

SFX = [(w('stops', 3, default=0.9), 'pop', -18), (w('stopped', 8, default=0.3), 'impact', -16),
       (w('cows', 8, default=0.9), 'pop', -16), (w('136', 12, default=0.7), 'ding', -18)]

if __name__ == '__main__':
    if sys.argv[1:2] == ['frames']:
        print(int(DUR * FPS))
    elif sys.argv[1:2] == ['mix']:
        audio.MUSIC_FILE = 'music_discover.mp3'
        print(audio.mix(D, SFX, DUR, music_db=-24, sfx_db=-20))
    else:
        main(video)
