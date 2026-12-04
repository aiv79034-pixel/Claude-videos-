"""Antipodes ("dig through the Earth") -- fact-series style storyboard stills.
python3 videos/antipodes/storyboard.py [names...] -> videos/antipodes/stills/<n>.jpg + board_*.jpg"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from engine.render import *
from engine.layers import *
from engine.dolls import Doll
from engine.flags import FlagBadge
from engine.globe import GlobeCam, GlobeShot, GlobeRegion
from engine.earthcut import EarthCutShot, Tunnel, LAYERS
from engine import geo
from PIL import Image, ImageDraw, ImageFont

D = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(D, 'stills')
A = os.path.join(D, '..', '..', 'assets')
os.makedirs(OUT, exist_ok=True)
C = geo.country
DOLL = os.path.join(A, 'dolls', 'airman.png')        # stand-in until the ChatGPT "digger" doll arrives
P = lambda n: os.path.join(A, 'props', n + '.png')

NYC, LON, MAD, BEJ = (-74.0, 40.71), (-0.13, 51.5), (-3.70, 40.42), (116.4, 39.9)
anti = lambda p: (p[0] + 180 if p[0] < 0 else p[0] - 180, -p[1])


def cap(text):
    return Captions([(-5, 99, text)], y=0.712)


def map_video(lon, lat, z, layers):
    return Video(5, [Shot(0, 5, Camera([dict(t=0, lon=lon, lat=lat, z=z)], drift=0), 'sat')], layers, grain=0.01)


def globe_video(lon, lat, R, layers):
    return Video(5, [GlobeShot(0, 5, GlobeCam([dict(t=0, lon=lon, lat=lat, R=R)], spin=0), intro='cut')], layers,
                 grain=0.01)


class CutOverlay(Layer):
    """Hole line through the Earth + layer labels + end labels, drawn in the cross-section's coordinates."""
    screen = True
    z = 60

    def __init__(self, shot, t0, t1=1e9, angle=90, top=None, bottom=None, labels=True, draw=1.0, km=None,
                 tiny=None):
        super().__init__(t0, t1)
        self.shot, self.angle, self.top, self.bottom, self.labels, self.k, self.km = shot, angle, top, bottom, labels, draw, km
        self.tiny = tiny

    def draw(self, c, view, t):
        sh = self.shot
        a = math.radians(self.angle)
        ax, ay = sh.to_screen(math.cos(a), math.sin(a), t)
        bx, by = sh.to_screen(-math.cos(a), -math.sin(a), t)
        if self.labels:
            names = [('Crust', 0.993), ('Mantle', 0.78), ('Outer core', 0.38), ('Inner core', 0.0)]
            for i, (nm, rr) in enumerate(names):
                x, y = sh.to_screen(-0.55 if i < 3 else 0, -(rr if i < 3 else 0.0) * (0.6 if i < 3 else 1) - 0.05, t)
                if i == 0:
                    x, y = sh.to_screen(-0.78, -0.70, t)
                if i == 1:
                    x, y = sh.to_screen(-0.55, -0.45, t)
                if i == 2:
                    x, y = sh.to_screen(-0.28, -0.24, t)
                if i == 3:
                    x, y = sh.to_screen(0.0, -0.05, t)
                draw_text(c, nm, x, y, font('GochiHand', 46), '#ffffff', 0.95, shadow=(2, 3, 5, 0.8))
        # glowing dashed tunnel
        ex, ey = ax + (bx - ax) * self.k, ay + (by - ay) * self.k
        for wdt, col, aa, blur in ((26, '#ffffff', 0.35, 12), (9, '#ffffff', 1.0, 0)):
            p = skia.Paint(AntiAlias=True, Color4f=rgba(col, aa), Style=skia.Paint.kStroke_Style, StrokeWidth=wdt,
                           StrokeCap=skia.Paint.kRound_Cap)
            if blur:
                p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
            else:
                p.setPathEffect(skia.DashPathEffect.Make([30, 18], -t * 80))
            pth = skia.Path(); pth.moveTo(ax, ay); pth.lineTo(ex, ey)
            c.drawPath(pth, p)
        if self.top:
            draw_text(c, self.top, ax, ay - 40, font('GochiHand', 66), '#ffffff', 1, shadow=(2, 4, 6, 0.8))
        if self.bottom and self.k >= 0.99:
            draw_text(c, self.bottom, bx + (40 if bx < W / 2 else -40), by + 70, font('GochiHand', 66), '#ffffff', 1,
                      shadow=(2, 4, 6, 0.8))
        if self.km:
            mx, my = (ax + bx) / 2, (ay + by) / 2
            draw_text(c, self.km, mx + sh.R * 1.08, my - 10, font('GochiHand', 72), '#ffd84a', 1, rot=-90, shadow=(2, 4, 6, 0.8))
        if self.tiny:
            # the deepest borehole: a tiny notch at the surface
            tx, ty = sh.to_screen(0.0, 1.0, t)
            tx2, ty2 = sh.to_screen(0.0, 1.0 - 12 / 6371, t)
            p = skia.Paint(AntiAlias=True, Color4f=rgba('#ff3b30'), Style=skia.Paint.kStroke_Style, StrokeWidth=6,
                           StrokeCap=skia.Paint.kRound_Cap)
            pth = skia.Path(); pth.moveTo(tx, ty); pth.lineTo(tx2, ty2 + 0.5); c.drawPath(pth, p)
            draw_text(c, self.tiny, tx + 230, ty - 120, font('GochiHand', 64), '#ffffff', 1, shadow=(2, 4, 6, 0.8))
            ar = skia.Path(); ar.moveTo(tx + 150, ty - 110); ar.quadTo(tx + 60, ty - 100, tx + 12, ty - 14)
            c.drawPath(ar, skia.Paint(AntiAlias=True, Color4f=rgba('#ffffff'), Style=skia.Paint.kStroke_Style,
                                      StrokeWidth=5, StrokeCap=skia.Paint.kRound_Cap))


def cut_video(layers_fn, keys=None, R=380):
    sh = EarthCutShot(0, 5, R=R, cy=H * 0.43, intro='cut', keys=keys)
    return Video(5, [sh], layers_fn(sh), grain=0.01)


STILLS = {}


def still(f):
    STILLS[f.__name__] = f
    return f


@still
def s01():  # "If you started digging a hole in America ..."
    return map_video(-80, 38.5, 5.35, [
        FlagRegion(C('United States of America'), 'us', -5),
        Doll(DOLL, (-77.0, 37.2), -5, h=280, z_ref=5.35, exprs='determined', arms='hold', props=[(-5, 99, 'r', 'shovel')]),
        Label('New York', (-70.5, 47.0), -5, style='pencil', size=78, z_ref=5.35),
        cap('digging a hole in America'), ]), 1.0


@still
def s02():  # "Most people would probably say China."
    return globe_video(100, 32, 520, [
        GlobeRegion(['China'], -5, flag='cn', opacity=1.0),
        FlyText('CHINA?', 0.4, 4.6, pos=('s', W / 2, H * 0.17), size=170, glow='#ff2030'),
        cap('would probably say China.')]), 1.2


@still
def s03():  # "But let's find out."
    return cut_video(lambda sh: [CutOverlay(sh, -5, top='New York', bottom='?', draw=1.0),
                                 cap('But let\'s find out.')]), 1.0


@still
def s04():  # "... passed through the Earth's core ..."
    tn = Tunnel(0, 5)
    return Video(5, [tn], [Label('through the mantle...', ('s', W / 2, H * 0.20), -5, style='pencil', size=90),
                           cap('passed through the Earth\'s core,')], grain=0.01), 1.3


@still
def s05():  # "... you'd find yourself in the middle of the Indian Ocean."
    p = anti(NYC)
    return map_video(p[0], p[1] + 1.0, 6.2, [
        PinDrop(p, -5, h=120),
        Label('Indian Ocean', (p[0], p[1] + 3.2), -5, style='pencil', size=86, z_ref=6.2),
        Doll(DOLL, (p[0] + 3.4, p[1] - 1.6), -5, h=240, z_ref=6.2, exprs='shock', arms='shock', bob=True),
        cap('in the middle of the Indian Ocean.')]), 1.0


@still
def s06():  # "Okay, what about London?"
    return map_video(-2.5, 53.5, 6.2, [
        FlagRegion(C('United Kingdom'), 'gb', -5),
        PinDrop(LON, -5, h=100),
        Label('London', (LON[0] + 3.4, LON[1] - 1.3), -5, style='pencil', size=78, z_ref=6.2),
        cap('Okay, what about London?')]), 1.0


@still
def s07():  # "... near New Zealand. Except you'd still be in the ocean."
    p = anti(LON)
    return map_video(174.5, -45.5, 5.5, [
        FlagRegion(C('New Zealand'), 'nz', -5),
        PinDrop(p, -5, h=110),
        Label('still ocean...', (p[0] - 3.0, p[1] + 2.6), -5, style='pencil', size=76, z_ref=5.5),
        cap('you\'d still be in the ocean.')]), 1.0


@still
def s08():  # "... about 71 percent of Earth's surface is covered in water."
    return globe_video(-160, 0, 520, [
        FlyText('71%', 0.4, 4.6, pos=('s', W / 2, H * 0.17), size=230, glow='#2aa8ff'),
        Label('of Earth is water', ('s', W / 2, H * 0.25), 0.1, style='pencil', size=80),
        cap('is covered in water.')]), 1.3


@still
def s09():  # "Madrid, Spain ... New Zealand's North Island."
    p = anti(MAD)
    return map_video(174.0, -39.5, 5.9, [
        FlagRegion(C('New Zealand'), 'nz', -5),
        PinDrop(p, -5, h=110),
        FlagBadge('es', ('s', W * 0.28, H * 0.20), -5, w=200, exprs='happy', look=0.5, arms=True),
        Speech('Hola!', ('s', W * 0.28, H * 0.20 - 95), -5, 99, size=44),
        Label('from Madrid', ('s', W * 0.28, H * 0.20 + 120), -5, style='pencil', size=60),
        Label('North Island', (p[0] + 4.5, p[1] + 1.5), -5, style='pencil', size=76, z_ref=5.9),
        cap('on New Zealand\'s North Island.')]), 1.0


@still
def s10():  # "These opposite points on Earth are called antipodes."
    def lay(sh):
        return [CutOverlay(sh, -5, angle=62, top='Beijing', bottom='Argentina', labels=False),
                FlyText('ANTIPODES', 0.4, 4.6, pos=('s', W / 2, H * 0.13), size=150, glow='#c15cff'),
                FlagBadge('cn', ('s', W * 0.80, H * 0.22), -5, w=160, exprs='surprised', look=-0.5),
                FlagBadge('ar', ('s', W * 0.20, H * 0.60), -5, w=160, exprs='surprised', look=0.5),
                cap('are called antipodes.')]
    return cut_video(lay), 1.2


@still
def s11():  # "... 12,742 kilometres ... almost as hot as the surface of the Sun."
    def lay(sh):
        return [CutOverlay(sh, -5, labels=False, top='', km='12,742 km'),
                Label('~5,200°C', ('s', W * 0.30, H * 0.47), -5, style='pencil', size=80, color='#fff2b0'),
                FlyText('AS HOT AS THE SUN', 0.4, 4.6, pos=('s', W / 2, H * 0.14), size=96, glow='#ff7a00'),
                cap('as hot as the surface of the Sun.')]
    return cut_video(lay), 1.2


@still
def s12():  # "... deepest hole humans have ever drilled is only about 12 kilometres deep."
    def lay(sh):
        return [CutOverlay(sh, -5, labels=False, draw=0.0, tiny='only 12 km!'),
                cap('only about 12 kilometres deep.')]
    return cut_video(lay, keys=[dict(t=0, zoom=3.2, fx=0.0, fy=0.86)]), 1.0


@still
def s13():  # "... I'd probably recommend taking a plane."
    return map_video(130, 20, 3.4, [
        FlagRegion(C('China'), 'cn', -5),
        Vehicle(P('b17'), [(116.4, 39.9), (150, 10), (175, -15)], -1, 9, move=(-1, 6), kind='plane', h=170,
                z_ref=3.4, alt_z=5.5, props=[(0.245, 0.19, 0.075), (0.385, 0.17, 0.075), (0.615, 0.17, 0.075),
                                             (0.755, 0.19, 0.075)], curve=0.1),
        Label('to Argentina', ('s', W * 0.60, H * 0.66), -5, style='pencil', size=80),
        cap('recommend taking a plane.')]), 2.2


def run(names):
    fnt = ImageFont.truetype(os.path.join(A, 'fonts', 'Roboto-Bold.ttf'), 22)
    tiles = []
    for n in names:
        v, t = STILLS[n]()
        im = Image.fromarray(v.frame(t)).resize((360, 640), Image.LANCZOS)
        tile = Image.new('RGB', (360, 680), (20, 20, 20)); tile.paste(im, (0, 40))
        ImageDraw.Draw(tile).text((8, 8), n, fill='#7fffb0', font=fnt)
        tile.save(os.path.join(OUT, f'{n}.jpg'), quality=90)
        print(n, flush=True)
    allt = [Image.open(os.path.join(OUT, f'{n}.jpg')) for n in sorted(STILLS)]
    for k in range(0, len(allt), 5):
        B = Image.new('RGB', (360 * 5, 680), (20, 20, 20))
        for i, im in enumerate(allt[k:k + 5]):
            B.paste(im, (360 * i, 0))
        B.save(os.path.join(OUT, f'board_{k // 5 + 1}.jpg'), quality=88)


if __name__ == '__main__':
    run(sys.argv[1:] or sorted(STILLS))
