import sys
sys.path.insert(0, "/tmp/w31")
import cv2
import numpy as np
from dev import *

key, i, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
part = [float(v) for v in sys.argv[4:8]] if len(sys.argv) > 7 else [0.05, 0.05, 0.95, 0.95]
bgr, rgb, fs = frame(key)
r = P.Region(rgb, fs[i])
P._DEBUG = []
P._spot_pass(r, 0.6)
h, w = r.shape
px0, py0, px1, py1 = int(part[0] * w), int(part[1] * h), int(part[2] * w), int(part[3] * h)
g = 0.6 if float(np.median(r.rgb)) < 0.25 else 1.0
k = min(3.0, 1500.0 / max(1, px1 - px0))
im = cv2.resize(show((np.clip(r.rgb, 0, 1) ** g)[py0:py1, px0:px1]), None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
print("u %.2f; n  x  y  area/u2  m_dl  m_da  darker/t_l  redder/t_a  creases" % r.u)
for n, (x, y, a, mdl, mda, dk, rd, cr, sp) in enumerate(P._DEBUG):
    ok = max(0.0, dk) + max(0.0, rd) >= 0.5
    print("%2d %4d %4d  %5.1f  %6.1f %5.1f   %5.2f  %5.2f   %.1f  specks %.3f  %s" % (n, x, y, a, mdl, mda, dk, rd, cr, sp, "spot" if ok else "-"))
    if px0 <= x < px1 and py0 <= y < py1:
        c = (int((x - px0) * k), int((y - py0) * k))
        cv2.circle(im, c, int(2.2 * r.u * k), (0, 0, 255) if ok else (255, 200, 0), 1, cv2.LINE_AA)
        cv2.putText(im, str(n), (c[0] + 12, c[1] - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2, cv2.LINE_AA)
print(save(out, im))
