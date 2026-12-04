"""Calibration stills: recreate reference frames 1:1 and build side-by-side comparisons.
python3 calib/calib.py c1 c2 ...   -> calib/out/<name>_cmp.jpg  (left = reference, right = ours)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from engine.render import *
from engine.layers import *
from engine.flags import FlagBadge
from engine import geo
from PIL import Image

REF = '/tmp/claude-0/s/960179285415/scratchpad/calib'
OUT = os.path.join(os.path.dirname(__file__), 'out')
os.makedirs(OUT, exist_ok=True)
C = geo.country

PASTEL = {'red': '#c8655a', 'yellow': '#c9a22c', 'blue': '#5a7ab8', 'green': '#3e8f70', 'teal': '#4a9ba3',
          'purple': '#8064a4', 'slate': '#5b82a0', 'orange': '#c98b38', 'gold': '#c9b347', 'uk': '#c98a2a'}


def c1():
    """v17 @4.0 : Central Europe pastel countries, Austria + Hungary flags (bored / smug)."""
    cam = Camera([dict(t=0, lon=16.6, lat=46.7, z=7.02)], drift=0)
    fills = [('Poland', 'red'), ('Czechia', 'yellow'), ('Slovakia', 'blue'), ('Hungary', 'green'), ('Austria', 'red'),
             ('Slovenia', 'teal'), ('Croatia', 'purple'), ('Bosnia and Herz.', 'slate'), ('Serbia', 'orange'),
             ('Romania', 'gold'), ('Montenegro', 'teal')]
    L = [Region(C(n), PASTEL[k], -5, anim='fade', dur=0.01, style='pastel') for n, k in fills]
    L += [FlagBadge('at', (14.0, 47.55), -5, w=200, z_ref=7.02, exprs='bored', look=0.1),
          FlagBadge('hu', (19.4, 47.35), -5, w=230, z_ref=7.02, exprs='smug', look=0.3, legs=True),
          Captions([(-5, 99, 'what its name')], y=0.803)]
    return Video(5, [Shot(0, 5, cam, 'sat')], L, grain=0.01), 1.0, 'ref_v17_4.0.png'


def c2():
    """v18 @10.5 : Ireland + UK orange, Ireland flag annoyed with puffs + 'Not' speech, UK flag smug."""
    cam = Camera([dict(t=0, lon=-4.6, lat=54.4, z=6.62)], drift=0)
    L = [Region(C('United Kingdom'), PASTEL['uk'], -5, anim='fade', dur=0.01, style='pastel', opacity=0.9),
         Region(C('Ireland'), PASTEL['uk'], -5, anim='fade', dur=0.01, style='pastel', opacity=0.9),
         Region(C('France'), PASTEL['purple'], -5, anim='fade', dur=0.01, style='pastel'),
         FlagBadge('ie', (-8.0, 53.1), -5, w=170, z_ref=6.62, exprs='bored', look=0.2, puffs=(-5, 99)),
         FlagBadge('gb', (-1.6, 52.75), -5, w=170, z_ref=6.62, exprs='smug', look=0.4, arms=True),
         Speech('Not', (-8.6, 54.4), -5, 99, size=40)]
    return Video(5, [Shot(0, 5, cam, 'sat')], L, grain=0.01), 1.0, 'ref_v18_10.5.png'


def run(name):
    v, t, ref = globals()[name]()
    ours = Image.fromarray(v.frame(t)).resize((480, 854), Image.LANCZOS)
    r = Image.open(os.path.join(REF, ref)).convert('RGB').resize((480, 854))
    cmp = Image.new('RGB', (960, 854)); cmp.paste(r, (0, 0)); cmp.paste(ours, (480, 0))
    p = os.path.join(OUT, f'{name}_cmp.jpg'); cmp.save(p, quality=92)
    print(p)


if __name__ == '__main__':
    for n in sys.argv[1:]:
        run(n)
