# per-video camera motion: frame-to-frame similarity transform (ORB + RANSAC) at 15 fps on 240x427 frames
import cv2, numpy as np, json, sys
def analyse(path):
    cap = cv2.VideoCapture(path); fps = cap.get(5); step = 2
    orb = cv2.ORB_create(600); prev = None; res = []; i = 0; hprev = None
    while True:
        ok, f = cap.read()
        if not ok: break
        if i % step: i += 1; continue
        g = cv2.cvtColor(cv2.resize(f, (240, 427)), cv2.COLOR_BGR2GRAY)
        h = cv2.calcHist([g], [0], None, [32], [0, 256]); cv2.normalize(h, h)
        rec = {'t': i / fps}
        if prev is not None:
            rec['hist'] = float(cv2.compareHist(hprev, h, cv2.HISTCMP_CORREL))
            k1, d1 = orb.detectAndCompute(prev, None); k2, d2 = orb.detectAndCompute(g, None)
            if d1 is not None and d2 is not None and len(k1) > 20 and len(k2) > 20:
                m = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d1, d2)
                if len(m) > 15:
                    p1 = np.float32([k1[x.queryIdx].pt for x in m]); p2 = np.float32([k2[x.trainIdx].pt for x in m])
                    A, inl = cv2.estimateAffinePartial2D(p1, p2, method=cv2.RANSAC, ransacReprojThreshold=2.0)
                    if A is not None and inl is not None and inl.sum() > 12:
                        s = float(np.hypot(A[0, 0], A[1, 0])); r = float(np.degrees(np.arctan2(A[1, 0], A[0, 0])))
                        rec.update(scale=s, rot=r, tx=float(A[0, 2]), ty=float(A[1, 2]), inl=int(inl.sum()))
        res.append(rec); prev = g; hprev = h; i += 1
    return {'fps': fps, 'dt': step / fps, 'frames': res}
out = {}
for k in sys.argv[1:]:
    out[k] = analyse(f'/home/user/Claude-videos-/refs/cine/{k}.mp4'); print(k, len(out[k]['frames']), flush=True)
json.dump(out, open('/home/user/Claude-videos-/refs/cine/analysis/motion_raw.json', 'w'))
