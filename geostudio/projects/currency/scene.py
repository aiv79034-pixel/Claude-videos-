"""'What if every country owned all the land where its currency is used?'  (ending A: Europe merges on the globe)

Render:  python3 -m projects.currency.scene preview|final|still T ...
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from engine import config as C  # noqa: E402
from engine.anim import ease, env  # noqa: E402
from engine.camera import Camera, Key  # noqa: E402
from engine.earth import project  # noqa: E402
from engine.geo import Region  # noqa: E402
from engine.narration import find_word  # noqa: E402
from engine.overlay import Layer  # noqa: E402
from engine.render import Counter, FlagActor, PlaceLabel, Scene, render  # noqa: E402
from engine.text import Captions, chunk_captions  # noqa: E402

WORDS = json.load(open(os.path.join(HERE, "words.json")))
DUR = WORDS["duration"] + 0.4
GLOBE = C.GLOBE_ALT
SY = -0.035


def at(word, line=None, nth=0, d=0.0):
    return find_word(WORDS, word, line, nth)[0] + d


def end(word, line=None, nth=0, d=0.0):
    return find_word(WORDS, word, line, nth)[1] + d


def line_t(n):
    return WORDS["lines"][n - 1][0]


EURO = ["AUT", "BEL", "HRV", "CYP", "EST", "FIN", "FRA", "DEU", "GRC", "IRL", "ITA", "LVA", "LTU", "LUX", "MLT", "NLD",
        "PRT", "SVK", "SVN", "ESP", "BGR"]
EURO_OTHERS = ["KOS", "MNE", "AND", "MCO", "SMR", "VAT"]
EU_BBOX = (-11, 34, 35, 71)
DOLLAR_LATAM_BBOX = (-92, -6, -76, 15)


def rings(items):
    """pulsing locator rings for tiny countries: items = [(lat, lon, t0, t1, rgb)]."""
    import skia

    def draw(img, view, t, W, H):
        arr = None
        for la, lo, t0, t1, rgb in items:
            o = env(t, t0, t1, 0.2)
            if o <= 0:
                continue
            x, y, vis = project(view, la, lo, W, H)
            if not bool(vis):
                continue
            if arr is None:
                arr = np.zeros((H, W, 4), np.uint8)
                surf = skia.Surface(arr, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
                cv = surf.getCanvas()
            for k in range(2):
                ph = ((t - t0) * 0.9 + k * 0.5) % 1.0
                r = W * (0.012 + 0.05 * ph)
                p = skia.Paint(AntiAlias=True, Color=skia.Color(*rgb, int(230 * (1 - ph) * o)),
                               Style=skia.Paint.kStroke_Style, StrokeWidth=W * 0.005)
                cv.drawCircle(float(x), float(y), r, p)
            cv.drawCircle(float(x), float(y), W * 0.008, skia.Paint(AntiAlias=True, Color=skia.Color(*rgb, int(255 * o))))
        if arr is None:
            return img
        out = surf.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType).astype(np.float32)
        a = out[..., 3:4] / 255.0
        return img * (1 - a) + out[..., :3] * a
    return draw


def arcs(src, dsts, t0, t1):
    """dashed great-circle lines from src to each destination (scattered islands)."""
    import skia
    from engine.road import _slerp_pts

    def draw(img, view, t, W, H):
        o = env(t, t0, t1, 0.25)
        if o <= 0:
            return img
        p = ease((t - t0) / 0.8, "out")
        arr = np.zeros((H, W, 4), np.uint8)
        surf = skia.Surface(arr, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
        cv = surf.getCanvas()
        paint = skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255, int(220 * o)), Style=skia.Paint.kStroke_Style,
                           StrokeWidth=W * 0.004, StrokeCap=skia.Paint.kRound_Cap)
        paint.setPathEffect(skia.DashPathEffect.Make([W * 0.012, W * 0.01], -t * W * 0.05))
        for d in dsts:
            pts = _slerp_pts(src, d, 50)
            n = max(2, int(len(pts) * p))
            la = np.array([q[0] for q in pts[:n]])
            lo = np.array([q[1] for q in pts[:n]])
            x, y, vis = project(view, la, lo, W, H)
            path = skia.Path()
            started = False
            for xi, yi, vi in zip(x, y, vis):
                if vi:
                    (path.lineTo if started else path.moveTo)(float(xi), float(yi))
                    started = True
                else:
                    started = False
            cv.drawPath(path, paint)
        out = surf.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType).astype(np.float32)
        a = out[..., 3:4] / 255.0
        return img * (1 - a) + out[..., :3] * a
    return draw


def build(W, H):
    L, A, K, sh, WD, LB, CN = [], [], [], [], [], [], []

    # ---------------- L1 globe opener: flags show their currency symbol
    t2 = line_t(2)
    tco = at("country", 1)
    tcu = at("currency", 1)
    K += [Key(0.0, 30, -40, GLOBE * 1.05, sy=SY), Key(t2 - 0.05, 32, -70, GLOBE * 0.9, ease="linear", sy=SY)]
    for i, (c, la, lo, sym) in enumerate([("US", 39.5, -99.0, "$"), ("GB", 53.5, -1.8, "£"), ("DE", 51.0, 10.3, "€"),
                                           ("CH", 46.8, 8.2, "₣"), ("BR", -10.0, -52.0, "R$")]):
        A.append(FlagActor(c, [(0, la, lo)], tco + 0.08 * i, t2 + 0.1, size=0.05, alt_ref=GLOBE, zoom_exp=0.0,
                           emotions=[(0, "happy")], says=[(tcu + 0.1 * i, t2, sym)]))

    # ---------------- L2 the USA expands right away
    tus = at("States", 2)
    t3 = line_t(3)
    K += [Key(tus, 36.0, -95.0, GLOBE * 0.62, sy=SY), Key(t3 - 0.05, 25.0, -90.0, GLOBE * 0.55, sy=SY)]
    L.append(Layer(Region.of(["USA"]), flag="US", reveal=dict(t0=tus - 0.05, t1=tus), pulse=[tus]))
    A.append(FlagActor("US", [(0, 39.5, -99.0)], tus, line_t(5), size=0.065, alt_ref=GLOBE * 0.6, zoom_exp=0.2,
                       emotions=[(0, "smug")], poses=[(0, "hips")]))

    # ---------------- L3 Ecuador, El Salvador, Panama -> US flag
    tec = at("Ecuador", 3)
    tsv = at("Salvador", 3)
    tpa = at("Panama", 3)
    tov = at("overnight", 3)
    t4 = line_t(4)
    K += [Key(tec + 0.3, 6.0, -82.0, 2.9), Key(tov, 6.5, -82.5, 2.6), Key(t4 - 0.05, 7.0, -83.0, 2.7)]
    for c, iso, tt, la, lo in [("ECU", "EC", tec, -1.5, -78.4), ("SLV", "SV", tsv, 13.8, -88.9), ("PAN", "PA", tpa, 8.6, -80.3)]:
        L.append(Layer(Region.of([c]), flag="US", flag_bbox=DOLLAR_LATAM_BBOX, reveal=dict(t0=tt - 0.05, t1=tt + 0.05)))
        A.append(FlagActor(iso, [(0, la, lo)], tt - 0.1, t4 + 0.3, size=0.06, alt_ref=2.7, zoom_exp=0.3,
                           emotions=[(0, "neutral"), (tt + 0.25, "shocked")], shakes=[(tt + 0.2, tt + 0.6)]))
    A.append(FlagActor("US", [(0, 20.0, -96.0)], tov - 0.4, t4 + 0.3, size=0.07, alt_ref=2.7, zoom_exp=0.3,
                       emotions=[(0, "celebrate")], poses=[(0, "up")], says=[(tov - 0.3, t4 + 0.2, "Welcome!")]))

    # ---------------- L4 Timor-Leste, Palau, Marshall Islands (Micronesia too)
    ttl = at("Timor-Leste", 4) if any("timor" in w[2].lower() for w in WORDS["words"]) else line_t(4) + 0.6
    tpw = at("Palau", 4)
    tmh = at("Marshall", 4)
    t5 = line_t(5)
    K += [Key(ttl, -2.0, 130.0, GLOBE * 0.62, sy=SY), Key(tmh + 0.3, 5.0, 150.0, GLOBE * 0.6, sy=SY),
          Key(t5 - 0.05, 8.0, 152.0, GLOBE * 0.62, sy=SY)]
    L.append(Layer(Region.of(["TLS"]), flag="US", reveal=dict(t0=ttl - 0.05, t1=ttl + 0.05)))
    L.append(Layer(Region.of(["PLW", "MHL", "FSM"]), flag="US", reveal=dict(t0=tpw - 0.05, t1=tpw + 0.05)))
    WD.append(rings([(7.5, 134.6, tpw - 0.1, t5 + 0.3, (90, 170, 255)), (7.1, 171.2, tmh - 0.1, t5 + 0.3, (90, 170, 255)),
                     (6.9, 158.2, tmh + 0.2, t5 + 0.3, (90, 170, 255))]))
    for iso, la, lo, tt in [("TL", -8.8, 125.7, ttl), ("PW", 7.5, 134.6, tpw), ("MH", 7.1, 171.2, tmh), ("FM", 6.9, 158.2, tmh + 0.25)]:
        A.append(FlagActor(iso, [(0, la + 2.2, lo)], tt, t5 + 0.3, size=0.05, alt_ref=GLOBE * 0.6, zoom_exp=0.1,
                           emotions=[(0, "confused")]))

    # ---------------- L5 Switzerland takes Liechtenstein
    tsw = at("Switzerland", 5)
    tli = at("Liechtenstein", 5)
    tfr = at("franc", 5)
    t6 = line_t(6)
    K += [Key(tsw + 0.2, 46.9, 8.6, 0.45, ease="inout"), Key(tli, 47.1, 9.4, 0.2), Key(end("franc", 5) - 0.2, 47.12, 9.5, 0.19)]
    L.append(Layer(Region.of(["CHE"]), flag="CH", reveal=dict(t0=tsw, t1=tsw + 0.05)))
    L.append(Layer(Region.of(["LIE"]), flag="CH", reveal=dict(t0=tli + 0.2, t1=tli + 0.25), pulse=[tli + 0.2]))
    A.append(FlagActor("CH", [(0, 46.9, 9.0)], tsw + 0.1, t6 + 0.3, size=0.08, alt_ref=0.3, zoom_exp=0.3,
                       emotions=[(0, "happy"), (tli + 0.3, "celebrate")], poses=[(tli + 0.3, "up")], says=[(tfr, t6 + 0.1, "Finally!")]))
    A.append(FlagActor("LI", [(0, 47.2, 9.55)], tli - 0.1, t6 + 0.3, size=0.06, alt_ref=0.2, zoom_exp=0.3,
                       emotions=[(0, "neutral"), (tli + 0.3, "shocked")], says=[(tli + 0.4, tfr + 0.3, "Hey!")]))

    # ---------------- L6 Australia grabs Kiribati, Nauru, Tuvalu
    tau = at("Australia", 6)
    tki = at("Kiribati", 6)
    tnr = at("Nauru", 6)
    ttv = at("Tuvalu", 6)
    tsc = at("scattered", 6)
    t7 = line_t(7)
    K += [Key(tau + 0.55, -15.0, 150.0, GLOBE * 0.72, sy=SY), Key(tsc, -6.0, 165.0, GLOBE * 0.66, sy=SY),
          Key(t7 - 0.05, -8.0, 168.0, GLOBE * 0.66, sy=SY)]
    L.append(Layer(Region.of(["AUS"]), flag="AU", reveal=dict(t0=tau - 0.05, t1=tau)))
    L.append(Layer(Region.of(["KIR", "NRU", "TUV"]), flag="AU", reveal=dict(t0=tki - 0.05, t1=tki)))
    isl = [(1.4, 173.0, tki), (-0.53, 166.9, tnr), (-8.5, 179.2, ttv)]
    WD.append(rings([(la, lo, tt - 0.1, t7 + 0.3, (255, 210, 80)) for la, lo, tt in isl]))
    WD.append(arcs((-25.0, 134.0), [(la, lo) for la, lo, _ in isl], tsc - 0.3, t7 + 0.2))
    A.append(FlagActor("AU", [(0, -25.0, 134.0)], tau, t7 + 0.3, size=0.07, alt_ref=GLOBE * 0.7, zoom_exp=0.2,
                       emotions=[(0, "smug"), (tki, "celebrate")], poses=[(tki, "up")]))
    for iso, (la, lo, tt) in zip(["KI", "NR", "TV"], isl):
        A.append(FlagActor(iso, [(0, la + 2.3, lo)], tt, t7 + 0.3, size=0.045, alt_ref=GLOBE * 0.66, zoom_exp=0.1,
                           emotions=[(0, "shocked")]))

    # ---------------- L7 South Africa: Lesotho (enclave) then Namibia
    tza = at("Africa", 7)
    tls = at("Lesotho", 7)
    tsu = at("surrounded", 7)
    tna = at("Namibia", 7)
    t8 = line_t(8)
    K += [Key(tza + 0.1, -28.0, 26.0, 3.3, ease="inout"), Key(tsu, -29.5, 27.8, 1.5), Key(tna, -25.5, 22.0, 3.0),
          Key(t8 - 0.05, -25.0, 21.5, 3.1)]
    L.append(Layer(Region.of(["ZAF"]), flag="ZA", reveal=dict(t0=tza - 0.05, t1=tza)))
    L.append(Layer(Region.of(["LSO"]), flag="ZA", reveal=dict(t0=tls + 0.2, t1=tls + 0.25), pulse=[tsu]))
    L.append(Layer(Region.of(["NAM"]), flag="ZA", reveal=dict(t0=tna - 0.1, t1=tna + 0.8, mode="grow", origin=(-28.5, 19.0),
                                                              radius_km=1400, noise_km=120)))
    A.append(FlagActor("ZA", [(0, -30.5, 23.0)], tza, t8 + 0.3, size=0.07, alt_ref=3.0, zoom_exp=0.3, emotions=[(0, "smug")]))
    A.append(FlagActor("LS", [(0, -29.4, 28.3)], tls, tna, size=0.06, alt_ref=1.5, zoom_exp=0.3,
                       emotions=[(0, "neutral"), (tsu, "nervous")], says=[(tsu, tna, "I was already surrounded!")]))
    A.append(FlagActor("NA", [(0, -22.5, 17.5)], tna, t8 + 0.3, size=0.06, alt_ref=3.0, zoom_exp=0.3, emotions=[(0, "shocked")]))

    # ---------------- L8 India takes Bhutan
    tin = at("India", 8)
    tbt = at("Bhutan", 8)
    t9 = line_t(9)
    K += [Key(tin + 0.3, 24.0, 82.0, GLOBE * 0.6, sy=SY), Key(tbt + 0.2, 27.3, 89.0, 0.75, ease="inout"),
          Key(t9 - 0.05, 27.4, 90.0, 0.7)]
    L.append(Layer(Region.of(["IND"]), flag="IN", reveal=dict(t0=tin - 0.05, t1=tin)))
    L.append(Layer(Region.of(["BTN"]), flag="IN", reveal=dict(t0=tbt + 0.2, t1=tbt + 0.25)))
    A.append(FlagActor("IN", [(0, 26.0, 86.0)], tbt, t9 + 0.3, size=0.075, alt_ref=0.75, zoom_exp=0.3, emotions=[(0, "happy")],
                       poses=[(0, "wave")]))
    A.append(FlagActor("BT", [(0, 27.9, 90.4)], tbt, t9 + 0.3, size=0.065, alt_ref=0.75, zoom_exp=0.3,
                       emotions=[(0, "neutral"), (tbt + 0.4, "confused")], says=[(tbt + 0.5, t9 + 0.2, "Wait, what?")]))

    # ---------------- L9-10 the euro: shared by twenty-one countries
    teu = at("euro", 9)
    t10 = line_t(10)
    ttw = at("twenty-one", 10) if any("twenty" in w[2].lower() for w in WORDS["words"]) else t10 + 1.5
    t11 = line_t(11)
    K += [Key(teu + 0.4, 47.0, 10.0, 2.6, ease="inout"), Key(ttw, 47.5, 13.0, 2.25), Key(t11 - 0.05, 48.5, 16.0, 1.95)]
    euro_layers = []
    for i, c in enumerate(EURO):
        t0 = ttw - 0.6 + 1.0 * i / len(EURO)
        lay = Layer(Region.of([c]), flag="EU", flag_bbox=EU_BBOX, reveal=dict(t0=t0, t1=t0 + 0.05), border=0.9)
        L.append(lay)
        euro_layers.append(lay)
    CN.append(Counter(ttw - 0.6, t11 + 1.0, [(ttw - 0.6, 0), (ttw + 0.4, 21)], fmt="{:.0f}", unit="countries", title="Euro area"))

    # ---------------- L11 Germany? France? Italy?
    tde = at("Germany", 11)
    tfr2 = at("France", 11)
    tit = at("Italy", 11)
    t12 = line_t(12)
    K += [Key(tde + 0.1, 48.5, 11.0, 1.8), Key(tit + 0.3, 46.5, 8.5, 1.6)]
    for iso, la, lo, tt in [("DE", 51.2, 10.4, tde), ("FR", 46.8, 2.5, tfr2), ("IT", 42.9, 12.6, tit)]:
        A.append(FlagActor(iso, [(0, la, lo)], tt, line_t(14), size=0.08, alt_ref=1.7, zoom_exp=0.3,
                           emotions=[(0, "angry"), (line_t(13) + 0.5, "happy")], poses=[(0, "point"), (line_t(13) + 0.5, "none")],
                           says=[(tt + 0.1, t12 + 0.2, "Mine!")], shakes=[(tt + 0.1, tt + 0.6)]))

    # ---------------- L12 Kosovo & Montenegro use it too
    tks = at("Kosovo", 12)
    tme = at("Montenegro", 12)
    t13 = line_t(13)
    K += [Key(tks + 0.2, 43.0, 19.5, 1.15, ease="inout"), Key(t13 - 0.05, 43.4, 18.2, 0.85)]
    others = []
    for c, tt in [("KOS", tks), ("MNE", tme), ("AND", tme + 0.3), ("MCO", tme + 0.3), ("SMR", tme + 0.3), ("VAT", tme + 0.3)]:
        lay = Layer(Region.of([c]), flag="EU", flag_bbox=EU_BBOX, reveal=dict(t0=tt, t1=tt + 0.05), border=0.9)
        L.append(lay)
        others.append(lay)
    A.append(FlagActor("XK", [(0, 42.6, 20.9)], tks, t13 + 0.3, size=0.065, alt_ref=1.05, zoom_exp=0.3,
                       emotions=[(0, "happy")], says=[(tks + 0.3, t13 + 0.2, "Us too!")]))
    A.append(FlagActor("ME", [(0, 42.7, 19.3)], tme, t13 + 0.3, size=0.065, alt_ref=1.05, zoom_exp=0.3, emotions=[(0, "happy")]))

    # ---------------- L13 merge into one giant country (borders dissolve) + population counter
    tme_ = at("merge", 13)
    tgi = at("giant", 13)
    t14 = line_t(14)
    K += [Key(tme_ + 0.3, 48.0, 12.0, 2.6, ease="inout"), Key(t14 - 0.05, 49.0, 16.0, 3.3)]
    for lay in euro_layers + others:
        lay.hide = dict(t0=tme_ + 0.1, t1=tme_ + 0.9)
    union = Region.of(EURO + EURO_OTHERS)
    L.append(Layer(union, flag="EU", flag_bbox=EU_BBOX, reveal=dict(t0=tme_ + 0.1, t1=tme_ + 0.9), flash=False,
                   border=1.4, pulse=[tgi], z=2))
    CN.append(Counter(tgi - 0.2, DUR, [(tgi - 0.2, 0), (end("people", 13), 350)], fmt="{:.0f} million", unit="people",
                      title="One giant country"))
    A.append(FlagActor("EU", [(0, 50.0, 9.5)], tgi, DUR + 1, size=0.11, alt_ref=2.6, zoom_exp=0.3,
                       emotions=[(0, "proud")], poses=[(0, "hips")], bounces=[tgi + 0.2]))

    # ---------------- L14 punchline: pull out to the globe, Europe as one blue country
    tse = at("seventy", 14) if any("seventy" in w[2].lower() for w in WORDS["words"]) else t14 + 2.0
    K += [Key(t14 + 0.9, 42.0, 18.0, GLOBE * 0.78, sy=SY), Key(DUR, 36.0, -8.0, GLOBE * 0.9, ease="linear", sy=SY)]
    A.append(FlagActor("GB", [(0, 53.5, -1.8)], tse - 0.4, DUR + 1, size=0.05, alt_ref=GLOBE * 0.8, zoom_exp=0.2,
                       emotions=[(0, "smug")], says=[(tse - 0.2, DUR + 1, "Told you.")]))
    sh.append((tgi, 0.35, 0.005))

    cap = Captions(chunk_captions(WORDS["words"]), W, H)
    return Scene(W, H, DUR, Camera(K, sh), L, A, LB, CN, cap, world_draw=WD)


def sound_cues():
    cues = []
    q = cues.append
    for i in range(5):
        q((at("country", 1) + 0.08 * i, "pop", -14, dict(f0=650 + 70 * i)))
    q((at("currency", 1), "counter", -14, dict(dur=0.8)))
    q((line_t(2) - 0.1, "whoosh", -8, dict(dur=0.7)))
    q((at("States", 2), "flap", -10, {}))
    q((at("Ecuador", 3) - 0.3, "dive", -7, dict(dur=0.6)))
    for w in ["Ecuador", "Salvador", "Panama"]:
        q((at(w, 3), "pop", -10, {}))
    q((at("overnight", 3), "ding", -12, {}))
    q((line_t(4), "whoosh", -6, dict(dur=0.8, f0=200, f1=3000)))
    for w in ["Palau", "Marshall"]:
        q((at(w, 4), "blip", -12, dict(f=1200)))
    q((at("Switzerland", 5) - 0.3, "dive", -6, dict(dur=0.7)))
    q((at("Liechtenstein", 5) + 0.2, "pop", -9, dict(f0=1300, f1=700)))
    q((line_t(6), "whoosh", -6, dict(dur=0.8)))
    for w in ["Kiribati", "Nauru", "Tuvalu"]:
        q((at(w, 6), "blip", -11, dict(f=1000)))
    q((at("scattered", 6), "riser", -14, dict(dur=1.0)))
    q((line_t(7), "whoosh", -6, dict(dur=0.8)))
    q((at("Lesotho", 7) + 0.2, "pop", -9, {}))
    q((at("surrounded", 7), "boing", -12, {}))
    q((at("Namibia", 7) - 0.1, "grow", -8, dict(dur=0.9)))
    q((line_t(8), "whoosh", -7, dict(dur=0.7)))
    q((at("Bhutan", 8) - 0.2, "dive", -8, dict(dur=0.5)))
    q((line_t(9) - 0.1, "pullout", -7, dict(dur=0.8)))
    q((line_t(9) + 0.3, "riser", -12, dict(dur=1.2)))
    q((line_t(10) + 1.0, "counter", -12, dict(dur=1.0)))
    for i in range(21):
        q((line_t(10) + 0.9 + i * 1.0 / 21, "blip", -19, dict(f=900 + 25 * i)))
    for w in ["Germany", "France", "Italy"]:
        q((at(w, 11), "boom", -14, dict(dur=0.4, f=90)))
    q((at("Kosovo", 12) - 0.3, "whoosh", -9, dict(dur=0.6)))
    q((at("Kosovo", 12), "pop", -11, {}))
    q((at("Montenegro", 12), "pop", -11, dict(f0=900)))
    q((at("merge", 13), "grow", -7, dict(dur=1.0)))
    q((at("giant", 13), "boom", -6, {}))
    q((at("giant", 13), "counter", -12, dict(dur=1.2)))
    q((line_t(14) + 0.2, "pullout", -8, dict(dur=0.9)))
    q((end("years", 14), "ding", -10, {}))
    return cues


def music_segments():
    return [(0.0, DUR, 0.05, 1.2, 0.0)]


if __name__ == "__main__":
    from engine.audio import mix
    mode = sys.argv[1] if len(sys.argv) > 1 else "preview"
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    if mode == "still":
        from PIL import Image
        W, H = C.PREVIEW
        sc = build(W, H)
        for t in map(float, sys.argv[2:]):
            Image.fromarray(sc.frame(t)).save(os.path.join(out, f"still_{t:.2f}.jpg"), quality=92)
        sys.exit()
    W, H = C.PREVIEW if mode == "preview" else C.FINAL
    mixwav = os.path.join(out, "mix.wav")
    mix(os.path.join(HERE, "voice.wav"), sound_cues(), DUR, mixwav, music=os.path.join(C.DATA, "music", "mk_514.mp3"),
        music_segments=music_segments(), music_gain_db=-13.0)
    render(build, os.path.join(out, f"currency_{mode}.mp4"), W, H, DUR, audio=mixwav, workers=4)
