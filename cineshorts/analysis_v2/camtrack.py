"""Per-frame camera motion of a reference clip: similarity transform (scale, rotation, translation) between
consecutive frames from ORB features + RANSAC, on the map only (captions/HUD band masked).
usage: python3 camtrack.py ref.mp4 t0 t1 out.json"""
import sys, json, math, subprocess, numpy as np, cv2
src, t0, t1, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
W, H = 480, 854
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t0), '-t', str(t1 - t0), '-i', src, '-vf', f'scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
F = np.frombuffer(raw, np.uint8).reshape(-1, H, W)
mask = np.full((H, W), 255, np.uint8); mask[int(H * 0.66):int(H * 0.76)] = 0   # caption band
orb = cv2.ORB_create(1500)
res = []; cum_s, cum_r = 1.0, 0.0
prev = orb.detectAndCompute(F[0], mask)
for i in range(1, len(F)):
    cur = orb.detectAndCompute(F[i], mask)
    rec = {'t': round(t0 + i / 30, 3)}
    try:
        bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True); m = bf.match(prev[1], cur[1])
        p0 = np.float32([prev[0][x.queryIdx].pt for x in m]); p1 = np.float32([cur[0][x.trainIdx].pt for x in m])
        M, inl = cv2.estimateAffinePartial2D(p0, p1, method=cv2.RANSAC, ransacReprojThreshold=2.0)
        s = math.hypot(M[0, 0], M[1, 0]); r = math.degrees(math.atan2(M[1, 0], M[0, 0]))
        cum_s *= s; cum_r += r
        rec.update(s=round(s, 5), rot=round(r, 4), tx=round(float(M[0, 2]), 2), ty=round(float(M[1, 2]), 2), inl=int(inl.sum()), cum_s=round(cum_s, 4), cum_r=round(cum_r, 3))
    except Exception as e:
        rec['err'] = str(e)[:40]; cum_s = 1.0
    res.append(rec); prev = cur
json.dump(res, open(out, 'w'))
# summary per 0.5 s
for k in range(0, len(res), 15):
    seg = [r for r in res[k:k + 15] if 's' in r]
    if not seg: print(res[k]['t'], 'cut/err'); continue
    z = np.prod([r['s'] for r in seg]); rot = sum(r['rot'] for r in seg); tx = sum(r['tx'] for r in seg); ty = sum(r['ty'] for r in seg); il = min(r['inl'] for r in seg)
    print(f"{seg[0]['t']:6.2f} zoom/0.5s {z:6.3f}  rot {rot:6.2f}deg  pan {tx:7.1f},{ty:7.1f}px  minInliers {il}")
