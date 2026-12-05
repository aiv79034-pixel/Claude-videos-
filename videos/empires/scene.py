"""What if every country got its old territory back?  (our own What-if style)
python3 videos/empires/scene.py stills t1,t2 [dir] | render out.mp4 [f0 f1] | prefetch | frames | mix
"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from engine.render import *
from engine.layers import *
from engine.globe import GlobeCam, GlobeShot, GlobeRegion
from engine.flags import FlagBadge
from engine.dolls import Doll
from engine.clouds import CloudWipe
from engine.empires import empire, W_, Stripes, ClaimBar, C as CC
from engine import geo, audio

D = os.path.dirname(os.path.abspath(__file__))
T = json.load(open(os.path.join(D, 'timing.json')))
WORDS = [tuple(x) for x in T['words']]
LN = [l[0] for l in T['lines']]
LE = [l[1] for l in T['lines']]
DUR = round(LE[-1] + 1.4, 2)
C = geo.country
E = empire


def L(i):
    return LN[i]


def w(word, line, n=0, default=None):
    lo, hi = LN[line] - 0.05, LE[line] + 0.05
    k = 0
    for (a, b, x) in WORDS:
        if lo <= a <= hi and x.strip('.,?!$\'').lower().startswith(word.lower()):
            if k == n:
                return a
            k += 1
    if default is not None:
        return LN[line] + default * (LE[line] - LN[line])
    raise KeyError((word, line))


ZB = dict(intro='zoomblur', intro_dur=0.35)
WB = lambda d: dict(intro='whipblur', intro_dur=0.3, intro_dir=d)
GB, FR, ES, PT, ROME, OTT, RU, MX, MN = ('#e8505b', '#3b7bdc', '#f2c230', '#2fae5b', '#9b59d6', '#2bb39a', '#5bc0eb',
                                         '#8bd14a', '#e08a2e')
LONDON, PARIS, MADRID, LISBON, ROMA, ISTANBUL, MOSCOW, MEXICO, KARAKORUM = (
    (-0.13, 51.5), (2.35, 48.85), (-3.7, 40.4), (-9.14, 38.7), (12.5, 41.9), (28.97, 41.0), (37.6, 55.75), (-99.1, 19.4),
    (102.8, 47.2))

# ------------------------------------------------------------------ times
t2 = L(2) - 0.1          # Britain close-up
t3 = L(3) - 0.1          # globe: a quarter of the land
t4 = L(4) - 0.1          # flat world: empires spread
t6b = w('Spain', 6, default=0.1) - 0.15    # pan to the Americas
t7 = L(7) - 0.1          # Europe
t10b = w('Alaska', 10, default=0.85) - 0.15   # whip to Alaska / USA
t13 = L(13) - 0.1        # colonial America
t15 = L(15) - 0.1        # Mongolia close-up
t16 = L(16) - 0.1        # globe: Mongol empire
t17 = L(17) - 0.1        # flat: Mongol vs Russia/China
t18 = L(18) - 0.1        # world: everything at once
t19 = L(19) - 0.1        # Iraq: five empires
t20 = L(20) - 0.1        # globe finale
tthr = w('end', 20, default=0.4) - 0.15   # throne room: the rulers argue

# ------------------------------------------------------------------ shots
S0 = GlobeShot(0, t2, GlobeCam([dict(t=0, lon=10, lat=30, R=430),
                                dict(t=0.05, lon=40, lat=35, R=470, ease='glide', dur=t2)], spin=10), intro='cut')
S1 = Shot(t2, t3, Camera([dict(t=t2, lon=-2.5, lat=54.2, z=5.55),
                          dict(t=t2 + 0.05, lon=-2.5, lat=54.0, z=5.75, ease='glide', dur=t3 - t2)], drift=0.0), 'bm', **ZB)
S2 = GlobeShot(t3, t4, GlobeCam([dict(t=t3, lon=-10, lat=40, R=470),
                                 dict(t=t3 + 0.05, lon=50, lat=15, R=470, ease='glide', dur=t4 - t3)], spin=0), **ZB)
S3 = Shot(t4, t7, Camera([dict(t=t4, lon=40, lat=15, z=2.75),
                          dict(t=t4 + 0.05, lon=62, lat=8, z=2.5, ease='glide', dur=2.4),
                          dict(t=w('France', 5, default=0.1) - 0.2, lon=40, lat=12, z=2.7, ease='glide', dur=1.6),
                          dict(t=t6b, lon=-62, lat=-5, z=2.85, ease='glide', dur=1.2)], drift=0.0), 'bm', **ZB)
S4 = Shot(t7, t10b, Camera([dict(t=t7, lon=18, lat=38, z=3.75),
                            dict(t=t7 + 0.05, lon=20, lat=37, z=3.7, ease='glide', dur=L(10) - t7),
                            dict(t=L(10) - 0.1, lon=55, lat=52, z=2.75, ease='glide', dur=1.6)], drift=0.0), 'bm', **WB((1, 0)))
S5 = Shot(t10b, t13, Camera([dict(t=t10b, lon=-125, lat=50, z=3.25),
                             dict(t=t10b + 0.05, lon=-118, lat=45, z=3.35, ease='glide', dur=L(12) - t10b),
                             dict(t=L(12) - 0.1, lon=-110, lat=35, z=4.55, ease='glide', dur=1.4)], drift=0.0), 'bm',
          **WB((-1, 0)))
S6 = Shot(t13, t15, Camera([dict(t=t13, lon=-110, lat=49, z=3.5),
                            dict(t=t13 + 0.05, lon=-108, lat=48, z=3.62, ease='glide', dur=t15 - t13)], drift=0.0), 'vintage',
          intro='cut')
S7 = Shot(t15, t16, Camera([dict(t=t15, lon=103, lat=46.5, z=4.6),
                            dict(t=t15 + 0.05, lon=103, lat=46.5, z=5.4, ease='glide', dur=t16 - t15)], drift=0.0), 'bm',
          intro='cut')
S8 = GlobeShot(t16, t17, GlobeCam([dict(t=t16, lon=95, lat=45, R=480),
                                   dict(t=t16 + 0.05, lon=65, lat=42, R=500, ease='glide', dur=t17 - t16)], spin=0), **ZB)
S9 = Shot(t17, t18, Camera([dict(t=t17, lon=85, lat=48, z=2.95),
                            dict(t=t17 + 0.05, lon=88, lat=46, z=3.05, ease='glide', dur=t18 - t17)], drift=0.0), 'bm', **ZB)
S10 = Shot(t18, t19, Camera([dict(t=t18, lon=30, lat=25, z=2.45),
                             dict(t=t18 + 0.05, lon=35, lat=25, z=2.5, ease='glide', dur=t19 - t18)], drift=0.0), 'bm', **ZB)
S11 = Shot(t19, t20, Camera([dict(t=t19, lon=43.5, lat=33, z=5.0),
                             dict(t=t19 + 0.05, lon=43.5, lat=33, z=5.25, ease='glide', dur=t20 - t19)], drift=0.0), 'bm', **ZB)
S12 = GlobeShot(t20, tthr, GlobeCam([dict(t=t20, lon=40, lat=35, R=520),
                                     dict(t=t20 + 0.05, lon=20, lat=30, R=440, ease='glide', dur=tthr - t20)], spin=8), **ZB)
S13 = SceneShot(tthr, DUR, os.path.join(D, '..', '..', 'assets', 'scenes', 'throne_room.png'), push=0.06, intro='zoomblur')
shots = [S0, S1, S2, S3, S4, S5, S6, S7, S8, S9, S10, S11, S12, S13]


def only(layer, *ss):
    layer.shot_ok = lambda shot, ss=ss: shot in ss
    return layer


def claim(name, col, t0, t1, origin, dur=0.9, op=0.66):
    return Region(W_(E(name)), col, t0, t1, anim='wipe', dur=dur, origin=origin, style='sat', opacity=op)


def badge(code, pos, t0, t1, w=120, exprs='happy', **kw):
    return FlagBadge(code, pos, t0, t1, w=w, exprs=exprs, **kw)


def pencil(text, pos, t0, t1, size=72, color='#ffffff', **kw):
    return Label(text, pos, t0, t1, style='pencil', size=size, color=color, **kw)


Lyr = []
# --- 0-1: the globe with every empire at once -> nightmare
ALL = [('british', GB), ('french', FR), ('spanish', ES), ('portuguese', PT), ('roman', ROME), ('ottoman', OTT),
       ('russian', RU), ('mongol', MN)]
Lyr += [Title3D('OLD TERRITORY?', w('territory', 0, default=0.75) - 0.15, L(1) - 0.1, pos=('s', W / 2, H * 0.2), size=120,
                glow='#ffb02a')]
for k, (nm, col) in enumerate(ALL):
    Lyr.append(only(GlobeRegion(None, L(1) + 0.08 * k, t2, color=col, geom=E(nm), opacity=0.55, dur=0.3), S0))
Lyr += [Title3D('NIGHTMARE', w('nightmare', 1, default=0.85) - 0.15, t2 - 0.05, pos=('s', W / 2, H * 0.21), size=145,
                glow='#ff2030')]
# --- 2: Britain
Lyr += [only(FlagRegion(C('United Kingdom'), 'gb', t2 + 0.15, t3), S1),
        only(badge('gb', ('s', W * 0.70, H * 0.30), t2 + 0.45, t3, w=170, exprs='smug'), S1)]
# --- 3: a quarter of the world's land
Lyr += [only(GlobeRegion(None, t3 + 0.2, t4, color=GB, geom=E('british'), opacity=0.78, dur=0.8), S2),
        Title3D('BRITISH EMPIRE', w('quarter', 3, default=0.6) - 0.15, t4 - 0.05, pos=('s', W / 2, H * 0.16), size=110, sub='¼ of all the land',
                glow='#ff2030')]
# --- 4-6: empires spread over the flat world map
brit = [('Canada', (-100, 58), 'Canada'), ('Australia', (134, -25), 'Australia'), ('India', (79, 22), 'India'),
        ('Africa', (25, -5), 'Africa')]
Lyr += [only(claim('british', GB, t4 + 0.1, t18 + 2.0, LONDON, dur=1.4), S3, S10),
        only(badge('gb', (0, 52), t4 + 0.3, t7, w=95, exprs='smug'), S3)]
for (word, pos, txt) in brit:
    Lyr.append(only(pencil(txt, pos, w(word, 4, default=0.6) - 0.05, t6b, size=64), S3))
Lyr += [only(claim('french', FR, w('France', 5, default=0.1) - 0.05, t18 + 2.0, PARIS, dur=1.3), S3, S10),
        only(badge('fr', (4, 18), w('France', 5, default=0.1) + 0.2, t7, w=95, exprs='determined'), S3),
        only(pencil('Southeast Asia', (104, 13), w('Southeast', 5, default=0.8) - 0.05, t6b, size=56), S3),
        only(claim('spanish', ES, w('Spain', 6, default=0.1) + 0.1, t18 + 2.0, MEXICO, dur=1.3), S3, S10),
        only(badge('es', (-65, -28), w('Spain', 6, default=0.1) + 0.6, t7, w=95, exprs='happy'), S3),
        only(claim('portuguese', PT, w('Portugal', 6, default=0.7) - 0.05, t18 + 2.0, (-47, -15), dur=1.0), S3, S10),
        only(badge('pt', (-50, -8), w('Portugal', 6, default=0.7) + 0.25, t7, w=95, exprs='happy'), S3),
        only(Speech('Brazil is mine!', (-50, -2), w('Brazil', 6, default=0.9), t7, size=42), S3)]
# --- 7-9: Europe -- Rome vs the Ottomans
Lyr += [Title3D('COMPLICATED', w('complicated', 7, default=0.7) - 0.15, L(8) - 0.05, pos=('s', W / 2, H * 0.21), size=112,
                glow='#ffb02a'),
        only(claim('roman', ROME, w('Roman', 8, default=0.3) - 0.1, t18 + 2.0, ROMA, dur=1.6), S4, S10),
        only(badge('it', (12.5, 43), w('Italy', 8, default=0.05) + 0.1, L(10), w=110, exprs='smug'), S4),
        only(pencil('Roman Empire', ('s', W / 2, H * 0.26), w('Roman', 8, default=0.3) + 0.3, L(9), size=84, color='#e9d8ff'), S4),
        only(claim('ottoman', OTT, w('Ottoman', 9, default=0.4) - 0.1, t18 + 2.0, ISTANBUL, dur=1.4), S4, S10),
        only(badge('tr', (35, 39), w('Turkey', 9, default=0.05) + 0.1, L(10), w=110, exprs='angry'), S4),
        only(pencil('Ottoman Empire', ('s', W / 2, H * 0.26), w('Ottoman', 9, default=0.4) + 0.3, L(10), size=84,
                    color='#c8fff2'), S4),
        only(Stripes(E('roman').intersection(E('ottoman')), [ROME, OTT], w('overlapping', 9, default=0.65), t18 + 2.0),
             S4, S10),
        only(Speech('Mine!', (12.5, 46.5), w('overlapping', 9, default=0.65) + 0.2, L(10), size=44), S4),
        only(Speech('No, mine!', (35, 42.5), w('overlapping', 9, default=0.65) + 0.6, L(10), size=44), S4)]
# --- 10: Russian Empire (Finland, Poland ... Alaska)
Lyr += [only(claim('russian', RU, L(10) + 0.3, t18 + 2.0, MOSCOW, dur=1.6), S4, S5, S10),
        only(badge('ru', (60, 58), L(10) + 0.6, t10b, w=120, exprs='smug'), S4),
        only(pencil('Finland', (26, 63), w('Finland', 10, default=0.6) - 0.05, t10b, size=60), S4),
        only(pencil('Poland', (21, 51.5), w('Poland', 10, default=0.7) - 0.05, t10b, size=60), S4),
        only(pencil('Alaska', (-152, 64), t10b + 0.25, L(12), size=76), S5),
        only(badge('ru', (-150, 67.5), t10b + 0.35, L(12), w=100, exprs='smug'), S5)]
# --- 11: America is not happy
Lyr += [only(badge('us', (-100, 40), L(11) + 0.1, t13, w=150, exprs=[(0, 'angry')], shake=(L(11) + 0.3, L(11) + 1.2)), S5),
        only(Speech('Hey!', (-100, 45), L(11) + 0.4, L(12), size=48), S5)]
# --- 12: Mexico wants the south-west back
Lyr += [only(claim('mexico', MX, L(12) + 0.15, t18 + 2.0, MEXICO, dur=1.4, op=0.7), S5, S6, S10),
        only(badge('mx', (-110, 30), L(12) + 0.4, t13, w=120, exprs='happy'), S5)]
for word, pos, txt in (('California', (-121.5, 35.5), 'California'), ('Nevada', (-116.5, 41.0), 'Nevada'),
                       ('Utah', (-111.6, 39.4), 'Utah')):
    Lyr.append(only(pencil(txt, pos, w(word, 12, default=0.4) - 0.05, t13, size=50), S5))
# --- 13-14: colonial America (cloud fly-through into an old parchment map)
Lyr += [CloudWipe(t13, dur=1.1), CloudWipe(t15, dur=1.1),
        only(pencil('1700s', ('s', W / 2, H * 0.25), t13 + 0.4, L(14), size=110, color='#2a2118', shadow=None), S6)]
for k, (nm, col, code, pos) in enumerate((('us_britain', GB, 'gb', (-79, 39)), ('us_france', FR, 'fr', (-96, 41)),
                                          ('us_spain', ES, 'es', (-110, 34)), ('us_russia', RU, 'ru', (-152, 65)))):
    tk = w('several', 13, default=0.6) + 0.25 * k
    Lyr += [only(Region(W_(E(nm)), col, tk, t15, anim='flash', style='vintage', opacity=0.85), S6),
            only(badge(code, pos, tk + 0.2, t15, w=95, exprs=[(0, 'happy'), (L(14), 'angry')],
                       shake=(L(14) + 0.2, t15)), S6)]
Lyr += [only(Stripes(E('us_spain').intersection(E('mexico')), [ES, MX], L(14) - 0.1, t15), S6),
        only(badge('mx', (-104, 27.5), L(14), t15, w=95, exprs='angry', shake=(L(14) + 0.2, t15)), S6),
        Title3D('WHO GETS', w('who', 14, default=0.3) - 0.1, t15 - 0.05, pos=('s', W / 2, H * 0.19), size=130, sub='AMERICA?', sub_size=110,
                glow='#ff2030')]
# --- 15: Mongolia
Lyr += [only(FlagRegion(C('Mongolia'), 'mn', t15 + 0.15, t16), S7),
        only(badge('mn', ('s', W * 0.5, H * 0.27), t15 + 0.4, t16, w=170, exprs='smug'), S7)]
# --- 16: the Mongol Empire stretches across Eurasia
Lyr += [only(GlobeRegion(None, t16 + 0.2, t17, color=MN, geom=E('mongol'), opacity=0.8, dur=1.2), S8),
        only(pencil('Mongol Empire', ('s', W / 2, H * 0.22), t16 + 0.6, t17, size=88, color='#ffe2bf'), S8)]
# --- 17: claiming Russia & China, who are already claiming others
Lyr += [only(claim('russian', RU, t17 + 0.05, t18, MOSCOW, dur=0.01), S9),
        only(Region(C('China'), '#d63a3a', t17 + 0.05, t18, anim='fade', style='sat', opacity=0.6), S9),
        only(claim('mongol', MN, w('claim', 17, default=0.3), t18, KARAKORUM, dur=1.2, op=0.55), S9),
        only(Stripes(E('mongol').intersection(E('russian')), [MN, RU], w('Russia', 17, default=0.5), t18), S9),
        only(Stripes(E('mongol').intersection(CC('China')), [MN, '#d63a3a'], w('China', 17, default=0.6), t18), S9),
        only(badge('ru', (75, 63), w('Russia', 17, default=0.5), t18, w=100, exprs='angry'), S9),
        only(badge('cn', (112, 32), w('China', 17, default=0.6), t18, w=100, exprs='angry'), S9),
        only(badge('mn', (103, 46.5), w('claim', 17, default=0.3) + 0.2, t18, w=110, exprs='smug'), S9)]
# --- 18: everything at once
Lyr += [only(claim('mongol', MN, t18 + 0.1, t19, KARAKORUM, dur=0.6, op=0.55), S10),
        only(Stripes(E('roman').intersection(E('british')), [ROME, GB], t18 + 0.3, t19), S10),
        only(Stripes(E('mongol').intersection(E('russian')), [MN, RU], t18 + 0.3, t19), S10),
        only(Stripes(E('ottoman').intersection(E('mongol')), [OTT, MN], t18 + 0.3, t19), S10),
        Title3D('THE PROBLEM', w('problem', 18, default=0.5) - 0.15, t19 - 0.05, pos=('s', W / 2, H * 0.21), size=140,
                glow='#ff2030')]
# --- 19: one piece of land, five empires (Iraq: Roman, Mongol, Ottoman, British ... and Persia)
IRQ = CC('Iraq')
Lyr += [only(Stripes(IRQ, [ROME, MN, OTT, GB, '#3aa655'], t19 + 0.2, t20, width=30), S11)]
for k, (code, ex) in enumerate((('it', 'angry'), ('mn', 'angry'), ('tr', 'angry'), ('gb', 'angry'), ('ir', 'angry'))):
    x = W * (0.14 + 0.18 * k)
    Lyr.append(only(badge(code, ('s', x, H * 0.32), w('five', 19, default=0.4) + 0.12 * k, t20, w=130, exprs=ex,
                          shake=(w('century', 19, default=0.8), t20)), S11))
Lyr += [Title3D('5 EMPIRES', w('five', 19, default=0.4) - 0.2, w('depending', 19, default=0.6), pos=('s', W / 2, H * 0.14),
                size=130, sub='one piece of land', glow='#ffb02a'),
        only(pencil('Iraq', (43.5, 33), t19 + 0.3, t20, size=80), S11)]
# --- 20: the biggest territorial argument in history
DOLL = lambda n: os.path.join(D, '..', '..', 'assets', 'dolls', n + '.png')
rulers = [('roman_emperor', 'Mine!', [(0, 'angry'), (tthr + 1.0, 'furious')], [(0, 'fist'), (tthr + 1.0, 'point')], False),
          ('ottoman_sultan', 'No, MINE!', [(0, 'furious')], [(0, 'point')], False),
          ('mongol_khan', 'All of it!', [(0, 'smug'), (tthr + 1.4, 'angry')], [(0, 'cross'), (tthr + 1.4, 'fist')], True),
          ('british_king', 'Ahem... 1/4!', [(0, 'angry')], [(0, 'hips'), (tthr + 1.2, 'point')], True)]
for k, (n, txt, ex, ar, fl) in enumerate(rulers):
    x = W * (0.13 + 0.248 * k)
    tk = tthr + 0.15 + 0.12 * k
    Lyr += [only(Doll(DOLL(n), ('s', x, H * 0.86), tk, DUR, h=600, exprs=ex, arms=ar, flip=fl,
                      talk=[(tk + 0.3 + 0.25 * k, DUR)]), S13),
            only(Speech(txt, ('s', x, H * (0.48 if k % 2 == 0 else 0.44)), tk + 0.4 + 0.3 * k, DUR, size=40), S13)]
for k, (nm, col) in enumerate(ALL):
    Lyr.append(only(GlobeRegion(None, t20 + 0.05 * k, tthr, color=col, geom=E(nm), opacity=0.5, dur=0.4), S12))
Lyr += [Title3D('BIGGEST ARGUMENT', w('biggest', 20, default=0.6) - 0.15, DUR - 0.1, pos=('s', W / 2, H * 0.12), size=110, sub='in human history',
                glow='#ff2030')]
# --- claims HUD (from the flat world map until the finale)
Lyr.append(ClaimBar([(t4 + 0.2, 'gb', GB), (w('France', 5, default=0.1), 'fr', FR), (w('Spain', 6, default=0.1) + 0.1, 'es', ES),
                     (w('Portugal', 6, default=0.7), 'pt', PT), (w('Roman', 8, default=0.3), 'it', ROME),
                     (w('Ottoman', 9, default=0.4), 'tr', OTT), (L(10) + 0.3, 'ru', RU), (L(12) + 0.15, 'mx', MX),
                     (t16 + 0.2, 'mn', MN)], t4, t19 - 0.1))

Lyr.append(Captions(Captions.from_words(WORDS), y=0.712))
video = Video(DUR, shots, Lyr)

SFX = [(w('nightmare', 1, default=0.85), 'impact', -18), (t4 + 0.1, 'pencil', -18), (w('overlapping', 9, default=0.65), 'pop', -18),
       (L(11) + 0.3, 'boing', -18), (w('who', 14, default=0.3), 'pop', -18), (t16 + 0.2, 'rumble', -20),
       (w('five', 19, default=0.4), 'pop', -18)]

if __name__ == '__main__':
    if sys.argv[1:2] == ['frames']:
        print(int(DUR * FPS))
    elif sys.argv[1:2] == ['mix']:
        audio.MUSIC_FILE = 'music_discover.mp3'
        print(audio.mix(D, SFX, DUR, music_db=-24, sfx_db=-20))
    else:
        main(video)
