import sys
sys.path.insert(0, "/tmp/w31")
import cv2
import numpy as np
from dev import *

key, i, mx, my = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
bgr, rgb, fs = frame(key)
r = P.Region(rgb, fs[i])
x0, y0 = r.x0, r.y0
px, py = mx - x0, my - y0
u, skin = r.u, r.skin_hard
L, a = r.lab[..., 0], r.lab[..., 1]
for s_small in (0.35, 0.2):
    Ls, _ = P.ncblur(L, skin, s_small * u)
    As, _ = P.ncblur(a, skin, s_small * u)
    Lb, _ = P.ncblur(L, skin, 2.5 * u)
    Ab, _ = P.ncblur(a, skin, 2.5 * u)
    dL, dA = (Ls - Lb) * skin, (As - Ab) * skin
    sel = skin > 0.5
    sL = 1.4826 * float(np.median(np.abs(dL[sel] - np.median(dL[sel])))) + 1e-3
    sA = 1.4826 * float(np.median(np.abs(dA[sel] - np.median(dA[sel])))) + 1e-3
    w = 7
    box = (slice(py - w, py + w + 1), slice(px - w, px + w + 1))
    print(f"u {u:.2f}  small sigma {s_small}u  sL {sL:.2f} sA {sA:.2f}  field L {Lb[py, px]:.1f}  skin at the mole {skin[py, px]:.0f}")
    print(" dL min in the box %.1f, dA max %.1f, dA at the darkest %.1f" % (dL[box].min(), dA[box].max(), dA[box].flat[int(np.argmin(dL[box]))]))
    print(" raw L min in the box %.1f (field %.1f) -> raw depth %.1f" % (L[box].min(), Lb[py, px], L[box].min() - Lb[py, px]))
    np.set_printoptions(linewidth=250)
    print((dL[box][::1, ::1]).round(0).astype(int))
