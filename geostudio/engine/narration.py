"""Narration assembly: joins line WAVs into one voice track and gets word timings.

The narration is the master timeline: every visual event is keyed to a word time
from words.json ({"lines": [[start, end, text]], "words": [[start, end, word, line_no]]}).
"""
import glob
import json
import os
import re

import numpy as np
import soundfile as sf

SR = 44100


def trim(w, sr, thresh_db=-45):
    e = np.abs(w)
    k = int(0.01 * sr)
    env = np.array([e[i:i + k].max() for i in range(0, len(e), k)]) + 1e-9
    on = np.nonzero(20 * np.log10(env) > thresh_db)[0]
    if len(on) == 0:
        return w
    a, b = max(0, (on[0] - 2) * k), min(len(w), (on[-1] + 4) * k)
    return w[a:b]


def assemble(lines_dir, script_path, out_wav, gaps=None, lead=0.05, tail=0.6, comma_gap=0.38, sentence_gap=0.55):
    import librosa
    texts = [l.strip() for l in open(script_path) if l.strip()]
    files = sorted(glob.glob(os.path.join(lines_dir, "[0-9][0-9][0-9].wav")))
    pieces, spans, t = [np.zeros(int(lead * SR))], [], lead
    for i, f in enumerate(files):
        w, sr = sf.read(f)
        if w.ndim > 1:
            w = w.mean(1)
        w = librosa.resample(w.astype(np.float32), orig_sr=sr, target_sr=SR)
        w = trim(w, SR)
        spans.append([round(t, 3), round(t + len(w) / SR, 3), texts[i]])
        pieces.append(w)
        t += len(w) / SR
        # pauses measured on the narrator source clip: comma ~0.38 s, sentence ~0.58 s
        g = (gaps or {}).get(i + 1, comma_gap if texts[i].rstrip()[-1] in ',;:' else sentence_gap)
        if i < len(files) - 1:
            pieces.append(np.zeros(int(g * SR)))
            t += g
    pieces.append(np.zeros(int(tail * SR)))
    voice = np.concatenate(pieces).astype(np.float32)
    sf.write(out_wav, voice, SR)
    return spans, len(voice) / SR


def word_times(wav, spans):
    from faster_whisper import WhisperModel
    import librosa
    y, sr = sf.read(wav)
    y16 = librosa.resample(y.astype(np.float32), orig_sr=sr, target_sr=16000)
    m = WhisperModel("small.en", device="cpu", compute_type="int8")
    segs, _ = m.transcribe(y16, word_timestamps=True, beam_size=5)
    words = []
    for s in segs:
        for w in s.words:
            mid = (w.start + w.end) / 2
            ln = next((i + 1 for i, sp in enumerate(spans) if sp[0] - 0.15 <= mid <= sp[1] + 0.15), None)
            words.append([round(w.start, 3), round(w.end, 3), w.word.strip(), ln])
    return words


def build(project_dir, gaps=None):
    spans, dur = assemble(os.path.join(project_dir, "lines"), os.path.join(project_dir, "script.txt"),
                          os.path.join(project_dir, "voice.wav"), gaps=gaps)
    words = word_times(os.path.join(project_dir, "voice.wav"), spans)
    data = dict(duration=round(dur, 3), lines=spans, words=words)
    json.dump(data, open(os.path.join(project_dir, "words.json"), "w"), indent=1)
    return data


def find_word(data, word, line=None, nth=0):
    """Time of the n-th occurrence of `word` (optionally inside a line). Returns (start, end)."""
    w = re.sub(r"[^a-z0-9]", "", word.lower())
    hits = [x for x in data["words"] if re.sub(r"[^a-z0-9]", "", x[2].lower()) == w and (line is None or x[3] == line)]
    if not hits:
        raise KeyError(f"word '{word}' not found (line {line})")
    return hits[nth][0], hits[nth][1]


if __name__ == "__main__":
    import sys
    d = build(sys.argv[1])
    print("duration", d["duration"])
    for l in d["lines"]:
        print(l)
