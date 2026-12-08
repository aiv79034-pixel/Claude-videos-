"""'What if every country was made entirely out of its most famous food?'  (ending A: soup globe)

Render:  python3 -m projects.food.scene preview|final|still T ...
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
from engine.camera import Camera, Key  # noqa: E402
from engine.earth import project  # noqa: E402
from engine.food import FoodLayer, SoupOcean, heat_fx, steam_fx  # noqa: E402
from engine.geo import Region, countries, poly_area_km2  # noqa: E402
from engine.narration import find_word  # noqa: E402
from engine.anim import ease  # noqa: E402
from engine.render import FlagActor, Scene, render, still  # noqa: E402
from engine.text import Captions, chunk_captions  # noqa: E402

WORDS = json.load(open(os.path.join(HERE, "words.json")))
DUR = WORDS["duration"] + 0.5
GLOBE = C.GLOBE_ALT
SY = -0.035


def at(word, line=None, nth=0, d=0.0):
    return find_word(WORDS, word, line, nth)[0] + d


def end(word, line=None, nth=0, d=0.0):
    return find_word(WORDS, word, line, nth)[1] + d


def line_t(n):
    return WORDS["lines"][n - 1][0]


def poly(coords):
    return [np.asarray(coords + [coords[0]], np.float64)]


MED_FLOW = poly([(2.0, 45.5), (24.0, 45.5), (24.0, 31.0), (2.0, 31.0)])  # water mask keeps it in the sea
INDIAN_FLOW = poly([(66.0, 24.5), (72.5, 21.5), (76.6, 8.0), (80.2, 8.5), (82.0, 16.5), (87.5, 21.5), (92.0, 21.0),
                    (95.0, 5.0), (90.0, -8.0), (72.0, -10.0), (58.0, 2.0), (56.0, 18.0)])
SYRUP = [(-140, 49.5), (-55, 49.5), (-55, 70), (-140, 70)]


def italy_parts():
    ita = countries()["ITA"]
    sic = [p for p in ita if 36.4 < p[0][:, 1].mean() < 38.4 and 12 < p[0][:, 0].mean() < 15.8 and poly_area_km2([p]) > 20000]
    rest = [p for p in ita if not any(p is q for q in sic)]
    return Region("food_ITA_main", rest), Region("food_ITA_sicily", sic)


def build(W, H):
    L, A, K, sh, WD, POST = [], [], [], [], [], []

    # ---------------- L1 globe opener
    t2 = line_t(2)
    K += [Key(0.0, 34, -12, GLOBE * 1.05, sy=SY), Key(t2 - 0.05, 41, 6, GLOBE * 0.9, ease="linear", sy=SY)]
    tc = at("country", 1)
    tfood = at("food", 1)
    for i, (c, la, lo) in enumerate([("IT", 42.8, 12.6), ("FR", 46.6, 2.4), ("DE", 51.0, 10.3), ("ES", 40.2, -3.7),
                                       ("GB", 53.5, -1.8)]):
        A.append(FlagActor(c, [(0, la, lo)], tc + 0.08 * i, t2 + 0.1, size=0.05, alt_ref=GLOBE, zoom_exp=0.0,
                           emotions=[(0, "neutral"), (tfood, "happy")]))

    # ---------------- L2 Italy pizza, Sicily slice breaks off
    tit = at("Italy", 2)
    tpz = at("pizza", 2)
    tsi = at("Sicily", 2)
    tbr = at("broke", 2)
    K += [Key(t2 + 0.75, 42.0, 12.8, 0.62, ease="inout"),
          Key(tsi - 0.1, 41.2, 13.6, 0.6),
          Key(tbr + 0.2, 39.2, 14.5, 0.52),
          Key(line_t(3) - 0.05, 39.6, 13.6, 0.55)]
    ita, sic = italy_parts()
    L.append(FoodLayer(ita, "pizza", tile_deg=1.5, reveal=dict(t0=tpz - 0.15, t1=tpz + 0.7, mode="grow", origin=(42.5, 12.6),
                                                              radius_km=1050, noise_km=60)))
    L.append(FoodLayer(sic, "pizza", tile_deg=1.5, reveal=dict(t0=tpz + 0.35, t1=tpz + 0.8, mode="grow",
                                                              origin=(37.6, 14.2), radius_km=250, noise_km=30),
                       offset=[(tbr - 0.15, 0, 0), (tbr + 0.45, -0.55, -0.85)]))
    A.append(FlagActor("IT", [(0, 42.6, 12.8)], tit, line_t(4), size=0.09, alt_ref=0.6,
                       emotions=[(0, "happy"), (tpz, "celebrate"), (tbr, "shocked")], poses=[(0, "wave"), (tpz, "up"), (tbr, "shrug")],
                       says=[(tpz + 0.1, tsi, "Mamma mia!"), (tbr + 0.25, line_t(3) + 0.3, "My slice!")]))

    # ---------------- L3 France croissant, Germany sausage
    t3 = line_t(3)
    tfr = at("France", 3)
    tcr = at("croissant", 3)
    tge = at("Germany", 3)
    tsa = at("sausage", 3)
    K += [Key(tfr + 0.2, 46.8, 4.5, 0.95, arc=0.2),
          Key(tge, 48.5, 6.5, 0.98),
          Key(line_t(4) - 0.05, 49.2, 8.0, 0.9)]
    L.append(FoodLayer(Region.of(["FRA"]), "croissant", tile_deg=4.5,
                       reveal=dict(t0=tcr - 0.15, t1=tcr + 0.6, mode="grow", origin=(46.6, 2.4), radius_km=800, noise_km=60)))
    L.append(FoodLayer(Region.of(["DEU"]), "sausage", tile_deg=2.6, gloss=0.35,
                       reveal=dict(t0=tsa - 0.15, t1=tsa + 0.6, mode="grow", origin=(51.0, 10.3), radius_km=650, noise_km=50)))
    A.append(FlagActor("FR", [(0, 46.6, 2.4)], tfr, line_t(4) + 0.3, size=0.08, alt_ref=0.95,
                       emotions=[(0, "neutral"), (tcr + 0.2, "happy")], says=[(tcr + 0.3, tge, "Magnifique!")]))
    A.append(FlagActor("DE", [(0, 51.0, 10.3)], tge, line_t(4) + 0.3, size=0.08, alt_ref=0.95,
                       emotions=[(0, "neutral"), (tsa + 0.2, "proud")], poses=[(tsa + 0.2, "hips")],
                       says=[(tsa + 0.3, line_t(4) + 0.2, "Wunderbar!")]))

    # ---------------- L4 messy in Asia: pull-out + spin
    t4 = line_t(4)
    K += [Key(t4 + 0.7, 40.0, 30.0, GLOBE * 0.85, sy=SY),
          Key(line_t(5) - 0.05, 32.0, 100.0, GLOBE * 0.7, sy=SY)]

    # ---------------- L5 Japan sushi, China dumpling, India curry
    tja = at("Japan", 5)
    tsu = at("sushi", 5)
    tch = at("China", 5)
    tdu = at("dumpling", 5)
    tin = at("India", 5)
    tcu = at("curry", 5)
    K += [Key(tsu, 36.0, 136.0, 1.9),
          Key(tdu + 0.1, 34.0, 106.0, 3.2),
          Key(tcu + 0.1, 22.0, 80.0, 2.3),
          Key(line_t(6) - 0.05, 21.0, 79.0, 2.25)]
    L.append(FoodLayer(Region.of(["JPN"]), "sushi", tile_deg=1.6,
                       reveal=dict(t0=tsu - 0.15, t1=tsu + 0.5, mode="grow", origin=(36.5, 138.5), radius_km=1300, noise_km=60)))
    L.append(FoodLayer(Region.of(["CHN"]), "dumpling", tile_deg=9.0, thickness=0.014,
                       reveal=dict(t0=tdu - 0.15, t1=tdu + 0.6, mode="grow", origin=(34.0, 104.0), radius_km=3200, noise_km=200)))
    L.append(FoodLayer(Region.of(["IND"]), "curry", tile_deg=5.0, bubbles=True, gloss=0.15,
                       reveal=dict(t0=tcu - 0.15, t1=tcu + 0.6, mode="grow", origin=(22.0, 79.0), radius_km=1900, noise_km=120)))
    A.append(FlagActor("JP", [(0, 37.5, 139.5)], tja, line_t(6), size=0.07, alt_ref=1.9, zoom_exp=0.3,
                       emotions=[(0, "neutral"), (tsu + 0.2, "happy")]))
    A.append(FlagActor("CN", [(0, 35.0, 104.0)], tch, line_t(6), size=0.07, alt_ref=3.2, zoom_exp=0.3,
                       emotions=[(0, "neutral"), (tdu + 0.2, "proud")], says=[(tdu + 0.3, tin, "Steamy!")]))
    A.append(FlagActor("IN", [(0, 23.0, 78.5)], tin, line_t(6) + 0.2, size=0.075, alt_ref=2.3, zoom_exp=0.3,
                       emotions=[(0, "neutral"), (tcu + 0.2, "celebrate")], poses=[(tcu + 0.2, "up")],
                       says=[(tcu + 0.35, line_t(6) + 0.1, "Spicy!")]))

    # ---------------- L6 USA cheeseburger, Canada pancake + maple syrup
    t6 = line_t(6)
    tus = at("States", 6)
    tbu = at("cheeseburger", 6)
    tca = at("Canada", 6)
    tpa = at("pancake", 6)
    tsy = at("syrup", 6)
    K += [Key(tus, 30.0, 170.0, GLOBE * 0.8, sy=SY),
          Key(tbu - 0.1, 40.0, -100.0, GLOBE * 0.55, sy=SY),
          Key(tbu + 0.6, 40.0, -98.0, 3.1),
          Key(tca + 0.2, 48.0, -98.0, 3.6),
          Key(tsy + 0.2, 50.0, -96.0, 3.7),
          Key(line_t(7) - 0.05, 49.0, -97.0, 3.6)]
    L.append(FoodLayer(Region.of(["USA"]), "burger_bun", tile_deg=6.0, edge="burger_edge", thickness=0.03,
                       reveal=dict(t0=tbu - 0.15, t1=tbu + 0.6, mode="grow", origin=(39.0, -98.0), radius_km=3200, noise_km=150)))
    L.append(FoodLayer(Region.of(["CAN"]), "pancake", tile_deg=9.0, thickness=0.016,
                       reveal=dict(t0=tpa - 0.15, t1=tpa + 0.6, mode="grow", origin=(57.0, -100.0), radius_km=3800, noise_km=200)))
    L.append(FoodLayer(Region.of(["CAN"], clip=SYRUP), "maple_syrup", tile_deg=6.0, gloss=0.6, thickness=0.004, opacity=0.86,
                       reveal=dict(t0=tsy - 0.3, t1=tsy + 1.4, mode="grow", origin=(56.0, -96.0), radius_km=2600,
                                   noise_km=700, noise_scale=4.0, ease="out"), z=1))
    A.append(FlagActor("US", [(0, 39.5, -99.0)], tus + 0.3, line_t(7) + 0.2, size=0.065, alt_ref=3.1, zoom_exp=0.3,
                       emotions=[(0, "neutral"), (tbu + 0.2, "celebrate")], poses=[(tbu + 0.2, "up")],
                       says=[(tbu + 0.3, tca, "Yeehaw!")]))
    A.append(FlagActor("CA", [(0, 58.0, -105.0)], tca, line_t(7) + 0.2, size=0.06, alt_ref=3.6, zoom_exp=0.3,
                       emotions=[(0, "neutral"), (tsy, "happy")], says=[(tsy + 0.2, line_t(7) + 0.1, "Sweet, eh?")]))

    # ---------------- L7 Australia's unusual problem
    t7 = line_t(7)
    tau = at("Australia", 7)
    K += [Key(tau + 0.3, -8.0, 175.0, GLOBE * 0.8, sy=SY),
          Key(line_t(8) - 0.05, -24.0, 136.0, GLOBE * 0.6, sy=SY)]
    A.append(FlagActor("AU", [(0, -24.5, 134.0)], tau + 0.5, line_t(9), size=0.075, alt_ref=GLOBE * 0.6, zoom_exp=0.3,
                       emotions=[(0, "nervous"), (at("Vegemite", 8) + 0.2, "smug")],
                       says=[(at("Vegemite", 8) + 0.3, at("foreigners", 8), "Delicious!")]))

    # ---------------- L8 Vegemite + foreigners say yuck
    tve = at("Vegemite", 8)
    tfo = at("foreigners", 8)
    K += [Key(tve + 0.2, -26.0, 134.0, 2.6), Key(line_t(9) - 0.05, -26.5, 134.5, 2.5)]
    L.append(FoodLayer(Region.of(["AUS"]), "vegemite", tile_deg=7.0, gloss=0.5, thickness=0.014,
                       reveal=dict(t0=tve - 0.15, t1=tve + 0.6, mode="grow", origin=(-25.0, 134.0), radius_km=2600, noise_km=200)))
    for i, (c, x, s) in enumerate([("US", 0.22, "Yuck!"), ("GB", 0.5, "No thanks."), ("FR", 0.78, "Non!")]):
        A.append(FlagActor(c, [(0, 0, 0)], tfo + 0.12 * i, line_t(9) - 0.05, size=0.075, screen=(x, 0.22),
                           emotions=[(0, "disgust")], says=[(tfo + 0.12 * i + 0.1, line_t(9) - 0.1, s)]))

    # ---------------- L9 Switzerland chocolate
    t9 = line_t(9)
    tsw = at("Switzerland", 9)
    tco = at("chocolate", 9)
    K += [Key(tsw + 0.2, 30.0, 60.0, GLOBE * 0.85, sy=SY),
          Key(tco - 0.05, 46.8, 8.2, 0.45, ease="inout"),
          Key(line_t(10) - 0.05, 46.75, 8.25, 0.42)]
    choc = FoodLayer(Region.of(["CHE"]), "chocolate", tile_deg=0.55, gloss=0.3, thickness=0.02,
                     reveal=dict(t0=tco - 0.5, t1=tco + 0.2, mode="grow", origin=(46.8, 8.2), radius_km=260, noise_km=20),
                     melt=None)
    L.append(choc)
    A.append(FlagActor("CH", [(0, 46.85, 8.3)], tsw + 0.6, line_t(11) + 0.6, size=0.09, alt_ref=0.45, zoom_exp=0.4,
                       emotions=[(0, "neutral"), (tco + 0.2, "happy")]))

    # ---------------- L10 sounds good: wide globe, everyone happy
    t10 = line_t(10)
    for i, (c, la, lo, s_) in enumerate([("IT", 42.6, 12.8, "Yum!"), ("FR", 46.6, 2.4, ""), ("DE", 51.0, 10.3, ""),
                                          ("IN", 23.0, 78.5, "Yum!"), ("EG", 26.5, 30.0, "")]):
        A.append(FlagActor(c, [(0, la, lo)], t10 + 0.5 + 0.07 * i, line_t(11) + 0.3, size=0.05, alt_ref=GLOBE, zoom_exp=0.0,
                           emotions=[(0, "celebrate")], poses=[(0, "up")], bounces=[t10 + 1.0 + 0.05 * i],
                           says=[(t10 + 0.7, line_t(11) + 0.1, s_)] if s_ else []))
    K += [Key(t10 + 0.75, 38.0, 20.0, GLOBE * 0.92, sy=SY), Key(line_t(11) - 0.05, 36.0, 26.0, GLOBE * 0.88, sy=SY)]

    # ---------------- L11 summer: melting, cheese slides, curry flows
    t11 = line_t(11)
    tsum = at("summer", 11)
    tme = at("melting", 11)
    tch = at("cheese", 11)
    tme2 = at("Mediterranean", 11)
    tind = at("India's", 11) if any(w[2].startswith("India's") for w in WORDS["words"]) else at("curry", 11) - 0.3
    tfl = at("flow", 11)
    K += [Key(tsum + 0.3, 44.6, 10.0, 1.45, ease="inout"),
          Key(tme + 0.2, 45.2, 9.2, 1.2),
          Key(tch, 42.5, 12.5, 1.7),
          Key(tme2 + 0.35, 40.5, 13.8, 1.85),
          Key(tind + 0.55, 18.0, 76.0, 3.4, arc=0.6),
          Key(tfl + 0.2, 13.0, 78.0, 2.7),
          Key(line_t(12) - 0.05, 11.0, 79.0, 2.8)]
    choc.melt = dict(t0=tme - 0.1, t1=tme + 2.2, length=0.08)
    L.append(FoodLayer(Region("med_flow", [MED_FLOW]), "cheese", tile_deg=2.0, gloss=0.0, thickness=0.004, water_only=True,
                       reveal=dict(t0=tch - 0.35, t1=tme2 + 0.5, mode="grow", origin=(41.0, 13.8), radius_km=620, noise_km=260, noise_scale=7.0,
                                   ease="out"), flash=False, z=-1))
    L.append(FoodLayer(Region("indian_flow", [INDIAN_FLOW]), "curry", tile_deg=5.0, gloss=0.2, thickness=0.004, water_only=True,
                       bubbles=True, reveal=dict(t0=tfl - 0.2, t1=tfl + 2.0, mode="grow", origin=(8.3, 77.5), radius_km=1300,
                                                 noise_km=520, noise_scale=6.0, ease="out"), flash=False, z=-1))
    A.append(FlagActor("IT", [(0, 42.6, 12.8)], tch - 0.1, line_t(12), size=0.06, alt_ref=1.5, zoom_exp=0.3,
                       emotions=[(0, "shocked")], says=[(tch + 0.3, tme2 + 0.6, "My cheese!")], shakes=[(tch, tch + 0.6)]))

    def heat(img, t):
        s = min(1.0, max(0.0, (t - tsum + 0.2) / 0.8)) * (1 - min(1.0, max(0.0, (t - line_t(12) - 0.5) / 1.0)))
        return heat_fx(img, t, s * 0.9)
    POST.append(heat)

    # ---------------- L12 the soup
    t12 = line_t(12)
    tev = at("eventually", 12)
    tgi = at("giant", 12)
    tdi = at("disgusting", 12)
    K += [Key(t12 + 0.8, 20.0, 45.0, GLOBE * 0.95, sy=SY),
          Key(tgi, 18.0, 30.0, GLOBE * 1.02, sy=SY),
          Key(DUR, 16.0, 18.0, GLOBE * 1.1, sy=SY)]
    soup = SoupOcean(tev - 0.3, tgi + 1.0, origins=[(36.0, 18.0), (0.0, 75.0)])
    soup.z = -5
    L.append(soup)
    WD.append(lambda img, view, t, W_, H_: soup.draw_pieces(img, view, t, W_, H_, project))
    POST.append(lambda img, t: steam_fx(img, t, min(1.0, max(0.0, (t - tev) / 1.2))))
    for i, (c, la, lo, s) in enumerate([("IT", 42.8, 12.6, "Ew!"), ("FR", 46.6, 2.4, ""), ("DE", 51.0, 10.3, "Yuck!"),
                                         ("EG", 26.5, 30.0, ""), ("IN", 23.0, 78.5, "Ew!"), ("SA", 24.0, 45.0, ""),
                                         ("NG", 9.5, 8.0, ""), ("CN", 34.0, 104.0, "")]):
        A.append(FlagActor(c, [(0, la, lo)], tdi - 0.3 + 0.06 * i, 1e9, size=0.045, alt_ref=GLOBE, zoom_exp=0.0,
                           emotions=[(0, "disgust")], says=[(tdi + 0.1 * i, DUR, s)] if s else [],
                           shakes=[(tdi, tdi + 0.6)]))
    sh.append((end("soup", 12), 0.4, 0.006))

    def rim(t):
        p = min(1.0, max(0.0, (t - tgi) / 1.2))
        return tuple(np.array(C.ATMO_RIM) * (1 - p) + np.array((235, 150, 70)) * p)

    cap = Captions(chunk_captions(WORDS["words"]), W, H)
    return Scene(W, H, DUR, Camera(K, sh), L, A, [], [], cap, world_draw=WD, post=POST, rim_fn=rim, want_water=True)


def sound_cues():
    cues = []
    q = cues.append
    for i in range(5):
        q((at("country", 1) + 0.08 * i, "pop", -14, dict(f0=650 + 60 * i)))
    q((line_t(2) - 0.05, "dive", -4, dict(dur=0.75)))
    q((at("pizza", 2) - 0.15, "sizzle", -9, dict(dur=1.1)))
    q((at("broke", 2), "splat", -8, {}))
    q((at("France", 3) - 0.15, "whoosh", -10, dict(dur=0.5)))
    q((at("croissant", 3) - 0.15, "sizzle", -12, dict(dur=0.8)))
    q((at("sausage", 3) - 0.15, "sizzle", -8, dict(dur=1.2)))
    q((line_t(4), "pullout", -7, dict(dur=0.7)))
    q((line_t(4) + 0.6, "whoosh", -8, dict(dur=0.8)))
    q((at("sushi", 5) - 0.1, "pop", -10, {}))
    q((at("dumpling", 5) - 0.3, "whoosh", -11, dict(dur=0.5)))
    q((at("dumpling", 5), "splat", -12, {}))
    q((at("curry", 5) - 0.3, "whoosh", -11, dict(dur=0.5)))
    q((at("curry", 5), "bubbling", -10, dict(dur=1.5)))
    q((at("States", 6) - 0.3, "whoosh", -6, dict(dur=0.8, f0=200, f1=3000)))
    q((at("cheeseburger", 6) - 0.1, "sizzle", -9, dict(dur=1.0)))
    q((at("pancake", 6) - 0.1, "pop", -12, dict(f0=500, f1=260)))
    q((at("syrup", 6) - 0.3, "glug", -6, {}))
    q((line_t(7), "whoosh", -7, dict(dur=0.8)))
    q((at("Vegemite", 8) - 0.1, "splat", -6, {}))
    for i in range(3):
        q((at("foreigners", 8) + 0.12 * i, "boing", -14, {}))
    q((at("Switzerland", 9) - 0.1, "whoosh", -8, dict(dur=0.6)))
    q((at("chocolate", 9) - 0.6, "dive", -7, dict(dur=0.6)))
    q((at("chocolate", 9), "ding", -12, {}))
    q((line_t(10), "pullout", -8, dict(dur=0.7)))
    q((at("summer", 11) - 0.2, "riser", -10, dict(dur=1.0)))
    q((at("melting", 11), "steam", -12, dict(dur=1.4)))
    q((at("cheese", 11), "glug", -8, {}))
    q((at("flow", 11) - 0.5, "whoosh", -8, dict(dur=0.7)))
    q((at("flow", 11), "glug", -7, {}))
    q((line_t(12), "pullout", -7, dict(dur=0.8)))
    q((at("eventually", 12), "bubbling", -8, dict(dur=max(1.5, DUR - at("eventually", 12)))))
    q((at("eventually", 12), "steam", -14, dict(dur=max(1.5, DUR - at("eventually", 12)))))
    q((at("disgusting", 12), "boing", -12, {}))
    q((end("soup", 12) - 0.05, "blub", -2, dict(f0=150, gain=0.9)))
    q((end("soup", 12) - 0.05, "boom", -9, dict(dur=0.6, f=48)))
    return cues


def music_segments():
    # playful bed until 'summer', silence (heat, bubbling) to the end
    return [(0.0, at("summer", 11) + 0.1, 0.05, 0.6, 0.0)]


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
    mix(os.path.join(HERE, "voice.wav"), sound_cues(), DUR, mixwav,
        music=os.path.join(C.DATA, "music", "mk_514.mp3"), music_segments=music_segments())
    render(build, os.path.join(out, f"food_{mode}.mp4"), W, H, DUR, audio=mixwav, workers=4)
