"""After a bake: remove blue specks (shadows taken for water) from city close-ups. Keeps <name>.orig.jpg and is safe to run again.
usage: python3 tools/clean_city_tex.py <project> <region> [<region> ...]      tinyeats: manhattan nyc monaco riviera"""
import os, shutil, sys, numpy as np
from PIL import Image
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
for n in sys.argv[2:]:
    f = f'build/{sys.argv[1]}/tex/{n}.jpg'; o = f[:-4] + '.orig.jpg'
    if not os.path.exists(o): shutil.copy(f, o)
    a = np.asarray(Image.open(o).convert('RGB')).astype(np.float32)
    m = (a[..., 2] > a[..., 0] + 14) & (a[..., 2] > a[..., 1] - 14); core = ndimage.binary_opening(m, iterations=5); lab, k = ndimage.label(core)
    sz = ndimage.sum(core, lab, range(1, k + 1)) if k else []; big = np.isin(lab, [i + 1 for i, s in enumerate(sz) if s > a.shape[0] * a.shape[1] * 0.0012])
    keep = ndimage.binary_dilation(big, iterations=9); spk = (~keep) & (a[..., 2] > a[..., 0] - 4); L = a @ np.array([.299, .587, .114], np.float32)
    w = ndimage.gaussian_filter(spk.astype(np.float32), 1.2)[..., None]; b = a * (1 - w) + np.stack([L * 1.03, L, L * .86], -1) * w
    land = ndimage.gaussian_filter((~keep).astype(np.float32), 3)[..., None]; b = b * (1 - land * .35) + (b * .82 + np.array([38, 36, 28])) * land * .35
    Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).save(f, quality=94); print(n, 'cleaned')
