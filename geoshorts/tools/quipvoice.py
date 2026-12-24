#!/usr/bin/env python3
"""Character quips (reactions.json) with Fish library voices: N takes per quip (temps 0.75-1.0); keep the take Whisper
understands (match >= 0.85) with the most lively pitch and no internal stop-start pause (user rule: one breath, not robotic).
Writes audio/reactions/r_XX.wav + audio/reactions_voiced.json for assemble_voice.py.
usage: python3 tools/quipvoice.py projects/<p> [--takes 4] [--only 0,3]"""
import sys, os, json, re, subprocess, difflib, urllib.request, msgpack, tempfile, shutil, numpy as np, librosa
P = sys.argv[1]; TAKES = int(sys.argv[sys.argv.index('--takes') + 1]) if '--takes' in sys.argv else 4
ONLY = {int(x) for x in sys.argv[sys.argv.index('--only') + 1].split(',')} if '--only' in sys.argv else None
CB = json.load(open(os.path.join(P, 'voice.json'))).get('engine') == 'chatterbox'   # free local voices: reaction "cb" = file in assets/voice/kokoro_refs
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = '' if CB else (os.environ.get('FISH_API_KEY') or open(os.path.expanduser('~/.secrets/fish_key')).read()).strip(); A = os.path.join(P, 'audio', 'reactions'); os.makedirs(A, exist_ok=True)
RX = json.load(open(os.path.join(P, 'reactions.json')))['reactions']
OUTF = os.path.join(P, 'audio', 'reactions_voiced.json')
prev = {r['index']: r for r in json.load(open(OUTF))} if os.path.exists(OUTF) else {}
from faster_whisper import WhisperModel
wh = WhisperModel('small.en', device='cpu', compute_type='int8')
def tts(text, rid, temp):
    body = {'text': text, 'format': 'wav', 'sample_rate': 44100, 'normalize': True, 'latency': 'normal', 'temperature': temp, 'top_p': 0.8, 'chunk_length': 200, 'reference_id': rid}
    req = urllib.request.Request('https://api.fish.audio/v1/tts', data=msgpack.packb(body), method='POST', headers={'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/msgpack', 'model': 's1'})
    return urllib.request.urlopen(req, timeout=180).read()
n = lambda s: re.findall(r"[a-z0-9']+", s.lower())
td = tempfile.mkdtemp(); out = []
if CB:
    jobs = [{'text': r.get('say', r['text']), 'ref': os.path.join(ROOT, 'assets', 'voice', 'kokoro_refs', r['cb'] + '.wav'), 'out': f'{td}/{i}_{k}r.wav', 'ex': r.get('ex', 0.8), 'cfg': 0.5, 'temp': 0.8, 'seed': 50 * i + k + 1}
            for i, r in enumerate(RX) if ONLY is None or i in ONLY for k in range(min(TAKES, 5))]
    json.dump(jobs, open(td + '/jobs.json', 'w')); subprocess.check_call([os.path.join(ROOT, '.venv-cb', 'bin', 'python'), os.path.join(ROOT, 'tools', 'cb_tts.py'), td + '/jobs.json'])
for i, r in enumerate(RX):
    dst = os.path.join(A, f'r_{i:02d}.wav')
    if ONLY is not None and i not in ONLY and i in prev: out.append(prev[i]); continue
    best = None
    for k, temp in enumerate([0.8, 0.9, 1.0, 0.85, 0.95][:TAKES]):
        raw, tmp = os.path.join(td, f'{i}_{k}r.wav'), os.path.join(td, f'{i}_{k}.wav')
        if not CB: open(raw, 'wb').write(tts(r.get('fish_say', r['text']), r['fish'], temp))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', 'highpass=f=70,silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse', '-ac', '1', '-ar', '44100', tmp])
        y, sr = librosa.load(tmp, sr=22050); f0, _, _ = librosa.pyin(y, fmin=60, fmax=700, sr=sr); f = f0[~np.isnan(f0)]
        var = float(np.std(np.log(f))) if len(f) > 5 else 0
        pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', tmp, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout
        heard = ' '.join(s.text for s in wh.transcribe(np.frombuffer(pcm, np.float32), language='en')[0])
        m = difflib.SequenceMatcher(None, n(r.get('check', r['text'])), n(heard)).ratio()
        sil = subprocess.run(['ffmpeg', '-i', tmp, '-af', 'silencedetect=noise=-38dB:d=0.12', '-f', 'null', '-'], capture_output=True, text=True).stderr
        gap = max([float(x) for x in re.findall(r'silence_duration: ([0-9.]+)', sil)] or [0])
        dur = len(y) / sr; score = var - 0.8 * gap - 0.15 * max(0, dur - 0.45 * len(r['text'].split()) - 0.6)
        ok = bool(m >= 0.85 or r.get('foreign'))
        print(f"[{i}] {r['country']:12s} t{k} match {m:.2f} var {var:.3f} gap {gap:.2f} dur {dur:.2f} \"{heard.strip()}\"", flush=True)
        if best is None or (ok, score) > (best[0], best[1]): best = (ok, score, tmp, dur)
    shutil.copy(best[2], dst)
    out.append({**{k: r[k] for k in ('after_line', 'country', 'text', 'fish', 'cb') if k in r}, 'mood': r.get('mood'), 'index': i,
                'file': f'audio/reactions/r_{i:02d}.wav', 'dur': round(best[3], 2), 'engine': 'chatterbox' if CB else 'fish'})
json.dump(out, open(OUTF, 'w'), indent=1); shutil.rmtree(td); print('done')
