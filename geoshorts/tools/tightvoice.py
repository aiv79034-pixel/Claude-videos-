#!/usr/bin/env python3
"""Natural-flow post step for countryball dialogue: shorten every internal pause in audio/dlg/*.wav
(silence > 0.09 s at -40 dBFS becomes 0.05 s, 10 ms crossfades), then cartoon pitch/tempo
(+3 semitones, x1.25 speed) -> audio/dlgfx/*.wav + dlgfx.json.  usage: tightvoice.py projects/<p>"""
import sys, os, glob, json, subprocess, numpy as np, soundfile as sf
P = sys.argv[1]; A = os.path.join(P, 'audio'); os.makedirs(os.path.join(A, 'dlgfx'), exist_ok=True)
meta = {}
for f in sorted(glob.glob(os.path.join(A, 'dlg', '*.wav'))):
    k = os.path.basename(f)[:-4]; x, sr = sf.read(f, dtype='float32'); x = x if x.ndim == 1 else x.mean(1)
    hop = int(0.01 * sr); n = len(x) // hop
    rms = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(n)])
    sil = 20 * np.log10(rms) < -40
    keep = np.ones(n, bool); i = 0
    while i < n:
        if sil[i]:
            j = i
            while j < n and sil[j]: j += 1
            if i > 0 and j < n and (j - i) * 0.01 > 0.09: keep[i + 5:j] = False   # keep 50 ms
            i = j
        else: i += 1
    out = []; fade = int(0.01 * sr)
    segs = []; i = 0
    while i < n:
        if keep[i]:
            j = i
            while j < n and keep[j]: j += 1
            segs.append(x[i * hop:j * hop].copy()); i = j
        else: i += 1
    y = segs[0]
    for s in segs[1:]:
        if len(y) > fade and len(s) > fade:
            r = np.linspace(0, 1, fade); y[-fade:] = y[-fade:] * (1 - r) + s[:fade] * r; y = np.concatenate([y, s[fade:]])
        else: y = np.concatenate([y, s])
    y = np.concatenate([y, x[n * hop:]])
    tmp = os.path.join(A, 'dlgfx', k + '_t.wav'); sf.write(tmp, y, sr)
    o = os.path.join(A, 'dlgfx', k + '.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-af', 'asetrate=44100*1.189,aresample=44100,atempo=1.05', '-ac', '1', o]); os.remove(tmp)
    d = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', o]))
    meta[k] = {'dur': round(d, 3), 'cut': round((len(x) - len(y)) / sr, 2)}
json.dump(meta, open(os.path.join(A, 'dlgfx.json'), 'w'), indent=1)
print({k: v['cut'] for k, v in meta.items() if v['cut'] > 0}, 'total', round(sum(v['dur'] for v in meta.values()), 1))
