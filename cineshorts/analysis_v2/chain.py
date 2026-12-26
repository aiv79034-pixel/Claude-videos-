"""Chain the measured per-frame similarity transforms (camtrack.py) into camera states.
segments: [{"t0":..,"t1":..,"ta":..,"lon":..,"lat":..,"span":..,"roll":..}] — the state is known at time ta inside
the segment (default t0). Frames with < 60 inliers (cuts) are skipped. Output: dense track [{t, lon, lat, span, roll}]."""
import sys, json, math, numpy as np
cam, segs, out = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), sys.argv[3]
W, H = 480, 854; C = np.array([W / 2, H / 2, 1.0]); track = []
for sg in segs:
    T = np.eye(3); rows = []
    for r in cam:
        if r['t'] < sg['t0'] or r['t'] > sg['t1']: continue
        if 's' in r and r.get('inl', 0) >= 60:
            a = math.radians(r['rot']); T = np.array([[r['s'] * math.cos(a), -r['s'] * math.sin(a), r['tx']], [r['s'] * math.sin(a), r['s'] * math.cos(a), r['ty']], [0, 0, 1]]) @ T
        c0 = np.linalg.inv(T) @ C
        rows.append((r['t'], math.hypot(T[0, 0], T[1, 0]), math.degrees(math.atan2(T[1, 0], T[0, 0])), c0[0] - W / 2, c0[1] - H / 2))
    ta = sg.get('ta', sg['t0']); ra = min(rows, key=lambda x: abs(x[0] - ta))
    span0 = sg['span'] * ra[1]; roll0 = sg.get('roll', 0) + ra[2]
    def off(dx, dy, lat):
        kmpx = span0 / W; rr = math.radians(roll0)
        ex, ny = dx * math.cos(rr) + dy * math.sin(rr), -(-dx * math.sin(rr) + dy * math.cos(rr))
        return ex * kmpx / (111.32 * math.cos(math.radians(lat))), ny * kmpx / 111.32
    dlo, dla = off(ra[3], ra[4], sg['lat']); lon0, lat0 = sg['lon'] - dlo, sg['lat'] - dla
    for (t, sc, rot, dx, dy) in rows:
        a, b = off(dx, dy, lat0)
        track.append({'t': round(t, 3), 'lon': round(lon0 + a, 4), 'lat': round(lat0 + b, 4), 'span': round(span0 / sc, 1), 'roll': round(roll0 - rot, 2)})
json.dump(track, open(out, 'w'))
for k in track[::15]: print(k)
