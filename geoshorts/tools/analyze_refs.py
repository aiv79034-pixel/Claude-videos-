"""Reference analysis: frames every 0.2 s, contact sheets, per-frame camera motion (phase correlation +
affine optical flow -> pan / zoom / rotation), cut detection, colour statistics and audio metrics.

usage: python3 tools/analyze_refs.py refs/R1.mp4 [...]
Writes analysis/<R>/frames/*.jpg, analysis/<R>/sheet_XX.jpg, analysis/<R>/metrics.json
"""
import sys, os, json, math, subprocess
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def frames(path):
    cap = cv2.VideoCapture(path)
    while True:
        ok, f = cap.read()
        if not ok:
            break
        yield f


def motion(prev, cur):
    """Estimate similarity transform prev->cur from tracked features. Returns (dx, dy, scale, rot_deg, inlier_ratio)."""
    g0 = cv2.cvtColor(prev, cv2.COLOR_BGR2GRAY)
    g1 = cv2.cvtColor(cur, cv2.COLOR_BGR2GRAY)
    p0 = cv2.goodFeaturesToTrack(g0, 400, 0.01, 8)
    if p0 is None or len(p0) < 12:
        return None
    p1, st, _ = cv2.calcOpticalFlowPyrLK(g0, g1, p0, None, winSize=(21, 21), maxLevel=4)
    ok = st.ravel() == 1
    if ok.sum() < 12:
        return None
    M, inl = cv2.estimateAffinePartial2D(p0[ok], p1[ok], method=cv2.RANSAC, ransacReprojThreshold=2.0)
    if M is None:
        return None
    s = math.hypot(M[0, 0], M[1, 0])
    r = math.degrees(math.atan2(M[1, 0], M[0, 0]))
    # translation of the frame centre
    h, w = g0.shape
    cx, cy = w / 2, h / 2
    nx = M[0, 0] * cx + M[0, 1] * cy + M[0, 2]
    ny = M[1, 0] * cx + M[1, 1] * cy + M[1, 2]
    return float(nx - cx), float(ny - cy), float(s), float(r), float(inl.mean())


def analyze(path):
    name = os.path.splitext(os.path.basename(path))[0]
    out = os.path.join(ROOT, 'analysis', name)
    os.makedirs(os.path.join(out, 'frames'), exist_ok=True)
    fps = 30
    rows, prev, prevhist = [], None, None
    thumbs = []
    for i, f in enumerate(frames(path)):
        t = i / fps
        hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [30, 32], [0, 180, 0, 256])
        cv2.normalize(hist, hist)
        r = {'f': i, 't': round(t, 3),
             'luma': float(hsv[..., 2].mean()), 'sat': float(hsv[..., 1].mean()),
             'mean_bgr': [float(x) for x in f.reshape(-1, 3).mean(0)],
             'sharp': float(cv2.Laplacian(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())}
        if prev is not None:
            r['diff'] = float(np.abs(f.astype(np.int16) - prev.astype(np.int16)).mean())
            r['hist_d'] = float(cv2.compareHist(prevhist, hist, cv2.HISTCMP_BHATTACHARYYA))
            m = motion(prev, f)
            if m:
                r['dx'], r['dy'], r['scale'], r['rot'], r['inl'] = m
        rows.append(r)
        if i % 6 == 0:  # 0.2 s
            cv2.imwrite(os.path.join(out, 'frames', f'{name}_{t:06.2f}.jpg'), f, [cv2.IMWRITE_JPEG_QUALITY, 88])
            thumbs.append((t, cv2.resize(f, (160, 284))))
        prev, prevhist = f, hist
    # cuts: large histogram jump that is a local maximum
    hd = np.array([r.get('hist_d', 0) for r in rows])
    df = np.array([r.get('diff', 0) for r in rows])
    cuts = []
    for i in range(1, len(rows) - 1):
        if hd[i] > 0.35 and hd[i] >= hd[i - 1] and hd[i] >= hd[i + 1] and df[i] > 18:
            cuts.append(rows[i]['t'])
    # contact sheets, 10 x 5 thumbs = 10 s per sheet
    per = 50
    for s in range(0, len(thumbs), per):
        chunk = thumbs[s:s + per]
        sheet = np.zeros((5 * 300, 10 * 160, 3), np.uint8)
        for k, (t, im) in enumerate(chunk):
            y, x = (k // 10) * 300, (k % 10) * 160
            sheet[y:y + 284, x:x + 160] = im
            cv2.putText(sheet, f'{t:.1f}', (x + 4, y + 297), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
        cv2.imwrite(os.path.join(out, f'sheet_{s // per:02d}.jpg'), sheet, [cv2.IMWRITE_JPEG_QUALITY, 85])
    json.dump({'name': name, 'fps': fps, 'n': len(rows), 'cuts': cuts, 'rows': rows},
              open(os.path.join(out, 'metrics.json'), 'w'))
    print(name, len(rows), 'frames, cuts at', cuts)


if __name__ == '__main__':
    for p in sys.argv[1:]:
        analyze(p)
