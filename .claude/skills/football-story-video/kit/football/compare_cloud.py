"""Does this machine draw the same picture as the Mac?  python compare_cloud.py   (renders 5 frames, writes out/compare.jpg)
Shots run side by side when there is memory for it (one render needs 5-6 GB); JOBS=1 forces one at a time."""
import subprocess, sys, os, time, cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); os.chdir(H); T = {"siu": [42, 60], "sad": [60], "kick": [14], "run": [26]}; rows = {}; B = sys.argv[1:] or [sys.executable, "test.py", "--"]
try: ram = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30
except (ValueError, OSError): ram = 8
JOBS = int(os.environ.get("JOBS", max(1, min(4, os.cpu_count() // 2, int(ram // 6)))))
os.makedirs("out", exist_ok=True)
def one(s):
    fr = T[s]; t = time.time()
    with open(f"out/cmp_{s}.log", "w") as log: subprocess.run(B + [s, "720x1280", "12", ",".join(map(str, fr))], check=True, stdout=log, stderr=subprocess.STDOUT)
    dt = time.time() - t
    for f in fr:
        a, b = cv2.imread(f"reference_mac/{s}_{f:04d}.png").astype(float), cv2.imread(f"out/st_{s}_720/{f:04d}.png").astype(float); d = np.abs(a - b).mean(); e = np.abs(cv2.GaussianBlur(a, (0, 0), 4) - cv2.GaussianBlur(b, (0, 0), 4)).mean(); print(f"{s} {f}: mean difference {d:.2f}/255, without grain {e:.2f}/255, {dt / len(fr):.0f} s a frame including setup ({JOBS} side by side)", flush=True); rows[s, f] = np.hstack([a, b])
with ThreadPoolExecutor(JOBS) as ex: list(ex.map(one, T))
cv2.imwrite("out/compare.jpg", cv2.resize(np.hstack([rows[s, f] for s in T for f in T[s]]), None, fx=.3, fy=.3).astype(np.uint8))
