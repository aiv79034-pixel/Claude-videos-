"""grade like the reference (deep blacks, warm highlights, soft vignette), join shots   python post_test.py <out.mp4> [width 720|1080] [shot,shot,...]"""
import cv2, numpy as np, glob, subprocess, sys
W = int(sys.argv[2]) if len(sys.argv) > 2 else 720; H = W * 16 // 9; K = W / 720; O = [(s, W) for s in (sys.argv[3].split(",") if len(sys.argv) > 3 else ("run", "kick", "siu", "sad"))]
y, x = np.mgrid[0:H, 0:W].astype(np.float32); r = np.hypot((x / W - .5) * 1.05, (y / H - .5) * .95) / .72; V = (1 - .42 * np.clip(r - .35, 0, 1) ** 1.6)[..., None]
def grade(im, sad=0.0):
    a = im.astype(np.float32) / 255; g = cv2.GaussianBlur(np.clip(a - .72, 0, 1), (0, 0), 14 * K) * .55; a = 1 - (1 - a) * (1 - g); a = a + .055 * np.sin((a - .5) * np.pi * 1.0) * (1 - np.abs(a - .5)); l = a @ np.array([.114, .587, .299], np.float32); l = l[..., None]
    sat = 1.04 - .22 * sad; a = l + (a - l) * sat; warm = np.array([.965, 1.0, 1.035], np.float32); cool = np.array([1.05, 1.0, .965], np.float32); a = a * (cool + (warm - cool) * np.clip(l * 1.5, 0, 1)); s = cv2.GaussianBlur(a, (0, 0), 1.1 * K); a = a + (a - s) * .35; return (np.clip(a * V, 0, 1) * 255).astype(np.uint8)
out = sys.argv[1]; p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE); k = 0
for s, w in O:
    f = sorted(glob.glob(f"out/fr_{s}_{w}/*.png"))
    for i, q in enumerate(f): p.stdin.write(grade(cv2.imread(q), min(1, i / 40) if s == "sad" else 0).tobytes()); k += 1
p.stdin.close(); p.wait(); print(k, "frames", k / 24, "s")
