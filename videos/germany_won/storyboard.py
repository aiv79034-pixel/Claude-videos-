"""'What if' style storyboard stills for the Germany video (approval before any video render).
python3 videos/germany_won/storyboard.py [names...]  -> videos/germany_won/stills/<n>.jpg + board.jpg
Each still is shown next to the reference frame it imitates."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from engine.render import *
from engine.layers import *
from engine.flags import FlagBadge
from engine.globe import GlobeCam, GlobeShot, GlobeRegion
from engine import geo
from engine.render import View
from PIL import Image, ImageDraw, ImageFont

D = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(D, 'stills')
REF = '/tmp/claude-0/s/960179285415/scratchpad/ref'
os.makedirs(OUT, exist_ok=True)
CAP_Y = 0.80
C = geo.country
U = geo.countries_union

# pastel palette sampled from the what-if references
DE, IT, JP, US, SU, UK = '#6f7fa0', '#3e8f70', '#c8655a', '#5a7ab8', '#c9a22c', '#c98a2a'
OTHERS = {'France': '#8064a4', 'Spain': '#3e8f70', 'Portugal': '#c9b347', 'Poland': '#c8655a', 'Netherlands': '#c98a2a',
          'Belgium': '#4a9ba3', 'Denmark': '#c8655a', 'Norway': '#8064a4', 'Sweden': '#c9a22c', 'Finland': '#4a9ba3',
          'Czechia': '#c9a22c', 'Austria': '#c8655a', 'Switzerland': '#c8655a', 'Hungary': '#3e8f70',
          'Romania': '#c9b347', 'Yugoslavia': None, 'Greece': '#5a7ab8', 'Ireland': '#3e8f70', 'Italy': IT,
          'Germany': DE, 'United Kingdom': UK, 'Slovakia': '#5a7ab8', 'Croatia': '#8064a4', 'Serbia': '#c98a2a',
          'Bulgaria': '#4a9ba3', 'Belarus': '#c9a22c', 'Ukraine': '#5a7ab8', 'Lithuania': '#8064a4',
          'Latvia': '#c98a2a', 'Estonia': '#5a7ab8', 'Slovenia': '#4a9ba3', 'Bosnia and Herz.': '#5b82a0',
          'Turkey': '#c8655a', 'Russia': SU}
GERMAN_SPHERE = ['Germany', 'France', 'Belgium', 'Netherlands', 'Luxembourg', 'Denmark', 'Norway', 'Poland', 'Czechia',
                 'Austria', 'Slovakia', 'Hungary', 'Lithuania', 'Latvia', 'Estonia', 'Belarus', 'Ukraine', 'Slovenia',
                 'Croatia', 'Serbia', 'Bosnia and Herz.', 'Romania', 'Bulgaria', 'Moldova']
ITALIAN = ['Italy', 'Albania', 'Greece', 'Montenegro', 'Libya', 'Tunisia', 'Egypt', 'Kosovo']
JAPAN = ['Japan', 'South Korea', 'North Korea', 'China', 'Taiwan', 'Mongolia', 'Vietnam', 'Laos', 'Cambodia',
         'Thailand', 'Myanmar', 'Malaysia', 'Indonesia', 'Philippines']
USSR = ['Russia', 'Ukraine', 'Belarus', 'Lithuania', 'Latvia', 'Estonia', 'Moldova', 'Georgia', 'Armenia', 'Azerbaijan',
        'Kazakhstan', 'Uzbekistan', 'Turkmenistan', 'Kyrgyzstan', 'Tajikistan']


def fills(names, color=None, style='pastel'):
    out = []
    for n in names:
        col = color or OTHERS.get(n)
        if col:
            out.append(Region(C(n), col, -5, anim='fade', dur=0.01, style=style))
    return out


def cap(text):
    return Captions([(-5, 99, text)], y=CAP_Y)


def map_still(lon, lat, z, layers):
    # every country in view gets a pastel fill (what-if look); story regions drawn on top
    have = set()
    for l in layers:
        if isinstance(l, Region):
            have.add(id(l.geom))
    v = View(*geo.W(lon, lat), z)
    x0, y0, x1, y1 = v.bounds(pad=300)
    base = []
    for n in world_base(set()):
        g = C(n)
        if id(g) in have:
            continue
        bx0, by0, bx1, by1 = g.bounds
        if bx1 < x0 or bx0 > x1 or by1 < y0 or by0 > y1:
            continue
        base.append(Region(g, OTHERS.get(n) or PAL[hash(n) % len(PAL)], -5, anim='fade', dur=0.01, style='pastel'))
    return Video(5, [Shot(0, 5, Camera([dict(t=0, lon=lon, lat=lat, z=z)], drift=0), 'sat')], layers, grain=0.01)


def globe_still(lon, lat, R, layers, exclude=()):
    excl = set()
    for l in layers:
        if isinstance(l, GlobeRegion):
            excl.update(l.names)
    base = [GlobeRegion([n], -5, color=PAL[hash(n) % len(PAL)], opacity=0.70) for n in world_base(excl)]
    return Video(5, [GlobeShot(0, 5, GlobeCam([dict(t=0, lon=lon, lat=lat, R=R)], spin=0), intro='cut')],
                 layers, grain=0.01)


PAL = ['#c98a2a', '#8064a4', '#3e8f70', '#c8655a', '#5a7ab8', '#c9a22c', '#4a9ba3', '#d77fa1', '#9cb86a']


def world_base(exclude):
    names = sorted(set(n for n, g in geo._countries().items() if len(n) > 3 and n.isascii()))
    seen, out = set(), []
    for i, n in enumerate(names):
        g = geo._countries()[n]
        if id(g) in seen or n in exclude:
            continue
        seen.add(id(g))
        out.append(n)
    return out



EUROPE = list(OTHERS)

STILLS = {}


def still(ref):
    def deco(f):
        STILLS[f.__name__] = (f, ref)
        return f
    return deco


@still(('v17', 4.0))
def s01():  # "What if Germany actually won World War Two?"  -> Germany only (+ neighbours' flags)
    return map_still(10.4, 50.6, 6.0, fills(['Germany'], DE) +
                     [FlagBadge('de', (10.4, 51.0), -5, w=210, z_ref=6.0, exprs='smug', look=0.3, legs=True),
                      FlagBadge('fr', (2.5, 46.8), -5, w=150, z_ref=6.0, exprs='worried', look=0.5),
                      FlagBadge('pl', (19.3, 52.1), -5, w=150, z_ref=6.0, exprs='suspicious', look=-0.6),
                      cap('actually won World War Two?')])


@still(('v18', 1.0))
def s02():  # "Well, Europe would look a little different."  -> Germany stays, Europe in view
    return map_still(8, 50.5, 5.25, fills(['Germany'], DE) +
                     [FlagBadge('de', (10.4, 51.0), -5, w=150, z_ref=5.25, exprs='smug', look=-0.3),
                      cap('look a little different.')])


@still(('v18', 10.5))
def s03():  # "Let's imagine Britain surrenders,"  -> Britain (+ German flag watching)
    return map_still(-3.5, 53.6, 6.4, fills(['United Kingdom'], UK) +
                     [FlagBadge('gb', (-1.7, 52.8), -5, w=190, z_ref=6.4, exprs='sad', look=0.4, arms=True),
                      Speech('Fine. We give up.', (-1.7, 54.6), -5, 99, size=40),
                      FlagBadge('de', ('s', W * 0.82, H * 0.80 - 160), -5, w=150, exprs='smug', look=-0.8),
                      cap('Britain surrenders,')])


@still(('v18', 6.0))
def s04():  # "the Soviet Union collapses,"  -> USSR on a flat map (Germany persists)
    return map_still(45, 55, 4.05, fills(['Germany'], DE) + fills(USSR, SU) +
                     [FlagBadge('su', (55, 58), -5, w=200, z_ref=4.05, exprs='shock', look=0.0, arms=True),
                      FlagBadge('de', (13.0, 51.0), -5, w=130, z_ref=4.05, exprs='smug', look=0.8),
                      cap('the Soviet Union collapses,')])


@still(('v18', 16.0))
def s05():  # "and America decides Europe is no longer its problem."  -> globe: USA + Germany
    return globe_still(-45, 38, 520, [GlobeRegion(['United States of America'], -5, color=US, opacity=0.82),
                                      GlobeRegion(['Germany'], -5, color=DE, opacity=0.82),
                                      FlagBadge('us', (-98, 39), -5, w=150, exprs='bored', look=0.6),
                                      Speech('Not our problem.', (-98, 50), -5, 99, size=40),
                                      cap('no longer its problem.')])


@still(('v18', 6.0))
def s06():  # "Germany would dominate most of Europe,"  -> German sphere
    return map_still(14, 50, 5.15, fills(GERMAN_SPHERE, DE) +
                     [FlagBadge('de', (13, 51.0), -5, w=220, z_ref=5.15, exprs='smug', look=0.2, legs=True),
                      FlagBadge('fr', (2.0, 46.4), -5, w=130, z_ref=5.15, exprs='sad', look=0.6),
                      FlagBadge('pl', (21.0, 52.0), -5, w=130, z_ref=5.15, exprs='shock', look=-0.4),
                      cap('dominate most of Europe,')])


@still(('v17', 13.4))
def s07():  # "while Italy would probably demand a bigger piece of the Mediterranean."  -> + Italy
    return map_still(15, 40, 5.4, fills(GERMAN_SPHERE, DE) + fills(ITALIAN, IT) +
                     [FlagBadge('it', (12.6, 42.6), -5, w=180, z_ref=5.4, exprs='happy', look=0.4, legs=True),
                      Speech('Mine too?', (12.6, 44.6), -5, 99, size=40),
                      FlagBadge('de', (10.5, 50.0), -5, w=150, z_ref=5.4, exprs='suspicious', look=0.4),
                      cap('of the Mediterranean.')])


@still(('v18', 17.0))
def s08():  # "Meanwhile, Japan would attempt to expand its empire across Asia."  -> flat map of Asia
    return map_still(118, 28, 4.1, fills(JAPAN, JP) +
                     [FlagBadge('jp', (138.5, 36.5), -5, w=190, z_ref=4.1, exprs='smug', look=-0.6, legs=True),
                      cap('its empire across Asia.')])


@still(('v18', 24.5))
def s09():  # "Germany and Japan weren't exactly best friends."  -> globe: DE + JP (+ Italy persists)
    return globe_still(70, 35, 520, [GlobeRegion(GERMAN_SPHERE, -5, color=DE, opacity=0.82),
                                     GlobeRegion(ITALIAN, -5, color=IT, opacity=0.82),
                                     GlobeRegion(JAPAN, -5, color=JP, opacity=0.82),
                                     FlagBadge('de', (20, 51), -5, w=130, exprs='suspicious', look=0.8),
                                     FlagBadge('jp', (112, 34), -5, w=130, exprs='suspicious', look=-0.8),
                                     Speech('Friends?', (20, 61), -5, 99, size=40),
                                     Speech('...sure.', (112, 44), -5, 99, size=40),
                                     cap('weren\'t exactly best friends.')])


@still(('v18', 31.0))
def s10():  # "a three-way Cold War between America, Germany, and Japan."  -> globe + 3 flags
    return globe_still(10, 30, 520, [GlobeRegion(['United States of America'], -5, color=US, opacity=0.82),
                                     GlobeRegion(GERMAN_SPHERE, -5, color=DE, opacity=0.82),
                                     GlobeRegion(ITALIAN, -5, color=IT, opacity=0.82),
                                     GlobeRegion(JAPAN, -5, color=JP, opacity=0.82),
                                     FlagBadge('us', ('s', W * 0.22, H * 0.20), -5, w=190, exprs='angry', look=0.8),
                                     FlagBadge('de', ('s', W * 0.78, H * 0.20), -5, w=190, exprs='angry', look=-0.8),
                                     FlagBadge('jp', ('s', W * 0.50, H * 0.69), -5, w=190, exprs='angry', look='track'),
                                     cap('America, Germany, and Japan.')])


@still(('v18', 44.0))
def s11():  # "It might just mean the beginning of a much longer one."  -> globe, the three blocs
    return globe_still(30, 30, 400, [GlobeRegion(['United States of America'], -5, color=US, opacity=0.82),
                                     GlobeRegion(GERMAN_SPHERE, -5, color=DE, opacity=0.82),
                                     GlobeRegion(ITALIAN, -5, color=IT, opacity=0.82),
                                     GlobeRegion(JAPAN, -5, color=JP, opacity=0.82),
                                     cap('a much longer one.')])


def ref_frame(v, t):
    import subprocess
    p = f'/tmp/claude-0/s/960179285415/scratchpad/calib/sb_{v}_{t}.png'
    if not os.path.exists(p):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(t), '-i', f'{REF}/{v}.mp4', '-frames:v', '1', p])
    return Image.open(p).convert('RGB').resize((360, 640))


def run(names):
    for n in names:
        f, (rv, rt) = STILLS[n]
        ours = Image.fromarray(f().frame(1.0)).resize((360, 640), Image.LANCZOS)
        pair = Image.new('RGB', (740, 680), (20, 20, 20))
        pair.paste(ref_frame(rv, rt), (0, 40)); pair.paste(ours, (380, 40))
        d = ImageDraw.Draw(pair)
        fnt = ImageFont.truetype(os.path.join(D, '..', '..', 'assets', 'fonts', 'Roboto-Bold.ttf'), 22)
        d.text((10, 8), f'REFERENCE {rv} @{rt}s', fill='#ffd84a', font=fnt)
        d.text((390, 8), f'OURS {n}', fill='#7fffb0', font=fnt)
        pair.save(os.path.join(OUT, f'{n}.jpg'), quality=90)
        print(n, flush=True)


if __name__ == '__main__':
    run(sys.argv[1:] or sorted(STILLS))
