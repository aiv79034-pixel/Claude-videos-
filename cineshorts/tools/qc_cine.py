#!/usr/bin/env python3
"""CineShorts QC: measures a rendered video with the same method used on the 10 references and compares to their ranges.
usage: python3 cineshorts/tools/qc_cine.py video.mp4 [--words projects/<p>/audio/script_words.json]"""
import sys, os, json, cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'analysis'))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = json.load(open(os.path.join(ROOT, 'analysis', 'motion_summary.json')))
import importlib.util
spec = importlib.util.spec_from_file_location('motion', os.path.join(ROOT, 'analysis', 'motion_core.py')); M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
v = sys.argv[1]; d = M.analyse(v); s = M.summarise(d)
rng = lambda key: (min(r[key] for r in REF.values() if r[key] is not None), max(r[key] for r in REF.values() if r[key] is not None))
rows = []
for key, label in [('pct_moving', 'camera moving %'), ('slow_drift_pct', 'slow drift %'), ('move_dur_median', 'median move (s)'), ('peak_pos_median', 'velocity peak position'),
                   ('zoom_rate_p90', '|zoom| p90 (ln/s)'), ('pan_p90', 'pan p90 (frame-w/s)'), ('rot_p95', 'roll p95 (deg/s)')]:
    lo, hi = rng(key); val = s[key]; ok = val is not None and lo * 0.85 <= val <= hi * 1.15
    rows.append((label, val, lo, hi, ok))
# caption band
cap = cv2.VideoCapture(v); n = int(cap.get(7)); ys = []
for f in np.linspace(0, n - 1, 25).astype(int):
    cap.set(1, f); ok, fr = cap.read()
    if not ok: continue
    fr = cv2.resize(fr, (480, 854)); m = (fr.min(2) > 235).astype(np.uint8); m[:560] = 0; m[680:] = 0
    r = np.nonzero(m.sum(1) > 3)[0]
    if len(r) > 3: ys.append((r.min() + r.max()) / 2 / 854)
cy = float(np.median(ys)) if ys else None
rows.append(('caption centre y/H', cy, 0.70, 0.72, cy is not None and 0.69 <= cy <= 0.73))
print(f'| metric | ours | reference range | ok |\n|---|---|---|---|')
for l, val, lo, hi, ok in rows: print(f'| {l} | {val if val is None else round(val, 3)} | {round(lo, 3)}–{round(hi, 3)} | {"✅" if ok else "❌"} |')
print(f'\nscore {sum(r[4] for r in rows)}/{len(rows)}')
