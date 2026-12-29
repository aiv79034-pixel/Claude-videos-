# Fingerprint every Mixkit SFX preview (ids 1..3400): log-mel 64 bands @ 22050 Hz, hop 256 (~11.6 ms). Stores features only.
import sys, os, io, subprocess, urllib.request, numpy as np, concurrent.futures as cf, librosa, json
OUT = '/tmp/claude-0/s/367196180028/mk/feat'; os.makedirs(OUT, exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) asset-fetch'}
def one(i):
    p = f'{OUT}/{i}.npy'
    if os.path.exists(p) or os.path.exists(p + '.none'): return
    try:
        b = urllib.request.urlopen(urllib.request.Request(f'https://assets.mixkit.co/active_storage/sfx/{i}/{i}-preview.mp3', headers=UA), timeout=60).read()
    except Exception:
        open(p + '.none', 'w').close(); return
    y = subprocess.run(['ffmpeg', '-v', 'error', '-i', '-', '-ac', '1', '-ar', '22050', '-f', 'f32le', '-'], input=b, capture_output=True).stdout
    y = np.frombuffer(y, np.float32)
    if len(y) < 512: open(p + '.none', 'w').close(); return
    y = y[:22050 * 40]
    M = librosa.feature.melspectrogram(y=y, sr=22050, n_fft=1024, hop_length=256, n_mels=64, fmin=40, fmax=11000)
    np.save(p, np.log(M + 1e-6).astype(np.float16))
ids = range(int(sys.argv[1]), int(sys.argv[2]))
with cf.ThreadPoolExecutor(6) as ex: list(ex.map(one, ids))
print('done')
