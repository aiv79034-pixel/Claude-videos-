"""Assemble per-line takes into voice.wav with authored pauses; QC each take with Whisper; write lines.json + words.json.
usage: python assemble.py <takes dir> <out dir>"""
import sys, os, json, re, numpy as np, soundfile as sf, subprocess, tempfile
from faster_whisper import WhisperModel
TK, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
lines = [l.strip() for l in open(os.environ.get('SCRIPT', f'{HERE}/script.txt')) if l.strip()]
# pause AFTER each line (s); lead-in before line 0
LEAD = float(os.environ.get('LEAD', 0.35))
GAP = [float(g) for g in os.environ['GAPS'].split(',')] if os.environ.get('GAPS') else [0.45, 0.55, 0.45, 0.5, 0.35, 0.45, 0.6, 0.35, 0.35, 0.6, 0.45, 0.3, 0.9, 0.5, 1.6]
SR = 48000
def rd(f):
    with tempfile.TemporaryDirectory() as td:
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', f, '-ar', str(SR), '-ac', '1', td + '/a.wav'])
        x, _ = sf.read(td + '/a.wav', dtype='float32'); return x
m = WhisperModel('base.en', device='cpu', compute_type='int8')
norm = lambda s: re.sub(r"[^a-z' ]", '', s.lower()).split()
buf = [np.zeros(int(LEAD * SR), np.float32)]; t = LEAD; L = []; W = []; bad = []
for i, line in enumerate(lines):
    x = rd(f'{TK}/{i:03d}.wav')
    segs, _ = m.transcribe(f'{TK}/{i:03d}.wav', word_timestamps=True, language='en')
    words = [w for s in segs for w in s.words]
    got = norm(' '.join(w.word for w in words)); want = norm(line)
    ok = got == want
    if not ok: bad.append((i, ' '.join(got)))
    L.append({'i': i, 's': round(t, 3), 'e': round(t + len(x) / SR, 3), 'text': line, 'heard': ' '.join(got), 'ok': ok})
    for w in words: W.append({'line': i, 'w': re.sub(r"[^a-z']", '', w.word.lower()), 's': round(t + w.start, 3), 'e': round(t + w.end, 3)})
    buf.append(x); t += len(x) / SR
    buf.append(np.zeros(int(GAP[i] * SR), np.float32)); t += GAP[i]
y = np.concatenate(buf); y = y / (np.abs(y).max() + 1e-9) * 0.89
os.makedirs(OUT, exist_ok=True); sf.write(f'{OUT}/voice.wav', y, SR)
json.dump(L, open(f'{OUT}/lines.json', 'w'), indent=1); json.dump(W, open(f'{OUT}/words.json', 'w'), indent=0)
print('total', round(t, 2)); [print(l['i'], l['s'], l['e'], 'OK' if l['ok'] else 'MISMATCH: ' + l['heard']) for l in L]
