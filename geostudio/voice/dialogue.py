"""Character (doll) dialogue with Chatterbox BUILT-IN voices (never the narrator clone, never a real person).

spec JSON: {"start_after": seconds after the narration ends,
            "lines": [{"who": "attendant", "voice": "std"|"turbo", "pitch": semitones, "text": "...", "label": "...",
                       "gap_before": 0.35}]}
Writes <project>/dialogue/NN_<who>.wav (44.1 kHz) and <project>/dialogue.json with absolute t0/t1 on the video timeline.

Run: /home/user/ttsenv/bin/python geostudio/voice/dialogue.py geostudio/projects/<name> spec.json
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def main(proj, spec_path):
    import librosa
    import soundfile as sf
    import torch
    from chatterbox.tts import ChatterboxTTS
    from chatterbox.tts_turbo import ChatterboxTurboTTS
    from faster_whisper import WhisperModel
    from narrate import wer, SR

    spec = json.load(open(spec_path))
    words = json.load(open(os.path.join(proj, "words.json")))
    t = words["lines"][-1][1] + spec.get("start_after", 0.4)
    torch.set_num_threads(os.cpu_count())
    std = ChatterboxTTS.from_pretrained(device="cpu")
    turbo = ChatterboxTurboTTS.from_pretrained(device="cpu")
    asr = WhisperModel("small.en", device="cpu", compute_type="int8")
    os.makedirs(os.path.join(proj, "dialogue"), exist_ok=True)
    out = []
    for i, ln in enumerate(spec["lines"]):
        best = None
        for k in range(4):
            torch.manual_seed(500 + 37 * i + k)
            if ln.get("voice", "std") == "turbo":
                w = turbo.generate(ln["text"], temperature=0.8).squeeze(0).numpy()
                sr = turbo.sr
            else:
                w = std.generate(ln["text"], exaggeration=ln.get("exaggeration", 0.7), cfg_weight=0.4,
                                 temperature=0.8).squeeze(0).numpy()
                sr = std.sr
            w = librosa.resample(w.astype(np.float32), orig_sr=sr, target_sr=SR)
            if ln.get("pitch"):
                with tempfile.TemporaryDirectory() as d:
                    a, b = os.path.join(d, "a.wav"), os.path.join(d, "b.wav")
                    sf.write(a, w, SR)
                    r = 2 ** (ln["pitch"] / 12)
                    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a, "-af",
                                    f"rubberband=pitch={r:.4f}:formant={ln.get('formant', 'preserved')}:pitchq=quality", b], check=True)
                    w, _ = sf.read(b)
            # trim silence
            e = np.abs(w)
            idx = np.nonzero(e > 0.02 * e.max())[0]
            w = w[max(0, idx[0] - 800):idx[-1] + 2000]
            hyp = " ".join(s.text for s in asr.transcribe(librosa.resample(w.astype(np.float32), orig_sr=SR, target_sr=16000), beam_size=5)[0])
            e_ = wer(ln["text"], hyp)
            print(f"{ln['who']} try {k}: WER {e_:.2f} | {hyp}", flush=True)
            if best is None or e_ < best[0]:
                best = (e_, w)
            if e_ == 0:
                break
        w = best[1] / max(1e-6, np.abs(best[1]).max()) * 0.85
        t += ln.get("gap_before", 0.0)
        f = os.path.join("dialogue", f"{i:02d}_{ln['who']}.wav")
        sf.write(os.path.join(proj, f), w.astype(np.float32), SR)
        out.append(dict(who=ln["who"], text=ln["text"], label=ln.get("label", ln["text"]), file=f,
                        t0=round(t, 3), t1=round(t + len(w) / SR, 3), wer=round(best[0], 3)))
        t += len(w) / SR
    json.dump(out, open(os.path.join(proj, "dialogue.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
