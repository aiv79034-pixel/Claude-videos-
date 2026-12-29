"""2.5D depth parallax: turn one still (plus its depth map) into a camera move with real parallax.

Depth maps are Depth Anything V2 relative DISPARITY (1 = near, 0 = far). A camera that moves forward by `dolly`
(fraction of the nearest object's distance) scales a layer of disparity d by 1 / (1 - dolly * d); a lateral move
`tx` shifts it by tx * d (in frame widths). The image is split into N depth slices; for each slice, everything
nearer is inpainted so that background revealed by the move is plausible texture, not a smeared copy.
"""
import os, hashlib, numpy as np, cv2
from .core import W, H, P
from . import img as I


def load_depth(path):
    d = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if d is None: raise FileNotFoundError(path)
    return (d.astype(np.float32) / (65535.0 if d.dtype == np.uint16 else 255.0))


def _inpaint(rgb_lin, mask, scale=0.35, radius=6):
    """Inpaint masked region (works at reduced resolution for speed, result composited back at full res)."""
    h, w = mask.shape
    s8 = I.to_srgb8(rgb_lin)
    sm = cv2.resize(s8, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    mm = cv2.resize(mask.astype(np.uint8) * 255, (sm.shape[1], sm.shape[0]), interpolation=cv2.INTER_NEAREST)
    fill = cv2.inpaint(sm, mm, radius, cv2.INPAINT_TELEA)
    fill = cv2.resize(fill, (w, h), interpolation=cv2.INTER_CUBIC)
    fill = I.srgb_to_lin(fill.astype(np.float32) / 255)
    m = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 2)[..., None]
    return rgb_lin * (1 - m) + fill * m


class DepthScene:
    def __init__(self, rgb_lin, depth, n_layers=6, feather=3.0, name=None, gamma=1.0):
        """rgb_lin: linear float32 image; depth: float32 disparity map (same size or resized to it).
        gamma > 1 pushes more of the scene into the far layers (useful for vast environments)."""
        h, w = rgb_lin.shape[:2]
        d = cv2.resize(depth, (w, h), interpolation=cv2.INTER_LINEAR) if depth.shape[:2] != (h, w) else depth
        d = np.clip(d, 0, 1) ** gamma
        self.size = (w, h); self.depth = d
        key = name and P("cache", "parallax", f"{name}_{n_layers}_{w}x{h}_{hashlib.md5(d[::37, ::37].tobytes()).hexdigest()[:8]}.npz")
        if key and os.path.exists(key):
            z = np.load(key); self.layers = list(z["layers"]); self.disp = list(z["disp"]); return
        qs = np.quantile(d, np.linspace(0, 1, n_layers + 1))
        qs[0], qs[-1] = -1, 2
        self.layers, self.disp = [], []
        for k in range(n_layers):
            lo, hi = qs[k], qs[k + 1]
            nearer = d > hi
            if k < n_layers - 1 and nearer.any():
                rgb = _inpaint(rgb_lin, cv2.dilate(nearer.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0)
            else:
                rgb = rgb_lin
            a = np.ones((h, w), np.float32) if k == 0 else cv2.GaussianBlur((d >= lo).astype(np.float32), (0, 0), feather)
            self.layers.append(I.rgba(rgb, a))
            sel = d[(d >= max(lo, 0)) & (d <= min(hi, 1))]
            self.disp.append(float(np.median(sel)) if sel.size else float(np.clip((lo + hi) / 2, 0, 1)))
        if key:
            os.makedirs(os.path.dirname(key), exist_ok=True)
            np.savez(key, layers=np.stack(self.layers).astype(np.float16), disp=np.float32(self.disp))
            self.layers = [l.astype(np.float32) for l in self.layers]

    def render(self, zoom=1.0, x=0.0, y=0.0, roll=0.0, dolly=0.0, tx=0.0, ty=0.0, cx=0.5, cy=0.5,
               focus=None, dof=0.0, size=None, layer_fx=None):
        """zoom/x/y/roll: lens + framing (like img.place). dolly: forward camera move (0..0.9).
        tx/ty: lateral camera move in frame fractions at disparity 1. focus: disparity in focus; dof: blur px per unit.
        layer_fx(k, layer_rgba) -> layer_rgba lets a shot modify individual layers (e.g. bend towers, add fog)."""
        sz = size or (W, H)
        out = np.zeros((sz[1], sz[0], 3), np.float32)
        for k, (L, dsp) in enumerate(zip(self.layers, self.disp)):
            s = 1.0 / max(0.05, 1 - dolly * dsp)
            M = I.affine(zoom * s, x - tx * dsp, y - ty * dsp, roll, self.size, sz, "cover", cx, cy)
            lay = cv2.warpAffine(L if layer_fx is None else layer_fx(k, L), M, sz, flags=cv2.INTER_LINEAR,
                                 borderMode=cv2.BORDER_REPLICATE if k == 0 else cv2.BORDER_CONSTANT, borderValue=0)
            if focus is not None and dof > 0:
                lay = I.blur(lay, abs(dsp - focus) * dof * sz[1] / 2560)
            out = lay[..., :3] + out * (1 - lay[..., 3:4])
        return out
