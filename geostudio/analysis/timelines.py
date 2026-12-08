"""Per-reference event timeline (globe/map segments, dives, pull-outs, cuts) -> markdown."""
import json
import numpy as np
A = json.load(open('analysis/out/audio.json'))
for i in range(1, 8):
    r = json.load(open(f'analysis/out/cam{i}.json'))
    print(f"\n### r{i} ({r[-1]['t']:.1f} s)\n")
    segs, cur = [], None
    for x in r:
        k = 'globe' if x['globe'] else 'map'
        if cur is None or cur[0] != k:
            if cur: segs.append(cur)
            cur = [k, x['t'], x['t']]
        cur[2] = x['t']
    segs.append(cur)
    segs = [s for s in segs if s[2] - s[1] >= 0.3]
    print("- Segments: " + ", ".join(f"{k} {a:.1f}-{b:.1f}" for k, a, b in segs))
    ev = []
    for x in r:
        if x.get('hist_corr', 1) < 0.45:
            ev.append((x['t'], 'cut', 0)); continue
        if 'scale' in x and x.get('inliers', 0) > 20:
            z = np.log(x['scale']) * 10
            if z > 0.9: ev.append((x['t'], 'zoom-in', z))
            elif z < -0.9: ev.append((x['t'], 'zoom-out', z))
    m = []
    for t, k, z in ev:
        if m and m[-1][0] == k and t - m[-1][2] <= 0.25:
            m[-1][2] = t; m[-1][3] = max(m[-1][3], abs(z))
        else:
            m.append([k, t, t, abs(z)])
    print("- Fast camera events: " + ", ".join(
        f"{k} {a:.1f}-{b + 0.1:.1f}s (peak {p:.1f} ln/s)" if k != 'cut' else f"cut {a:.1f}s" for k, a, b, p in m))
    print(f"- Narration: {A[f'r{i}']['words']} words, {A[f'r{i}']['words_per_s']} w/s, first word {A[f'r{i}']['first_word_t']} s, last word ends {A[f'r{i}']['last_word_t']} s of {A[f'r{i}']['dur']} s")
    print(f"- Transcript: {A[f'r{i}']['transcript']}")
