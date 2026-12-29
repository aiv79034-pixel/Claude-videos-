# Find exact Mixkit SFX in a reference stem: normalised cross-correlation of log-mel (64 bands, hop 256 @ 22050).
# usage: python3 match.py stem.wav out.json [maxsec]
import sys, os, glob, json, subprocess, numpy as np, librosa
FEAT = '/tmp/claude-0/s/367196180028/mk/feat'
stem, out = sys.argv[1], sys.argv[2]
y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', stem, '-ac', '1', '-ar', '22050', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
R = np.log(librosa.feature.melspectrogram(y=y, sr=22050, n_fft=1024, hop_length=256, n_mels=64, fmin=40, fmax=11000) + 1e-6).astype(np.float64)
B, N = R.shape
cs, cs2 = np.cumsum(np.pad(R.sum(0), (1, 0))), np.cumsum(np.pad((R ** 2).sum(0), (1, 0)))
FR = np.fft.rfft(R, n=2 ** int(np.ceil(np.log2(N + 400))), axis=1)
nfft = 2 ** int(np.ceil(np.log2(N + 400)))
res = []
for f in sorted(glob.glob(FEAT + '/*.npy'), key=lambda p: int(os.path.basename(p)[:-4])):
    C = np.load(f).astype(np.float64)
    e = C.mean(0); act = np.where(e > e.max() - 6)[0]
    if len(act) < 4: continue
    a0 = act[0]; C = C[:, a0:a0 + min(172, C.shape[1] - a0)]   # up to 2 s from onset
    T = C.shape[1]
    if T < 8 or T >= N: continue
    Cc = C - C.mean(); nC = np.sqrt((Cc ** 2).sum())
    if nC < 1e-6: continue
    num = np.fft.irfft((FR * np.conj(np.fft.rfft(Cc, n=nfft, axis=1))).sum(0), n=nfft)[:N - T + 1]
    s1 = cs[T:] - cs[:-T]; s2 = cs2[T:] - cs2[:-T]; n = B * T
    den = np.sqrt(np.maximum(s2 - s1 ** 2 / n, 1e-9)) * nC
    ncc = num / den
    k = int(np.argmax(ncc)); 
    # keep top peaks (separated by 0.5 s)
    order = np.argsort(-ncc)[:200]; peaks = []
    for j in order:
        if ncc[j] < 0.55: break
        if all(abs(j - p) > 43 for p, _ in peaks): peaks.append((int(j), float(ncc[j])))
        if len(peaks) >= 6: break
    for j, v in peaks:
        res.append({'id': os.path.basename(f)[:-4], 't': round((j - a0) * 256 / 22050, 3), 'onset': round(j * 256 / 22050, 3), 'ncc': round(v, 3), 'len': round(T * 256 / 22050, 2)})
res.sort(key=lambda r: -r['ncc'])
json.dump(res, open(out, 'w'), indent=0)
for r in res[:40]: print(r)
