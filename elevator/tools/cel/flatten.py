"""Flat 'cel' textures from the realistic character atlases (animacao-cel-3d style: chapado, few flat colours,
skin in cold pink #e98b96). usage: python flatten.py <glb> <image index> <out.png> [colours]"""
import sys, json, struct, io, numpy as np
from PIL import Image, ImageFilter
glb, idx, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; K = int(sys.argv[4]) if len(sys.argv) > 4 else 10
b = open(glb, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
bin0 = 20 + n + 8; bv = j['bufferViews'][j['images'][idx]['bufferView']]
im = Image.open(io.BytesIO(b[bin0 + bv.get('byteOffset', 0): bin0 + bv.get('byteOffset', 0) + bv['byteLength']])).convert('RGB')
im = im.resize((min(im.width, 2048), min(im.height, 2048)), Image.LANCZOS)
# smooth away photo detail, keep edges
for _ in range(2): im = im.filter(ImageFilter.MedianFilter(7))
a = np.asarray(im).astype(np.float32) / 255
mx, mn = a.max(2), a.min(2); v = mx; s = np.where(mx > 0, (mx - mn) / (mx + 1e-6), 0)
r, g, bb = a[..., 0], a[..., 1], a[..., 2]
h = np.degrees(np.arctan2(np.sqrt(3) * (g - bb), 2 * r - g - bb)) % 360
skin = ((h < 42) | (h > 345)) & (s > 0.18) & (s < 0.75) & (v > 0.38)
# quantize everything else to a small flat palette
q = im.quantize(K, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
o = np.asarray(q).astype(np.float32) / 255
pink = np.array([0xe9, 0x8b, 0x96]) / 255; pink_d = np.array([0xc9, 0x6e, 0x7c]) / 255
o[skin] = np.where((v[skin] < 0.5)[:, None], pink_d, pink)
Image.fromarray((np.clip(o, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.ModeFilter(5)).save(out)
print(out, im.size, 'skin %.1f%%' % (100 * skin.mean()))
