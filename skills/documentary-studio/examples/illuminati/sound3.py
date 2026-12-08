"""Illuminati v3 sound design (16:9 edit, film3.py): Mixkit music (Piano Horror + Vastness drone bed) + Mixkit SFX library
(72 files, see assets/sfx/mixkit/manifest.json) + Mixkit typewriter/stamp from the shared library. Stems + master at -14 LUFS."""
import os, sys, json, csv, subprocess, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import audio_lib as S
from audio_lib import SR, load, filt, db, wr

DUR = 98.0; N = int(SR * DUR)
ROOT = S.ROOT
MK = os.path.join(ROOT, "assets", "sfx", "mixkit")
MAN = {m["title"]: m for m in json.load(open(os.path.join(MK, "manifest.json")))}
OUT = os.path.join(ROOT, "audio3"); os.makedirs(OUT, exist_ok=True)
WORDS = json.load(open(os.path.join(ROOT, "narration", "narration_words.json")))
CUES = []
_c = {}


def WT(word, n=1):
    k = 0
    for w in WORDS:
        if w["w"].lower().strip(".,?!:…") == word.lower():
            k += 1
            if k == n: return w["start"]
    raise KeyError(word)


def sfx(title, rev=False, pitch=1.0, dur=None, frm=0.0, lp=None, hp=None):
    key = (title, rev, pitch, dur, frm, lp, hp)
    if key not in _c:
        if title in MAN: a = load(os.path.join(MK, MAN[title]["file"]))
        else: raise KeyError(f"SFX '{title}' not in assets/sfx/mixkit/manifest.json - run fetch_assets.py")
        a = a[int(frm * SR):]
        if dur: a = a[:int(dur * SR)]
        if pitch != 1.0:
            idx = np.arange(0, len(a) - 1, pitch); a = np.stack([np.interp(idx, np.arange(len(a)), a[:, c]) for c in (0, 1)], 1).astype(np.float32)
        if lp: a = filt(a, "low", lp)
        if hp: a = filt(a, "high", hp)
        f = min(len(a), int(0.04 * SR)); a[-f:] *= np.linspace(1, 0, f)[:, None]
        if rev: a = a[::-1].copy()
        _c[key] = a
    return _c[key]


def put(bus, name, title, at, gain, align="peak", event="", **kw):
    a = sfx(title, **kw) * db(gain)
    e = np.convolve(np.abs(a).mean(1), np.ones(480) / 480, "same")
    ref = int(np.argmax(e)) if align == "peak" else (int(np.argmax(e > e.max() * 0.1)) if align == "onset" else 0)
    s = int(at * SR) - ref; s0, s1 = max(0, s), min(len(bus), s + len(a))
    if s1 > s0: bus[s0:s1] += a[s0 - s:s1 - s]
    src = f"Mixkit '{title}'" if title in MAN else f"Mixkit sfx {title}"
    CUES.append(dict(time=round(at, 3), layer=name, sound=title, source=src, gain_db=gain, align=align, event=event))


def build():
    fx = np.zeros((N, 2), np.float32); amb = np.zeros((N, 2), np.float32)
    F = lambda *a, **k: put(fx, "sfx", *a, **k)
    A_ = lambda *a, **k: put(amb, "ambience", *a, **k)
    HIT, BIG, REV = "Epic movie impact", "Big cinematic impact", "Reverse cinematic impact trailer"
    WH1, WH2, WH3 = "Cinematic whoosh fast transition", "Cinematic tunnel reverb woosh", "Cinematic transition wind swoosh"
    PAPER, SLIDE, BRUSH = "Papers being moved or wrinkling", "Paper slide", "Paper quick movement"
    # A. opening
    F(BIG, 0.05, -6, event="black -> sky: opening hit")
    A_("Abstract wind howl interior", 0.0, -20, "start", "cold wind under the title", dur=4.0)
    F("Fire swoosh burning", 0.9, -15, event="embers ignite on the slab")
    F("Cinematic suspense swell", 3.5, -14, event="owl rises from the slab")
    F("Deep heartbeat impact", WT("nine") + 0.02, -10, event="'nine years': dates pulse red")
    # B/C. maps
    F(WH1, 3.8, -9, event="flash cut to the world map")
    for k, tt in enumerate(np.arange(4.4, 7.0, 0.22)): F("Mechanical typewriter hit", tt, -24 - (k % 2) * 3, "onset", "dots appear (ticks)")
    F("Intro text glitch", WT("millions") - 0.05, -17, "onset", "MILLIONS STILL BELIEVE type-on")
    F("Glitchy cinematic suspense hit", WT("controls") - 0.03, -10, event="IT CONTROLS THE WORLD?")
    F(WH2, 8.3, -10, event="camera flight into Bavaria")
    F("Intro text glitch", WT("may") - 0.02, -16, "onset", "MAY 1ST, 1776 types on")
    F("Drum deep impact", WT("1776") + 0.25, -9, event="1776 lands")
    F("Cinematic church bell hit", 10.3, -18, event="arrival over Ingolstadt (engraving)")
    # D. Weishaupt
    F("Writing scribble on paper", 11.75, -14, "onset", "red ink brush paints behind him", dur=1.1)
    F(WH3, 11.6, -14, event="ink transition")
    F(SLIDE, 11.7, -15, "onset", "cut-out slides in")
    F("Movie impact intro presentation", WT("adam") - 0.02, -13, event="name banner")
    F("Signing on a paper", WT("founded"), -17, "onset", "kinetic line")
    F(SLIDE, 15.2, -17, "onset", "emblem print drops")
    # E. secret network / church / monarchy
    F(HIT, 16.6, -10, event="hard cut: cracked red portrait")
    F("Writing scribble on paper", 16.8, -16, "onset", "brush window opens on the forest", dur=0.9)
    A_("Scary woods at night", 16.6, -24, "start", "forest at night", dur=3.6)
    F("Writing scribble on paper", WT("challenge") + 0.3, -16, "onset", "brush window: the Church", dur=0.8)
    F("Cinematic church bell hit", WT("church") - 0.02, -15, event="the Church")
    F("Writing scribble on paper", WT("church") + 0.2, -16, "onset", "brush window: the monarchy", dur=0.8)
    F("Drum deep impact", WT("monarchy"), -12, event="the monarchy")
    # F. code names
    F("Cinematic swoosh", 23.0, -13, event="blurred dissolve to the sheet")
    F(PAPER, 23.05, -16, "onset", "paper on the desk", dur=1.2)
    F("Typewriter return bell", WT("code") + 0.45, -22, "onset", "typed line")
    for i, t0 in enumerate([WT("code"), WT("names"), WT("weishaupt", 2) - 0.2]):
        for j in range(9): F("Mechanical typewriter hit", t0 + j * 0.055, -22 - (j % 2) * 2, "onset", "typed name")
    F("Writing pencil", WT("spartacus") - 0.15, -9, "onset", "'Spartacus' written in red", dur=0.9)
    F("Writing scribble on paper", WT("spartacus") + 0.7, -12, "onset", "circled", dur=0.7)
    # G. ranks
    F("Cinematic whoosh deep impact", 28.3, -11, event="flash to the blueprint")
    for i in range(4): F("Prison metal door close", WT("recruits") + 0.1 + i * 0.55 + 0.25, -17 - i, event=f"rank layer {i + 1} locks in", pitch=1.2 + 0.1 * i, dur=1.2)
    F("Cinematic trailer riser", WT("ranks") - 0.4, -21, "peak", "riser into SECRET RANKS")
    F("Dramatic metal explosion impact", WT("ranks") + 0.38, -12, event="SECRET RANKS slam + flash")
    # H. map spread
    F(WH2, 33.1, -14, event="dip to Europe")
    for k, tt in enumerate(np.arange(33.4, 36.0, 0.18)): F("Mechanical typewriter hit", tt, -26, "onset", "lodges appear", pitch=0.8)
    F("Fast sweep transition", WT("thousands") - 0.05, -14, event="stat card swings in")
    F("Movie impact intro presentation", WT("nobles"), -16, event="NOBLES card"); F("Movie impact intro presentation", WT("officials"), -16, event="OFFICIALS card")
    # I. table
    F("Cinematic swoosh", 38.2, -14, event="push-through to the table")
    for tt in (38.15, 38.25, 38.35): F(SLIDE, tt + 0.2, -15, "onset", "prints dropped on the table")
    F("Signing on a paper", WT("reportedly"), -18, "onset", "'reportedly' tag")
    F(HIT, WT("goethe"), -12, event="Goethe banner")
    # J. evidence board
    F("Cinematic swoosh", 41.0, -14, event="blur to the evidence board")
    for i in range(5): F("Vintage camera shutter", 41.05 + i * 0.12, -20, "onset", "polaroid pinned")
    F("Paper quick movement", 41.3, -16, "onset", "centre polaroid")
    F("Cinematic tunnel reverb woosh", 41.6, -20, event="red strings stretch")
    F("Glitchy cinematic suspense hit", WT("eye"), -12, event="question marks pop")
    F("Hard horror hit drum", WT("pyramid") + 0.02, -8, event="censor bar: myth")
    F("Paper slide", PT_owl() - 0.1, -13, "onset", "the real emblem slides in")
    # K. Minerva
    F("Fire swoosh burning", 45.0, -11, event="burn transition into MINERVA")
    F("Huge choir echo swell", 45.1, -15, "onset", "owl of Minerva reveal")
    A_("Campfire crackles", 45.0, -22, "start", "embers", dur=3.0)
    # L. ban
    F(HIT, 47.92, -9, event="cut on 'But'")
    F("Intro text glitch", WT("1785") - 0.05, -14, "onset", "1785 type-on")
    F("Drum deep impact", WT("1785") + 0.3, -10, event="1785 lands")
    F("Writing scribble on paper", 49.95, -15, "onset", "red brush behind the Elector", dur=0.9)
    F("Cinematic church bell hit", WT("bavarian") + 0.1, -17, event="name banner")
    F("Writing pencil", WT("banned") - 0.1, -8, "onset", "BANNED written", dur=0.7)
    F("Apocalyptic stomp impact", WT("banned") + 0.05, -8, event="BANNED impact")
    F("Writing scribble on paper", WT("banned") + 0.4, -12, "onset", "circled", dur=0.6)
    F("Big fire flame burning", 53.3, -13, "start", "the order collapses: the frame burns", dur=2.4)
    F("Reverse cinematic impact trailer", 55.4, -12, event="swell into the twist")
    # M. silence beat
    A_("Creepy tomb ambience", 55.4, -22, "start", "silence beat", dur=2.5)
    F("Heartbeat horror cinematic transition", WT("something") - 0.1, -12, event="question mark")
    # N. France
    F(WH2, 57.9, -11, event="flight to Paris")
    F("Intro text glitch", WT("1789") - 0.05, -14, "onset", "1789 type-on")
    F("Drum deep impact", WT("1789") + 0.25, -9, event="1789 lands")
    F("Writing scribble on paper", WT("began") - 0.05, -15, "onset", "brush window: Bastille", dur=0.9)
    A_("Big army crowd marching", WT("began") - 0.05, -22, "start", "revolution crowd", dur=1.8)
    F("Bomb distant explotion", 60.6, -16, event="distant cannon"); F("Bomb distant explotion", 61.2, -18, event="distant cannon")
    # O. the two books
    F(WH3, 61.65, -14, event="ink transition to the table")
    F(SLIDE, WT("two") + 0.15, -13, "onset", "Barruel book lands"); F(SLIDE, WT("books") + 0.15, -13, "onset", "Robison page lands")
    F("Movie impact intro presentation", WT("books") + 0.2, -16, event="name banners")
    F("Writing pencil", WT("no") + 0.0, -10, "onset", "red brush strike-through", dur=0.6)
    F("Hard horror hit drum", WT("no") + 0.05, -8, event="'no real evidence'")
    # P. blamed
    F("Cinematic swoosh", 68.2, -13, event="blur to the world")
    for k, tt in enumerate(np.arange(68.4, 71.6, 0.12)): F("Mechanical typewriter hit", tt, -27, "onset", "dots multiply", pitch=0.8 + 0.1 * (k % 3))
    F("Intro text glitch", WT("blamed") - 0.05, -14, "onset", "BLAMED FOR ALMOST EVERYTHING")
    # Q. giant words
    F(REV, 72.6, -12, event="swell into the giant words")
    F(BIG, WT("revolutions") - 0.03, -8, event="REVOLUTIONS")
    F("Dramatic metal explosion impact", WT("assassinations") - 0.03, -8, event="ASSASSINATIONS")
    F(HIT, WT("music") - 0.13, -8, event="THE MUSIC INDUSTRY", pitch=1.1)
    A_("Campfire crackles", 72.6, -22, "start", "embers", dur=3.3)
    # R. dollar
    F("Big fire flame burning", 75.5, -15, "start", "burn transition", dur=0.9)
    F("Turning the newspaper big page", 76.0, -16, "onset", "banknote on the table")
    F("Paper slide", 76.2, -16, "onset", "magnifying glass slides in")
    F("Movie impact intro presentation", WT("dollar") + 0.1, -14, event="Great Seal banner")
    F("Cinematic suspense swell", 79.3, -16, "peak", "push-in")
    F("Hard horror hit drum", WT("nothing"), -8, event="censor bar on the eye")
    # S. wall
    F("Cinematic whoosh deep impact", 81.9, -12, event="flash to the wall")
    F("Writing scribble on paper", WT("no", 2) - 0.05, -9, "onset", "NO CREDIBLE brushed", dur=0.8)
    F("Writing scribble on paper", WT("evidence", 2) - 0.05, -9, "onset", "EVIDENCE brushed", dur=0.7)
    # T. the idea
    F(REV, WT("idea") - 0.05, -12, event="swell into THE IDEA")
    F(BIG, WT("idea") - 0.02, -7, event="THE IDEA")
    F("Big fire flame burning", 87.8, -13, "start", "the medallion burns away", dur=3.2)
    A_("Campfire crackles", 85.3, -20, "start", "embers", dur=5.6)
    # U. chapter-card ending
    F("Fire swoosh burning", 90.9, -13, event="burn into the ending")
    F("Cinematic glitch trailer", WT("so", 2) - 0.12, -13, "onset", "glitch card 1")
    F("Cinematic glitch trailer", WT("or", 1) - 0.07, -13, "onset", "glitch card 2")
    for b in (90.92, 92.74, 94.56, 96.38): F("Slow heartbeat", b, -12, "onset", "red pulse at Ingolstadt", dur=1.2)
    F(BIG, 96.95, -9, event="final hit before black")
    return fx, amb


def PT_owl():
    for i, w in enumerate(WORDS):
        if w["w"].lower() == "it" and WORDS[i + 1]["w"].lower() == "was" and w["start"] > 43: return w["start"]
    return 43.6


def music():
    out = np.zeros((N, 2), np.float32)
    piano = load(os.path.join(ROOT, "assets", "music", "mixkit_piano_horror_671.mp3"))
    drone = load(os.path.join(ROOT, "assets", "music", "mixkit_vastness_184.mp3"))
    t = np.arange(N) / SR
    def env(points): xs, ys = zip(*points); return db(np.interp(t, xs, ys)).astype(np.float32)[:, None]
    # act I: piano from its start (0 - 55.2); act II: piano re-enters from 20 s into the track at 57.85 (after the silence beat)
    a = piano[:int(55.6 * SR)]; out[:len(a)] += a
    b = piano[int(20.0 * SR):int(20.0 * SR) + int((DUR - 57.85) * SR)]; s = int(57.85 * SR); out[s:s + len(b)] += b[:N - s]
    out *= env([(0, -2), (54.6, -2), (55.3, -40), (57.8, -40), (58.1, -1), (85.0, 0), (96.0, 0), (98, -30)])
    d = drone[:N]; d = np.pad(d, ((0, N - len(d)), (0, 0)))
    out += filt(d, "low", 900) * env([(0, -12), (55, -12), (55.3, -8), (57.8, -8), (58.2, -13), (98, -14)])
    return out


if __name__ == "__main__":
    voice = load(os.path.join(ROOT, "narration", "narration.wav"))[:N]; voice = np.pad(voice, ((0, N - len(voice)), (0, 0)))
    fx, amb = build(); mus = music()
    ve = np.convolve(np.abs(voice).mean(1), np.ones(2400) / 2400, "same"); sp = ve > ve.max() * 0.06
    vr = np.sqrt(np.mean(voice[sp] ** 2))
    gaps = (~sp) & (np.abs(mus).mean(1) > 1e-4)
    mus *= vr * db(-6) / np.sqrt(np.mean(mus[gaps] ** 2)); fx *= db(-2)  # music ~11 dB under speech in the gaps (measured on stems)
    act = np.clip(ve / (ve.max() * 0.08), 0, 1); sm = np.zeros_like(act); s = 0.0
    att, rel = 1 - np.exp(-1 / (0.03 * SR)), 1 - np.exp(-1 / (0.30 * SR))
    for i in range(0, len(act), 48):
        x = act[i]; s += (x - s) * (att if x > s else rel) * 48; sm[i:i + 48] = s
    mus *= db(-6 * sm)[:, None]; fx *= db(-3 * sm)[:, None]; amb *= db(-3 * sm)[:, None]
    full = voice + mus + fx + amb
    pre = os.path.join(OUT, "_pre.wav"); wr(pre, full, "pcm_f32le")
    chain = "alimiter=limit=0.89:attack=3:release=60:level=false"
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", pre, "-af", f"{chain},loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
          f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    mixp = os.path.join(OUT, "illuminati_v3_mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", pre, "-af", f"{chain},{ln},aresample=48000", "-ar", "48000", "-c:a", "pcm_s24le", "-t", str(DUR), mixp], check=True)
    os.remove(pre)
    g = db(-14 - float(j["input_i"]))
    for name, a in [("stem_voice", voice), ("stem_music", mus), ("stem_sfx", fx), ("stem_ambience", amb)]: wr(os.path.join(OUT, name + ".wav"), a * g)
    with open(os.path.join(ROOT, "docs", "SOUND_DESIGN_CUE_SHEET.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["time", "layer", "sound", "source", "gain_db", "align", "event"]); w.writeheader()
        w.writerow(dict(time=0.0, layer="music", sound="'Piano Horror' (act I 0-55.2 s; act II from 57.85 s) + 'Vastness' drone bed", source="Mixkit Stock Music Free License (ids 671, 184)",
                        gain_db="-11 dB vs speech in gaps, ducked 6 dB under speech", align="start", event="silence beat 55.3-57.8 s (drone only)"))
        for c in sorted(CUES, key=lambda c: c["time"]): w.writerow(c)
    print(S.loud(mixp)); print(len(CUES), "cues")
