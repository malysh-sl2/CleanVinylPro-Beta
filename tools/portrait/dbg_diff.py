import sys
sys.path.insert(0, "/tmp/w31")
import cv2
import numpy as np
from dev import *

key, i, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
part = [float(v) for v in sys.argv[4:8]]
bgr, rgb, fs = frame(key)
r = P.Region(rgb, fs[i])
h, w = r.shape
px0, py0, px1, py1 = int(part[0] * w), int(part[1] * h), int(part[2] * w), int(part[3] * h)
print("region x0 %d y0 %d size %dx%d u %.2f; crop starts at frame x %d y %d" % (r.x0, r.y0, w, h, r.u, r.x0 + px0, r.y0 + py0))
ims = []
OFF = {"spots": 0, "hairs": 0, "tone": 0, "shine": 0, "undereye": 0, "eyes": 0, "teeth": 0}
for name in ("spots", "hairs", "tone", "shine", "undereye"):
    params = dict(OFF)
    params[name] = P.DEFAULTS[name]
    res = P.retouch_face(rgb, fs[i], params)
    comp = P.composite(rgb, res)
    d = (comp[r.y0:r.y1, r.x0:r.x1] - r.rgb)[py0:py1, px0:px1]
    lum = P.luma(d) * 255
    yy, xx = np.unravel_index(int(np.argmax(np.abs(lum))), lum.shape)
    print(f"{name:9s} largest luma change {lum[yy, xx]:+.1f} levels at crop ({xx}, {yy}) = frame ({r.x0 + px0 + xx}, {r.y0 + py0 + yy}); changed px {(np.abs(lum) > 0.5).sum()}")
    vis = np.clip(0.5 + d * 8.0, 0, 1)
    im = show(vis)
    cv2.putText(im, name, (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2, cv2.LINE_AA)
    ims.append(im)
print(save(out, side(*ims, gap=4)))
