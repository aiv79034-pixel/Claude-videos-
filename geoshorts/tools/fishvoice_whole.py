#!/usr/bin/env python3
"""Narrator in ONE continuous Fish take (user rule 2026-12-22: no stop-start cuts, one natural flow).
The whole script is sent as one text (respell applied), 3 takes, best Whisper match wins. Nothing is cut or squeezed
inside the take. Line times come from Whisper word timestamps aligned to the script words.
Writes audio/voice_raw.wav + audio/lines.json (+ audio/narr_take.wav). Then run assemble_voice.py, align_voice.py,
captions.py as usual.
usage: python3 tools/fishvoice_whole.py projects/<p> [--takes 3]"""
import sys, os, re, json, subprocess, difflib, urllib.request, msgpack, numpy as np
P = sys.argv[1]; TAKES = int(sys.argv[sys.argv.index('--takes') + 1]) if '--takes' in sys.argv else 3
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = os.path.join(P, 'audio'); os.makedirs(A, exist_ok=True)
cfg = json.load(open(os.path.join(P, 'voice.json')))
KEY = (os.environ.get('FISH_API_KEY') or open(os.path.expanduser('~/.secrets/fish_key')).read()).strip()
REF = (os.path.join(ROOT, 'assets', 'voice', 'fish_ref.wav'), open(os.path.join(ROOT, 'assets', 'voice', 'fish_ref.txt')).read().strip())
lines = [l.split(':', 1)[1].strip() for l in open(os.path.join(P, 'script.txt')) if l.strip()]
def say(s):
    for k, v in cfg.get('respell', {}).items(): s = s.replace(k, v)
    return s
# optional voice.json "tts_lines": the same lines with [chuckle]/[laugh]/[smiling] cues (fish_model s2-pro only; s1 reads them aloud)
text = ' '.join(say(l) for l in cfg.get('tts_lines', lines))
def tts(temp):
    body = {'text': text, 'format': 'wav', 'sample_rate': 44100, 'normalize': True, 'latency': 'normal', 'temperature': temp, 'top_p': 0.7,
            'chunk_length': 300, **({'reference_id': cfg['narrator_id']} if cfg.get('narrator_id') else {'references': [{'audio': open(REF[0], 'rb').read(), 'text': REF[1]}]})}
    req = urllib.request.Request('https://api.fish.audio/v1/tts', data=msgpack.packb(body), method='POST',
                                 headers={'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/msgpack', 'model': cfg.get('fish_model', 's1')})
    return urllib.request.urlopen(req, timeout=300).read()
from faster_whisper import WhisperModel
wh = WhisperModel('small.en', device='cpu', compute_type='int8')
def words_of(path):
    pcm = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    segs, _ = wh.transcribe(pcm, word_timestamps=True)
    return [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]
n = lambda s: re.findall(r"[a-z0-9']+", s.lower())
script_w = [(w, i) for i, l in enumerate(lines) for w in n(say(l))]
best = None
for k in range(TAKES):
    raw = os.path.join(A, f'narr_take{k}.wav')
    # --file x.wav: use an already recorded / chosen take instead of synthesising
    open(raw + '.tmp', 'wb').write(open(sys.argv[sys.argv.index('--file') + 1], 'rb').read() if '--file' in sys.argv else tts([0.7, 0.75, 0.8][k % 3]))
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', raw + '.tmp', '-af', 'highpass=f=60', '-ar', '24000', '-ac', '1', raw]); os.remove(raw + '.tmp')
    ws = words_of(raw); heard = [x for w in ws for x in n(w[0])]
    sc = difflib.SequenceMatcher(None, [w for w, _ in script_w], heard).ratio()
    print(f'take {k}: match {sc:.3f}, {len(ws)} words', flush=True)
    if best is None or sc > best[0]: best = (sc, raw, ws)
    if sc >= 0.97 and '--all' not in sys.argv: break
sc, raw, ws = best
# map heard words -> script lines
hw = []; [hw.extend([(x, s, e)] * 1) for (w, s, e) in ws for x in n(w)]
sm = difflib.SequenceMatcher(None, [w for w, _ in script_w], [h[0] for h in hw], autojunk=False)
line_of_h = {}
for a, b, size in sm.get_matching_blocks():
    for j in range(size): line_of_h[b + j] = script_w[a + j][1]
span = {}
for j, (x, s, e) in enumerate(hw):
    if j in line_of_h: i = line_of_h[j]; t0, t1 = span.get(i, (s, e)); span[i] = (min(t0, s), max(t1, e))
dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', raw]))
out = []
for i, l in enumerate(lines):
    if i not in span: raise SystemExit(f'line {i} not found in the take: {l}')
    out.append({'line': i, 'speaker': 'Narrator', 'text': l, 'tags': [], 'engine': 'fish_whole', 'pitch_st': 0, 't0': round(span[i][0], 3), 't1': round(span[i][1], 3)})
for i in range(len(out) - 1):   # keep lines ordered and non-overlapping
    out[i]['t1'] = min(out[i]['t1'], out[i + 1]['t0'] - 0.02)
subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', 'loudnorm=I=-18:TP=-2:LRA=11', '-ar', '24000', os.path.join(A, 'voice_raw.wav')])
json.dump(out, open(os.path.join(A, 'lines.json'), 'w'), indent=1)
for f in ('narration_only.wav', 'lines_narr.json'):   # assemble_voice must start from this new take
    if os.path.exists(os.path.join(A, f)): os.remove(os.path.join(A, f))
print(f'best match {sc:.3f}, {dur:.2f} s'); [print(o['line'], o['t0'], o['t1']) for o in out]
