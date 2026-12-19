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

import json, numpy as np

def easing_shape(v):   # v: speed samples over one move; returns accel fraction & decel fraction & peak position
    v = np.abs(np.asarray(v)); n = len(v)
    if n < 5: return None
    pk = int(np.argmax(v)); return pk / (n - 1)

def summarise(d):
    out = {}
    k = 'x'
    F = d['frames']; dt = d['dt']; T = np.array([f['t'] for f in F])
    hist = np.array([f.get('hist', 1) for f in F]); cut = hist < 0.55
    cuts = T[cut]
    # merge cuts closer than 0.3s
    cl = []; 
    for c in cuts:
        if not cl or c - cl[-1] > 0.3: cl.append(c)
    shots = np.diff([0] + cl + [T[-1]])
    sc = np.array([f.get('scale', np.nan) for f in F]); tx = np.array([f.get('tx', np.nan) for f in F]); ty = np.array([f.get('ty', np.nan) for f in F]); rot = np.array([f.get('rot', np.nan) for f in F])
    zr = np.log(sc) / dt                      # zoom rate (log scale / s)
    pan = np.hypot(tx, ty) / 240 / dt         # frame widths per second
    rr = rot / dt
    valid = ~np.isnan(zr) & ~cut
    moving = valid & ((np.abs(zr) > 0.03) | (pan > 0.02))
    # moves: runs of moving frames
    moves = []; i = 0
    while i < len(F):
        if moving[i]:
            j = i
            while j < len(F) and moving[j]: j += 1
            if j - i >= 4:
                seg = np.where(np.isnan(zr[i:j]), 0, np.abs(zr[i:j])) + np.where(np.isnan(pan[i:j]), 0, pan[i:j])
                moves.append(dict(t0=float(T[i]), dur=float((j - i) * dt), zoom=float(np.nansum(zr[i:j]) * dt), pan=float(np.nansum(pan[i:j]) * dt), peak=easing_shape(seg)))
            i = j
        else: i += 1
    durs = [m['dur'] for m in moves]; pk = [m['peak'] for m in moves if m['peak'] is not None]
    out[k] = dict(duration=float(T[-1]), cuts=len(cl), cut_times=[round(c, 2) for c in cl], mean_shot=float(np.mean(shots)), median_shot=float(np.median(shots)),
        pct_moving=float(moving[valid].mean() * 100), moves=len(moves), move_dur_median=float(np.median(durs)) if durs else 0,
        zoom_in_moves=sum(m['zoom'] > 0.05 for m in moves), zoom_out_moves=sum(m['zoom'] < -0.05 for m in moves),
        zoom_rate_p90=float(np.nanpercentile(np.abs(zr[valid]), 90)), pan_p90=float(np.nanpercentile(pan[valid], 90)),
        rot_p95=float(np.nanpercentile(np.abs(rr[valid]), 95)), peak_pos_median=float(np.median(pk)) if pk else None,
        slow_drift_pct=float(((np.abs(zr) > 0.005) & (np.abs(zr) <= 0.03))[valid].mean() * 100))
    return out['x']
