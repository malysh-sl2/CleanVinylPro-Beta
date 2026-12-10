"""Spots and stray hairs of one face: what is found (red spots, cyan hairs) and the face before and after mending.

    t_heal.py <frame> <face> <out prefix> [fx0 fy0 fx1 fy1]    - the part of the face region to show, as fractions
"""
import sys
import time

import cv2
import numpy as np
from dev import *

key, i, prefix = sys.argv[1], int(sys.argv[2]), sys.argv[3]
part = [float(v) for v in sys.argv[4:8]] if len(sys.argv) >= 8 else [0.0, 0.0, 1.0, 1.0]
st_spots = float(sys.argv[8]) if len(sys.argv) > 8 else 60
st_hairs = float(sys.argv[9]) if len(sys.argv) > 9 else 60
r = region(key, i)
t = time.time()
spots, info_s = P.find_spots(r, st_spots)
hairs, info_h = P.find_hairs(r, st_hairs)
both = np.maximum(spots, hairs)
healed, soft = P.heal(r.rgb, both, r.skin_hard * (1 - both), r.u)
print(f"{key} #{i + 1}: u {r.u:.1f}, {info_s}, {info_h}, {time.time() - t:.2f} s; changed px {int((soft > 0.01).sum())}")
h, w = r.shape
x0, y0, x1, y1 = int(part[0] * w), int(part[1] * h), int(part[2] * w), int(part[3] * h)
g = 0.6 if r.skin_L < 45 else 1.0
base = np.clip(r.rgb, 0, 1) ** g
over = tint(base, hairs, (0, 1, 1), 0.75)
over = tint(over, spots, (1, 0, 0), 0.75)
ims = [show(base[y0:y1, x0:x1]), show(over[y0:y1, x0:x1]), show((np.clip(healed, 0, 1) ** g)[y0:y1, x0:x1])]
k = min(4.0, 640.0 / max(1, x1 - x0))
ims = [cv2.resize(x, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA) for x in ims]
print(save(prefix + ".jpg", side(*ims)), "scale %.2f" % k)
