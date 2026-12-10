import sys
sys.path.insert(0, "/tmp/w31")
import numpy as np
from dev import *

key, i, mx, my = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
bgr, rgb, fs = frame(key)
w = 6
box = (slice(my - w, my + w + 1), slice(mx - w, mx + w + 1))
print("before: min luma in the box %.3f" % float(P.luma(rgb[box]).min()))
for name, params in (("all defaults", {}), ("spots=0", {"spots": 0}), ("hairs=0", {"hairs": 0}), ("spots=0 hairs=0", {"spots": 0, "hairs": 0}),
                     ("only spots", {"hairs": 0, "tone": 0, "shine": 0, "undereye": 0, "eyes": 0, "teeth": 0}),
                     ("only hairs", {"spots": 0, "tone": 0, "shine": 0, "undereye": 0, "eyes": 0, "teeth": 0}),
                     ("only tone", {"spots": 0, "hairs": 0, "shine": 0, "undereye": 0, "eyes": 0, "teeth": 0})):
    res = P.retouch_face(rgb, fs[i], params)
    comp = P.composite(rgb, res)
    d = np.abs(comp[box] - rgb[box]).max() * 255
    print(f"{name:18s} min luma {float(P.luma(comp[box]).min()):.3f}  largest change in the box {d:.0f} levels  {res['info']}")
