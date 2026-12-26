"""Geo-register reference frames: find our camera state {lon,lat,span,roll} that reproduces a reference frame.
Renders our map (project cinereg, static camera), matches ORB features ref<->render, corrects, iterates.
usage: python3 georeg.py ref.mp4 anchors.json out.json   anchors: [{"t":..,"lon":..,"lat":..,"span":..,"roll":..,"tilt":..}]"""
import sys, os, json, math, subprocess, numpy as np, cv2
GEO = '/home/user/Claude-videos-/geoshorts'
ref, anchors, out = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
W, H = 480, 854
ROTSIGN = float(os.environ.get('ROTSIGN', '1'))
TL = """export async function build(api) { const cam = api.camera([{ t: 0, lon: %f, lat: %f, span: %f, roll: %f, tilt: %f }]);
 const FILLS = %s;
 return { flat: true, duration: 1, camera: cam, sfx: [], update(t, st) { for (const [c, col] of FILLS) { try { st.fill(c, col, 0.92); } catch (e) {} } }, drawWorld() {}, drawHud() {} }; }"""
def render(s):
    open(f'{GEO}/projects/cinereg/timeline.js', 'w').write(TL % (s['lon'], s['lat'], s['span'], s.get('roll', 0), s.get('tilt', 0), json.dumps(s.get('fills', []))))
    subprocess.run(['node', 'engine/render.mjs', 'cinereg', '--w', str(W), '--h', str(H), '--stills', '0.5'], cwd=GEO, capture_output=True)
    return cv2.imread(f'{GEO}/build/cinekorea/stills/still_0.50.png', cv2.IMREAD_GRAYSCALE)
def frame(t):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', ref, '-frames:v', '1', '-vf', f'scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W)
mask = np.full((H, W), 255, np.uint8); mask[int(H * 0.66):int(H * 0.77)] = 0
sift = cv2.SIFT_create(4000); res = []
for a in anchors:
    s = dict(a); R = frame(a['t']); kr = sift.detectAndCompute(cv2.equalizeHist(R), mask)
    for it in range(4):
        G = render(s); kg = sift.detectAndCompute(cv2.equalizeHist(G), None)
        try:
            kn = cv2.BFMatcher(cv2.NORM_L2).knnMatch(kr[1], kg[1], k=2); m = [x for x, y in kn if x.distance < 0.75 * y.distance]
            p0 = np.float32([kr[0][x.queryIdx].pt for x in m]); p1 = np.float32([kg[0][x.trainIdx].pt for x in m])
            M, inl = cv2.estimateAffinePartial2D(p0, p1, method=cv2.RANSAC, ransacReprojThreshold=3.0)
        except Exception as e:
            print(a['t'], 'match failed', e); break
        if int(inl.sum()) < 15: print(a['t'], 'too few inliers', int(inl.sum())); break
        sc = math.hypot(M[0, 0], M[1, 0]); rot = math.degrees(math.atan2(M[1, 0], M[0, 0]))
        c = M @ np.array([W / 2, H / 2, 1.0])            # where the ref centre sits in our render
        dx, dy = c[0] - W / 2, c[1] - H / 2
        kmpx = s['span'] / W; rr = math.radians(s.get('roll', 0))
        ex, ny = dx * math.cos(rr) + dy * math.sin(rr), -(-dx * math.sin(rr) + dy * math.cos(rr))   # screen -> east/north
        s['lon'] += ex * kmpx / (111.32 * math.cos(math.radians(s['lat']))); s['lat'] += ny * kmpx / 111.32
        s['span'] *= sc; s['roll'] = s.get('roll', 0) + ROTSIGN * rot
        print(f"t={a['t']} it{it} inliers {int(inl.sum())} scale {sc:.3f} rot {rot:.2f} shift {dx:.1f},{dy:.1f} -> lon {s['lon']:.2f} lat {s['lat']:.2f} span {s['span']:.0f} roll {s['roll']:.2f}", flush=True)
        if abs(sc - 1) < 0.01 and abs(rot) < 0.3 and abs(dx) < 2 and abs(dy) < 2: break
    s['inliers'] = int(inl.sum()) if 'inl' in dir() else 0; res.append(s)
json.dump(res, open(out, 'w'), indent=1)
