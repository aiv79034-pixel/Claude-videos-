"""Render approval stills: python3 stills.py [t ...] -> out/stills/*.jpg + contact sheet"""
import sys, os, cv2, numpy as np, time
from scene import build, L, E, w, TM
v, DUR = build()
os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'stills'), exist_ok=True)
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'stills')
ts = [float(x) for x in sys.argv[1:]] or None
if ts is None:
    ts = [1.6, L[0] + 2.6, w(2, 'Vikings') + 0.4, w(3, 'now'), E[3] + 0.45, L[4] + 0.6, w(4, 'back') + 0.6, E[4] + 0.5,
          L[5] + 0.6, w(5, 'continent') + 0.3, w(6, 'Italian') + 0.4, E[7] + 0.6, w(8, 'Venezuela') + 0.6,
          w(9, 'Dutch') + 0.6, E[10] + 0.05, w(11, 'Savio') + 0.5, w(12, 'Vatican') + 0.6, w(13, '43') + 0.8,
          E[13] + 0.1, E[13] + 1.6, E[13] + 3.8]
ims = []
for i, t in enumerate(ts):
    t0 = time.time(); im = v.frame(t)
    cv2.imwrite(f'{D}/s{i:02d}_{t:05.2f}.jpg', im[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
    ims.append(cv2.resize(im, (270, 480), interpolation=cv2.INTER_AREA)); print(i, round(t, 2), round(time.time() - t0, 2), flush=True)
while len(ims) % 5: ims.append(np.zeros_like(ims[0]))
rows = [np.hstack(ims[k:k + 5]) for k in range(0, len(ims), 5)]
cv2.imwrite(f'{D}/contact.jpg', np.vstack(rows)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
