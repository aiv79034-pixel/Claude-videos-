# Fingerprint Mixkit music (ids 1..1500): chroma (12) + log-mel (32) @ 11025 Hz hop 512 (~46 ms). Features only.
import os, sys, subprocess, urllib.request, numpy as np, concurrent.futures as cf, librosa
OUT = '/tmp/claude-0/s/367196180028/mk/mfeat'; os.makedirs(OUT, exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) asset-fetch'}
def one(i):
    p = f'{OUT}/{i}.npy'
    if os.path.exists(p) or os.path.exists(p + '.none'): return
    try: b = urllib.request.urlopen(urllib.request.Request(f'https://assets.mixkit.co/music/{i}/{i}.mp3', headers=UA), timeout=120).read()
    except Exception: open(p + '.none', 'w').close(); return
    y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', '-', '-ac', '1', '-ar', '11025', '-f', 'f32le', '-'], input=b, capture_output=True).stdout, np.float32)
    if len(y) < 11025: open(p + '.none', 'w').close(); return
    M = np.log(librosa.feature.melspectrogram(y=y, sr=11025, n_fft=2048, hop_length=512, n_mels=32, fmin=40, fmax=5000) + 1e-6)
    np.save(p, M.astype(np.float16))
with cf.ThreadPoolExecutor(6) as ex: list(ex.map(one, range(1, 1500)))
print('done')
