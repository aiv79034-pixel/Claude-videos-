"""Gemini prop -> transparent PNG: erase the Gemini sparkle watermark (bottom-right), rembg (isnet), keep only the
largest connected component(s) (drops leftover specks), trim, max side 1024.
usage: /home/user/rembgenv/bin/python tools/clean_props.py src_dir out_dir"""
import sys, os, glob, numpy as np
from PIL import Image
from rembg import remove, new_session
from scipy import ndimage
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
S = new_session('isnet-general-use')
RECT = set(sys.argv[3].split(',')) if len(sys.argv) > 3 else set()
for f in sorted(glob.glob(os.path.join(src, '*.png'))):
    im = Image.open(f).convert('RGB'); a = np.array(im); h, w = a.shape[:2]
    bg = np.median(a[:40, :40].reshape(-1, 3), 0).astype(np.uint8)
    # Gemini sparkle watermark: pure-white 4-point star around (0.805, 0.805); erase only near-white pixels there
    y0, y1, x0, x1 = int(h * 0.76), int(h * 0.85), int(w * 0.76), int(w * 0.85)
    box = a[y0:y1, x0:x1].astype(int); m = box.min(2) > 246
    m = ndimage.binary_dilation(m, iterations=4)
    if os.path.basename(f) in RECT: m[:] = True   # star over a soft edge (wake): erase the whole box
    box[m] = bg; a[y0:y1, x0:x1] = box.astype(np.uint8)
    r = np.array(remove(Image.fromarray(a), session=S, post_process_mask=True))
    al = r[..., 3] > 30; lab, n = ndimage.label(al)
    if n > 1:
        sz = ndimage.sum(al, lab, range(1, n + 1)); keep = np.isin(lab, 1 + np.where(sz >= sz.max() * 0.08)[0])
        r[..., 3] = np.where(keep, r[..., 3], 0)
    ys, xs = np.where(r[..., 3] > 10); r = r[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    o = Image.fromarray(r); o.thumbnail((1024, 1024), Image.LANCZOS); o.save(os.path.join(out, os.path.basename(f)))
    print(os.path.basename(f), o.size)
