"""Prepare creator-generated images for compositing (run in the ML venv: torch + spandrel + opencv).

  python src/tools/prepare_assets.py [IDS...]

For each assets/generated/original/<ID>_*.{png,jpg}:
  1. Default: the original is converted to PNG at its native size (creator decision: no upscaling).
     With --esrgan: AI upscale x2 with Real-ESRGAN (tiled, CPU).
     Chroma-key plates (green/magenta) are upscaled too; keying happens later on the upscaled image.
  2. With --esrgan, A016 (dream bedroom) is registered to the real footage frame (ORB features + RANSAC homography) and written
     at 3840x2160 so the reality split lines up with Mixkit 3111.
Writes assets/generated/processed/<ID>.png (8-bit sRGB). Originals are never modified.
"""
import sys, os, glob, time, numpy as np, cv2, torch
from spandrel import ModelLoader
from huggingface_hub import hf_hub_download

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "assets", "generated", "original"); OUT = os.path.join(ROOT, "assets", "generated", "processed")
os.makedirs(OUT, exist_ok=True); torch.set_num_threads(os.cpu_count())
model = None


def upscale(bgr, tile=384, pad=16):
    global model
    if model is None:
        model = ModelLoader().load_from_file(hf_hub_download("ai-forever/Real-ESRGAN", "RealESRGAN_x2.pth")).eval()
    s = model.scale; h, w = bgr.shape[:2]
    x = torch.from_numpy(bgr[..., ::-1].astype(np.float32) / 255).permute(2, 0, 1)[None]
    out = torch.zeros(1, 3, h * s, w * s)
    for y0 in range(0, h, tile):
        for x0 in range(0, w, tile):
            ya, yb, xa, xb = max(0, y0 - pad), min(h, y0 + tile + pad), max(0, x0 - pad), min(w, x0 + tile + pad)
            with torch.no_grad(): o = model(x[:, :, ya:yb, xa:xb])
            oy, ox = (y0 - ya) * s, (x0 - xa) * s
            th, tw = (min(h, y0 + tile) - y0) * s, (min(w, x0 + tile) - x0) * s
            out[:, :, y0 * s:y0 * s + th, x0 * s:x0 * s + tw] = o[:, :, oy:oy + th, ox:ox + tw]
    o = (out[0].permute(1, 2, 0).clamp(0, 1).numpy() * 255 + 0.5).astype(np.uint8)[..., ::-1]
    # blend back 15% of a Lanczos upscale: keeps natural grain, avoids the 'painted' ESRGAN look
    lz = cv2.resize(bgr, (w * s, h * s), interpolation=cv2.INTER_LANCZOS4)
    return cv2.addWeighted(o, 0.85, lz, 0.15, 0)


def register_to_footage(img, ref_path):
    ref = cv2.imread(ref_path); rh, rw = ref.shape[:2]
    a = cv2.resize(img, (rw, int(img.shape[0] * rw / img.shape[1])))
    orb = cv2.ORB_create(8000)
    ga, gr = [cv2.cvtColor(cv2.resize(z, (1920, int(z.shape[0] * 1920 / z.shape[1]))), cv2.COLOR_BGR2GRAY) for z in (a, ref)]
    ka, da = orb.detectAndCompute(ga, None); kr, dr = orb.detectAndCompute(gr, None)
    m = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(da, dr), key=lambda q: q.distance)[:1500]
    pa = np.float32([ka[q.queryIdx].pt for q in m]) * (rw / 1920); pr = np.float32([kr[q.trainIdx].pt for q in m]) * (rw / 1920)
    Hm, inl = cv2.findHomography(pa, pr, cv2.RANSAC, 6.0)
    print(f"  registration: {int(inl.sum())}/{len(m)} inliers")
    if inl is None or inl.sum() < 80:  # too few matches to trust: the generator kept the framing, so a resize aligns
        print("  -> weak match, using direct resize"); return cv2.resize(img, (rw, rh), interpolation=cv2.INTER_CUBIC)
    return cv2.warpPerspective(a, Hm, (rw, rh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


ESRGAN = "--esrgan" in sys.argv  # creator decision: NO upscaling by default; originals are used at native size
ids = [a for a in sys.argv[1:] if not a.startswith("--")] or sorted({os.path.basename(p).split("_")[0] for p in glob.glob(os.path.join(SRC, "A*_*.*"))})
for aid in ids:
    cands = [p for p in glob.glob(os.path.join(SRC, f"{aid}_*")) if "_alt" not in p]
    if not cands: print("missing", aid); continue
    t = time.time(); im = cv2.imread(cands[0])
    up = upscale(im) if ESRGAN else im
    if aid == "A016" and ESRGAN:
        up = register_to_footage(up, os.path.join(ROOT, "assets", "generated", "references", "REF_A016_bedroom_from_footage.jpg"))
    cv2.imwrite(os.path.join(OUT, f"{aid}.png"), up)
    print(aid, im.shape[1::-1], "->", up.shape[1::-1], f"{time.time() - t:.0f}s", flush=True)
