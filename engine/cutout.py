"""Cut a ChatGPT doll out of a dark (or white) background with a glow halo -> transparent PNG.
   python -m engine.cutout assets/dolls/raw/x.png assets/dolls/x.png"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage


def disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def smooth_silhouette(m, w):
    """Peg dolls are one solid span per row: fill each row between its outermost pixels, then smooth
    the left/right edges over rows (removes notches/bumps from dark clothes vs dark glow) and square up
    the bottom so the base is a clean flat curve."""
    h = m.shape[0]
    rows = np.nonzero(m.any(1))[0]
    y0, y1 = rows.min(), rows.max()
    L = np.full(h, np.nan)
    R = np.full(h, np.nan)
    for y in range(y0, y1 + 1):
        xs = np.nonzero(m[y])[0]
        if len(xs):
            L[y], R[y] = xs.min(), xs.max()
    ys = np.arange(h)
    ok = ~np.isnan(L)
    L = np.interp(ys, ys[ok], L[ok])
    R = np.interp(ys, ys[ok], R[ok])
    k = max(5, int(w / 1024 * 121)) | 1
    Lm = ndimage.median_filter(L, k, mode='nearest')
    Rm = ndimage.median_filter(R, k, mode='nearest')
    # only pull edges in where they stick out (bumps) or fill where they dip (notches) -> use median,
    # but keep sharp real features in the head/hat zone (top 45%) less filtered
    top = y0 + int((y1 - y0) * 0.45)
    Lf, Rf = L.copy(), R.copy()
    Lf[top:] = Lm[top:]
    Rf[top:] = Rm[top:]
    k2 = max(3, int(w / 1024 * 9)) | 1
    Lf[:top] = ndimage.median_filter(L, k2, mode='nearest')[:top]
    Rf[:top] = ndimage.median_filter(R, k2, mode='nearest')[:top]
    Lf = ndimage.gaussian_filter1d(Lf, 2)
    Rf = ndimage.gaussian_filter1d(Rf, 2)
    # bottom: body is widest near the base; force the last 8% of rows to stay at least as wide as 10% up
    base = y1 - int((y1 - y0) * 0.10)
    Lf[base:y1 + 1] = np.minimum(Lf[base:y1 + 1], Lf[base])
    Rf[base:y1 + 1] = np.maximum(Rf[base:y1 + 1], Rf[base])
    out = np.zeros_like(m)
    X = np.arange(m.shape[1])[None, :]
    span = (X >= Lf[:, None]) & (X <= Rf[:, None])
    span[:y0] = False
    span[y1 + 1:] = False
    # rounded bottom corners
    rr = int((Rf[y1] - Lf[y1]) * 0.10)
    for i in range(rr):
        y = y1 - i
        d = rr - np.sqrt(max(0, rr * rr - (rr - i) ** 2))
        span[y, :int(Lf[y] + d)] = False
        span[y, int(Rf[y] - d) + 1:] = False
    return span


def cutout(src, dst, thr=None, rim=None):
    im = Image.open(src).convert('RGB')
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    lum = a.mean(-1)
    corner = np.median(np.concatenate([lum[:20, :20].ravel(), lum[:20, -20:].ravel(), lum[-20:, :20].ravel(), lum[-20:, -20:].ravel()]))
    dark_bg = corner < 128
    if dark_bg:
        thr = thr or 54
        inside = (lum > thr) | ((a[..., 2] - a[..., 0] > 10) & (lum > 34))
    else:
        thr = thr or 32
        inside = np.abs(lum - corner) > thr
    s = max(1, round(w / 1024 * 6))
    inside = ndimage.binary_closing(inside, disk(s))
    inside = ndimage.binary_fill_holes(inside)
    lab, n = ndimage.label(inside)
    sizes = ndimage.sum(inside, lab, range(1, n + 1))
    keep = [i + 1 for i, v in enumerate(sizes) if v > 0.02 * sizes.max()]
    inside = np.isin(lab, keep)
    inside = ndimage.binary_opening(inside, disk(s))
    inside = smooth_silhouette(inside, w)
    rim = rim or max(2, round(w / 1024 * 9))
    sil = ndimage.binary_fill_holes(ndimage.binary_dilation(inside, disk(rim)))
    inside = ndimage.binary_fill_holes(inside) | (sil & ~ndimage.binary_erosion(sil, disk(rim)) == 0) & sil
    alpha = ndimage.gaussian_filter(sil.astype(np.float32), 0.9)
    rgb = a.copy()
    # paint the rim as a clean ink outline (the dark band around the art)
    band = sil & ~inside
    rgb[band] = [28, 22, 19]
    out = np.dstack([rgb, alpha * 255]).clip(0, 255).astype(np.uint8)
    ys, xs = np.nonzero(sil)
    out = out[max(0, ys.min() - 4):ys.max() + 5, max(0, xs.min() - 4):xs.max() + 5]
    Image.fromarray(out).save(dst)
    return dst


if __name__ == '__main__':
    cutout(sys.argv[1], sys.argv[2])


def reshape_body(path, out=None, flare=1.30, power=1.25, corner=0.07, ink=(29, 26, 24)):
    """Redraw the lower body of a cut-out doll as a clean pawn/bell shape (like the references):
    every row below the chin is resampled so its span follows a smooth bell profile, then a fresh
    ink outline and a soft right-side shade are drawn on top."""
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.open(path).convert('RGBA')
    a0 = np.asarray(im).astype(np.float32)
    px = int(a0.shape[1] * 0.18)
    a = np.zeros((a0.shape[0] + 6, a0.shape[1] + 2 * px, 4), np.float32)
    a[:a0.shape[0], px:px + a0.shape[1]] = a0
    h, w = a.shape[:2]
    al = a[..., 3] > 128
    rows = np.nonzero(al.any(1))[0]
    y0, y1 = rows.min(), rows.max()
    L = np.array([np.nonzero(al[y])[0].min() if al[y].any() else 0 for y in range(h)], np.float32)
    R = np.array([np.nonzero(al[y])[0].max() if al[y].any() else 0 for y in range(h)], np.float32)
    span = R - L
    # head = widest row in the top half; chin/neck = narrowest row between head centre and 70% height
    top = y0 + int((y1 - y0) * 0.15)
    mid = y0 + int((y1 - y0) * 0.50)
    yh = top + int(np.argmax(span[top:mid]))
    head_w = span[yh]
    lo, hi = yh, y0 + int((y1 - y0) * 0.75)
    yn = lo + int(np.argmin(span[lo:hi]))
    # shoulders: first row below the chin that is at least 78% of the head width
    ys_ = np.arange(yn, y1)
    cand = ys_[span[yn:y1] >= 0.78 * head_w]
    ysh = int(cand[0]) if len(cand) else yn + int((y1 - yn) * 0.1)
    cx = (L[ysh] + R[ysh]) / 2
    w0 = span[ysh] / 2
    wb = max(head_w * flare / 2, w0 * 1.12)
    yb = y1
    out_a = a.copy()
    out_a[ysh:] = 0
    ys = np.arange(ysh, yb + 1)
    u = (ys - ysh) / max(1, yb - ysh)
    hw = w0 + (wb - w0) * u ** power
    rc = corner * (yb - y0)
    for i, y in enumerate(ys):
        dd = yb - y
        if dd < rc:
            hw[i] -= rc - np.sqrt(max(0.0, rc * rc - (rc - dd) ** 2))
    yn = ysh
    X = np.arange(w)
    for i, y in enumerate(ys):
        src_l, src_r = L[y], R[y]
        if src_r - src_l < 4:
            src_l, src_r = L[y - 1], R[y - 1]
        tl, tr = cx - hw[i], cx + hw[i]
        m = (X >= tl) & (X <= tr)
        sx = src_l + (X[m] - tl) / max(1e-3, tr - tl) * (src_r - src_l)
        for ch in range(3):
            out_a[y, m, ch] = np.interp(sx, np.arange(w), a[y, :, ch])
        out_a[y, m, 3] = 255
    res = Image.fromarray(out_a.clip(0, 255).astype(np.uint8))
    # soft right-side shade on the new body
    sh = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(sh)
    pts = [(cx + hw[i] * 0.45, y) for i, y in enumerate(ys)] + [(cx + hw[i] + 2, y) for i, y in reversed(list(enumerate(ys)))]
    d.polygon(pts, fill=60)
    sh = sh.filter(ImageFilter.GaussianBlur(a0.shape[1] * 0.03))
    alpha = np.asarray(res)[..., 3].astype(np.float32) / 255
    shade = np.asarray(sh).astype(np.float32) / 255 * alpha
    rgb = np.asarray(res).astype(np.float32)
    rgb[..., :3] *= (1 - 0.35 * shade[..., None])
    res = Image.fromarray(rgb.clip(0, 255).astype(np.uint8))
    # fresh ink outline around the whole new silhouette
    m = np.asarray(res)[..., 3] > 128
    sw = max(3, int(round(a0.shape[1] * 0.011)))
    edge = m & ~ndimage.binary_erosion(m, disk(sw))
    outer = ndimage.binary_dilation(m, disk(max(1, sw // 3))) & ~m
    rgb = np.asarray(res).copy()
    body = np.zeros_like(m)
    body[yn - sw:] = True
    sel = (edge | outer) & body
    rgb[sel, :3] = ink
    rgb[sel, 3] = 255
    rgb[..., 3] = (ndimage.gaussian_filter((rgb[..., 3] > 128).astype(np.float32), 0.7) * 255).astype(np.uint8)
    ys_, xs_ = np.nonzero(rgb[..., 3] > 10)
    rgb = rgb[max(0, ys_.min() - 3):ys_.max() + 4, max(0, xs_.min() - 3):xs_.max() + 4]
    Image.fromarray(rgb).save(out or path)
    return out or path


if __name__ == '__main__' and len(sys.argv) > 3 and sys.argv[3] == '--reshape':
    reshape_body(sys.argv[2])


def round_head(path, out=None):
    """Make the (often egg-shaped) ChatGPT face a perfect circle like the reference peg dolls:
    squash everything above the bottom of the face vertically by face_width/face_height."""
    from PIL import Image
    im = Image.open(path).convert('RGBA')
    a = np.asarray(im)
    h, w = a.shape[:2]
    rgb = a[..., :3].astype(np.float32)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    skin = (a[..., 3] > 200) & (r > 170) & (r - b > 35) & (r - b < 130) & (g > b) & (r > g)
    skin[int(h * 0.7):] = False
    lab, n = ndimage.label(skin)
    sizes = ndimage.sum(skin, lab, range(1, n + 1))
    face = lab == int(np.argmax(sizes)) + 1
    face = ndimage.binary_fill_holes(face)
    ys, xs = np.nonzero(face)
    fy0, fy1 = ys.min(), ys.max()
    # width measured at the widest row of the face
    widths = np.array([face[y].sum() for y in range(fy0, fy1 + 1)])
    fw = widths.max()
    fh = fy1 - fy0
    # hair/hat cover the top of the face: estimate the true top from the widest row (circle-ish bottom half)
    ywide = fy0 + int(np.argmax(widths))
    true_h = 2 * (fy1 - ywide) if (fy1 - ywide) > fw * 0.35 else fh
    s = min(1.0, fw / max(true_h, 1))
    if s > 0.97:
        im.save(out or path)
        return out or path
    cut = fy1 + int(fw * 0.02)
    top = Image.fromarray(a[:cut]).resize((w, int(cut * s)), Image.LANCZOS)
    rest = Image.fromarray(a[cut:])
    res = Image.new('RGBA', (w, top.height + rest.height), (0, 0, 0, 0))
    res.paste(top, (0, 0))
    res.paste(rest, (0, top.height))
    res.save(out or path)
    return out or path


if __name__ == '__main__' and len(sys.argv) > 3 and sys.argv[3] == '--round':
    round_head(sys.argv[2])
