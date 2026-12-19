"""Monocular depth maps for 2.5D parallax (Depth Anything V2, Apache-2.0 'Small' or 'Base' weights from Hugging Face).
Run in the ML venv (torch + transformers):  python src/tools/depth.py <image> [<image> ...]  [--model base]
Writes <image_stem>.depth.png (16-bit, 1 = near, 0 = far) into cache/depth/. Large images are processed at
long side 1036 px with test-time flip averaging, then upsampled with an edge-aware (guided) filter."""
import sys, os, numpy as np, cv2, torch
from transformers import AutoImageProcessor, AutoModelForDepthEstimation
args = [a for a in sys.argv[1:] if not a.startswith("--") and a not in ("base", "small")]
name = "depth-anything/Depth-Anything-V2-Base-hf" if "--model" in sys.argv and "base" in sys.argv else "depth-anything/Depth-Anything-V2-Small-hf"
torch.set_num_threads(os.cpu_count())
proc = AutoImageProcessor.from_pretrained(name); model = AutoModelForDepthEstimation.from_pretrained(name).eval()
root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
os.makedirs(os.path.join(root, "cache", "depth"), exist_ok=True)

def infer(rgb):
    h, w = rgb.shape[:2]; s = 1036 / max(h, w)
    small = cv2.resize(rgb, (int(w * s) // 14 * 14, int(h * s) // 14 * 14), interpolation=cv2.INTER_AREA)
    outs = []
    for flip in (False, True):
        x = small[:, ::-1] if flip else small
        inp = proc(images=x, return_tensors="pt", do_resize=False)
        with torch.no_grad(): d = model(**inp).predicted_depth[0].numpy()
        d = cv2.resize(d, (small.shape[1], small.shape[0]))
        outs.append(d[:, ::-1] if flip else d)
    d = np.mean(outs, 0)
    d = (d - d.min()) / (d.max() - d.min() + 1e-6)
    d = cv2.resize(d.astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    try:
        guide = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
        d = cv2.ximgproc.guidedFilter(guide, d, 8, 1e-4)
    except Exception:
        pass
    return np.clip(d, 0, 1)

for p in args:
    rgb = cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB)
    d = infer(rgb)
    out = os.path.join(root, "cache", "depth", os.path.basename(p).rsplit(".", 1)[0] + ".depth.png")
    cv2.imwrite(out, (d * 65535).astype(np.uint16)); print(out, d.shape)
