import json, numpy as np
D = json.load(open('motion_raw.json')); out = {}
def easing_shape(v):   # v: speed samples over one move; returns accel fraction & decel fraction & peak position
    v = np.abs(np.asarray(v)); n = len(v)
    if n < 5: return None
    pk = int(np.argmax(v)); return pk / (n - 1)
for k, d in D.items():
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
json.dump(out, open('motion_summary.json', 'w'), indent=1)
for k, v in out.items():
    print(k, f"dur {v['duration']:.0f}s cuts {v['cuts']} shot {v['mean_shot']:.1f}/{v['median_shot']:.1f}s moving {v['pct_moving']:.0f}% drift {v['slow_drift_pct']:.0f}% moves {v['moves']} med {v['move_dur_median']:.2f}s in/out {v['zoom_in_moves']}/{v['zoom_out_moves']} zr90 {v['zoom_rate_p90']:.2f} pan90 {v['pan_p90']:.2f} rot95 {v['rot_p95']:.1f}deg/s peak {v['peak_pos_median']}")
