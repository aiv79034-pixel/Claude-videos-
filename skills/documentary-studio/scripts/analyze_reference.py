"""Reference analysis: shots, camera motion, layer motion, easing, look, audio.

  python3 scripts/analyze_reference.py references/REF01_maps.mp4 REF01 [--crop x,y,w,h]

Outputs analysis/<tag>_analysis.json, analysis/shots/<tag>_shotNN.jpg (first|mid|last of every shot),
analysis/<tag>_motion.png (camera speed/zoom/rotation over time), analysis/<tag>_words.json.
Camera motion = similarity transform (dx, dy, scale, rotation) fitted with RANSAC to tracked features between
consecutive frames; 'layer motion' = share/size of residual flow of features that do NOT follow the camera.
"""
import sys, os, json, math, subprocess, numpy as np, cv2

src, tag = sys.argv[1], sys.argv[2]
crop = None
if "--crop" in sys.argv: crop = [int(v) for v in sys.argv[sys.argv.index("--crop") + 1].split(",")]
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "analysis"); os.makedirs(os.path.join(OUT, "shots"), exist_ok=True)

pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height,r_frame_rate",
                                "-of", "json", src], capture_output=True, text=True).stdout)["streams"][0]
n_, d_ = pr["r_frame_rate"].split("/"); FPS = float(n_) / float(d_)
vf = []
if crop: vf.append(f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]}")
AW = 480
vf.append(f"scale={AW}:-2")
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", ",".join(vf), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
w0, h0 = (crop[2], crop[3]) if crop else (pr["width"], pr["height"])
AH = int(round(h0 * AW / w0 / 2)) * 2
F = np.frombuffer(raw, np.uint8).reshape(-1, AH, AW, 3)
N = len(F); print(tag, N, "frames", FPS, "fps", AW, "x", AH)

# ---------------------------------------------------------------- shot boundaries
def hist(f):
    h = cv2.calcHist([cv2.cvtColor(f, cv2.COLOR_BGR2HSV)], [0, 1, 2], None, [16, 8, 8], [0, 180, 0, 256, 0, 256])
    return cv2.normalize(h, h).flatten()
H = [hist(f) for f in F]
hd = np.array([0] + [cv2.compareHist(H[i - 1], H[i], cv2.HISTCMP_BHATTACHARYYA) for i in range(1, N)])
md = np.array([0] + [np.abs(F[i].astype(np.int16) - F[i - 1]).mean() / 255 for i in range(1, N)])
score = hd * 0.6 + md * 1.5
thr = max(0.28, np.median(score) + 6 * np.std(score[score < np.percentile(score, 90)]))
cuts = [0]
for i in range(1, N):
    if score[i] > thr and i - cuts[-1] >= 4 and score[i] >= score[max(0, i - 2):i + 3].max(): cuts.append(i)
# gradual transitions: sustained medium change over 6+ frames between two different looks
grad = []
for i in range(6, N - 6):
    if cv2.compareHist(H[i - 6], H[i + 6], cv2.HISTCMP_BHATTACHARYYA) > 0.45 and max(score[i - 6:i + 7]) < thr and all(abs(i - c) > 10 for c in cuts):
        if not grad or i - grad[-1] > 12: grad.append(i)
bounds = sorted(set(cuts))
shots = [(bounds[k], (bounds[k + 1] if k + 1 < len(bounds) else N) - 1) for k in range(len(bounds))]

# ---------------------------------------------------------------- camera motion per frame
G = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in F]
motion = []
for i in range(1, N):
    if i in bounds: motion.append(None); continue
    p0 = cv2.goodFeaturesToTrack(G[i - 1], 300, 0.01, 6)
    if p0 is None or len(p0) < 12: motion.append(dict(dx=0, dy=0, s=1, r=0, inl=0, layer=0, n=0)); continue
    p1, st, _ = cv2.calcOpticalFlowPyrLK(G[i - 1], G[i], p0, None, winSize=(21, 21), maxLevel=3)
    ok = st.flatten() == 1; a, b = p0[ok].reshape(-1, 2), p1[ok].reshape(-1, 2)
    if len(a) < 10: motion.append(dict(dx=0, dy=0, s=1, r=0, inl=0, layer=0, n=len(a))); continue
    M, inl = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=1.0)
    if M is None: motion.append(dict(dx=0, dy=0, s=1, r=0, inl=0, layer=0, n=len(a))); continue
    s = math.hypot(M[0, 0], M[1, 0]); r = math.degrees(math.atan2(M[1, 0], M[0, 0]))
    inl = inl.flatten().astype(bool); res = np.linalg.norm(b - (a @ M[:, :2].T + M[:, 2]), axis=1)
    layer = float(np.mean(res[~inl])) if (~inl).sum() > 5 else 0.0
    motion.append(dict(dx=float(M[0, 2] - (1 - s) * 0), dy=float(M[1, 2]), s=float(s), r=float(r), inl=float(inl.mean()),
                       layer=layer, layer_share=float((~inl).mean()), n=int(len(a))))

def sharp(g): return float(cv2.Laplacian(g, cv2.CV_64F).var())

# ---------------------------------------------------------------- per-shot summary
def ease_class(speed):
    if len(speed) < 6 or speed.max() < 0.15: return "static"
    v = speed / (speed.max() + 1e-9); n = len(v); t = np.linspace(0, 1, n)
    peak = t[np.argmax(np.convolve(v, np.ones(3) / 3, "same"))]
    start, end = v[: max(1, n // 6)].mean(), v[-max(1, n // 6):].mean()
    if start < 0.35 and end < 0.35: return f"ease-in-out (peak at {peak:.0%})"
    if start < 0.35: return "ease-in (accelerating)"
    if end < 0.35: return "ease-out (decelerating)"
    return "constant/linear"

def palette(f, k=5):
    z = cv2.resize(f, (96, int(96 * f.shape[0] / f.shape[1]))).reshape(-1, 3).astype(np.float32)
    _, lab, cen = cv2.kmeans(z, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0), 3, cv2.KMEANS_PP_CENTERS)
    cnt = np.bincount(lab.flatten(), minlength=k); o = np.argsort(-cnt)
    return ["#%02x%02x%02x" % tuple(int(c) for c in cen[i][::-1]) for i in o], [round(float(cnt[i] / cnt.sum()), 2) for i in o]

S = []
for si, (a, b) in enumerate(shots):
    ms = [m for m in motion[a:b] if m]  # motion of frames a+1..b
    dx = np.array([m["dx"] for m in ms]) if ms else np.zeros(1); dy = np.array([m["dy"] for m in ms]) if ms else np.zeros(1)
    sc = np.array([m["s"] for m in ms]) if ms else np.ones(1); rt = np.array([m["r"] for m in ms]) if ms else np.zeros(1)
    spd = np.hypot(dx, dy) + np.abs(np.log(sc)) * AW * 0.5
    zoom_total = float(np.prod(sc)); pan = (float(dx.sum() / AW), float(dy.sum() / AH)); rot = float(rt.sum())
    lay = np.array([m["layer"] for m in ms]) if ms else np.zeros(1); lsh = np.array([m.get("layer_share", 0) for m in ms]) if ms else np.zeros(1)
    mid = (a + b) // 2; f = F[mid]; hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    pal, share = palette(f)
    # grain: high-frequency residual on a flat-ish region proxy
    g = G[mid].astype(np.float32); hf = g - cv2.GaussianBlur(g, (0, 0), 1.2)
    desc = []
    if abs(math.log(zoom_total)) > 0.04: desc.append(("push-in" if zoom_total > 1 else "pull-out") + f" x{zoom_total:.2f}")
    if abs(pan[0]) > 0.04: desc.append(f"pan/track {'right' if pan[0] < 0 else 'left'} {abs(pan[0]):.0%} of width")
    if abs(pan[1]) > 0.04: desc.append(f"tilt/crane {'down' if pan[1] < 0 else 'up'} {abs(pan[1]):.0%} of height")
    if abs(rot) > 1.0: desc.append(f"roll {rot:+.1f} deg")
    if not desc: desc.append("locked-off / micro drift")
    S.append(dict(id=si + 1, start=round(a / FPS, 3), end=round((b + 1) / FPS, 3), dur=round((b - a + 1) / FPS, 3), frames=b - a + 1,
                  camera=", ".join(desc), easing=ease_class(spd), zoom_total=round(zoom_total, 3), pan_frac=[round(pan[0], 3), round(pan[1], 3)],
                  roll_deg=round(rot, 2), peak_speed_px_per_frame_480w=round(float(spd.max()), 2),
                  layer_motion=round(float(np.median(lay)), 2), layer_share=round(float(np.median(lsh)), 2),
                  luma=round(float(G[mid].mean() / 255), 3), sat=round(float(hsv[..., 1].mean() / 255), 3),
                  contrast=round(float(G[mid].std() / 255), 3), sharpness=round(sharp(G[mid]), 1), grain_hf=round(float(hf.std()), 2),
                  palette=pal, palette_share=share))
    trio = [F[a], F[mid], F[b]]
    cv2.imwrite(os.path.join(OUT, "shots", f"{tag}_shot{si + 1:02d}.jpg"), np.hstack([cv2.resize(x, (240, int(240 * AH / AW))) for x in trio]))

# motion plot
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
t = np.arange(1, N) / FPS
fig, ax = plt.subplots(4, 1, figsize=(14, 9), sharex=True)
ax[0].plot(t, [m["dx"] if m else np.nan for m in motion], lw=.8, label="dx"); ax[0].plot(t, [m["dy"] if m else np.nan for m in motion], lw=.8, label="dy"); ax[0].legend(); ax[0].set_ylabel("px/frame")
ax[1].plot(t, [math.log(m["s"]) * 100 if m else np.nan for m in motion], lw=.8, c="g"); ax[1].set_ylabel("zoom %/frame")
ax[2].plot(t, [m["r"] if m else np.nan for m in motion], lw=.8, c="r"); ax[2].set_ylabel("roll deg/frame")
ax[3].plot(np.arange(N) / FPS, score, lw=.6, c="k"); ax[3].axhline(thr, c="r", lw=.5); ax[3].set_ylabel("cut score")
for c in bounds: [x.axvline(c / FPS, c="orange", lw=.4) for x in ax]
plt.tight_layout(); plt.savefig(os.path.join(OUT, f"{tag}_motion.png"), dpi=80)

# ---------------------------------------------------------------- audio
a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
hop = 160; frames = len(a) // hop
rms = np.array([np.sqrt(np.mean(a[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(frames)])
db = 20 * np.log10(rms + 1e-9)
spec = np.abs(np.fft.rfft(a[: frames * hop].reshape(frames, hop) * np.hanning(hop), axis=1))
flux = np.r_[0, np.maximum(0, np.diff(spec, axis=0)).sum(1)]
on = [i for i in range(2, frames - 2) if flux[i] > np.percentile(flux, 98.5) and flux[i] == flux[i - 2:i + 3].max()]
from scipy.signal import butter, sosfilt
sub = sosfilt(butter(4, 90, "low", fs=16000, output="sos"), a)
subr = np.array([np.sqrt(np.mean(sub[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(frames)])
impacts = [i for i in range(5, frames - 5) if subr[i] > np.percentile(subr, 99) and subr[i] == subr[i - 5:i + 6].max()]
words = []
try:
    from faster_whisper import WhisperModel
    m = WhisperModel("small.en", device="cpu", compute_type="int8")
    for sgm in m.transcribe(a, language="en", word_timestamps=True, beam_size=5)[0]:
        for w in sgm.words: words.append(dict(w=w.word.strip(), s=round(w.start, 2), e=round(w.end, 2)))
except Exception as e:
    print("ASR failed", e)
speech = np.zeros(frames, bool)
for w in words: speech[int(w["s"] * 100):int(w["e"] * 100)] = True
gaps_db = float(np.median(db[~speech])) if (~speech).any() else None
speech_db = float(np.median(db[speech])) if speech.any() else None
json.dump(words, open(os.path.join(OUT, f"{tag}_words.json"), "w"), indent=0)

res = dict(tag=tag, file=os.path.basename(src), fps=FPS, frames=N, analysed_size=[AW, AH], crop=crop, cut_threshold=round(float(thr), 3),
           n_shots=len(S), avg_shot=round(float(np.mean([s["dur"] for s in S])), 2), median_shot=round(float(np.median([s["dur"] for s in S])), 2),
           gradual_transition_frames=[round(g / FPS, 2) for g in grad], shots=S,
           audio=dict(onsets_s=[round(i / 100, 2) for i in on], sub_bass_impacts_s=[round(i / 100, 2) for i in impacts],
                      speech_median_db=speech_db, gaps_median_db=gaps_db, bed_vs_speech_db=(round(gaps_db - speech_db, 1) if gaps_db and speech_db else None),
                      words=len(words), wpm=round(len(words) / (len(a) / 16000) * 60, 1)),
           transcript=" ".join(w["w"] for w in words))
json.dump(res, open(os.path.join(OUT, f"{tag}_analysis.json"), "w"), indent=1)
print(json.dumps({k: res[k] for k in ("n_shots", "avg_shot", "median_shot")}), "| audio", res["audio"]["bed_vs_speech_db"], "dB bed vs speech,", res["audio"]["wpm"], "wpm")
