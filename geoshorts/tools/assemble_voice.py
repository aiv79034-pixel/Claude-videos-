"""Interleave the narrator with the voiced character reactions.

Reads   audio/voice_raw.wav + audio/lines.json        (narrate.py output, narrator only)
        audio/reactions_voiced.json                   (charvoices.py output)
Writes  audio/narration_only.wav + audio/lines_narr.json   (untouched narrator copy, first run only)
        audio/voice_raw.wav + audio/lines.json        (narrator lines shifted to make room for the reactions)
        audio/reactions_timed.json                    (t0/t1 of every reaction clip in the final track)
Each reaction plays right after the narrator line it answers (`after_line`), separated by short gaps.
usage: python3 tools/assemble_voice.py projects/<p> [--gap 0.22] [--between 0.12] [--after 0.35]
"""
import sys, os, json, shutil
import numpy as np, soundfile as sf

P = sys.argv[1]
arg = lambda k, d: float(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
GAP, BETWEEN, AFTER = arg('--gap', 0.22), arg('--between', 0.12), arg('--after', 0.35)
A = os.path.join(P, 'audio')
if not os.path.exists(os.path.join(A, 'narration_only.wav')) or os.path.getmtime(os.path.join(A, 'voice_raw.wav')) > os.path.getmtime(os.path.join(A, 'narration_only.wav')) + 1 and not os.path.exists(os.path.join(A, 'reactions_timed.json.lock')):
    shutil.copy(os.path.join(A, 'voice_raw.wav'), os.path.join(A, 'narration_only.wav'))
    shutil.copy(os.path.join(A, 'lines.json'), os.path.join(A, 'lines_narr.json'))
nar, sr = sf.read(os.path.join(A, 'narration_only.wav'), dtype='float32')
lines = json.load(open(os.path.join(A, 'lines_narr.json')))
reacts = json.load(open(os.path.join(A, 'reactions_voiced.json')))
WAIT = {i: r.get('wait', 0) for i, r in enumerate(json.load(open(os.path.join(P, 'reactions.json')))['reactions'])} if os.path.exists(os.path.join(P, 'reactions.json')) else {}
out, t, new_lines, timed = [], 0.0, [], []
# Whisper word ends are often early: cut only in real silence (user: the narrator was clipped before each quip).
hop = int(0.01 * sr); env = np.sqrt(np.convolve(nar ** 2, np.ones(hop) / hop, 'same')); quiet = env.max() * 10 ** (-38 / 20)
def silence_after(s, limit):   # first point >= s where 60 ms are below the noise floor
    k = s
    while k < limit:
        if env[k:k + int(0.06 * sr)].max(initial=0) < quiet: return k + int(0.03 * sr)
        k += hop
    return limit
def silence_before(s, limit):   # last point <= s with 60 ms of silence before it
    k = s
    while k > limit:
        if env[max(0, k - int(0.06 * sr)):k].max(initial=0) < quiet: return k - int(0.02 * sr)
        k -= hop
    return limit
def fade(x, n_in, n_out):
    x = x.copy()
    if n_in: x[:n_in] *= np.linspace(0, 1, n_in)
    if n_out: x[-n_out:] *= np.linspace(1, 0, n_out)
    return x
cut_prev = False
for i, ln in enumerate(lines):
    a = int(ln['t0'] * sr) if i else 0
    if i and cut_prev: a = max(0, silence_before(a, max(int(lines[i - 1]['t1'] * sr), a - int(0.4 * sr))))
    b = int(lines[i + 1]['t0'] * sr) if i + 1 < len(lines) else len(nar)
    rs = [r for r in reacts if r['after_line'] == i]
    seg_speech_end = silence_after(int(ln['t1'] * sr), min(b, int(ln['t1'] * sr) + int(0.7 * sr))) if rs else int(ln['t1'] * sr)
    seg = nar[a:b] if not rs else fade(nar[a:seg_speech_end], int(0.01 * sr) if cut_prev else 0, int(0.03 * sr))
    if not rs and cut_prev: seg = fade(seg, int(0.01 * sr), 0)
    cut_prev = bool(rs)
    nl = dict(ln); nl['t0'] = round(t + (ln['t0'] * sr - a) / sr, 3); nl['t1'] = round(t + (seg_speech_end - a) / sr, 3)
    new_lines.append(nl); out.append(seg); t += len(seg) / sr
    if rs:
        w = GAP + sum(WAIT.get(r['index'], 0) for r in rs)   # reactions.json "wait": extra silent seconds for a visual before the quip
        out.append(np.zeros(int(w * sr), np.float32)); t += int(w * sr) / sr
        for j, r in enumerate(rs):
            clip, csr = sf.read(os.path.join(P, r['file']), dtype='float32')
            if csr != sr:
                import librosa; clip = librosa.resample(clip, orig_sr=csr, target_sr=sr)
            clip = clip / max(np.abs(clip).max(), 1e-6) * 0.85
            timed.append({'index': r['index'], 'country': r['country'], 'text': r['text'], 'mood': r.get('mood'), 'after_line': i,
                          't0': round(t, 3), 't1': round(t + len(clip) / sr, 3)})
            out.append(clip); t += len(clip) / sr
            g = BETWEEN if j + 1 < len(rs) else AFTER
            out.append(np.zeros(int(g * sr), np.float32)); t += g
y = np.concatenate(out + [np.zeros(int(0.4 * sr), np.float32)])
sf.write(os.path.join(A, 'voice_raw.wav'), y, sr)
json.dump(new_lines, open(os.path.join(A, 'lines.json'), 'w'), indent=1)
json.dump(timed, open(os.path.join(A, 'reactions_timed.json'), 'w'), indent=1, ensure_ascii=False)
print(f'voice {len(y) / sr:.2f} s  ({len(timed)} reactions)')
for r in timed: print(f"  {r['t0']:6.2f}-{r['t1']:6.2f}  {r['country']:10s} {r['text']}")
