"""'What if every country owned all the land where its language is spoken?'

Scene plan (see SCENE_PLAN.md). Every event is keyed to a narration word via at().
Render:  python3 -m projects.languages.scene preview|final|still T
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from engine import config as C  # noqa: E402
from engine.camera import Camera, Key  # noqa: E402
from engine.geo import Region  # noqa: E402
from engine.narration import find_word  # noqa: E402
from engine.overlay import Layer  # noqa: E402
from engine.render import Counter, FlagActor, PlaceLabel, Scene, render, still  # noqa: E402
from engine.text import Captions, chunk_captions  # noqa: E402

WORDS = json.load(open(os.path.join(HERE, "words.json")))
DUR = WORDS["duration"] + 0.4


def at(word, line=None, nth=0, d=0.0):
    return find_word(WORDS, word, line, nth)[0] + d


def end(word, line=None, nth=0, d=0.0):
    return find_word(WORDS, word, line, nth)[1] + d


def line_t(n):
    return WORDS["lines"][n - 1][0]


GLOBE = C.GLOBE_ALT
SY = -0.035  # globe sits slightly above centre, like the references

# ------------------------------------------------------------------ territories
SWISS_DE = [(5.9, 47.9), (10.6, 47.9), (10.6, 46.55), (9.0, 46.45), (8.3, 46.6), (7.6, 46.3), (7.0, 46.9), (7.1, 47.5), (5.9, 47.6)]
QUEBEC = [(-79.6, 62.6), (-64.0, 60.6), (-57.0, 52.0), (-63.0, 51.0), (-68.0, 48.6), (-64.5, 48.8), (-66.0, 45.0), (-74.7, 44.9), (-79.6, 46.6)]
SPANISH = ["MEX", "GTM", "SLV", "HND", "NIC", "CRI", "PAN", "CUB", "DOM", "COL", "VEN", "ECU", "PER", "BOL", "PRY", "CHL", "ARG", "URY"]
FRANCO_AFRICA = ["SEN", "GIN", "MLI", "CIV", "BFA", "TGO", "BEN", "NER", "TCD", "CMR", "CAF", "GAB", "COG", "COD", "MDG"]
ARABIC = ["MAR", "MRT", "DZA", "TUN", "LBY", "EGY", "SDN", "SAU", "YEM", "OMN", "ARE", "QAT", "BHR", "KWT", "IRQ", "SYR", "JOR", "LBN", "PSX"]
ENGLISH_MORE = ["IRL", "JAM", "GUY", "BLZ", "NGA", "GHA", "KEN", "UGA", "ZMB", "ZWE", "BWA", "NAM", "ZAF", "IND", "PAK", "PHL"]
AMERICAS_BBOX = (-118, -56, -34, 33)
AFRICA_BBOX = (-18, -26, 51, 24)
NA_BBOX = (-170, 15, -52, 84)
OCEANIA_BBOX = (112, -48, 179, -10)
WORLD_BBOX = (-180, -60, 180, 80)


def build(W, H):
    L = []          # layers
    A = []          # flag actors
    LB = []         # place labels
    CN = []         # counters
    K = []          # camera keys
    sh = []         # camera shakes

    # ---------------- L1: opening globe, Europe/Atlantic, flags greet in their languages
    t_l1 = 0.0
    K += [Key(0.0, 36, -26, GLOBE * 1.04, sy=SY),
          Key(line_t(2) - 0.05, 42, -2, GLOBE * 0.88, ease="linear", sy=SY)]
    greet = [("DE", 52.0, 13.0, "Hallo!"), ("FR", 46.0, 2.0, "Bonjour!"), ("ES", 39.5, -3.0, "¡Hola!"),
             ("PT", 39.0, -11.5, "Olá!"), ("GB", 55.0, -3.5, "Hello!")]
    t_country = at("country", 1)
    t_lang = at("language", 1)
    for i, (c, la, lo, word) in enumerate(greet):
        A.append(FlagActor(c, [(0, la, lo)], t_country + i * 0.1, line_t(2) + 0.05, size=0.048, alt_ref=GLOBE,
                           zoom_exp=0.0, emotions=[(0, "happy")],
                           says=[(t_lang + i * 0.12, line_t(2) - 0.1, word)] if c in ("DE", "ES", "GB") else []))

    # ---------------- L2: dive into Germany, expand into Austria + German Switzerland
    t2 = line_t(2)
    tg = at("Germany", 2)
    te = at("expand", 2)
    ts = at("Switzerland", 2)
    K += [Key(t2 + 0.75, 49.6, 11.0, 0.62, ease="inout"),
          Key(te, 49.2, 11.3, 0.58),
          Key(ts + 0.1, 47.9, 10.2, 0.5),
          Key(line_t(3) - 0.05, 47.6, 9.6, 0.47)]
    de = Region.of(["DEU"])
    de_big = (5.5, 45.7, 17.3, 55.1)
    L.append(Layer(de, flag="DE", flag_bbox=de_big, reveal=dict(t0=tg, t1=tg + 0.01)))
    L.append(Layer(Region.of(["AUT"]), flag="DE", flag_bbox=de_big,
                   reveal=dict(t0=te, t1=te + 1.1, mode="grow", origin=(48.1, 11.6), radius_km=720, noise_km=60)))
    L.append(Layer(Region.of(["CHE"], clip=SWISS_DE), flag="DE", flag_bbox=de_big,
                   reveal=dict(t0=ts - 0.1, t1=ts + 0.8, mode="grow", origin=(47.8, 9.0), radius_km=260, noise_km=30)))
    A.append(FlagActor("DE", [(0, 51.0, 10.3)], tg, line_t(3) + 0.3, size=0.10, alt_ref=0.6,
                       emotions=[(0, "happy"), (te, "smug"), (ts + 0.5, "celebrate")], poses=[(0, "wave"), (ts + 0.5, "up")]))
    A.append(FlagActor("AT", [(0, 47.5, 14.4)], te - 0.15, line_t(3) + 0.3, size=0.075, alt_ref=0.6,
                       emotions=[(0, "neutral"), (te + 0.3, "shocked")], says=[(te + 0.4, ts + 0.3, "Hey!")],
                       shakes=[(te + 0.3, te + 0.8)]))
    A.append(FlagActor("CH", [(0, 46.75, 7.8)], ts - 0.2, line_t(3) + 0.3, size=0.075, alt_ref=0.6,
                       emotions=[(0, "nervous"), (ts + 0.6, "confused")], says=[(ts + 0.7, line_t(3) + 0.2, "Only half!")]))

    # ---------------- L3: Portugal (tiny) -> across the Atlantic -> Brazil
    t3 = line_t(3)
    tp = at("Portugal", 3)
    tsm = at("smallest", 3)
    tsu = at("suddenly", 3)
    tbr = at("Brazil", 3)
    K += [Key(tp + 0.35, 40.0, -6.5, 0.75, arc=0.25),
          Key(tsm + 0.3, 39.6, -7.8, 0.55),
          Key(tsu - 0.05, 39.4, -8.2, 0.5),
          Key(tsu + 0.55, 20.0, -25.0, GLOBE * 0.8, ease="inout", sy=SY),       # pull out, globe spins west
          Key(tbr - 0.35, -6.0, -42.0, GLOBE * 0.62, ease="inout", sy=SY),
          Key(tbr + 0.25, -11.0, -51.0, 2.4, ease="inout")]                         # dive onto Brazil
    L.append(Layer(Region.of(["PRT"]), flag="PT", reveal=dict(t0=tp, t1=tp + 0.01)))
    A.append(FlagActor("PT", [(0, 39.6, -8.0)], tp, tsu + 0.6, size=0.05, alt_ref=0.55, zoom_exp=0.6,
                       emotions=[(0, "sad"), (tsm + 0.6, "smug")], poses=[(0, "none")], says=[(tsm, tsu, "Tiny...")]))
    L.append(Layer(Region.of(["BRA"]), flag="PT",
                   reveal=dict(t0=tbr - 0.05, t1=tbr + 1.2, mode="grow", origin=(-8.0, -35.0), radius_km=4300, noise_km=250)))
    A.append(FlagActor("PT", [(0, -10.0, -50.5)], tbr + 0.3, line_t(4) + 0.4, size=0.08, alt_ref=2.4,
                       emotions=[(0, "celebrate")], poses=[(0, "up")], bounces=[tbr + 0.5]))
    A.append(FlagActor("BR", [(0, -16.5, -45.0)], tbr + 0.1, line_t(4) + 0.4, size=0.07, alt_ref=2.4,
                       emotions=[(0, "shocked"), (tbr + 0.9, "confused")], says=[(tbr + 0.6, line_t(4) + 0.3, "Wait, what?")]))
    K += [Key(line_t(4) - 0.1, -12.0, -51.5, 2.2)]

    # ---------------- L4: Spain on the globe (Atlantic view shows both Spain and Latin America)
    t4 = line_t(4)
    tsp = at("Spain", 4)
    K += [Key(t4 + 0.7, 18.0, -38.0, GLOBE * 0.72, ease="inout", sy=SY),
          Key(tsp + 0.1, 25.0, -25.0, GLOBE * 0.66, sy=SY)]
    L.append(Layer(Region.of(["ESP"]), flag="ES", reveal=dict(t0=tsp - 0.05, t1=tsp)))
    A.append(FlagActor("ES", [(0, 40.2, -3.7)], tsp - 0.05, 1e9, size=0.075, alt_ref=GLOBE * 0.66, zoom_exp=0.25,
                       emotions=[(0, "smug")], poses=[(0, "hips")]))

    # ---------------- L5: Spanish across the Americas + counter
    t5 = line_t(5)
    tc = at("Central", 5)
    tam = at("America", 5)
    tme = at("meaning", 5)
    tru = at("Russia", 5)
    K += [Key(tc, 8.0, -62.0, GLOBE * 0.66, sy=SY),
          Key(tam + 0.4, -2.0, -72.0, GLOBE * 0.6, sy=SY),
          Key(line_t(6) - 0.05, 2.0, -68.0, GLOBE * 0.64, sy=SY)]
    order = SPANISH  # north -> south
    span = max(0.9, tam - tc + 0.3)
    for i, c in enumerate(order):
        t0 = tc - 0.1 + span * i / len(order)
        L.append(Layer(Region.of([c]), flag="ES", flag_bbox=AMERICAS_BBOX, reveal=dict(t0=t0, t1=t0 + 0.05), border=0.8))
    CN.append(Counter(tme, line_t(6) - 0.15, [(tme, 0.5), (tru - 0.6, 11.9)], fmt="{:.1f}", unit="million km²",
                      title="Spain"))
    A.append(FlagActor("MX", [(0, 23.6, -102.0)], tc - 0.1, line_t(6), size=0.05, alt_ref=GLOBE * 0.6, zoom_exp=0.2,
                       emotions=[(0, "shocked")]))
    A.append(FlagActor("AR", [(0, -35.0, -65.0)], tam - 0.1, line_t(6), size=0.05, alt_ref=GLOBE * 0.6, zoom_exp=0.2,
                       emotions=[(0, "confused")]))
    A.append(FlagActor("RU", [(0, 0, 0)], tru - 0.05, line_t(6) - 0.1, size=0.07, screen=(0.78, 0.2),
                       emotions=[(0, "smug")], says=[(tru + 0.15, line_t(6) - 0.15, "Still bigger.")]))

    # ---------------- L6: France -> Quebec -> Africa
    tf = at("France", 6)
    tca = at("Canada", 6)
    taf = at("Africa", 6)
    K += [Key(tf + 0.25, 40.0, -30.0, GLOBE * 0.7, sy=SY),
          Key(tca - 0.1, 50.0, -68.0, GLOBE * 0.5, sy=SY),
          Key(taf - 0.35, 49.0, -66.0, GLOBE * 0.52, sy=SY),
          Key(taf - 0.1, 25.0, -20.0, GLOBE * 0.66, sy=SY),
          Key(taf + 0.5, 6.0, 8.0, GLOBE * 0.52, sy=SY),
          Key(line_t(7) - 0.05, 9.0, 10.0, GLOBE * 0.5, sy=SY)]
    L.append(Layer(Region.of(["FRA"]), flag="FR", reveal=dict(t0=tf - 0.05, t1=tf)))
    A.append(FlagActor("FR", [(0, 46.6, 2.4)], tf - 0.05, line_t(7), size=0.07, alt_ref=GLOBE * 0.6, zoom_exp=0.25,
                       emotions=[(0, "happy"), (taf, "celebrate")], poses=[(0, "wave"), (taf, "up")]))
    L.append(Layer(Region.of(["CAN"], clip=QUEBEC), flag="FR",
                   reveal=dict(t0=tca - 0.35, t1=tca + 0.35, mode="grow", origin=(46.8, -71.2), radius_km=1900, noise_km=120)))
    A.append(FlagActor("CA", [(0, 56.0, -100.0)], tca + 0.1, line_t(7), size=0.06, alt_ref=GLOBE * 0.5, zoom_exp=0.2,
                       emotions=[(0, "confused")], says=[(tca + 0.3, taf, "Pardon?")]))
    for i, c in enumerate(FRANCO_AFRICA):
        t0 = taf - 0.05 + 0.7 * i / len(FRANCO_AFRICA)
        L.append(Layer(Region.of([c]), color=(30, 80, 200), reveal=dict(t0=t0, t1=t0 + 0.05), border=0.8))

    # ---------------- L7: Arabic-speaking union, Atlantic -> Persian Gulf
    t7 = line_t(7)
    tar = at("Arabic", 7)
    tun = at("united", 7)
    tst = at("stretching", 7)
    tatl = at("Atlantic", 7)
    tpg = at("Gulf", 7)
    K += [Key(tar + 0.2, 25.0, 12.0, GLOBE * 0.48, sy=SY),
          Key(tst, 27.0, -2.0, 2.6),
          Key(tatl + 0.3, 28.0, -6.0, 2.5),
          Key(tpg - 0.1, 26.0, 40.0, 2.7, arc=0.15),
          Key(line_t(8) - 0.05, 26.0, 44.0, 2.75)]
    arab_flags = [("MA", 31.8, -7.0), ("DZ", 28.0, 2.6), ("EG", 26.5, 30.0), ("SA", 24.0, 45.0), ("IQ", 33.0, 43.7)]
    for i, (c, la, lo) in enumerate(arab_flags):
        A.append(FlagActor(c, [(0, la, lo)], tar + 0.08 * i, tun + 0.15 + 0.05 * i, size=0.055, alt_ref=GLOBE * 0.48,
                           zoom_exp=0.2, emotions=[(0, "happy")]))
    arab = Region.of(ARABIC)
    L.append(Layer(arab, color=(18, 150, 82), reveal=dict(t0=tun + 0.1, t1=tpg + 0.2, mode="grow", origin=(30.5, -9.8),
                                                         radius_km=7400, noise_km=260, ease="linear"), border=1.0))
    LB.append(PlaceLabel("Atlantic Ocean", 31.5, -12.5, tatl - 0.1, tpg + 0.3))
    LB.append(PlaceLabel("Persian Gulf", 27.2, 51.5, tpg - 0.15, line_t(8) + 0.2))

    # ---------------- L8: suspense - globe spins, 'one country'
    t8 = line_t(8)
    tev = at("every", 8)
    K += [Key(t8 + 0.7, 30.0, 30.0, GLOBE, sy=SY),
          Key(tev, 35.0, -20.0, GLOBE * 0.98, ease="inout", sy=SY),
          Key(line_t(9) - 0.02, 42.0, -10.0, GLOBE * 0.92, sy=SY)]

    # ---------------- L9: The United Kingdom (dive + impact)
    t9 = line_t(9)
    tk = at("Kingdom", 9)
    K += [Key(t9 + 0.7, 54.0, -2.5, 0.9, ease="inout"),
          Key(end("Kingdom", 9) + 0.15, 54.2, -2.8, 0.84)]
    sh.append((tk, 0.35, 0.006))
    L.append(Layer(Region.of(["GBR"]), flag="GB", reveal=dict(t0=tk - 0.05, t1=tk), pulse=[tk]))
    A.append(FlagActor("GB", [(0, 53.2, -1.6)], tk - 0.05, line_t(10) + 0.5, size=0.15, alt_ref=0.9, zoom_exp=0.55,
                       emotions=[(0, "proud")], poses=[(0, "hips")]))

    # ---------------- L10: USA & Canada -> Australia & NZ -> everywhere
    t10 = line_t(10)
    tus = at("States", 10)
    tcn = at("Canada", 10)
    tau = at("Australia", 10)
    tnz = at("Zealand", 10)
    ten = at("English", 10)
    K += [Key(max(tus - 0.1, end("Kingdom", 9) + 1.05), 45.0, -60.0, GLOBE * 0.7, sy=SY),
          Key(tcn + 0.2, 46.0, -96.0, GLOBE * 0.56, sy=SY),
          Key(tau - 0.15, -5.0, 170.0, GLOBE * 0.8, ease="inout", sy=SY),
          Key(tnz + 0.2, -32.0, 150.0, GLOBE * 0.55, sy=SY),
          Key(ten + 0.4, -10.0, 110.0, GLOBE * 0.85, sy=SY),
          Key(line_t(11) - 0.05, 0.0, 80.0, GLOBE * 0.88, sy=SY)]
    L.append(Layer(Region.of(["USA"]), flag="GB", flag_bbox=NA_BBOX, reveal=dict(t0=tus - 0.05, t1=tus)))
    L.append(Layer(Region.of(["CAN"]), flag="GB", flag_bbox=NA_BBOX, reveal=dict(t0=tcn - 0.05, t1=tcn)))
    A.append(FlagActor("US", [(0, 39.5, -99.0)], tus, t10 + 4.0, size=0.06, alt_ref=GLOBE * 0.56, zoom_exp=0.2,
                       emotions=[(0, "shocked"), (tcn, "angry")], says=[(tus + 0.3, tau - 0.2, "Not again!")]))
    A.append(FlagActor("CA", [(0, 58.0, -105.0)], tcn, t10 + 4.0, size=0.055, alt_ref=GLOBE * 0.56, zoom_exp=0.2,
                       emotions=[(0, "nervous")]))
    L.append(Layer(Region.of(["AUS"]), flag="GB", flag_bbox=OCEANIA_BBOX, reveal=dict(t0=tau - 0.05, t1=tau)))
    L.append(Layer(Region.of(["NZL"]), flag="GB", flag_bbox=OCEANIA_BBOX, reveal=dict(t0=tnz - 0.05, t1=tnz)))
    A.append(FlagActor("AU", [(0, -25.5, 134.0)], tau, line_t(12), size=0.06, alt_ref=GLOBE * 0.55, zoom_exp=0.2,
                       emotions=[(0, "smug")], says=[(tau + 0.25, ten, "Already got one.")]))
    A.append(FlagActor("NZ", [(0, -42.0, 172.5)], tnz, line_t(12), size=0.05, alt_ref=GLOBE * 0.55, zoom_exp=0.2,
                       emotions=[(0, "confused")]))
    for i, c in enumerate(ENGLISH_MORE):
        t0 = ten + 0.6 * i / len(ENGLISH_MORE)
        L.append(Layer(Region.of([c]), flag="GB", flag_bbox=WORLD_BBOX, reveal=dict(t0=t0, t1=t0 + 0.05), border=0.8))

    # ---------------- L11: empire bigger than the original + counter
    t11 = line_t(11)
    temp = at("empire", 11)
    tor = at("original", 11)
    K += [Key(temp, 10.0, 30.0, GLOBE * 0.9, sy=SY),
          Key(tor + 0.3, 30.0, -20.0, GLOBE * 0.92, sy=SY),
          Key(line_t(12) - 0.02, 38.0, -30.0, GLOBE * 0.9, sy=SY)]
    CN.append(Counter(t11 + 0.1, line_t(12) - 0.1, [(t11 + 0.1, 0.24), (tor, 38.2)], fmt="{:.1f}",
                      unit="million km²  (old empire: 35.5)", title="New British Empire"))

    # ---------------- L12: 'But there's a problem.' - freeze & punch-in
    t12 = line_t(12)
    tpr = at("problem", 12)
    K += [Key(t12 + 0.25, 39.0, -29.0, GLOBE * 0.8, ease="outback", sy=SY),
          Key(line_t(13) - 0.02, 39.5, -28.0, GLOBE * 0.78, sy=SY)]
    A.append(FlagActor("GB", [(0, 0, 0)], t12 + 0.05, line_t(13) + 0.1, size=0.16, screen=(0.5, 0.36),
                       emotions=[(0, "proud"), (tpr, "nervous")]))

    # ---------------- L13: multilingual countries -> everyone claims everyone
    t13 = line_t(13)
    tmu = at("multiple", 13)
    tcl = at("claiming", 13)
    K += [Key(t13 + 0.75, 47.8, 6.0, 1.15, ease="inout"),
          Key(tcl, 48.0, 5.6, 1.0),
          Key(line_t(14) - 0.38, 47.6, 6.4, 0.95)]
    hat = dict(color=(225, 40, 40))
    for i, c in enumerate(["CHE", "BEL", "LUX"]):
        t0 = tmu + 0.15 * i
        L.append(Layer(Region.of([c]), color=(250, 225, 120), reveal=dict(t0=t0, t1=t0 + 0.05),
                       hatch=dict(t0=tcl, **hat), opacity=0.8))
    claimers = [("FR", 47.3, 3.0, "Mine!"), ("DE", 50.2, 9.5, "No, mine!"), ("IT", 45.6, 10.8, "Ours!"),
                ("NL", 52.1, 5.4, "Half mine!")]
    for i, (c, la, lo, s) in enumerate(claimers):
        A.append(FlagActor(c, [(0, la, lo)], tmu + 0.1 * i, line_t(14) + 0.5, size=0.075, alt_ref=1.0, zoom_exp=0.4,
                           emotions=[(0, "angry")], poses=[(0, "point")], says=[(tcl + 0.18 * i, line_t(14) + 0.2, s)],
                           shakes=[(tcl, tcl + 0.6)]))
    A.append(FlagActor("CH", [(0, 46.8, 8.2)], tmu, line_t(14) + 0.5, size=0.07, alt_ref=1.0, emotions=[(0, "nervous")]))
    A.append(FlagActor("BE", [(0, 50.6, 4.6)], tmu + 0.15, line_t(14) + 0.5, size=0.06, alt_ref=1.0, emotions=[(0, "shocked")]))

    # ---------------- L14: pull out: the world's biggest border dispute
    t14 = line_t(14)
    tdi = at("dispute", 14)
    tbig = at("biggest", 14)
    K += [Key(t14 + 0.7, 35.0, 0.0, GLOBE * 0.95, ease="inout", sy=SY),
          Key(tbig, 30.0, -20.0, GLOBE * 0.9, sy=SY),
          Key(DUR, 28.0, -32.0, GLOBE * 0.84, sy=SY)]
    for i, c in enumerate(["CAN", "BEL", "CHE", "IND", "ZAF", "NGA", "CMR", "BOL", "PRY", "ESP", "MAR", "DZA"]):
        L.append(Layer(Region.of([c]), color=(250, 225, 120), opacity=0.55, reveal=dict(t0=tbig - 0.4 + 0.05 * i, t1=tbig + 0.05 * i),
                       hatch=dict(t0=tbig, **hat), border=0.6, z=5))
    fight = [("US", 39.5, -99.0), ("CA", 58, -105), ("BR", -10, -52), ("ES", 40.2, -3.7), ("FR", 46.6, 2.4),
             ("GB", 53.2, -1.6), ("DE", 51, 10.3), ("MA", 31.8, -7), ("NG", 9.5, 8.0), ("AR", -35, -65)]
    for i, (c, la, lo) in enumerate(fight):
        A.append(FlagActor(c, [(0, la, lo)], t14 + 0.6 + 0.07 * i, 1e9, size=0.045, alt_ref=GLOBE, zoom_exp=0.0,
                           emotions=[(0, "angry")], shakes=[(tdi - 0.1, DUR)], poses=[(0, "point")]))
    sh.append((tdi, 0.5, 0.008))

    # character punchline scene (ChatGPT artwork, animated here): cut with zoom-blur on line 14
    cuts = []
    if os.path.exists(os.path.join(ROOT, "assets", "dolls", "french_doll.png")):
        from engine.dolls import Doll, DollScene
        tcr = at("creating", 14)
        tbo = at("border", 14)
        de_d = Doll(os.path.join(ROOT, "assets/dolls/german_doll.png"), 0.29, 0.33, t_in=t14 + 0.05,
                    emotions=[(0, "smug"), (tcr + 0.3, "angry"), (tdi - 0.15, "shout")],
                    arms=[(0, "hips"), (tcr + 0.3, "point")], look=[(0, (0.5, 0))], shakes=[(tdi - 0.1, DUR)],
                    bounces=[t14 + 0.6])
        fr_d = Doll(os.path.join(ROOT, "assets/dolls/french_doll.png"), 0.71, 0.33, t_in=t14 + 0.15, flip=True,
                    emotions=[(0, "neutral"), (tcr, "angry"), (tbo, "shout")], point_dir=-1,
                    arms=[(0, "down"), (tcr, "point")], look=[(0, (-0.5, 0))], shakes=[(tdi - 0.1, DUR)])
        labels = [(tcr + 0.05, tbo, "This side is mine!", 0.31, 0.415), (tcr + 0.85, DUR, "Non! Mine!", 0.71, 0.415),
                  (tbo + 0.05, DUR, "Nein!", 0.29, 0.415)]
        cuts.append((t14, DUR + 1, DollScene(os.path.join(ROOT, "assets/scenes/border_checkpoint.png"), [de_d, fr_d],
                                             t14, DUR, labels=labels, push=0.08)))
        K.append(Key(t14 - 0.02, 47.6, 6.4, 0.7, ease="in"))  # punch toward the camera right before the cut
    cap = Captions(chunk_captions(WORDS["words"]), W, H)
    return Scene(W, H, DUR, Camera(K, sh), L, A, LB, CN, cap, cuts=cuts)


def sound_cues():
    """(t, name, gain_db, kwargs) - every cue tied to a visual event."""
    cues = []
    q = cues.append
    q((at("country", 1), "pop", -10, {}))
    for i in range(5):
        q((at("country", 1) + i * 0.1, "pop", -14, dict(f0=700 + 60 * i)))
    q((line_t(2) - 0.05, "dive", -4, dict(dur=0.7)))
    q((at("Germany", 2), "flap", -10, {}))
    q((at("expand", 2), "grow", -7, dict(dur=1.2)))
    q((at("Switzerland", 2) - 0.1, "grow", -10, dict(dur=0.8)))
    q((at("Portugal", 3) - 0.1, "whoosh", -10, dict(dur=0.5)))
    q((at("Portugal", 3), "pop", -10, dict(f0=1200, f1=700)))
    q((at("suddenly", 3) - 0.05, "pullout", -6, dict(dur=0.6)))
    q((at("Brazil", 3) - 0.4, "dive", -6, dict(dur=0.6)))
    q((at("Brazil", 3), "grow", -7, dict(dur=1.2)))
    q((line_t(4), "pullout", -8, dict(dur=0.7)))
    q((at("Spain", 4) - 0.05, "pop", -9, {}))
    for i in range(len(SPANISH)):
        q((at("Central", 5) - 0.1 + max(0.9, at("America", 5) - at("Central", 5) + 0.3) * i / len(SPANISH), "blip", -16,
           dict(f=900 + 40 * i)))
    q((at("meaning", 5), "counter", -12, dict(dur=max(0.5, at("Russia", 5) - 0.6 - at("meaning", 5)))))
    q((at("Russia", 5) - 0.05, "pop", -10, dict(f0=500, f1=250)))
    q((at("France", 6) - 0.2, "whoosh", -9, dict(dur=0.5)))
    q((at("France", 6), "pop", -11, {}))
    q((at("Canada", 6) - 0.2, "whoosh", -9, dict(dur=0.5)))
    q((at("Canada", 6), "grow", -9, dict(dur=0.7)))
    q((at("Africa", 6) - 0.2, "whoosh", -9, dict(dur=0.6)))
    for i in range(len(FRANCO_AFRICA)):
        q((at("Africa", 6) - 0.05 + 0.7 * i / len(FRANCO_AFRICA), "blip", -17, dict(f=700 + 30 * i)))
    for i in range(5):
        q((at("Arabic", 7) + 0.08 * i, "pop", -14, dict(f0=650 + 50 * i)))
    q((at("united", 7) + 0.1, "grow", -6, dict(dur=max(1.0, at("Gulf", 7) - at("united", 7)))))
    q((line_t(8), "pullout", -7, dict(dur=0.7)))
    q((line_t(8) + 0.3, "riser", -9, dict(dur=max(1.0, line_t(9) - line_t(8) - 0.2))))
    q((line_t(9) - 0.05, "dive", -4, dict(dur=0.6)))
    q((at("Kingdom", 9), "boom", -3, {}))
    q((at("States", 10) - 0.3, "whoosh", -8, dict(dur=0.6)))
    q((at("States", 10), "flap", -10, {}))
    q((at("Canada", 10), "flap", -11, {}))
    q((at("Australia", 10) - 0.5, "whoosh", -6, dict(dur=0.8, f0=200, f1=3000)))
    q((at("Australia", 10), "flap", -10, {}))
    q((at("Zealand", 10), "pop", -12, {}))
    for i in range(len(ENGLISH_MORE)):
        q((at("English", 10) + 0.6 * i / len(ENGLISH_MORE), "blip", -18, dict(f=1000 + 25 * i)))
    q((line_t(11) + 0.1, "counter", -12, dict(dur=max(0.6, at("original", 11) - line_t(11) - 0.1))))
    q((at("original", 11), "ding", -12, {}))
    q((line_t(12) - 0.05, "scratch", -6, {}))
    q((line_t(13) - 0.05, "dive", -6, dict(dur=0.65)))
    for i in range(3):
        q((at("multiple", 13) + 0.15 * i, "pop", -12, dict(f0=900 - 100 * i)))
    q((at("claiming", 13), "boing", -12, {}))
    q((line_t(14), "pullout", -6, dict(dur=0.8)))
    q((at("dispute", 14), "boom", -4, {}))
    return cues


def music_segments():
    # music bed all the way, hard stop on 'But there's a problem', back in under L13
    t12, t13 = line_t(12), line_t(13)
    return [(0.0, t12 + 0.02, 0.05, 0.08, 0.0), (t13 + 0.3, DUR, 0.6, 1.2, t12 + 0.02)]


if __name__ == "__main__":
    from engine.audio import mix
    mode = sys.argv[1] if len(sys.argv) > 1 else "preview"
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    if mode == "still":
        from PIL import Image
        W, H = C.PREVIEW
        for t in map(float, sys.argv[2:]):
            Image.fromarray(still(build, W, H, t)).save(os.path.join(out, f"still_{t:.2f}.jpg"), quality=92)
        sys.exit()
    W, H = C.PREVIEW if mode == "preview" else C.FINAL
    mixwav = os.path.join(out, "mix.wav")
    mix(os.path.join(HERE, "voice.wav"), sound_cues(), DUR, mixwav,
        music=os.path.join(C.DATA, "music", "mk_514.mp3"), music_segments=music_segments())
    t0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    t1 = float(sys.argv[3]) if len(sys.argv) > 3 else None
    render(build, os.path.join(out, f"languages_{mode}.mp4"), W, H, DUR, audio=mixwav, t0=t0, t1=t1, workers=4)
