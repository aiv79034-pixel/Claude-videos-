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
ref = " ".join(l["text"] for l in json.load(open(script))["lines"]).replace("...", "…").split()
key = lambda s: re.sub(r"[^a-z]", "", s.lower().replace("’", "'").replace("'", ""))
if [key(w) for w in ref] != [key(h.word) for h in hyp]:
    print("WARNING: ASR words differ from script; check alignment"); print([h.word for h in hyp])
words = [dict(w=r, start=round(h.start, 3), end=round(h.end, 3), f0=int(round(h.start * FPS)), f1=int(round(h.end * FPS)))
         for r, h in zip(ref, hyp)]
for w in words:
    for l in lines:
        if l["start"] - 0.4 <= w["start"] < l["start"]: w["start"] = l["start"]
        if l["end"] < w["end"] <= l["end"] + 0.4: w["end"] = l["end"]
    w["f0"], w["f1"] = int(round(w["start"] * FPS)), int(round(w["end"] * FPS))
json.dump(words, open(out, "w"), indent=0); print(" ".join(f"{w['w']}@{w['start']:.2f}" for w in words))
