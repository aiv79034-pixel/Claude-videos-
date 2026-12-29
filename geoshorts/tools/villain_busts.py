#!/usr/bin/env python3
"""Hand-built cartoon bust portraits (reference-style: elongated cel-shaded heads, thin ink line,
head + shoulders, soft drop shadow) for the villains Short. Original drawings, written as SVG.
Usage: python3 tools/villain_busts.py OUTDIR   -> OUTDIR/<name>.svg  (render with svg2png)"""
import sys, os

INK = '#17131a'
SW = 5.5


def hx(c):
    c = c.lstrip('#'); return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def mix(c, d, k):
    a, b = hx(c), hx(d); return '#%02x%02x%02x' % tuple(round(a[i] + (b[i] - a[i]) * k) for i in range(3))


def dark(c, k=.3): return mix(c, '#140a1e', k)
def light(c, k=.3): return mix(c, '#ffffff', k)


def P(d, fill, sw=SW, extra=''):
    st = f'stroke="{INK}" stroke-width="{sw}"' if sw else 'stroke="none"'
    return f'<path d="{d}" fill="{fill}" {st} stroke-linejoin="round" stroke-linecap="round" {extra}/>'


def L(d, sw=4, col=INK, op=1):
    return f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round" opacity="{op}"/>'


def head_d(w=172, top=196, chin=692, jaw=.36):
    c = 500
    return (f'M{c},{top} C{c+w*.82},{top} {c+w},{top+95} {c+w},{top+215} '
            f'C{c+w},{top+335} {c+w*.78},{chin-70} {c+w*jaw},{chin-12} C{c+w*.18},{chin+3} {c-w*.18},{chin+3} {c-w*jaw},{chin-12} '
            f'C{c-w*.78},{chin-70} {c-w},{top+335} {c-w},{top+215} C{c-w},{top+95} {c-w*.82},{top} {c},{top} Z')


class Bust:
    def __init__(s, name, skin, w=172, top=196, chin=692, jaw=.36):
        s.name, s.skin, s.w, s.top, s.chin, s.jaw = name, skin, w, top, chin, jaw
        s.back, s.body, s.face, s.front = [], [], [], []
        s.hd = head_d(w, top, chin, jaw)

    # ---- standard parts
    def shoulders(s, col, wide=1.0, y=772):
        a = 330 * wide
        s.body.append(P(f'M{500-a-10},1010 C{500-a},{y+80} {500-a*.7},{y+20} {500-a*.42},{y} L{500+a*.42},{y} '
                        f'C{500+a*.7},{y+20} {500+a},{y+80} {500+a+10},1010 Z', col))
        s.body.append(f'<path d="M{500+a*.15},{y+6} C{500+a*.7},{y+30} {500+a*.95},{y+90} {500+a+6},1010 L{500+a*.25},1010 Z" fill="{dark(col,.35)}" opacity=".45"/>')

    def neck(s, col=None, nw=58, y0=600, y1=800):
        col = col or s.skin
        s.body.append(P(f'M{500-nw},{y0} L{500-nw-6},{y1} L{500+nw+6},{y1} L{500+nw},{y0} Z', col))
        s.body.append(f'<path d="M{500-nw-4},{s.chin-40} C{500-nw},{s.chin+40} {500+nw},{s.chin+40} {500+nw+4},{s.chin-40} L{500+nw+6},{y1} L{500+nw-30},{y1} Z" fill="{dark(col,.4)}" opacity=".35"/>')

    def ears(s, col=None, y=440):
        col = col or s.skin
        for sg in (-1, 1):
            x = 500 + sg * (s.w - 4)
            s.body.append(P(f'M{x},{y-48} C{x+sg*40},{y-62} {x+sg*44},{y+30} {x+sg*6},{y+52} Z', col))
            s.body.append(L(f'M{x+sg*8},{y-30} C{x+sg*26},{y-34} {x+sg*26},{y+16} {x+sg*8},{y+24}', 3, dark(col, .45)))

    def head(s, col=None, shade=.32, hilite=.22):
        col = col or s.skin
        s.face.append(P(s.hd, col))
        cid = f'c_{s.name}'
        s.face.append(f'<clipPath id="{cid}"><path d="{s.hd}"/></clipPath><g clip-path="url(#{cid})">'
                      f'<path d="M548,120 C690,260 690,560 520,760 L820,760 L820,120 Z" fill="{dark(col,.5)}" opacity="{shade}"/>'
                      f'<path d="M{500-s.w},560 C{500-s.w*.6},{s.chin+10} {500+s.w*.6},{s.chin+10} {500+s.w},560 L{500+s.w},800 L{500-s.w},800 Z" fill="{dark(col,.5)}" opacity="{shade*.45}"/>'
                      f'<ellipse cx="438" cy="{s.top+95}" rx="70" ry="34" fill="#fff" opacity="{hilite}" transform="rotate(-18 438 {s.top+95})"/>'
                      f'<ellipse cx="400" cy="520" rx="34" ry="22" fill="{light(col,.4)}" opacity="{hilite*.8}"/></g>')
        s.face.append(f'<path d="{s.hd}" fill="none" stroke="{INK}" stroke-width="{SW}"/>')

    def eyes(s, y=448, iris='#6f7c78', white='#f6f4ee', gap=78, ew=44, angry=1.0, glow=None, brows=True, browcol=None, sockets=None):
        for sg in (-1, 1):
            x = 500 + sg * gap
            if sockets:
                s.face.append(f'<ellipse cx="{x}" cy="{y}" rx="{ew+18}" ry="34" fill="{sockets}" opacity=".55"/>')
            d = f'M{x-ew},{y+2} C{x-ew*.5},{y-21} {x+ew*.5},{y-21} {x+ew},{y+2} C{x+ew*.5},{y+15} {x-ew*.5},{y+15} {x-ew},{y+2} Z'
            ei = f'e_{s.name}{sg}'
            s.face.append(P(d, white, 3.5))
            s.face.append(f'<clipPath id="{ei}"><path d="{d}"/></clipPath><g clip-path="url(#{ei})">'
                          f'<circle cx="{x-sg*4}" cy="{y}" r="14" fill="{iris}" stroke="{INK}" stroke-width="2.5"/>'
                          f'<circle cx="{x-sg*4}" cy="{y}" r="6" fill="{INK}"/><circle cx="{x-sg*4-4}" cy="{y-5}" r="3" fill="#fff"/>'
                          f'<path d="M{x-ew},{y-30} L{x+ew},{y-30} L{x+ew},{y-4+sg*7*angry} L{x-ew},{y-4-sg*7*angry} Z" fill="{s.skin}" opacity=".0"/></g>')
            # upper lid (angry slant: inner side lower)
            s.face.append(L(f'M{x-ew-4},{y+4} C{x-ew*.45},{y-22+sg*6*angry} {x+ew*.45},{y-22-sg*6*angry} {x+ew+4},{y+2}', 6.5))
            if brows:
                bc = browcol or dark(s.skin, .6)
                inner, outer = x - sg * (ew - 2), x + sg * (ew + 14)
                s.face.append(P(f'M{outer},{y-44-12*angry} Q{(inner+outer)/2},{y-52-6*angry} {inner},{y-28+4*angry} '
                                f'L{inner+sg*2},{y-18+4*angry} Q{(inner+outer)/2},{y-38-4*angry} {outer},{y-36-12*angry} Z', bc, 3))
            if glow:
                s.face.append(f'<path d="{d}" fill="{glow}" filter="url(#glow)" opacity=".9"/>')

    def nose(s, y=470, col=None):
        c = dark(col or s.skin, .5)
        s.face.append(L(f'M494,{y} C488,{y+45} 474,{y+62} 486,{y+72} C496,{y+78} 512,{y+78} 522,{y+70}', 4, c))

    def mouth(s, d, sw=4.5, col=INK):
        s.face.append(L(d, sw, col))

    def svg(s):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1000" viewBox="0 0 1000 1000"><defs>'
                f'<filter id="ds" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="9" dy="12" stdDeviation="7" flood-color="#000" flood-opacity=".45"/></filter>'
                f'<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
                f'</defs><g filter="url(#ds)">{"".join(s.back + s.body + s.face + s.front)}</g></svg>')


B = {}

# ---------------- JOKER
j = Bust('joker', '#f3f1ec', w=165, top=210)
j.shoulders('#6b36a6'); j.neck('#efece6', 52)
j.body += [P('M430,772 L500,905 L570,772 Z', '#f4f4f0'), P('M454,772 L500,860 L546,772 Z', '#2f9a48'),
           P('M490,792 L510,792 L516,880 L500,905 L484,880 Z', '#1f6e33', 3),
           P('M410,772 L470,772 L500,905 L430,860 Z', '#4a2380', 3.5), P('M590,772 L530,772 L500,905 L570,860 Z', '#4a2380', 3.5)]
j.ears(); j.head()
j.front.append(P('M318,420 C290,230 370,150 500,150 C640,150 718,230 684,420 C676,330 650,286 610,272 C578,300 540,262 500,286 C460,260 420,300 392,272 C350,288 328,330 318,420 Z', '#3ea548'))
j.front.append(L('M380,200 C420,180 470,182 500,200 M520,186 C570,176 620,196 650,240 M360,250 C390,226 420,222 440,230', 3.5, '#20702c'))
j.eyes(iris='#7d8a7a', sockets='#7a7486', angry=.8)
j.nose()
j.face += [P('M372,566 C420,612 580,612 628,566 C600,646 400,646 372,566 Z', '#7e1020', 4.5),
           P('M392,578 C440,604 560,604 608,578 C600,594 400,594 392,578 Z', '#f4efe6', 2.5),
           L('M340,540 C352,560 362,566 372,566 M660,540 C648,560 638,566 628,566', 5, '#b3122a'),
           L('M372,566 C420,592 580,592 628,566', 4)]
B['joker'] = j

# ---------------- VENOM
v = Bust('venom', '#22232d', w=186, top=190, chin=700, jaw=.4)
v.shoulders('#1e1f28', 1.08); v.neck('#1e1f28', 74)
v.body.append(L('M500,800 L500,960 M500,840 C440,830 360,840 280,880 M500,840 C560,830 640,840 720,880 M500,880 C430,900 380,930 340,980 M500,880 C570,900 620,930 660,980 M500,810 C470,790 430,780 400,778 M500,810 C530,790 570,780 600,778', 9, '#eef0f4'))
v.head(shade=.35, hilite=.0)
v.face.append('<path d="M360,250 C400,215 450,205 500,206" fill="none" stroke="#9aa6c8" stroke-width="10" stroke-linecap="round" opacity=".7"/>')
for sg in (-1, 1):
    v.face.append(P(f'M{500+sg*18},430 C{500+sg*60},388 {500+sg*140},352 {500+sg*176},330 C{500+sg*170},400 {500+sg*120},462 {500+sg*30},470 Z', '#f5f6f2', 5))
v.face.append(P('M340,548 C400,500 600,500 660,548 C640,670 360,670 340,548 Z', '#5b0c1a', 5))
tt = ''
for i in range(11):
    x = 355 + i * 29; t = 520 + abs(i - 5) ** 1.6 * 1.6
    tt += f'M{x},{t+8} L{x+14},{t+44} L{x+28},{t+8} Z '
for i in range(9):
    x = 372 + i * 29; t = 640 - abs(i - 4) ** 1.6 * 2.2
    tt += f'M{x},{t-4} L{x+14},{t-38} L{x+28},{t-4} Z '
v.face.append(P(tt, '#f4efe2', 2.5))
v.face.append(P('M440,610 C420,680 380,720 330,730 C350,700 360,660 400,600 Z', '#e0637a', 4))
B['venom'] = v

# ---------------- LOKI
l = Bust('loki', '#f1c8a8', w=160, top=206, chin=690)
l.back.append(P('M300,360 C280,200 380,150 500,150 C620,150 722,200 700,360 L736,830 L628,840 L606,560 L394,560 L372,840 L264,830 Z', '#1b1a22'))
l.shoulders('#2b7d40'); l.neck(nw=50)
l.body += [P('M200,860 C260,800 330,780 400,778 L600,778 C670,780 740,800 800,860 L790,890 C730,836 660,820 600,818 L400,818 C340,820 270,836 210,890 Z', '#e0b43c', 4),
           L('M330,900 L340,1000 M380,890 L386,1000 M620,890 L614,1000 M670,900 L660,1000', 10, '#141414')]
l.ears(); l.head()
l.front.append(P('M330,400 C320,300 380,260 440,250 C430,310 410,360 360,400 L346,560 L326,560 Z', '#1b1a22'))
l.front.append(P('M670,400 C680,300 620,260 560,250 C570,310 590,360 640,400 L654,560 L674,560 Z', '#1b1a22'))
l.front.append(P('M318,350 C340,250 410,214 500,214 C590,214 660,250 682,350 L664,362 C630,306 570,292 500,292 C430,292 370,306 336,362 Z', '#e3b43a'))
l.front.append(P('M470,292 L500,350 L530,292 Z', '#e3b43a', 4.5))
for sg in (-1, 1):
    l.front.append(P(f'M{500+sg*80},228 C{500+sg*120},170 {500+sg*120},100 {500+sg*90},40 C{500+sg*150},90 {500+sg*165},170 {500+sg*128},246 Z', '#e8bb3e'))
    l.front.append(L(f'M{500+sg*100},210 C{500+sg*126},160 {500+sg*120},110 {500+sg*102},74', 4, '#a57a1a'))
l.front.append(L('M340,330 C390,280 610,280 660,330', 4, '#a57a1a'))
l.eyes(iris='#3f9a5a', angry=1.1, browcol='#1b1a22')
l.nose(col='#e0a888')
l.mouth('M440,596 C470,606 520,604 562,580', 5)
l.mouth('M548,586 C556,582 562,578 566,574', 4)
B['loki'] = l

# ---------------- GREEN GOBLIN
g = Bust('green_goblin', '#79bf45', w=170, top=210, chin=698)
g.shoulders('#6a34a0'); g.neck(nw=52)
g.body += [P('M380,772 C420,820 580,820 620,772 L640,800 C580,860 420,860 360,800 Z', '#4e2480', 4)]
for sg in (-1, 1):
    g.body.append(P(f'M{500+sg*160},400 L{500+sg*310},320 L{500+sg*170},500 Z', '#79bf45'))
    g.body.append(L(f'M{500+sg*176},420 L{500+sg*270},350', 3.5, '#3f7a22'))
g.head()
g.front.append(P('M300,400 C270,220 380,150 520,150 C650,155 730,230 704,400 C680,320 630,282 500,282 C390,282 330,320 300,400 Z', '#6c33a8'))
g.front.append(P('M610,168 C700,130 780,150 812,230 C770,214 724,222 700,268 C680,220 650,190 610,168 Z', '#6c33a8'))
g.front.append(L('M360,250 C420,220 520,214 600,236', 4, '#45207a'))
g.eyes(iris='#d01818', white='#f2d42a', angry=1.3, browcol='#2f5a18')
g.face.append(P('M500,450 L470,560 C490,570 512,570 530,560 Z', '#86cc50', 4))
g.face += [P('M368,588 C430,660 570,660 632,580 C570,612 430,616 368,588 Z', '#3a0e10', 4.5),
           P('M384,596 C440,618 560,616 616,590 L606,612 C556,632 444,634 392,612 Z', '#f2ead4', 2.5),
           L('M430,604 L432,626 M470,610 L470,632 M510,610 L510,632 M550,606 L548,628', 2.5)]
B['green_goblin'] = g

# ---------------- THANOS
t = Bust('thanos', '#9a6cc4', w=186, top=200, chin=712, jaw=.46)
t.shoulders('#2c4fa8', 1.12); t.neck(nw=72)
t.body += [P('M200,880 C250,800 340,770 420,770 L580,770 C660,770 750,800 800,880 L760,920 C700,850 640,830 580,826 L420,826 C360,830 300,850 240,920 Z', '#e6b22a'),
           P('M430,826 L500,900 L570,826 Z', '#e6b22a', 4), L('M300,840 L330,900 M700,840 L670,900', 4, '#9a7414')]
t.ears(); t.head(shade=.38)
t.face += [L('M380,250 C420,236 460,234 480,240 M520,240 C540,234 580,236 620,250', 3.5, dark('#9a6cc4', .45), .7)]
t.eyes(iris='#6a5a8a', angry=1.2, browcol=dark('#9a6cc4', .55), ew=40)
t.nose()
t.mouth('M440,600 C470,592 530,592 560,600', 5)
t.face += [L('M458,628 L456,700 M486,632 L486,708 M514,632 L514,708 M542,628 L544,700', 5, dark('#9a6cc4', .55))]
B['thanos'] = t

# ---------------- DOCTOR DOOM
d = Bust('doom', '#b8bfc8', w=164, top=214, chin=690)
hood = 'M230,1010 C220,620 250,260 500,150 C750,260 780,620 770,1010 Z'
d.back.append(P(hood, '#2c6b3c'))
d.back.append('<path d="M500,150 C740,260 770,620 770,1010 L620,1010 C640,600 620,320 500,150 Z" fill="#163e22" opacity=".45"/>')
d.shoulders('#2c6b3c'); d.neck('#8c949e', 60)
d.body += [P('M340,780 C400,760 600,760 660,780 L690,860 C600,840 400,840 310,860 Z', '#9aa2ac'),
           '<circle cx="360" cy="815" r="9" fill="#555c66"/><circle cx="430" cy="806" r="9" fill="#555c66"/><circle cx="570" cy="806" r="9" fill="#555c66"/><circle cx="640" cy="815" r="9" fill="#555c66"/>']
d.head(shade=.35, hilite=.35)
d.face += [L('M500,220 L500,690', 4, '#6d747e'),
           L('M350,560 C400,560 420,580 440,640 M650,560 C600,560 580,580 560,640', 4, '#6d747e'),
           P('M372,392 L478,404 L478,420 L378,416 Z', '#555c66', 4), P('M628,392 L522,404 L522,420 L622,416 Z', '#555c66', 4),
           P('M384,440 L470,448 L466,468 L390,462 Z', '#101418', 4), P('M616,440 L530,448 L534,468 L610,462 Z', '#101418', 4),
           '<path d="M396,446 L462,452 L460,462 L400,458 Z M604,446 L538,452 L540,462 L600,458 Z" fill="#5dff9a" filter="url(#glow)"/>',
           P('M420,592 L580,592 L576,610 L424,610 Z', '#101418', 4),
           L('M470,500 L470,560 M530,500 L530,560', 3.5, '#6d747e')]
d.front.append(P('M500,150 C750,260 780,620 770,1010 L700,1010 C700,700 690,420 664,340 C630,250 570,214 500,214 C430,214 370,250 336,340 C310,420 300,700 300,1010 L230,1010 C220,620 250,260 500,150 Z', '#2f7240'))
d.front.append(L('M336,340 C370,250 430,214 500,214 C570,214 630,250 664,340', 3, '#164022'))
B['doom'] = d

# ---------------- BANE
b = Bust('bane', '#d9a585', w=182, top=198, chin=702, jaw=.44)
b.shoulders('#24242c', 1.18); b.neck('#24242c', 84)
b.body += [L('M330,600 C250,700 260,800 330,860 M670,600 C750,700 740,800 670,860', 12, '#3a9a4a'),
           L('M330,600 C250,700 260,800 330,860 M670,600 C750,700 740,800 670,860', 4, '#1e5a28', .6)]
b.head('#26262e', shade=.3, hilite=.14)
for sg in (-1, 1):
    b.face.append(P(f'M{500+sg*20},416 C{500+sg*70},398 {500+sg*130},404 {500+sg*144},440 C{500+sg*130},486 {500+sg*60},486 {500+sg*22},468 Z', b.skin, 4))
b.skin_save = b.skin
b.eyes(iris='#7a5a38', angry=1.3, gap=80, ew=38, browcol='#26262e')
b.face += [P('M432,556 C460,540 540,540 568,556 L560,640 C530,656 470,656 440,640 Z', b.skin, 4),
           L('M456,600 C480,592 520,592 544,600', 4.5),
           L('M500,206 L500,410 M380,240 C420,330 440,380 460,412 M620,240 C580,330 560,380 540,412', 3.5, '#4a4a56'),
           L('M490,250 L510,250 M490,290 L510,290 M490,330 L510,330 M490,370 L510,370', 3, '#6a6a76')]
B['bane'] = b

# ---------------- MAGNETO
m = Bust('magneto', '#efc6a4', w=162, top=212, chin=694)
m.back.append(P('M230,1010 C230,840 300,780 400,770 L600,770 C700,780 770,840 770,1010 Z', '#c4202e'))
m.shoulders('#5a2a86', .92); m.neck(nw=50)
m.body.append(P('M400,772 L500,850 L600,772 Z', '#3e1a62', 4))
m.ears(); m.head()
m.eyes(iris='#4a7cc8', angry=1.0, browcol='#c8c2bc')
m.nose()
m.mouth('M450,600 C480,596 520,596 550,602', 5)
m.face += [L('M420,560 C430,580 440,590 446,598 M580,560 C570,580 560,590 554,598', 3, dark('#efc6a4', .4), .8)]
helm = ('M290,560 C262,260 372,150 500,150 C628,150 738,260 710,560 L676,600 C668,520 666,440 650,380 '
        'C620,330 560,320 500,320 C440,320 380,330 350,380 C334,440 332,520 324,600 Z')
m.front.append(P(helm, '#c8202e'))
m.front.append('<path d="M500,150 C628,150 738,260 710,560 L676,600 C668,520 666,440 650,380 C640,300 600,200 500,150 Z" fill="#7a0a16" opacity=".35"/>')
m.front += [L('M500,152 L500,318', 5), P('M480,160 L500,140 L520,160 L512,318 L488,318 Z', '#e23444', 4),
            L('M350,380 C380,330 440,320 500,320 C560,320 620,330 650,380', 6, '#7a0a16'),
            '<ellipse cx="410" cy="220" rx="44" ry="20" fill="#fff" opacity=".3" transform="rotate(-30 410 220)"/>']
B['magneto'] = m

# ---------------- ULTRON
u = Bust('ultron', '#c6ccd4', w=158, top=200, chin=700, jaw=.3)
u.shoulders('#b0b7c1', 1.05); u.neck('#8a919c', 46)
u.body += [L('M470,640 L470,780 M500,640 L500,780 M530,640 L530,780', 6, '#5a616c'),
           P('M300,800 C380,770 620,770 700,800 L680,860 C600,830 400,830 320,860 Z', '#d4dae2', 4),
           '<circle cx="500" cy="900" r="34" fill="#2a2e36" stroke="#17131a" stroke-width="5"/><circle cx="500" cy="900" r="20" fill="#ff3b30" filter="url(#glow)"/>']
u.head(shade=.4, hilite=.4)
u.face += [L('M500,204 L500,330 M380,300 C420,280 460,276 500,276 C540,276 580,280 620,300', 4, '#7d8590'),
           L('M352,500 C380,580 420,640 470,690 M648,500 C620,580 580,640 530,690', 4, '#7d8590'),
           P('M382,432 L476,462 L470,482 L384,458 Z', '#2a2e36', 4), P('M618,432 L524,462 L530,482 L616,458 Z', '#2a2e36', 4),
           '<path d="M392,440 L468,465 L465,474 L392,452 Z M608,440 L532,465 L535,474 L608,452 Z" fill="#ff3b30" filter="url(#glow)"/>',
           P('M400,580 L430,606 L460,580 L500,610 L540,580 L570,606 L600,580 L592,616 L560,640 L530,622 L500,646 L470,622 L440,640 L408,616 Z', '#2a2e36', 4),
           '<path d="M414,590 L430,612 L460,592 L500,620 L540,592 L570,612 L586,590 L584,610 L560,628 L530,610 L500,632 L470,610 L440,628 L416,610 Z" fill="#ff3b30" filter="url(#glow)"/>']
B['ultron'] = u

# ---------------- APOCALYPSE
a = Bust('apocalypse', '#8c94a6', w=166, top=230, chin=704)
a.shoulders('#2d45b0', 1.1); a.neck('#7a8296', 56)
a.body += [P('M260,860 C300,790 380,770 440,770 L560,770 C620,770 700,790 740,860 L700,900 C650,840 600,826 560,826 L440,826 C400,826 350,840 300,900 Z', '#5d6577'),
           P('M440,826 L500,900 L560,826 Z', '#2d45b0', 4)]
a.head(shade=.36)
a.eyes(iris='#d01818', white='#f0e6dc', angry=1.4, browcol='#3a4152')
a.nose(col='#8c94a6')
a.face += [P('M444,598 C470,588 530,588 556,598 C536,612 464,612 444,598 Z', '#2638a0', 4),
           L('M500,612 L500,690 M480,640 L470,690 M520,640 L530,690', 6, '#2638a0')]
a.front.append(P('M318,420 C300,260 380,170 500,166 C620,170 700,260 682,420 C660,360 620,330 500,326 C380,330 340,360 318,420 Z', '#3b4458'))
a.front.append(P('M470,170 L500,120 L530,170 L520,380 L480,380 Z', '#aab3c4', 4))
for sg in (-1, 1):
    a.front.append(L(f'M{500+sg*150},360 C{500+sg*215},460 {500+sg*210},620 {500+sg*230},800', 14, '#3b4458'))
    a.front.append(L(f'M{500+sg*150},360 C{500+sg*215},460 {500+sg*210},620 {500+sg*230},800', 4, '#7a86a0'))
    a.front.append(L(f'M{500+sg*170},380 C{500+sg*250},480 {500+sg*250},640 {500+sg*270},810', 12, '#3b4458'))
a.front.append(L('M360,280 C420,240 580,240 640,280', 4, '#7a86a0'))
B['apocalypse'] = a

# ---------------- LEX LUTHOR
x = Bust('lex_luthor', '#f0c7a5', w=164, top=200, chin=694)
x.shoulders('#2f8a4c', 1.06); x.neck(nw=52)
x.body += [P('M250,880 C300,800 380,776 430,774 L570,774 C620,776 700,800 750,880 L720,910 C670,850 610,830 570,828 L430,828 C390,830 330,850 280,910 Z', '#7a3ab0'),
           P('M430,828 L500,890 L570,828 Z', '#7a3ab0', 4), L('M500,890 L500,1000', 5, '#1c5a30')]
x.ears(); x.head(hilite=.35)
x.eyes(iris='#4f7a5a', angry=1.0, browcol=dark('#f0c7a5', .45))
x.nose()
x.mouth('M446,600 C472,606 520,606 558,592', 5)
x.face += [L('M420,560 C428,580 438,592 446,600', 3, dark('#f0c7a5', .4), .8)]
B['lex_luthor'] = x

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for k, bb in B.items():
        open(os.path.join(out, k + '.svg'), 'w').write(bb.svg())
    print(' '.join(B))
