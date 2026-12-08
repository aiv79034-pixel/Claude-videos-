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


def assemble(lines_dir, script_path, out_wav, gaps=None, lead=0.05, tail=0.6, comma_gap=0.30, sentence_gap=0.52):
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
        # pauses matched to the 7 reference videos: comma ~0.34 s, sentence ~0.48 s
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


def _norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def align_to_script(heard, spans):
    """Captions/anchors must use the SCRIPT text (Whisper can mishear). Script words are aligned to the
    heard words line by line (difflib); matched words take Whisper's times, unmatched ones are interpolated
    between their neighbours (or spread across the line span)."""
    import difflib
    out = []
    for ln, (a, b, text) in enumerate(spans, 1):
        sw = text.split()
        hw = [w for w in heard if w[3] == ln]
        sm = difflib.SequenceMatcher(a=[_norm(x) for x in sw], b=[_norm(x[2]) for x in hw], autojunk=False)
        times = [None] * len(sw)
        for blk in sm.get_matching_blocks():
            for k in range(blk.size):
                h = hw[blk.b + k]
                times[blk.a + k] = (h[0], h[1])
        # interpolate gaps
        i = 0
        while i < len(sw):
            if times[i] is None:
                j = i
                while j < len(sw) and times[j] is None:
                    j += 1
                t0 = times[i - 1][1] if i > 0 else a
                t1 = times[j][0] if j < len(sw) else b
                n = j - i
                for k in range(n):
                    times[i + k] = (t0 + (t1 - t0) * k / n, t0 + (t1 - t0) * (k + 1) / n)
                i = j
            else:
                i += 1
        out += [[round(t[0], 3), round(t[1], 3), w, ln] for w, t in zip(sw, times)]
    return out


def build(project_dir, gaps=None):
    spans, dur = assemble(os.path.join(project_dir, "lines"), os.path.join(project_dir, "script.txt"),
                          os.path.join(project_dir, "voice.wav"), gaps=gaps)
    heard = word_times(os.path.join(project_dir, "voice.wav"), spans)
    words = align_to_script(heard, spans)
    data = dict(duration=round(dur, 3), lines=spans, words=words)
    json.dump(data, open(os.path.join(project_dir, "words.json"), "w"), indent=1)
    return data


def find_word(data, word, line=None, nth=0):
    """Time of the n-th occurrence of `word` (optionally inside a line). Returns (start, end)."""
    w = re.sub(r"[^a-z0-9]", "", word.lower())
    def match(tok):
        parts = [re.sub(r"[^a-z0-9]", "", p.lower()) for p in re.split(r"[-\u2013\u2014]", tok)]
        return re.sub(r"[^a-z0-9]", "", tok.lower()) == w or w in parts
    hits = [x for x in data["words"] if match(x[2]) and (line is None or x[3] == line)]
    if not hits:
        raise KeyError(f"word '{word}' not found (line {line})")
    return hits[nth][0], hits[nth][1]


if __name__ == "__main__":
    import sys
    d = build(sys.argv[1])
    print("duration", d["duration"])
    for l in d["lines"]:
        print(l)
