# Which Mixkit music track (if any) is the reference bed? 8-s ref chunks vs every track, NCC on log-mel; exact match
# -> high NCC for many chunks at consistent offsets (offset - chunk time constant).
import sys, os, glob, subprocess, numpy as np, librosa
y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-ac', '1', '-ar', '11025', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
R = np.log(librosa.feature.melspectrogram(y=y, sr=11025, n_fft=2048, hop_length=512, n_mels=32, fmin=40, fmax=5000) + 1e-6)
def prep(X):
    X = np.maximum(X, X.max() - 9); X = X - X.mean(1, keepdims=True); return X - X.mean(0, keepdims=True)
R = prep(R)
hop = 512 / 11025; L = int(8 / hop)
chunks = [(s, R[:, s:s + L] - R[:, s:s + L].mean()) for s in range(0, R.shape[1] - L, int(4 / hop))]
res = []
for f in glob.glob('/tmp/claude-0/s/367196180028/mk/mfeat/*.npy'):
    M = prep(np.load(f).astype(np.float64)); B, N = M.shape
    if N <= L: continue
    n = 1 << int(np.ceil(np.log2(N + L))); FM = np.fft.rfft(M, n, axis=1)
    cs = np.cumsum(np.pad(M.sum(0), (1, 0))); cs2 = np.cumsum(np.pad((M ** 2).sum(0), (1, 0)))
    s1 = cs[L:] - cs[:-L]; s2 = cs2[L:] - cs2[:-L]; den0 = np.sqrt(np.maximum(s2 - s1 ** 2 / (B * L), 1e-9)); den0 = np.maximum(den0, np.median(den0) * 0.3)
    offs = []
    for s, C in chunks:
        num = np.fft.irfft((FM * np.conj(np.fft.rfft(C, n, axis=1))).sum(0), n)[:N - L + 1]
        v = num / (den0 * np.sqrt((C ** 2).sum())); j = int(np.argmax(v)); offs.append((float(v[j]), (j - s) * hop))
    vs = np.array([o[0] for o in offs]); d = np.array([o[1] for o in offs])
    best = max(((np.sum((np.abs(d - x) < 0.3) & (vs > 0.5)), x) for x in d), key=lambda z: z[0])
    res.append((float(np.median(vs)), float(vs.max()), int(best[0]), round(float(best[1]), 2), os.path.basename(f)[:-4]))
res.sort(reverse=True)
print('chunks', len(chunks))
for r in res[:12]: print(r)
