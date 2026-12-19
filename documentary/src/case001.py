"""UNSEALED — CASE 001: THE MOON LANDING (30 s, 1080x1920, 30 fps).

Edit decisions are tied to narration word times through WT(). Every archival label states the true source and date.
Render:  python3 src/render.py case001 [--stills 0,45,...] [--preview|--final]
"""
import os, json, math, numpy as np, cv2
import unsealed as U
from unsealed import W, H, S, I, clamp, prog, lerp, ease_out, ease_in_out
from engine.clip import Clip
from engine.render import Shot, Film

ROOT = U.ROOT
A = lambda *p: os.path.join(ROOT, "assets", "archival", *p)
WORDS = json.load(open(os.path.join(ROOT, "voice", "narration_words.json")))


def WT(word, n=1, end=False):
    k = 0
    for w in WORDS:
        if "".join(c for c in w["w"].lower() if c.isalnum()) == word:
            k += 1
            if k == n: return w["end"] if end else w["start"]
    raise KeyError(word)


CONTENT_43 = (160, 0, 960, 720)  # 4:3 picture inside the 1280x720 transfers


class Case001(Shot):
    name, t0, t1 = "case001", 0.0, 30.0

    def prepare(self):
        tv = A("video", "apollo11_restored_tv_720p.mov")
        self.c_ign = Clip(A("video", "hd", "tower_clear.mp4"), 1.35, src_in=0.8, crop=CONTENT_43, name="c001_liftoff").prepare()
        self.c_step = Clip(tv, 1.6, src_in=57.0, crop=CONTENT_43, name="c001_firststep").prepare()
        self.c_crowd = Clip(A("video", "hd", "crowd_b.mp4"), 2.1, src_in=11.0, crop=CONTENT_43, name="c001_crowd").prepare()
        self.c_walk = Clip(tv, 2.4, src_in=78.0, crop=CONTENT_43, name="c001_twomen").prepare()
        self.c_flag = Clip(A("video", "hd", "flag_planting.mp4"), 3.1, src_in=12.0, crop=CONTENT_43, name="c001_flag").prepare()
        self.c_train = Clip(A("video", "hd", "training_earth.mp4"), 3.6, src_in=12.0, crop=CONTENT_43, name="c001_training").prepare()
        g = U.archival_grade
        self.s_sky = g(I.load_rgb(A("images", "black_sky.jpg")))
        self.s_shadow = g(I.load_rgb(A("images", "lm_shadows.jpg")))
        self.s_rock = g(I.load_rgb(A("images", "moon_rock_10075.jpg")), warmth=0.0)
        self.s_laser = g(I.load_rgb(A("images", "laser_reflector.jpg")))
        self.s_visor = g(I.load_rgb(A("images", "aldrin_visor.jpg")))
        self.s_flag = g(I.load_rgb(A("images", "flag_salute.jpg")))
        # beat times
        self.T = dict(step=1.25, crowd=WT("an") - 0.04, walk=WT("watched") - 0.05, title=WT("but", 1) - 0.12,
                      flag=WT("they") - 0.10, sky=WT("sky") - 0.12, shadow=WT("shadows") - 0.10,
                      train=WT("to", 3) - 0.05, rock=WT("but", 2) - 0.10, laser=WT("left") - 0.40,
                      end=WT("so") - 0.12)

    # ---------------------------------------------------------------- shots
    def full_bleed_clip(self, clip, tl, zoom0=1.0, zoom1=1.08, dur=1.4, cx=0.5, cy=0.5):
        f = U.archival_grade(clip.get(tl))
        return I.place(f, zoom=lerp(zoom0, zoom1, clamp(tl / dur)), cx=cx, cy=cy)

    def kb(self, img, t, t0, t1, z0, z1, cx0, cx1, cy0=0.5, cy1=0.5):
        u = ease_in_out(clamp((t - t0) / (t1 - t0)), 2)
        return I.place(img, zoom=lerp(z0, z1, u), cx=lerp(cx0, cx1, u), cy=lerp(cy0, cy1, u)), (lerp(z0, z1, u), lerp(cx0, cx1, u), lerp(cy0, cy1, u))

    def render(self, t):
        T = self.T; L = []  # overlay layers
        if t < T["step"]:  # HOOK: ignition, full bleed, pushing in
            f = self.full_bleed_clip(self.c_ign, t, 1.0, 1.12, 1.35, cx=0.5, cy=0.5)
            f = U.film(f, t, weave=1.2, grain=0.045)
        elif t < T["crowd"]:  # first step on live TV
            src = U.archival_grade(self.c_step.get(t - T["step"]), sat=0.5)
            f, box = U.archive_window(src, t, cy=0.42, label="APOLLO 11 · LIVE TELEVISION", sub="NASA", tc_start=109 * 3600 + 24 * 60, intro=(T["step"], 0.18))
            f = U.film(f, t, grain=0.04)
            L.append(U.typewriter("20 · 07 · 1969", t, WT("1969") - 0.15, 0.5, 0.17, size=64, key="typeb", align="center", cps=30))
        elif t < T["walk"]:  # spectators (correctly labelled as launch day)
            src = U.archival_grade(self.c_crowd.get(t - T["crowd"]))
            f, box = U.archive_window(src, t, cy=0.42, label="LAUNCH SPECTATORS · FLORIDA", sub="16.07.1969", tc_start=13 * 3600 + 31 * 60)
            f = U.film(f, t)
            L.append(U.typewriter("600,000,000", t, WT("600") - 0.05, 0.5, 0.155, size=92, key="typeb", align="center", cps=24))
            L.append(U.typewriter("ESTIMATED VIEWERS", t, WT("million") + 0.1, 0.5, 0.215, size=30, align="center", cps=40, cursor=False, alpha=0.8))
        elif t < T["title"]:  # two men on the Moon (TV)
            src = U.archival_grade(self.c_walk.get(t - T["walk"]), sat=0.5)
            f, box = U.archive_window(src, t, cy=0.42, label="APOLLO 11 · LIVE TELEVISION", sub="21.07.1969 UTC", tc_start=109 * 3600 + 51 * 60)
            f = U.film(f, t)
        elif t < T["flag"]:  # TITLE CARD (cold open ends)
            bg = I.place(self.s_flag, zoom=1.15 + 0.04 * (t - T["title"]), cx=0.55, cy=0.5)
            f = U.backdrop(t) + I.fast_blur(bg, 6 * S) * 0.10
            f = U.film(f, t, dust=0.3)
            L += U.title_card(t, T["title"] + 0.05, case="CASE 001", name="THE MOON LANDING", t_out=T["flag"] - 0.25)
        elif t < T["sky"]:  # CLAIM 1: the flag
            src = U.archival_grade(self.c_flag.get(t - T["flag"]))
            f, box = U.archive_window(src, t, cy=0.42, label="APOLLO 11 · 16MM DATA ACQUISITION CAMERA", sub="20.07.1969", tc_start=4 * 3600 + 13 * 60, zoom=1.0 + 0.05 * (t - T["flag"]))
            f = U.film(f, t)
            L.append(U.stamp("THE WAVING FLAG", t, WT("wave") - 0.05, 0.5, 0.715, number="CLAIM #1"))
        elif t < T["shadow"]:  # CLAIM 2: no stars — tilt up into the black sky
            f, _ = self.kb(self.s_shadow, t, T["sky"], T["shadow"], 1.62, 1.50, 0.33, 0.35, 0.24, 0.28)
            f = U.film(f, t, grain=0.04)
            L.append(U.stamp("NO STARS", t, WT("star") - 0.05, 0.5, 0.20, number="CLAIM #2", rot=5))
            L.append(U.typewriter("AS11-40-5961 · NASA", t, T["sky"] + 0.1, 0.06, 0.93, size=24, cps=50, cursor=False, alpha=0.7))
        elif t < T["train"]:  # CLAIM 3: shadows — pan across, construction lines extend along both shadows
            if t < T["shadow"] + 0.6:  # glide down from the sky to the astronaut's shadow ...
                f, (z, cx, cy) = self.kb(self.s_shadow, t, T["shadow"], T["shadow"] + 0.6, 1.50, 1.0, 0.35, 0.27, 0.28, 0.5)
            else:                       # ... then pan across to the second shadow
                f, (z, cx, cy) = self.kb(self.s_shadow, t, T["shadow"] + 0.6, T["train"], 1.0, 1.04, 0.27, 0.66, 0.5, 0.5)
            M = I.affine(z, 0, 0, 0, (self.s_shadow.shape[1], self.s_shadow.shape[0]), (W, H), "cover", cx, cy)
            hS, wS = self.s_shadow.shape[:2]
            def P_(x, y): return cv2.transform(np.float32([[[x * wS, y * hS]]]), M)[0][0]
            lines = np.zeros((H, W), np.float32)
            for (x0, y0, x1, y1), td in (((0.13, 1.0, 0.152, 0.62), WT("shadows") + 0.1), ((0.80, 0.985, 0.47, 0.71), WT("line") - 0.1)):
                u = ease_out(clamp((t - td) / 0.45), 3)
                if u <= 0: continue
                a, b = P_(x0, y0), P_(x1, y1); d = b - a; e = a + d * (1 + 1.6 * u)
                for k in range(0, 40, 2):  # dashed construction line
                    p0 = a + (e - a) * (k / 40); p1 = a + (e - a) * ((k + 1) / 40)
                    cv2.line(lines, tuple(np.int32(p0)), tuple(np.int32(p1)), 1.0, max(2, int(4 * S)), cv2.LINE_AA)
            f = U.film(f, t, grain=0.04)
            f = f * (1 - lines[..., None] * 0.9) + lines[..., None] * I.srgb_to_lin(np.float32(U.RED) / 255) * 1.4
            L.append(U.stamp("SHADOWS DON'T LINE UP", t, WT("up") - 0.05, 0.5, 0.2, number="CLAIM #3", rot=-4))
            L.append(U.typewriter("AS11-40-5961 · NASA", t, T["shadow"] - 1.0, 0.06, 0.93, size=24, cps=500, cursor=False, alpha=0.7))
        elif t < T["rock"]:  # "it was a film set" — real training footage, labelled as such
            src = U.archival_grade(self.c_train.get(t - T["train"]))
            f, box = U.archive_window(src, t, cy=0.40, label="ASTRONAUT TRAINING · EARTH", sub="REAL NASA FOOTAGE", tc_start=2 * 3600 + 6 * 60)
            f = U.film(f, t)
            L.append(U.statement("IT WAS A FILM SET.", t, WT("it", 3) - 0.05, y=0.70, size=118, redact=True, accent_word="SET."))
        elif t < T["laser"]:  # EVIDENCE 1: moon rock + counter
            f, _ = self.kb(self.s_rock, t, T["rock"], T["laser"], 1.25, 1.12, 0.38, 0.40, 0.55, 0.52)
            f = U.burn(U.film(f, t, grain=0.03), t, T["rock"], 0.35)
            L.append(U.stamp("APOLLO SAMPLES", t, T["rock"] + 0.25, 0.5, 0.2, color=U.PAPER, number="EVIDENCE #1", rot=3))
            n = int(round(382 * ease_out(clamp((t - WT("382")) / 1.1), 2))) if t > WT("382") else 0
            if t > WT("382") - 0.05: L.append(U.statement(f"{n} KG", t, WT("382") - 0.05, y=0.62, size=210, accent_word=None))
            L.append(U.typewriter("SAMPLE 10075 · APOLLO 11 · NASA JSC", t, T["rock"] + 0.2, 0.06, 0.93, size=24, cps=50, cursor=False, alpha=0.7))
        elif t < T["end"]:  # EVIDENCE 2: retroreflector + laser
            f, (z, cx, cy) = self.kb(self.s_laser, t, T["laser"], T["end"], 1.05, 1.22, 0.52, 0.52, 0.47, 0.46)
            f = U.film(f, t, grain=0.03)
            M = I.affine(z, 0, 0, 0, (self.s_laser.shape[1], self.s_laser.shape[0]), (W, H), "cover", cx, cy)
            hS, wS = self.s_laser.shape[:2]
            tgt = cv2.transform(np.float32([[[0.50 * wS, 0.44 * hS]]]), M)[0][0]
            u = ease_in_out(clamp((t - (WT("lasers") - 0.35)) / 0.35), 3)
            if u > 0:  # beam from the top of frame (Earth) to the reflector, then a pulse travels back
                beam = np.zeros((H, W), np.float32); src_pt = np.float32([W * 0.82, -20])
                end = src_pt + (tgt - src_pt) * u
                cv2.line(beam, tuple(np.int32(src_pt)), tuple(np.int32(end)), 1.0, max(2, int(3 * S)), cv2.LINE_AA)
                glow = I.fast_blur(beam, 10 * S) * 3 + I.blur(beam, 2)
                if u >= 1:
                    cv2.circle(beam, tuple(np.int32(tgt)), int(18 * S * (1 + 0.3 * math.sin(t * 20))), 1.0, -1, cv2.LINE_AA)
                    glow += I.fast_blur(beam, 25 * S) * 2
                f = f + glow[..., None] * np.float32([1.0, 0.12, 0.1]) * 0.9
            L.append(U.stamp("STILL IN USE TODAY", t, WT("mirrors") - 0.05, 0.5, 0.2, color=U.PAPER, number="EVIDENCE #2", rot=-3))
            L.append(U.typewriter("LASER RANGING RETROREFLECTOR · AS11-40-5952", t, T["laser"] + 0.1, 0.06, 0.93, size=22, cps=60, cursor=False, alpha=0.7))
        else:  # THE QUESTION
            f, _ = self.kb(self.s_visor, t, T["end"], 30.0, 1.0, 1.12, 0.5, 0.5, 0.42, 0.40)
            f = U.film(f, t, grain=0.04) * (1 - 0.55 * prog(t, T["end"], T["end"] + 0.6))
            L.append(U.statement("WHY DO MILLIONS STILL BELIEVE IT WAS FAKED?", t, WT("so") - 0.02, y=0.62, size=128, accent_word="FAKED?"))
            if t > 29.25:
                L.append(U.typewriter("UNSEALED  ·  CASE 001", t, 29.25, 0.5, 0.88, size=30, align="center", cps=45, cursor=False, alpha=0.9))
        # cut accents: flash frames on hard cuts, film burn into the title
        for tc in (T["step"], T["crowd"], T["walk"], T["flag"], T["sky"], T["train"], T["laser"], T["end"]):
            f = U.flash(f, t, tc, 0.09, strength=0.9)
        f = U.burn(f, t, T["title"], 0.4)
        if not (T["title"] <= t < T["flag"]) and t < 29.2:
            L.append(U.brand_bug(t, 0.8))
        f = I.vignette(f, 0.28, 0.7)
        y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        f = f * (1 - 0.62 * np.clip((y - 0.68) / 0.22, 0, 1) ** 1.3)
        for lay in L:
            if lay is not None: f = I.over(f, lay)
        return f


# ---------------------------------------------------------------- captions
def captions():
    import captions.captions as C
    C.AMBER = U.RED; C.WHITE = U.PAPER
    w = json.load(open(os.path.join(ROOT, "voice", "narration_words.json")))
    phrases = ["July 20th, 1969.", "An estimated 600 million people", "watched two men walk on the Moon.", "But some believe…",
               "it never happened.", "They point to a flag", "that seems to wave…", "with no air.", "A sky without a single star.",
               "Shadows that don't line up.", "To them, it wasn't a landing.", "It was a film set.", "But Apollo brought back",
               "382 kilograms of moon rock…", "and left mirrors", "that scientists still hit", "with lasers today.",
               "So why do millions", "still believe it was faked?"]
    pj = os.path.join(ROOT, "voice", "script", "case001_phrases.json"); json.dump(phrases, open(pj, "w"), indent=0)
    cap = C.Captions(os.path.join(ROOT, "voice", "narration_words.json"), phrases=pj,
                     accents={"1969", "600", "never", "flag", "star", "shadows", "film", "382", "mirrors", "lasers", "faked"},
                     hidden=[(WT("but", 1) - 0.12, WT("they") - 0.10), (WT("it", 3) - 0.05, WT("but", 2) - 0.10),
                             (WT("382") - 0.05, WT("and", 1) - 0.05), (WT("so") - 0.12, 30.0)],
                     size_px=76, y=0.80)
    return cap


def build():
    shot = Case001(); cap = [None]

    def overlay(t):
        if cap[0] is None: cap[0] = captions()
        return [cap[0].layer(t)]
    return Film([shot], post=None, overlay=overlay)
