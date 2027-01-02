"""Fine scene segmentation + transition classification + per-frame camera motion export.

  python3 scripts/analyze_transitions.py references/REF01_maps.mp4 REF01 [--crop x,y,w,h]
Writes analysis/<tag>_scenes.json and analysis/<tag>_motion.npz (per-frame dx, dy, zoom, roll, sharpness, luma).
"""
import sys, os, json, math, subprocess, numpy as np, cv2

src, tag = sys.argv[1], sys.argv[2]
crop = [int(v) for v in sys.argv[sys.argv.index("--crop") + 1].split(",")] if "--crop" in sys.argv else None
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height,r_frame_rate", "-of", "json", src], capture_output=True, text=True).stdout)["streams"][0]
a_, b_ = pr["r_frame_rate"].split("/"); FPS = float(a_) / float(b_)
vf = ([f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]}"] if crop else []) + ["scale=320:-2"]
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", ",".join(vf), "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
w0, h0 = (crop[2], crop[3]) if crop else (pr["width"], pr["height"]); h = int(round(h0 * 320 / w0 / 2)) * 2
G = np.frombuffer(raw, np.uint8).reshape(-1, h, 320); N = len(G)
small = np.array([cv2.resize(g, (64, int(64 * h / 320))).astype(np.float32) / 255 for g in G])
luma = small.mean((1, 2)); sharp = np.array([cv2.Laplacian(g, cv2.CV_64F).var() for g in G])
d1 = np.r_[0, np.abs(np.diff(small, axis=0)).mean((1, 2))]
d3 = np.r_[np.zeros(3), np.abs(small[3:] - small[:-3]).mean((1, 2))]
# camera motion per frame
mot = np.zeros((N, 4)); mot[:, 2] = 1
for i in range(1, N):
    p0 = cv2.goodFeaturesToTrack(G[i - 1], 250, 0.01, 5)
    if p0 is None or len(p0) < 10: continue
    p1, st, _ = cv2.calcOpticalFlowPyrLK(G[i - 1], G[i], p0, None, winSize=(21, 21), maxLevel=3)
    ok = st.ravel() == 1
    if ok.sum() < 10: continue
    M, inl = cv2.estimateAffinePartial2D(p0[ok], p1[ok], method=cv2.RANSAC, ransacReprojThreshold=1.0)
    if M is None or inl.mean() < 0.4: continue
    s = math.hypot(M[0, 0], M[1, 0]); mot[i] = [M[0, 2], M[1, 2], s, math.degrees(math.atan2(M[1, 0], M[0, 0]))]
np.savez(os.path.join(ROOT, "analysis", f"{tag}_motion.npz"), dx=mot[:, 0], dy=mot[:, 1], zoom=mot[:, 2], roll=mot[:, 3], sharp=sharp, luma=luma, d1=d1, d3=d3, fps=FPS)
# boundaries: local maxima of d3 well above the running median
base = np.array([np.median(d3[max(0, i - 45):i + 45]) for i in range(N)])
cand = [i for i in range(4, N - 4) if d3[i] > max(0.045, base[i] * 3.2) and d3[i] == d3[i - 4:i + 5].max()]
bounds = []
for c in cand:
    if not bounds or c - bounds[-1] > 8: bounds.append(c)
def classify(i):
    w = slice(max(0, i - 8), min(N, i + 8))
    sh = sharp[w]; ref = np.median(np.r_[sharp[max(0, i - 30):max(1, i - 10)], sharp[min(N - 1, i + 10):min(N, i + 30)]]) + 1e-6
    zm = np.abs(np.log(mot[w, 2])).max(); mv = np.hypot(mot[w, 0], mot[w, 1]).max()
    if luma[w].min() < 0.035 and luma[w].min() < 0.5 * min(luma[max(0, i - 15)], luma[min(N - 1, i + 15)]): return "dip-to-black"
    if d1[i] > 0.75 * d3[i] and d1[max(0, i - 1)] < 0.3 * d1[i]: kind = "hard cut"
    else: kind = "soft (dissolve/morph)"
    if sh.min() < 0.35 * ref: kind += " + blur"
    if zm > 0.04: kind += " + zoom-through"
    elif mv > 12: kind += " + whip/fast move"
    if luma[w].max() > max(luma[max(0, i - 15)], luma[min(N - 1, i + 15)]) + 0.12: kind += " + flash"
    return kind
scenes = []
edges = [0] + bounds + [N]
for k in range(len(edges) - 1):
    a, b = edges[k], edges[k + 1]
    m = mot[a + 1:b]
    z = float(np.prod(m[:, 2])) if len(m) else 1.0
    spd = np.hypot(m[:, 0], m[:, 1]) + np.abs(np.log(np.maximum(m[:, 2], 1e-6))) * 160 if len(m) else np.zeros(1)
    scenes.append(dict(scene=k + 1, start=round(a / FPS, 2), end=round(b / FPS, 2), dur=round((b - a) / FPS, 2),
                       zoom=round(z, 3), pan_x=round(float(m[:, 0].sum() / 320), 3) if len(m) else 0, pan_y=round(float(m[:, 1].sum() / h), 3) if len(m) else 0,
                       roll=round(float(m[:, 3].sum()), 2) if len(m) else 0, mean_speed=round(float(spd.mean()), 2), peak_speed=round(float(spd.max()), 2),
                       transition_out=classify(b) if b < N else "end"))
json.dump(dict(tag=tag, fps=FPS, frames=N, n_scenes=len(scenes), scenes=scenes), open(os.path.join(ROOT, "analysis", f"{tag}_scenes.json"), "w"), indent=1)
print(tag, len(scenes), "scenes; median", np.median([s["dur"] for s in scenes]), "s")
for s in scenes: print(f"{s['scene']:2d} {s['start']:6.2f}-{s['end']:6.2f} ({s['dur']:5.2f}) zoom {s['zoom']:.2f} pan {s['pan_x']:+.2f},{s['pan_y']:+.2f} roll {s['roll']:+.1f} spd {s['mean_speed']:.1f}/{s['peak_speed']:.1f} -> {s['transition_out']}")
