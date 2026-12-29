#!/usr/bin/env python3
"""Countryball dialogue voices: 3 Fish takes per line (temps 0.8/0.9/1.0), keep the most expressive one
(highest pitch variance) that Whisper still understands. Input projects/<p>/lines.json, output audio/dlg/<id>.wav
+ audio/dlg.json. Key: ~/.secrets/fish_key (never in the repo)."""
import sys, os, json, subprocess, urllib.request, msgpack, numpy as np, librosa, difflib, re, tempfile, shutil
P = sys.argv[1]; ONLY = set(sys.argv[sys.argv.index('--only') + 1].split(',')) if '--only' in sys.argv else None
K = (os.environ.get('FISH_API_KEY') or open(os.path.expanduser('~/.secrets/fish_key')).read()).strip(); A = os.path.join(P, 'audio', 'dlg'); os.makedirs(A, exist_ok=True)
from faster_whisper import WhisperModel
wh = WhisperModel('small', device='cpu', compute_type='int8')
def tts(text, rid, temp):
    body = {'text': text, 'format': 'wav', 'sample_rate': 44100, 'normalize': True, 'latency': 'normal', 'temperature': temp, 'top_p': 0.8, 'chunk_length': 200, 'reference_id': rid}
    req = urllib.request.Request('https://api.fish.audio/v1/tts', data=msgpack.packb(body), method='POST', headers={'Authorization': 'Bearer ' + K, 'Content-Type': 'application/msgpack', 'model': 's1'})
    return urllib.request.urlopen(req, timeout=180).read()
def score(path, want):
    y, sr = librosa.load(path, sr=22050); f0, _, _ = librosa.pyin(y, fmin=60, fmax=600, sr=sr)
    f = f0[~np.isnan(f0)]; var = float(np.std(np.log(f))) if len(f) > 5 else 0
    pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout
    heard = ' '.join(s.text for s in wh.transcribe(np.frombuffer(pcm, np.float32), language='en')[0])
    n = lambda s: re.sub(r'[^a-z ]', '', s.lower().replace('-', ' '))
    return var, difflib.SequenceMatcher(None, n(want).split(), n(heard).split()).ratio(), heard
L = json.load(open(os.path.join(P, 'lines.json')))['lines']
meta = json.load(open(os.path.join(P, 'audio', 'dlg.json'))) if os.path.exists(os.path.join(P, 'audio', 'dlg.json')) else {}
td = tempfile.mkdtemp()
for l in L:
    if ONLY and l['id'] not in ONLY: continue
    best = None; fallback = None
    TEMPS = [0.7, 0.8, 0.9, 1.0, 0.85][:int(sys.argv[sys.argv.index('--takes') + 1]) if '--takes' in sys.argv else 3]
    for k, temp in enumerate(TEMPS):
        raw = os.path.join(td, f"{l['id']}_{k}r.wav"); tmp = os.path.join(td, f"{l['id']}_{k}.wav")
        open(raw, 'wb').write(tts(l['say'], l['fish'], temp))
        # trim silence at both ends, mono 44.1k
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', 'highpass=f=60,silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse', '-ac', '1', '-ar', '44100', tmp])
        var, m, heard = score(tmp, l['text'])
        # natural flow: penalise long internal pauses (the user disliked stop-start delivery)
        sil = subprocess.run(['ffmpeg', '-i', tmp, '-af', 'silencedetect=noise=-38dB:d=0.1', '-f', 'null', '-'], capture_output=True, text=True).stderr
        gaps = [float(x) for x in re.findall(r'silence_duration: ([0-9.]+)', sil)]
        flow = var - 0.6 * (max(gaps) if gaps else 0)
        print(f"{l['id']:4s} take{k} var {var:.3f} maxgap {max(gaps) if gaps else 0:.2f} match {m:.2f} \"{heard.strip()}\"", flush=True)
        if m >= 0.6 and (best is None or (m >= 0.85) > (best[2] >= 0.85) or ((m >= 0.85) == (best[2] >= 0.85) and flow > best[0])): best = (flow, tmp, m)
        if fallback is None or m > fallback[2]: fallback = (flow, tmp, m)
    if best is None: best = fallback
    dst = os.path.join(A, l['id'] + '.wav'); shutil.copy(best[1], dst)
    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', dst]))
    meta[l['id']] = {'dur': round(dur, 3), 'match': round(best[2], 2), 'pitchvar': round(best[0], 3)}
json.dump(meta, open(os.path.join(P, 'audio', 'dlg.json'), 'w'), indent=1)
shutil.rmtree(td); print('done')
