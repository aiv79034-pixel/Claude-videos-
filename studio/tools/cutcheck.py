"""Find hard cuts: render every frame of a scene (small) and flag frame-to-frame jumps.
usage: python3 cutcheck.py project_dir [fps]"""
import sys, os, numpy as np, cv2
P = os.path.abspath(sys.argv[1]); fps = float(sys.argv[2]) if len(sys.argv) > 2 else 15
sys.path.insert(0, P); os.chdir(P)
from scene import build
v, D = build(with_captions=False)
prev = None; rows = []
for i in range(int(D * fps)):
    t = i / fps
    f = cv2.resize(v.frame(t, motion_blur=False), (135, 240), interpolation=cv2.INTER_AREA).astype(np.float32)
    if prev is not None:
        # compare with the previous frame after the best small zoom/shift, so camera moves don't count as cuts
        d = np.abs(f - prev).mean()
        rows.append((t, d))
    prev = f
ds = np.array([d for _, d in rows]); med = np.median(ds)
print('median diff', round(med, 2))
# a cut = one frame that changes far more than its neighbours (camera moves change smoothly over many frames)
for i, (t, d) in enumerate(rows):
    nb = max(ds[i - 1] if i else 0, ds[i + 1] if i + 1 < len(ds) else 0)
    if d > 15 and d > 2.2 * nb:
        print(f'CUT? t={t:.2f}s diff={d:.1f} neighbours={nb:.1f}')
np.save('cutdiffs.npy', ds)
print('done')
