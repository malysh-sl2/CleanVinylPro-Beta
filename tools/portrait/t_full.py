"""The whole retouch of one face: before and after (and, optionally, one effect alone).

    t_full.py <frame> <face> <out.jpg> [fx0 fy0 fx1 fy1] [key=value ...]
"""
import sys
import time

import cv2
import numpy as np
from dev import *

key, i, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
rest = sys.argv[4:]
part = [0.08, 0.04, 0.92, 0.9]
if len(rest) >= 4 and "=" not in rest[0]:
    part = [float(v) for v in rest[:4]]
    rest = rest[4:]
params = {a.split("=")[0]: float(a.split("=")[1]) for a in rest}
bgr, rgb, fs = frame(key)
t = time.time()
res = P.retouch_face(rgb, fs[i], params)
dt = time.time() - t
comp = P.composite(rgb, res)
x0, y0, x1, y1 = res["rect"]
print(f"{key} #{i + 1}: {res['info']} layers {list(res['layers'])} {dt:.2f} s")
a, b = rgb[y0:y1, x0:x1], comp[y0:y1, x0:x1]
d = np.abs(b - a).max(axis=2) * 255
print("changed px (> 0.5 level): %d, max change %.0f levels, mean over changed %.1f" % (int((d > 0.5).sum()), d.max(), float(d[d > 0.5].mean()) if (d > 0.5).any() else 0))
h, w = a.shape[:2]
px0, py0, px1, py1 = int(part[0] * w), int(part[1] * h), int(part[2] * w), int(part[3] * h)
g = 0.6 if float(np.median(a)) < 0.25 else 1.0
ims = [show((np.clip(x, 0, 1) ** g)[py0:py1, px0:px1]) for x in (a, b)]
k = min(4.0, 780.0 / max(1, px1 - px0))
ims = [cv2.resize(x, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA) for x in ims]
print(save(out, side(*ims)), "scale %.2f" % k)
