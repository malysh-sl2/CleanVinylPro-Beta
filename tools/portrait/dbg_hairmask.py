import sys
sys.path.insert(0, "/tmp/w31")
import cv2
import numpy as np
from dev import *

key, i, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
strength = float(sys.argv[4]) if len(sys.argv) > 4 else 50
part = [float(v) for v in sys.argv[5:9]] if len(sys.argv) > 8 else [0.05, 0.02, 0.95, 0.95]
bgr, rgb, fs = frame(key)
r = P.Region(rgb, fs[i])
pass
smask, sinfo, moles = P.find_spots(r, 60); r.blobs = np.maximum(smask, moles)
mask, info = P.find_hairs(r, strength)
mask = mask * (1.0 - moles)
print(key, i, "hairs", info, "spots", sinfo, "u %.2f" % r.u)
n, lbl, st, _ = cv2.connectedComponentsWithStats((mask > 0.5).astype(np.uint8), 8)
for j in range(1, n):
    x, y, bw, bh, area = st[j]
    print("  hair piece: frame x %d..%d y %d..%d, %d px" % (r.x0 + x, r.x0 + x + bw, r.y0 + y, r.y0 + y + bh, area))
h, w = r.shape
px0, py0, px1, py1 = int(part[0] * w), int(part[1] * h), int(part[2] * w), int(part[3] * h)
g = 0.6 if float(np.median(r.rgb)) < 0.25 else 1.0
base = np.clip(r.rgb, 0, 1) ** g
edge = cv2.morphologyEx((mask > 0.5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32)
sedge = cv2.morphologyEx((smask > 0.5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32)
marked = tint(tint(base, edge, (0, 1, 0), 1.0), sedge, (1, 0.2, 0.2), 1.0)
k = min(3.0, 1500.0 / max(1, px1 - px0))
ims = [cv2.resize(show(x[py0:py1, px0:px1]), None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA) for x in (marked,)]
print(save(out, ims[0]), "scale %.2f" % k)
