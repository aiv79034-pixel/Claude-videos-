"""Sound design for CASE 001 (no music: the creator adds platform music).
Builds output/case001_sfx.json from the narration word times, then mixes with the shared mixer
(voice dominant, SFX ducked under speech, -14 LUFS, true peak <= -1.5 dBTP)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unsealed as U  # noqa: F401  (sets engine path)
import case001 as C

T = None
cues = []


def cue(sfx, at, gain, align="peak", event="", **kw):
    cues.append(dict(sfx=str(sfx), at=round(at, 3), gain=gain, align=align, event=event, **kw))


def typing(t0, n, cps, gain=-20, event="typewriter"):
    keys = ["1365", "1367", "1369"]
    for i in range(n):
        cue(keys[i % 3], t0 + i / cps, gain - (3 if i % 2 else 0), align="onset", event=event, dur=0.12, fade_out=0.04)


def build():
    shot = C.Case001(); shot.T = None
    WT = C.WT
    T = dict(step=1.25, crowd=WT("an") - 0.04, walk=WT("watched") - 0.05, title=WT("but", 1) - 0.12, flag=WT("they") - 0.10,
             sky=WT("sky") - 0.12, shadow=WT("shadows") - 0.10, train=WT("to", 3) - 0.05, rock=WT("but", 2) - 0.10,
             laser=WT("left") - 0.40, end=WT("so") - 0.12)
    # beds
    cue(1443, 0.0, -31, "start", "film projector bed (archive texture)", fade_in=0.4, fade_out=0.8, dur=30.0, until=29.6, until_fade=0.6)
    cue(1717, 0.0, -7, "start", "Saturn V roar on the hook", src_from=20.6, dur=2.4, fade_out=1.2)
    cue(1143, 0.03, -11, "peak", "low impact on frame 0")
    # cold open
    cue(1457, T["step"], -24, "start", "TV static under live television", dur=1.4, fade_out=0.3)
    cue(1438, T["step"], -17, "onset", "shutter on cut")
    typing(WT("1969") - 0.15, 14, 30, -22, "date typed")
    cue(1438, T["crowd"], -18, "onset", "shutter on cut")
    typing(WT("600") - 0.05, 11, 24, -20, "600,000,000 typed")
    cue(221, T["walk"] + 0.08, -20, "peak", "radio beep: live TV from the Moon")
    cue(1446, T["walk"], -28, "start", "radio chatter bed", src_from=1.0, dur=2.2, fade_out=0.4)
    # title
    cue(2604, T["title"] - 0.05, -15, "peak", "film-burn whoosh into title")
    cue(1143, T["title"] + 0.08, -9, "peak", "title impact")
    typing(T["title"] + 0.40, 26, 40, -24, "case line typed")
    # claims
    cue(1468, T["flag"], -18, "peak", "swish into flag footage")
    cue(2182, WT("wave") - 0.05, -7, "onset", "CLAIM #1 stamp")
    cue(1438, T["sky"], -17, "onset", "shutter: still photo")
    cue(2182, WT("star") - 0.05, -7, "onset", "CLAIM #2 stamp")
    cue(2380, WT("shadows") + 0.1, -14, "peak", "construction line drawn")
    cue(2380, WT("line") - 0.1, -14, "peak", "construction line drawn")
    cue(2182, WT("up") - 0.05, -7, "onset", "CLAIM #3 stamp")
    cue(1468, T["train"], -18, "peak", "swish into training footage")
    for k in range(5):
        cue(2380, WT("it", 3) - 0.05 + 0.12 * k, -16, "peak", "redaction bar slides off")
    # evidence
    cue(1143, T["rock"], -13, "peak", "reverse swell into the evidence turn", reverse=True, fade_in=0.4)
    cue(1143, T["rock"] + 0.04, -9, "peak", "evidence impact")
    cue(2182, T["rock"] + 0.25, -8, "onset", "EVIDENCE #1 stamp")
    typing(WT("382"), 14, 13, -24, "counter ticks")
    cue(2182, WT("mirrors") - 0.05, -8, "onset", "EVIDENCE #2 stamp")
    cue(221, WT("lasers") - 0.3, -16, "peak", "laser fired")
    cue(916, WT("lasers"), -22, "start", "laser return pulse", dur=0.6, fade_out=0.3)
    # the question
    cue(1143, T["end"], -12, "peak", "low hit into the question")
    cue(490, T["end"] + 1.3, -12, "peak", "single heartbeat")
    typing(29.25, 20, 45, -26, "end slate typed")
    os.makedirs(os.path.join(C.ROOT, "output"), exist_ok=True)
    out = os.path.join(C.ROOT, "output", "case001_sfx.json")
    json.dump(cues, open(out, "w"), indent=0)
    return out


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(C.ROOT, "..", "cinematic-storytelling", "src", "audio"))
    import mixer
    p = build()
    print(mixer.mix(os.path.join(C.ROOT, "voice", "narration.wav"), p, os.path.join(C.ROOT, "assets", "sfx", "original"),
                    os.path.join(C.ROOT, "output", "case001_mix.wav"), duration=30.0, duck_db=5.0, target_lufs=-14.0, tp=-1.5))
