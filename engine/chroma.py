"""Green-screen doll sheet -> one transparent PNG per doll.
   python -m engine.chroma sheet.png name1 name2 ...   (dolls ordered top-to-bottom, left-to-right)"""
import sys, os
import numpy as np
from PIL import Image
from scipy import ndimage


def key(a):
    rgb = a[..., :3].astype(np.float32)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    gness = g - np.maximum(r, b)              # how "green-screen" a pixel is
    alpha = np.clip(1 - (gness - 40) / 90, 0, 1)   # >130 fully bg, <40 fully fg
    # despill: clamp green to max(r,b) on semi/edge pixels
    spill = g > np.maximum(r, b)
    g2 = np.where(spill & (alpha < 0.999), np.maximum(r, b), g)
    rgb[..., 1] = g2
    return rgb, alpha


def split(sheet, names, outdir='assets/dolls'):
    outdir = os.environ.get('CHROMA_OUT', outdir)
    a = np.asarray(Image.open(sheet).convert('RGB'))
    rgb, alpha = key(a)
    fg = alpha > 0.5
    fg = ndimage.binary_fill_holes(ndimage.binary_closing(fg, iterations=2))
    lab, n = ndimage.label(fg)
    sizes = ndimage.sum(fg, lab, range(1, n + 1))
    big = [i + 1 for i, s in enumerate(sizes) if s > 0.05 * sizes.max()]
    # attach small detached bits (flags, antennas, propeller discs) to the nearest big object
    cents = {i: np.array(ndimage.center_of_mass(fg, lab, i)) for i in big}
    for i in range(1, n + 1):
        if i in big or sizes[i - 1] < 30:
            continue
        ci = np.array(ndimage.center_of_mass(fg, lab, i))
        j = min(big, key=lambda b: np.linalg.norm(cents[b] - ci))
        lab[lab == i] = j
    objs = ndimage.find_objects(lab)
    boxes = sorted([(objs[i - 1], i) for i in big], key=lambda o: (round(o[0][0].start / (a.shape[0] / 4)), o[0][1].start))
    outs = []
    for (sl, i), name in zip(boxes, names):
        ys, xs = sl
        m = ndimage.binary_dilation(lab == i, iterations=3)
        al = (alpha * m)[ys.start - 4 if ys.start >= 4 else 0: ys.stop + 4, max(0, xs.start - 4): xs.stop + 4]
        c = rgb[ys.start - 4 if ys.start >= 4 else 0: ys.stop + 4, max(0, xs.start - 4): xs.stop + 4]
        # fully opaque interior (green-ish details inside like olive jacket stay solid)
        inner = ndimage.binary_erosion(ndimage.binary_fill_holes(al > 0.5), iterations=3)
        al = np.where(inner, 1.0, al)
        img = np.dstack([c, al * 255]).clip(0, 255).astype(np.uint8)
        p = os.path.join(outdir, name + '.png')
        Image.fromarray(img).save(p)
        j = os.path.splitext(p)[0] + '.json'
        if os.path.exists(j):
            os.remove(j)
        outs.append(p)
        print(name, img.shape)
    return outs


if __name__ == '__main__':
    split(sys.argv[1], sys.argv[2:])
