# Sample-level verification: waveform normalised cross-correlation of a Mixkit file against the reference around
# the mel-match position. Exact same recording -> high peak (phase-coherent); a merely similar whoosh -> ~0.1.
# usage: python3 verify.py ref.wav matches.json out.json [ncc_min]
import sys, os, json, subprocess, urllib.request, numpy as np
SR = 22050; CACHE = '/tmp/claude-0/s/367196180028/mk/mp3'; os.makedirs(CACHE, exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) asset-fetch'}
def dec(src, data=None):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], input=data, capture_output=True).stdout, np.float32).astype(np.float64)
def cand(i):
    p = f'{CACHE}/{i}.mp3'
    if not os.path.exists(p): open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(f'https://assets.mixkit.co/active_storage/sfx/{i}/{i}-preview.mp3', headers=UA), timeout=60).read())
    return dec(p)
ref = dec(sys.argv[1]); M = json.load(open(sys.argv[2])); mn = float(sys.argv[4]) if len(sys.argv) > 4 else 0.7
out = []
for m in M:
    if m['ncc'] < mn: continue
    c = cand(m['id']); e = np.abs(c); pk = int(np.argmax(np.convolve(e, np.ones(2048), 'same')))
    a, b = max(0, pk - SR // 2), min(len(c), pk + SR // 2); seg = c[a:b]          # 1 s around the candidate's loudest part
    if np.sqrt((seg ** 2).mean()) < 1e-4: continue
    t0 = m['t'] + a / SR                                                          # where that part should sit in ref
    r0 = int((t0 - 0.25) * SR); r1 = int((t0 + 0.25) * SR) + len(seg)
    if r0 < 0 or r1 > len(ref): continue
    R = ref[r0:r1]; L = len(seg); n = 1 << int(np.ceil(np.log2(len(R) + L)))
    num = np.fft.irfft(np.fft.rfft(R, n) * np.conj(np.fft.rfft(seg - seg.mean(), n)), n)[:len(R) - L + 1]
    c1 = np.cumsum(np.pad(R, (1, 0))); c2 = np.cumsum(np.pad(R ** 2, (1, 0)))
    s1 = c1[L:] - c1[:-L]; s2 = c2[L:] - c2[:-L]
    den = np.sqrt(np.maximum(s2 - s1 ** 2 / L, 1e-12)) * np.sqrt(((seg - seg.mean()) ** 2).sum())
    v = np.abs(num / den); j = int(np.argmax(v))
    start = (r0 + j) / SR - a / SR
    g = float(num[j] / ((seg - seg.mean()) ** 2).sum())
    out.append({**m, 'wncc': round(float(v[j]), 3), 'start': round(start, 3), 'gain_db': round(20 * np.log10(abs(g) + 1e-9), 1)})
out.sort(key=lambda r: -r['wncc'])
json.dump(out, open(sys.argv[3], 'w'), indent=0)
for r in out[:30]: print(r)
