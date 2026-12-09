"""'What if every country in the world was connected by one giant road?'  (ending B: petrol-station dolls)

Render:  python3 -m projects.road.scene preview|final|still T ...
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
from engine.anim import ease, env, pop_scale  # noqa: E402
from engine.camera import Camera, Key  # noqa: E402
from engine.earth import EarthRenderer  # noqa: E402
from engine.narration import find_word  # noqa: E402
from engine.render import Counter, FlagActor, PlaceLabel, Scene, render  # noqa: E402
from engine.road import Car, RoadNet, Route, measure_arrow  # noqa: E402
from engine.text import Captions, chunk_captions  # noqa: E402

WORDS = json.load(open(os.path.join(HERE, "words.json")))
DIALOGUE = json.load(open(os.path.join(HERE, "dialogue.json"))) if os.path.exists(os.path.join(HERE, "dialogue.json")) else []
NARR_END = WORDS["lines"][-1][1]
DUR = (max(d["t1"] for d in DIALOGUE) if DIALOGUE else NARR_END) + 0.7
GLOBE = C.GLOBE_ALT
SY = -0.035


def at(word, line=None, nth=0, d=0.0):
    return find_word(WORDS, word, line, nth)[0] + d


def end(word, line=None, nth=0, d=0.0):
    return find_word(WORDS, word, line, nth)[1] + d


def line_t(n):
    return WORDS["lines"][n - 1][0]


# ------------------------------------------------------------------ routes (lat, lon)
UK = [(51.51, -0.13), (51.13, 1.31), (50.95, 1.86), (49.9, 2.3), (48.86, 2.35)]
EU = [(38.72, -9.14), (39.5, -7.0), (40.42, -3.70), (42.8, -1.6), (44.84, -0.58), (47.4, 0.7), (48.86, 2.35),
      (50.85, 4.35), (51.9, 7.5), (52.52, 13.40), (52.4, 16.9), (52.23, 21.01), (53.9, 27.56), (54.8, 32.0), (55.75, 37.62)]
RU = [(55.75, 37.62), (55.8, 49.1), (56.84, 60.6), (54.99, 73.37), (55.03, 82.92), (56.01, 92.87), (52.29, 104.3),
      (52.03, 113.5), (56.5, 121.0), (62.03, 129.73), (62.5, 140.0), (59.56, 150.8), (62.5, 152.5), (63.6, 158.5),
      (64.5, 166.0), (64.73, 177.5), (66.3, -179.0), (65.6, -172.5), (66.08, -169.65)]
BERING = [(66.08, -169.65), (65.78, -168.95), (65.64, -168.1)]
NA = [(65.64, -168.1), (65.55, -167.3), (65.35, -166.3), (64.9, -165.6), (64.5, -165.4), (64.9, -162.3), (65.0, -160.0), (64.84, -147.7),
      (62.0, -141.0), (60.72, -135.06), (58.8, -122.7), (53.55, -113.49), (51.05, -114.07), (46.6, -112.0),
      (39.74, -104.99), (35.2, -101.8), (32.78, -96.8), (29.4, -98.5), (25.69, -100.32), (22.15, -100.98),
      (19.43, -99.13), (17.0, -96.7), (16.75, -93.1), (14.63, -90.5), (13.7, -89.2), (13.75, -87.6), (13.1, -86.6),
      (12.1, -86.3), (9.93, -84.08), (8.4, -82.4), (8.98, -79.52)]
DARIEN = [(8.98, -79.52), (9.17, -79.1), (8.95, -78.5), (8.6, -78.1), (8.16, -77.69), (7.9, -77.3), (8.09, -76.73)]
SA = [(8.09, -76.73), (6.24, -75.58), (4.71, -74.07), (1.6, -70.0), (-3.12, -60.02), (-9.0, -55.0),
      (-15.79, -47.88), (-19.9, -43.9), (-23.55, -46.63)]
ASIA_AUS = [(52.29, 104.3), (47.89, 106.9), (43.0, 111.5), (39.9, 116.4), (34.8, 113.6), (30.6, 114.3),
            (26.6, 106.7), (25.04, 102.7), (20.0, 101.0), (13.75, 100.5), (13.5, 99.85), (12.6, 99.95), (10.5, 99.2), (8.4, 99.1),
            (6.9, 100.45), (5.4, 100.45), (3.14, 101.69), (1.35, 103.82), (1.1, 104.0), (1.05, 103.62), (1.0, 103.4), (0.75, 103.2),
            (0.5, 102.85), (-0.2, 103.0), (-1.6, 103.6), (-2.99, 104.76), (-5.4, 105.3), (-5.9, 105.85), (-6.2, 106.85),
            (-6.9, 108.6), (-7.0, 110.4), (-7.25, 112.75), (-7.65, 112.85), (-7.9, 113.6), (-8.1, 114.4), (-8.65, 115.2),
            (-8.58, 116.1), (-8.5, 117.4), (-8.6, 119.0), (-8.6, 121.0), (-8.5, 122.9), (-8.4, 123.5),
            (-8.25, 124.5), (-8.6, 125.4), (-8.56, 125.57), (-8.52, 127.0), (-11.55, 130.6), (-12.46, 130.84),
            (-16.0, 133.0), (-23.7, 133.88), (-28.5, 140.0), (-31.95, 147.0), (-33.87, 151.21)]
PACIFIC_A = [(-27.47, 153.03), (-22.27, 166.44), (-17.73, 168.32), (-18.14, 178.44), (-21.14, -175.2), (-13.83, -171.76)]
PACIFIC_B = [(-12.46, 130.84), (-10.6, 142.2), (-9.44, 147.18), (-9.43, 159.95), (-17.73, 168.32)]


def build_routes():
    wf = EarthRenderer().tex.water
    R = dict(
        uk=Route(UK, wf, wiggle=0.05, seed=1), eu=Route(EU, wf, wiggle=0.12, seed=2), ru=Route(RU, wf, wiggle=0.25, seed=3),
        bering=Route(BERING, wf), na=Route(NA, wf, wiggle=0.2, seed=4), darien=Route(DARIEN, None, wiggle=0.03, seed=5),
        sa=Route(SA, wf, wiggle=0.2, seed=6), asia=Route(ASIA_AUS, wf, wiggle=0.15, seed=7),
        pac_a=Route(PACIFIC_A, wf), pac_b=Route(PACIFIC_B, wf))
    R["bering"].bridge[:] = True
    return R


_ROUTES = None


def routes():
    global _ROUTES
    if _ROUTES is None:
        _ROUTES = build_routes()
    return _ROUTES


def build(W, H):
    R = routes()
    L, A, K, sh, WD, POST, LB, CN = [], [], [], [], [], [], [], []
    sched = {k: [] for k in R}

    # ---------------- L1 globe + glowing teaser road wrapping the world
    t2 = line_t(2)
    tco = at("connected", 1)
    K += [Key(0.0, 30, -10, GLOBE * 1.05, sy=SY), Key(t2 - 0.05, 42, 0, GLOBE * 0.92, ease="linear", sy=SY)]
    net = RoadNet([(R[k], sched[k]) for k in R])
    for k in ["eu", "ru", "na", "sa", "asia", "pac_a", "uk", "bering", "darien"]:
        net.add_ghost(R[k], tco - 0.3, t2 - 0.2)

    # ---------------- L2-3 Europe: Lisbon -> Moscow, car drives at the build head
    t3 = line_t(3)
    tpo = at("Portugal", 3)
    tru = at("Russia", 3)
    t4 = line_t(4)
    K += [Key(t2 + 0.75, 39.5, -6.5, 0.75, ease="inout"),
          Key(tpo, 39.8, -5.0, 0.8),
          Key(tru, 52.0, 24.0, 1.25, arc=0.25),
          Key(t4 - 0.05, 54.5, 34.0, 1.2)]
    eu_len = R["eu"].length
    sched["eu"].append((t2 + 0.5, t4 - 0.1, 0.0, eu_len))
    for c, la, lo, tt in [("PT", 39.6, -8.0, tpo), ("ES", 40.2, -3.7, tpo + 0.5), ("FR", 46.6, 2.4, tpo + 1.2),
                           ("DE", 51.0, 10.3, tpo + 1.8), ("PL", 52.1, 19.4, tpo + 2.4), ("RU", 55.75, 40.0, tru)]:
        A.append(FlagActor(c, [(0, la + 1.2, lo)], tt, t4 + 0.4, size=0.06, alt_ref=1.0, zoom_exp=0.35,
                           emotions=[(0, "happy")], poses=[(0, "wave")]))

    # ---------------- L4 across Russia to the eastern edge
    tea = at("eastern", 4)
    t5 = line_t(5)
    K += [Key(t4 + 0.8, 58.0, 80.0, GLOBE * 0.7, sy=SY),
          Key(tea, 63.0, 150.0, GLOBE * 0.55, sy=SY),
          Key(t5 - 0.05, 65.5, 178.0, 2.0)]
    sched["ru"].append((t4, t5 - 0.2, 0.0, R["ru"].length))
    A.append(FlagActor("RU", [(0, 66.5, 175.0)], tea, t5 + 1.5, size=0.07, alt_ref=2.0, zoom_exp=0.3,
                       emotions=[(0, "neutral"), (t5 - 0.4, "confused")], says=[(t5 - 0.3, t5 + 1.4, "Now what?")]))

    # ---------------- L5-6 Bering strait: 82 km + bridge
    t6 = line_t(6)
    tkm = at("kilometers", 5)
    tbr = at("bridge", 6)
    t7 = line_t(7)
    K += [Key(t5 + 0.6, 65.9, -169.0, 0.32, ease="inout"),
          Key(tkm + 0.5, 65.85, -168.9, 0.3),
          Key(t7 - 0.05, 65.8, -168.6, 0.36)]
    WD.append(lambda img, v, t, W_, H_: measure_arrow(img, v, t, W_, H_, (66.08, -169.65), (65.64, -168.1), "82 km",
                                                       at("eighty-two", 5) if any(w[2].lower().startswith("eighty") for w in WORDS["words"]) else tkm - 0.6,
                                                       tbr - 0.2))
    sched["bering"].append((tbr - 0.4, t7 - 0.2, 0.0, R["bering"].length))
    A.append(FlagActor("US", [(0, 65.2, -166.5)], tbr - 0.2, t7 + 1.0, size=0.07, alt_ref=0.33, zoom_exp=0.3,
                       emotions=[(0, "shocked"), (tbr + 0.8, "happy")], says=[(tbr + 0.6, t7 + 0.9, "Welcome?")]))

    # ---------------- L7 Canada, USA, Mexico
    tca = at("Canada", 7)
    tus = at("States", 7)
    tmx = at("Mexico", 7)
    t8 = line_t(8)
    K += [Key(tca, 58.0, -125.0, GLOBE * 0.45, sy=SY),
          Key(tus, 40.0, -105.0, GLOBE * 0.45, sy=SY),
          Key(tmx + 0.3, 20.0, -95.0, GLOBE * 0.42, sy=SY),
          Key(t8 - 0.05, 12.0, -85.0, GLOBE * 0.4, sy=SY)]
    sched["na"].append((t7 - 0.1, t8 - 0.2, 0.0, R["na"].length))
    for c, la, lo, tt in [("CA", 56.0, -112.0, tca), ("US", 39.5, -99.0, tus), ("MX", 23.6, -102.0, tmx)]:
        A.append(FlagActor(c, [(0, la, lo)], tt, t8 + 0.3, size=0.06, alt_ref=GLOBE * 0.45, zoom_exp=0.2,
                           emotions=[(0, "happy")], poses=[(0, "wave")]))

    # ---------------- L8 Darien Gap: road through the jungle, slowly, with dust
    tpa = at("Panama", 8)
    tju = at("jungles", 8)
    t9 = line_t(9)
    K += [Key(tpa + 0.6, 8.6, -78.6, 0.42, ease="inout"),
          Key(tju, 8.4, -77.6, 0.34),
          Key(t9 - 0.05, 8.3, -77.3, 0.33)]
    sched["darien"].append((tpa + 0.9, t9 + 0.3, 0.0, R["darien"].length))
    LB.append(PlaceLabel("Darién Gap", 8.0, -77.6, tpa + 0.6, t9))
    A.append(FlagActor("PA", [(0, 8.9, -79.8)], tpa, t9 + 0.3, size=0.07, alt_ref=0.34, zoom_exp=0.3, emotions=[(0, "nervous")]))
    A.append(FlagActor("CO", [(0, 7.2, -75.8)], at("Colombia", 8), t9 + 0.3, size=0.07, alt_ref=0.34, zoom_exp=0.3,
                       emotions=[(0, "nervous")], says=[(tju, t9 + 0.2, "Good luck...")]))

    def dust(img, v, t, W_, H_):
        if not (tpa + 0.9 <= t <= t9 + 0.3):
            return img
        s = RoadNet.built_km(sched["darien"], t)
        la, lo = R["darien"].at(s)
        from engine.earth import project
        x, y, vis = project(v, la, lo, W_, H_)
        if not bool(vis):
            return img
        import cv2
        lay = np.zeros(img.shape[:2], np.float32)
        rng = np.random.default_rng(int(t * 30))
        for i in range(10):
            ph = (t * 1.7 + i * 0.13) % 1.0
            r = (0.01 + 0.03 * ph) * W_
            cx = float(x) + rng.normal(0, W_ * 0.02) + ph * W_ * 0.03
            cy = float(y) - ph * W_ * 0.04
            cv2.circle(lay, (int(cx), int(cy)), int(r), float(0.5 * (1 - ph)), -1)
        lay = cv2.GaussianBlur(lay, (0, 0), W_ * 0.01)
        return img * (1 - lay[..., None]) + np.array([214, 196, 160], np.float32) * lay[..., None]
    WD.append(dust)

    # ---------------- L9 Australia: island-hopping bridges
    tau = at("Australia", 9)
    tbri = at("bridges", 9)
    t10 = line_t(10)
    K += [Key(t9 + 0.8, 5.0, 115.0, GLOBE * 0.75, sy=SY),
          Key(tau + 0.2, -6.0, 117.0, 2.6),
          Key(tbri + 0.3, -9.5, 124.0, 2.5),
          Key(t10 - 0.05, -14.0, 130.0, 2.7)]
    asia = R["asia"]
    k_sing = asia.dist[np.argmin(np.hypot(asia.lat - 1.35, asia.lon - 103.82))]
    sched["asia"] += [(t9 + 0.3, tau, 0.0, k_sing), (tau, t10 - 0.1, k_sing, asia.length)]
    # honest figure: measured on the un-bent route (the bends are cosmetic and would add fake sea crossings)
    bridge_km = Route(ASIA_AUS, EarthRenderer().tex.water).bridge_km
    CN.append(Counter(tbri - 0.3, t10 + 0.2, [(tbri - 0.3, 0), (t10 - 0.2, bridge_km)], fmt="{:,.0f}",
                      unit="km of bridges", title="Southeast Asia to Australia"))
    A.append(FlagActor("ID", [(0, -7.5, 110.5)], tau, t10 + 0.3, size=0.06, alt_ref=2.5, zoom_exp=0.3, emotions=[(0, "shocked")]))
    A.append(FlagActor("AU", [(0, -22.0, 133.0)], tbri, t10 + 0.3, size=0.07, alt_ref=2.6, zoom_exp=0.3,
                       emotions=[(0, "happy")], says=[(tbri + 0.3, t10 + 0.2, "G'day!")]))

    # ---------------- L10 Pacific islands: ridiculous bridges
    tre = at("remote", 10)
    tri = at("ridiculous", 10)
    t11 = line_t(11)
    K += [Key(tre, -18.0, 158.0, GLOBE * 0.62, sy=SY), Key(t11 - 0.05, -17.0, 170.0, GLOBE * 0.6, sy=SY)]
    sched["pac_a"].append((tre - 0.2, tri + 0.3, 0.0, R["pac_a"].length))
    sched["pac_b"].append((tre, tri + 0.5, 0.0, R["pac_b"].length))
    for i, (c, la, lo) in enumerate([("FJ", -17.8, 178.0), ("TO", -21.1, -175.2), ("WS", -13.8, -172.0),
                                      ("VU", -16.0, 167.5), ("SB", -9.0, 160.0)]):
        A.append(FlagActor(c, [(0, la, lo)], tre + 0.15 * i, t11 + 0.2, size=0.045, alt_ref=GLOBE * 0.6, zoom_exp=0.1,
                           emotions=[(0, "shocked"), (tri, "confused")]))

    # ---------------- L11 completed: the whole network glows
    tco2 = at("completing", 11)
    t12 = line_t(12)
    K += [Key(t11 + 0.9, 30.0, 60.0, GLOBE * 1.05, sy=SY), Key(t12 - 0.05, 35.0, 20.0, GLOBE * 1.0, sy=SY)]
    sched["sa"].append((tco2 - 0.5, t12, 0.0, R["sa"].length))
    sched["uk"].append((tco2 - 0.5, t12, 0.0, R["uk"].length))
    for k in R:
        net.add_ghost(R[k], tco2 - 0.2, t12 - 0.1)

    # ---------------- L12 the journey: London -> Asia -> America -> Brazil -> Australia (+ odometer)
    tlo = at("London", 12)
    tas = at("Asia", 12)
    tam = at("America", 12)
    tbz = at("Brazil", 12)
    taus = at("Australia", 12)
    t13 = line_t(13)
    K += [Key(tlo + 0.2, 51.3, 0.5, 0.9, ease="inout"),
          Key(tas + 0.2, 56.0, 90.0, GLOBE * 0.6, sy=SY),
          Key(tam + 0.2, 62.0, -160.0, GLOBE * 0.55, sy=SY),
          Key(tbz + 0.2, -12.0, -52.0, GLOBE * 0.5, sy=SY),
          Key(taus + 0.3, -25.0, 135.0, GLOBE * 0.55, sy=SY),
          Key(t13 - 0.05, -27.0, 140.0, GLOBE * 0.6, sy=SY)]
    A.append(FlagActor("GB", [(0, 52.6, -1.0)], tlo, tas, size=0.08, alt_ref=0.9, zoom_exp=0.3, emotions=[(0, "happy")], poses=[(0, "wave")]))
    A.append(FlagActor("BR", [(0, -10.5, -50.0)], tbz, taus, size=0.06, alt_ref=GLOBE * 0.5, zoom_exp=0.2, emotions=[(0, "celebrate")], poses=[(0, "up")]))
    A.append(FlagActor("AU", [(0, -25.0, 134.0)], taus, line_t(14), size=0.065, alt_ref=GLOBE * 0.55, zoom_exp=0.2, emotions=[(0, "celebrate")], poses=[(0, "up")]))
    total = JOURNEY_KM
    k = 1.15  # real-road factor, same as JOURNEY_KM
    km_asia = (R["uk"].length + R["eu"].length * 0.75 + R["ru"].length * 0.35) * k
    km_amer = (R["uk"].length + R["eu"].length * 0.75 + R["ru"].length + R["bering"].length) * k
    km_braz = km_amer + (R["na"].length + R["darien"].length + R["sa"].length * 0.7) * k
    CN.append(Counter(tlo, line_t(14) - 0.1, [(tlo, 0), (tas + 0.3, km_asia), (tam + 0.3, km_amer), (tbz + 0.3, km_braz),
                                             (taus + 0.4, total)], fmt="{:,.0f}", unit="km driven", title="London to Sydney"))

    # cars: one that follows the building road head during L2-L9, journey cars in L12
    cars = []
    cars.append(Car(R["eu"], [(t2 + 0.5, 0.0), (t4 - 0.1, R["eu"].length)], t_in=t2 + 0.6, t_out=t4 + 0.3, size=0.055, alt_ref=1.0))
    cars.append(Car(R["ru"], [(t4, 0.0), (t5 - 0.2, R["ru"].length)], t_in=t4, t_out=t5 + 0.6, size=0.05, alt_ref=2.0))
    cars.append(Car(R["bering"], [(tbr, 0.0), (t7 - 0.1, R["bering"].length)], t_in=t5 + 0.6, t_out=t7 + 0.4, size=0.06,
                    alt_ref=0.33, honk=[tbr + 0.2]))
    cars.append(Car(R["na"], [(t7, 0.0), (t8 - 0.2, R["na"].length)], t_in=t7, t_out=t8 + 0.4, size=0.05, alt_ref=GLOBE * 0.45))
    cars.append(Car(R["uk"], [(tlo, 0.0), (tas - 0.3, R["uk"].length)], t_in=tlo - 0.2, t_out=tas, size=0.06, alt_ref=0.9))
    cars.append(Car(R["ru"], [(tas - 0.2, 0.0), (tam, R["ru"].length)], t_in=tas - 0.2, t_out=tam + 0.1, size=0.05, alt_ref=GLOBE * 0.6))
    cars.append(Car(R["na"], [(tam, 0.0), (tbz - 0.3, R["na"].length)], t_in=tam, t_out=tbz, size=0.05, alt_ref=GLOBE * 0.55))
    cars.append(Car(R["sa"], [(tbz - 0.3, 0.0), (taus - 0.3, R["sa"].length)], t_in=tbz - 0.3, t_out=taus, size=0.05, alt_ref=GLOBE * 0.5))
    cars.append(Car(R["asia"], [(taus - 0.3, R["asia"].length * 0.75), (t13, R["asia"].length)], t_in=taus - 0.3,
                    t_out=line_t(14), size=0.055, alt_ref=GLOBE * 0.55, honk=[t13 + 0.3, t13 + 0.7]))
    WD.insert(0, net.draw)
    for c in cars:
        WD.append(c.draw)

    # ---------------- L13 'without boarding a single plane': plane icon + red X (screen space)
    tpl = at("plane", 13)

    def plane(img, t):
        o = env(t, t13 + 0.2, line_t(14) - 0.1, 0.12)
        if o <= 0:
            return img
        return _plane_icon(img, t, o, pop_scale(t, t13 + 0.2, 0.25, 0.12), tpl)
    POST.append(plane)

    # ---------------- L14 cut to the petrol-station doll scene (dialogue after the narration)
    cuts = []
    t14 = line_t(14)
    if os.path.exists(os.path.join(ROOT, "assets", "scenes", "gas_station.png")):
        cuts.append((t14, DUR + 1, _doll_scene(t14)))
    cap = Captions(chunk_captions(WORDS["words"]), W, H)
    sc = Scene(W, H, DUR, Camera(K, sh), L, A, LB, CN, cap, cuts=cuts, world_draw=WD, post=POST)
    return sc


def _plane_icon(img, t, o, s, tpl):
    import skia
    from engine.text import _text_layer, over
    H, W = img.shape[:2]

    def draw(cv):
        cx, cy, R = W * 0.5, H * 0.36, W * 0.14 * s
        if R <= 1:
            return
        p = skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255))
        ink = skia.Paint(AntiAlias=True, Color=skia.Color(25, 25, 30), Style=skia.Paint.kStroke_Style, StrokeWidth=W * 0.008)
        cv.save()
        cv.translate(cx, cy)
        cv.rotate(-35)
        path = skia.Path()
        pts = [(0, -1.0), (0.12, -0.75), (0.12, -0.2), (0.95, 0.25), (0.95, 0.4), (0.12, 0.15), (0.1, 0.65), (0.35, 0.85),
               (0.35, 0.97), (0, 0.88), (-0.35, 0.97), (-0.35, 0.85), (-0.1, 0.65), (-0.12, 0.15), (-0.95, 0.4),
               (-0.95, 0.25), (-0.12, -0.2), (-0.12, -0.75)]
        path.moveTo(pts[0][0] * R, pts[0][1] * R)
        for x, y in pts[1:]:
            path.lineTo(x * R, y * R)
        path.close()
        cv.drawPath(path, p)
        cv.drawPath(path, ink)
        cv.restore()
        q = ease((t - tpl) / 0.25, "out")
        if q > 0:
            red = skia.Paint(AntiAlias=True, Color=skia.Color(230, 40, 40), Style=skia.Paint.kStroke_Style,
                             StrokeWidth=W * 0.035, StrokeCap=skia.Paint.kRound_Cap)
            r2 = R * 1.25
            cv.drawLine(cx - r2, cy - r2, cx - r2 + 2 * r2 * q, cy - r2 + 2 * r2 * q, red)
            if q > 0.5:
                q2 = (q - 0.5) * 2
                cv.drawLine(cx + r2, cy - r2, cx + r2 - 2 * r2 * q2, cy - r2 + 2 * r2 * q2, red)
    L = _text_layer(W, H, draw)
    return over(img, L, o)


def _doll_scene(t14):
    from engine.dolls import Doll, DollScene
    d = {x["who"]: x for x in DIALOGUE}
    att, drv = d.get("attendant"), d.get("driver")
    talk_att = [(att["t0"], att["t1"])] if att else []
    talk_drv = [(drv["t0"], drv["t1"])] if drv else []
    driver = Doll(os.path.join(ROOT, "assets/dolls/driver_doll.png"), 0.70, 0.33, t_in=t14 + 0.05, flip=True,
                  emotions=[(0, "happy"), ((att["t1"] - 0.3) if att else t14 + 2, "shocked"), ((drv["t0"]) if drv else 1e9, "sad")],
                  talk=talk_drv, arms=[(0, "hips"), ((att["t1"] - 0.3) if att else 1e9, "shrug")], look=[(0, (-0.5, 0))])
    attendant = Doll(os.path.join(ROOT, "assets/dolls/attendant_doll.png"), 0.32, 0.33, t_in=t14 + 0.15,
                     emotions=[(0, "happy"), ((att["t0"]) if att else 1e9, "talk"), ((att["t1"]) if att else 1e9, "smug")],
                     talk=talk_att, arms=[(0, "down"), ((att["t0"]) if att else 1e9, "point")], point_dir=1,
                     look=[(0, (0.5, 0))])
    labels = []
    if att:
        labels.append((att["t0"], att["t1"] + 0.3, att["label"], 0.40, 0.448))
    if drv:
        labels.append((drv["t0"], DUR, drv["label"], 0.64, 0.448))
    cost = JOURNEY_KM * 0.075 * 1.37  # 7.5 L/100 km, $1.37 per litre (global average range)
    litres = JOURNEY_KM * 0.075
    t_meter0, t_meter1 = t14 + 0.4, (att["t0"] - 0.2) if att else NARR_END

    def meter(bg, t):
        import skia
        q = ease((t - t_meter0) / max(0.1, t_meter1 - t_meter0), "out")
        jit = 0 if q >= 1 else int(np.random.default_rng(int(t * 30)).integers(0, 9))
        usd, lit = cost * q, litres * q
        # pump display in photo pixels (941 x 1672 image): x 126..246, y 553..700
        x0, y0, x1, y1 = 128, 556, 244, 697
        arr = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
        surf = skia.Surface(arr, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
        cv = surf.getCanvas()
        from engine.text import typeface
        big = skia.Font(typeface("Roboto-Black.ttf"), 30)
        small = skia.Font(typeface("Roboto-Bold.ttf"), 15)
        amber = skia.Paint(AntiAlias=True, Color=skia.Color(255, 190, 60))
        glow = skia.Paint(AntiAlias=True, Color=skia.Color(255, 150, 30, 150), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 3))
        for txt, f, y in [("TOTAL $", small, 26), (f"{usd:,.0f}" if q < 1 else f"{cost:,.0f}", big, 66),
                          ("LITRES", small, 96), (f"{lit:,.0f}", big, 130)]:
            w = f.measureText(txt)
            cv.drawString(txt, (x1 - x0 - w) / 2, y, f, glow)
            cv.drawString(txt, (x1 - x0 - w) / 2, y, f, amber)
        out = surf.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType).astype(np.float32)
        a = out[..., 3:4] / 255.0
        bg[y0:y1, x0:x1] = bg[y0:y1, x0:x1] * 0.35 * (1 - a) + out[..., :3] * a + bg[y0:y1, x0:x1] * 0.0
        return bg
    return DollScene(os.path.join(ROOT, "assets/scenes/gas_station.png"), [attendant, driver], t14, DUR, labels=labels,
                     push=0.07, bg_draw=meter)


# total journey length (London -> Sao Paulo -> back north -> Bering -> Asia -> Sydney), roads only
def _journey():
    R = routes()
    return (R["uk"].length + R["eu"].length + R["ru"].length + R["bering"].length + R["na"].length +
            R["darien"].length + R["sa"].length +  # down to Brazil
            R["sa"].length + R["darien"].length + R["na"].length + R["bering"].length +  # back north
            R["ru"].length * 0.62 + R["asia"].length)  # Chukotka -> Irkutsk, then Asia -> Sydney


JOURNEY_KM = None


def _init_journey():
    global JOURNEY_KM
    if JOURNEY_KM is None:
        JOURNEY_KM = round(_journey() * 1.15, -2)  # real roads ~15 % longer than our route lines
    return JOURNEY_KM


def sound_cues():
    cues = []
    q = cues.append
    q((at("connected", 1) - 0.3, "riser", -12, dict(dur=1.4)))
    q((line_t(2) - 0.05, "dive", -4, dict(dur=0.75)))
    q((line_t(2) + 0.5, "engine", -12, dict(dur=line_t(4) - line_t(2) - 0.4)))
    for i, tt in enumerate([at("Portugal", 3), at("Russia", 3)]):
        q((tt, "pop", -12, {}))
    q((line_t(4), "whoosh", -7, dict(dur=0.8)))
    q((line_t(4) + 0.2, "engine", -14, dict(dur=line_t(5) - line_t(4) - 0.3)))
    q((line_t(5) - 0.1, "dive", -6, dict(dur=0.6)))
    q((at("kilometers", 5) - 0.5, "tick", -10, {}))
    q((at("bridge", 6) - 0.4, "construct", -6, dict(dur=line_t(7) - at("bridge", 6) + 0.1)))
    q((at("bridge", 6) + 0.2, "horn", -8, {}))
    q((line_t(7) - 0.1, "whoosh", -8, dict(dur=0.7)))
    q((line_t(7), "engine", -14, dict(dur=line_t(8) - line_t(7) - 0.2)))
    for w in ["Canada", "States", "Mexico"]:
        q((at(w, 7), "pop", -12, {}))
    q((at("Panama", 8) + 0.1, "dive", -7, dict(dur=0.6)))
    q((at("Panama", 8) + 0.6, "jungle", -10, dict(dur=line_t(9) - at("Panama", 8))))
    q((at("Panama", 8) + 0.9, "construct", -9, dict(dur=line_t(9) - at("Panama", 8) - 0.6)))
    q((line_t(9), "whoosh", -7, dict(dur=0.8)))
    q((at("bridges", 9) - 0.3, "counter", -12, dict(dur=1.4)))
    q((at("bridges", 9) - 0.4, "construct", -11, dict(dur=1.6)))
    for i in range(5):
        q((at("remote", 10) + 0.15 * i, "pop", -14, dict(f0=700 + 80 * i)))
    q((at("ridiculous", 10), "boing", -12, {}))
    q((line_t(11), "pullout", -7, dict(dur=0.8)))
    q((at("completing", 11) - 0.2, "riser", -10, dict(dur=1.2)))
    q((at("completing", 11) + 0.9, "ding", -10, {}))
    for w in ["London", "Asia", "America", "Brazil", "Australia"]:
        q((at(w, 12) - 0.3, "whoosh", -10, dict(dur=0.5)))
    q((at("London", 12), "engine", -12, dict(dur=line_t(13) - at("London", 12))))
    q((at("London", 12), "counter", -13, dict(dur=at("Australia", 12) - at("London", 12))))
    q((line_t(13) + 0.3, "horn", -6, {}))
    q((line_t(13) + 0.7, "horn", -8, {}))
    q((at("plane", 13), "boom", -10, dict(dur=0.5, f=70)))
    q((line_t(14) - 0.1, "dive", -6, dict(dur=0.5)))
    q((line_t(14) + 0.2, "counter", -12, dict(dur=max(1.0, NARR_END - line_t(14) - 0.2))))
    if DIALOGUE:
        q((DIALOGUE[0]["t1"] + 0.1, "ding", -12, dict(f=1975)))
    return cues


def music_segments():
    return [(0.0, DUR, 0.05, 1.5, 0.0)]


def voice_track(out_wav):
    """narration + doll dialogue on one track (dialogue clips placed at their times)."""
    import soundfile as sf
    v, sr = sf.read(os.path.join(HERE, "voice.wav"))
    if v.ndim > 1:
        v = v.mean(1)
    n = int((DUR + 0.5) * sr)
    out = np.zeros(n)
    out[:min(n, len(v))] = v[:n]
    for d in DIALOGUE:
        w, sr2 = sf.read(os.path.join(HERE, d["file"]))
        if w.ndim > 1:
            w = w.mean(1)
        assert sr2 == sr
        i = int(d["t0"] * sr)
        out[i:i + len(w)] += w[: max(0, n - i)]
    sf.write(out_wav, out.astype(np.float32), sr)
    return out_wav


_init_journey()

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
    vt = voice_track(os.path.join(out, "voice_all.wav"))
    mixwav = os.path.join(out, "mix.wav")
    mix(vt, sound_cues(), DUR, mixwav, music=os.path.join(C.DATA, "music", "mk_514.mp3"),
        music_segments=music_segments(), music_gain_db=-10.5)
    render(build, os.path.join(out, f"road_{mode}.mp4"), W, H, DUR, audio=mixwav, workers=4)
