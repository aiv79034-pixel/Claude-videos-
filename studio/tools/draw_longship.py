"""Draws our own Viking longship sticker (side view, facing right) -> assets/props_v3/longship.png
Hand-built vector art: curved plank hull, dragon-head prow, curled stern, shield row, oars, striped square sail."""
import os, sys, math
import numpy as np
import skia

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'assets', 'props_v3', 'longship.png')
W, H = 900, 760
INK = skia.Color4f(0.13, 0.08, 0.05, 1)


def C(h, a=1.0):
    h = h.lstrip('#'); return skia.Color4f(int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


def P(color=None, stroke=None, a=1.0, shader=None, cap=skia.Paint.kRound_Cap):
    p = skia.Paint(AntiAlias=True)
    if shader is not None:
        p.setShader(shader)
    else:
        p.setColor4f(C(color, a) if isinstance(color, str) else color)
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeCap(cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


def lin(x0, y0, x1, y1, cols, pos=None):
    return skia.GradientShader.MakeLinear([skia.Point(x0, y0), skia.Point(x1, y1)], [C(c) for c in cols], pos)


def draw(cv):
    WL = 560          # waterline
    # ---------------- rigging behind the sail
    for (x, y) in [(150, 470), (735, 455)]:
        cv.drawLine(450, 95, x, y, P('#3b2414', stroke=4))
    # ---------------- mast + yard
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(438, 70, 462, 500), 8, 8), P(shader=lin(438, 0, 462, 0, ['#9a6232', '#6a3d1c'])))
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(438, 70, 462, 500), 8, 8), P(INK, stroke=5))
    # ---------------- sail (billowing, vertical red/white stripes)
    sail = skia.Path()
    sail.moveTo(205, 118)
    sail.cubicTo(330, 104, 570, 104, 695, 118)          # top under the yard
    sail.cubicTo(735, 230, 735, 330, 700, 420)          # right edge billows out
    sail.cubicTo(560, 448, 340, 448, 200, 420)          # bottom
    sail.cubicTo(172, 320, 172, 220, 205, 118)          # left edge
    cv.save(); cv.clipPath(sail, doAntiAlias=True)
    n = 7
    for i in range(n):
        x0 = 170 + i * (580 / n)
        cv.drawRect(skia.Rect.MakeLTRB(x0, 90, x0 + 580 / n + 1, 460), P('#c8262c' if i % 2 == 0 else '#f6efe0'))
    # cloth shading: light from upper-left, belly shadow, fold lines
    cv.drawPath(sail, P(shader=skia.GradientShader.MakeLinear([skia.Point(170, 0), skia.Point(740, 0)],
                [C('#ffffff', 0.18), C('#ffffff', 0.0), C('#000000', 0.0), C('#000000', 0.28)], [0, 0.35, 0.6, 1])))
    cv.drawPath(sail, P(shader=skia.GradientShader.MakeLinear([skia.Point(0, 110), skia.Point(0, 440)],
                [C('#000000', 0.0), C('#000000', 0.0), C('#000000', 0.22)], [0, 0.6, 1])))
    for fx in (300, 450, 600):
        f = skia.Path(); f.moveTo(fx, 130); f.cubicTo(fx + 18, 230, fx + 18, 330, fx + 4, 430)
        cv.drawPath(f, P('#000000', stroke=6, a=0.10))
    cv.restore()
    cv.drawPath(sail, P(INK, stroke=6))
    # yard on top
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(180, 98, 720, 122), 10, 10), P(shader=lin(0, 98, 0, 122, ['#a76a36', '#6a3d1c'])))
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(180, 98, 720, 122), 10, 10), P(INK, stroke=5))
    # mast top + small pennant
    pen = skia.Path(); pen.moveTo(462, 58); pen.cubicTo(500, 52, 520, 68, 548, 62); pen.lineTo(462, 84); pen.close()
    cv.drawPath(pen, P('#c8262c')); cv.drawPath(pen, P(INK, stroke=4))
    cv.drawLine(450, 40, 450, 100, P(INK, stroke=7))
    # ---------------- oars (behind the hull, slanting back into the water)
    for i in range(8):
        x = 215 + i * 62
        cv.drawLine(x, 520, x - 70, WL + 95, P('#4a2a12', stroke=9))
        cv.drawLine(x, 520, x - 70, WL + 95, P('#8a5a2e', stroke=4))
        blade = skia.Path(); bx, by = x - 70, WL + 95
        blade.addOval(skia.Rect.MakeXYWH(bx - 16, by - 6, 30, 16))
        cv.drawPath(blade, P('#8a5a2e')); cv.drawPath(blade, P(INK, stroke=3))
    # ---------------- hull
    hull = skia.Path()
    hull.moveTo(95, 430)                                   # stern top
    hull.cubicTo(120, 520, 200, 600, 330, 604)             # stern belly
    hull.lineTo(560, 604)
    hull.cubicTo(700, 600, 780, 520, 805, 428)             # bow belly up
    hull.cubicTo(700, 470, 600, 482, 450, 484)             # gunwale (sheer line) back
    hull.cubicTo(300, 482, 200, 470, 95, 430)
    hull.close()
    cv.drawPath(hull, P(shader=lin(0, 440, 0, 604, ['#b3753c', '#8a5226', '#5e3416'])))
    cv.save(); cv.clipPath(hull, doAntiAlias=True)
    for k in range(1, 5):            # overlapping clinker planks
        pl = skia.Path(); o = k * 26
        pl.moveTo(80, 430 + o * 0.9); pl.cubicTo(250, 490 + o, 650, 492 + o, 820, 428 + o * 0.9)
        cv.drawPath(pl, P('#3a1f0c', stroke=4, a=0.75))
        pl2 = skia.Path(); pl2.moveTo(80, 434 + o * 0.9); pl2.cubicTo(250, 494 + o, 650, 496 + o, 820, 432 + o * 0.9)
        cv.drawPath(pl2, P('#e0a56a', stroke=2.5, a=0.45))
    for x in range(140, 800, 46):     # rivets
        cv.drawCircle(x, 500 + 0.0004 * (x - 450) ** 2 * -1 + 0, 3.2, P('#2b170a', a=0.6))
    cv.drawRect(skia.Rect.MakeLTRB(60, 400, 820, 620), P(shader=skia.GradientShader.MakeLinear(
        [skia.Point(60, 0), skia.Point(820, 0)], [C('#ffffff', 0.10), C('#ffffff', 0.0), C('#000000', 0.0), C('#000000', 0.18)], [0, 0.35, 0.6, 1])))
    cv.restore()
    cv.drawPath(hull, P(INK, stroke=6))
    # gunwale rail
    rail = skia.Path(); rail.moveTo(95, 430); rail.cubicTo(200, 470, 300, 482, 450, 484); rail.cubicTo(600, 482, 700, 470, 805, 428)
    cv.drawPath(rail, P('#c98a4c', stroke=12)); cv.drawPath(rail, P(INK, stroke=4))
    # ---------------- shields along the rail
    cols = ['#e8b830', '#c8262c', '#f3ead8', '#2f5fa8']
    for i in range(10):
        x = 175 + i * 55
        y = 470 - 0.00025 * (x - 450) ** 2 * -1 - 0.00028 * (x - 450) ** 2 + 8
        r = 26
        cv.drawCircle(x + 2, y + 4, r, P('#000000', a=0.25))
        cv.drawCircle(x, y, r, P(cols[i % 4]))
        if cols[i % 4] in ('#e8b830', '#f3ead8'):        # painted quarters
            q = skia.Path(); q.moveTo(x, y); q.arcTo(skia.Rect.MakeXYWH(x - r, y - r, 2 * r, 2 * r), -90, 90, False); q.close()
            cv.drawPath(q, P('#c8262c', a=0.85))
            q2 = skia.Path(); q2.moveTo(x, y); q2.arcTo(skia.Rect.MakeXYWH(x - r, y - r, 2 * r, 2 * r), 90, 90, False); q2.close()
            cv.drawPath(q2, P('#c8262c', a=0.85))
        cv.drawCircle(x - 7, y - 8, r * 0.45, P('#ffffff', a=0.18))
        cv.drawCircle(x, y, r, P(INK, stroke=4.5))
        cv.drawCircle(x, y, r - 5, P('#5a3a1a', stroke=2, a=0.6))
        cv.drawCircle(x, y, 7, P('#d9c27a')); cv.drawCircle(x, y, 7, P(INK, stroke=3))
    # ---------------- dragon-head prow
    neck = skia.Path()
    neck.moveTo(790, 440); neck.cubicTo(830, 380, 820, 300, 790, 250)
    neck.cubicTo(775, 225, 785, 195, 812, 188)            # up to the head
    cv.drawPath(neck, P(INK, stroke=34)); cv.drawPath(neck, P('#9a5f2c', stroke=24))
    cv.drawPath(neck, P('#c98a4c', stroke=7, a=0.7))
    head = skia.Path()
    head.moveTo(790, 205); head.cubicTo(800, 168, 840, 160, 868, 176)   # skull
    head.lineTo(892, 196); head.cubicTo(880, 206, 860, 208, 846, 206)  # snout tip + upper jaw
    head.lineTo(872, 222); head.cubicTo(850, 232, 820, 230, 800, 222)  # lower jaw
    head.close()
    cv.drawPath(head, P(shader=lin(790, 170, 890, 230, ['#b3753c', '#7a4520'])))
    cv.drawPath(head, P(INK, stroke=5))
    horn = skia.Path(); horn.moveTo(812, 176); horn.cubicTo(800, 150, 785, 140, 770, 140)
    cv.drawPath(horn, P(INK, stroke=10)); cv.drawPath(horn, P('#d9c27a', stroke=5))
    cv.drawCircle(842, 186, 7, P('#ffe14d')); cv.drawCircle(842, 186, 7, P(INK, stroke=3)); cv.drawCircle(844, 186, 2.6, P(INK))
    for k in range(3):   # neck scales
        cv.drawCircle(808 - k * 4, 290 + k * 45, 6, P('#d9c27a', a=0.8))
    # ---------------- curled stern
    tail = skia.Path()
    tail.moveTo(100, 440); tail.cubicTo(70, 380, 60, 300, 95, 255)
    tail.cubicTo(120, 222, 160, 236, 150, 270); tail.cubicTo(142, 292, 115, 285, 120, 266)
    cv.drawPath(tail, P(INK, stroke=30)); cv.drawPath(tail, P('#9a5f2c', stroke=20)); cv.drawPath(tail, P('#c98a4c', stroke=6, a=0.7))
    # ---------------- foam at the waterline
    for x, rw in [(160, 60), (300, 80), (470, 90), (640, 80), (780, 55)]:
        cv.drawOval(skia.Rect.MakeXYWH(x - rw / 2, 592, rw, 22), P('#ffffff', a=0.85))
        cv.drawOval(skia.Rect.MakeXYWH(x - rw / 2, 592, rw, 22), P('#a9d8e8', stroke=3, a=0.8))


def main():
    s = skia.Surface.MakeRaster(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
    cv = s.getCanvas(); cv.clear(skia.Color4f(0, 0, 0, 0))
    cv.translate(0, 40)
    draw(cv)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    s.makeImageSnapshot().save(OUT, skia.kPNG)
    if len(sys.argv) > 1:   # preview on a sea colour
        s2 = skia.Surface(W, H); c2 = s2.getCanvas(); c2.clear(skia.Color(40, 110, 140)); c2.drawImage(s.makeImageSnapshot(), 0, 0)
        s2.makeImageSnapshot().save(sys.argv[1], skia.kJPEG)


if __name__ == '__main__':
    main()
