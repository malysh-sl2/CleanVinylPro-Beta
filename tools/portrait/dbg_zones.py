import sys
sys.path.insert(0, "/tmp/w31")
import cv2
import numpy as np
from dev import *

key, i, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
part = [float(v) for v in sys.argv[4:8]]
bgr, rgb, fs = frame(key)
r = P.Region(rgb, fs[i])
smask, sinfo, moles = P.find_spots(r, 60)
h, w = r.shape
px0, py0, px1, py1 = int(part[0] * w), int(part[1] * h), int(part[2] * w), int(part[3] * h)

def edge(m):
    return cv2.morphologyEx((m > 0.5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32)

base = r.rgb.copy()
base = tint(base, edge(r.no_mend), (0, 0, 1), 1.0)       # blue: nothing is mended inside
base = tint(base, edge(r.creases), (1, 1, 0), 1.0)       # yellow: creases
base = tint(base, edge(r.nostrils), (0, 1, 1), 1.0)      # cyan: nostrils
base = tint(base, edge(smask), (1, 0, 0), 1.0)           # red: spots
base = tint(base, edge(moles), (0, 1, 0), 1.0)           # green: moles kept
im = show(base[py0:py1, px0:px1])
k = min(4.0, 1400.0 / max(1, px1 - px0))
im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
for idx in P.NOSTRILS:
    x, y = r.pts[idx]
    cv2.circle(im, (int((x - px0) * k), int((y - py0) * k)), 4, (255, 255, 0), -1)
for idx in P.NOSE_WINGS:
    x, y = r.pts[idx]
    cv2.circle(im, (int((x - px0) * k), int((y - py0) * k)), 4, (255, 0, 255), -1)
print(sinfo, "u %.2f" % r.u, save(out, im), "scale %.2f" % k)
