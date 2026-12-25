"""Word-level alignment of a narration stem with faster-whisper; snaps the script's exact wording onto the timings.
Usage: python3 src/audio/align_words.py voiceover/narration.wav voiceover/script/dreams_alternate_realities.json voiceover/narration_words.json [voiceover/narration_lines.json]
Each word gets start/end in seconds and frame indices at 30 fps."""
import sys, json, re, subprocess, numpy as np
from faster_whisper import WhisperModel
wav, script, out = sys.argv[1:4]; FPS = 30
lines = json.load(open(sys.argv[4]))["lines"] if len(sys.argv) > 4 else []  # optional <out>_lines.json: clamps words into their line span
a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", wav, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                                 capture_output=True, check=True).stdout, np.float32)
m = WhisperModel("small.en", device="cpu", compute_type="int8")
hyp = [w for s in m.transcribe(a, language="en", beam_size=5, word_timestamps=True)[0] for w in s.words]
# captions may differ from the spoken text (digits instead of spelled-out numbers): use "caption" when present
ref = " ".join(l.get("caption", l["text"]) for l in json.load(open(script))["lines"]).replace("...", "…").split()
key = lambda s: re.sub(r"(\d+)(st|nd|rd|th)$", r"\1", re.sub(r"[^a-z0-9]", "", s.lower().replace("’", "'").replace("'", "")))
# robust mapping: sequence-align keys; ref words inside a replaced block share its time span proportionally
import difflib
rk, hk = [key(w) for w in ref], [key(h.word) for h in hyp]
words = [None] * len(ref)
for op, a0, a1, b0, b1 in difflib.SequenceMatcher(None, rk, hk, autojunk=False).get_opcodes():
    if op == "equal":
        for i, j in zip(range(a0, a1), range(b0, b1)): words[i] = (hyp[j].start, hyp[j].end)
    elif op in ("replace", "delete") and a1 > a0:
        if b1 > b0: s0, s1 = hyp[b0].start, hyp[b1 - 1].end
        else:
            s0 = hyp[b0 - 1].end if b0 > 0 else 0.0; s1 = hyp[b0].start if b0 < len(hyp) else s0 + 0.3
        n = a1 - a0
        for k, i in enumerate(range(a0, a1)): words[i] = (s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n)
    if op != "equal" and a1 > a0: print("aligned by span:", ref[a0:a1], "<-", [hyp[j].word for j in range(b0, b1)])
words = [dict(w=r, start=round(se[0], 3), end=round(se[1], 3), f0=int(round(se[0] * FPS)), f1=int(round(se[1] * FPS)))
         for r, se in zip(ref, words)]
for w in words:
    for l in lines:
        if l["start"] - 0.4 <= w["start"] < l["start"]: w["start"] = l["start"]
        if l["end"] < w["end"] <= l["end"] + 0.4: w["end"] = l["end"]
    w["f0"], w["f1"] = int(round(w["start"] * FPS)), int(round(w["end"] * FPS))
json.dump(words, open(out, "w"), indent=0); print(" ".join(f"{w['w']}@{w['start']:.2f}" for w in words))
