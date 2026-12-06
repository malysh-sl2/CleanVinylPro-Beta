import sys, time
sys.path.insert(0, "/tmp/w31")
import cv2
import numpy as np
from dev import *

key = sys.argv[1]
bgr, rgb, fs = frame(key)
img8 = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
t = time.time()
people, layers = P.retouch_frame(img8, finder())
print("8 bit: %.2f s; people %s" % (time.time() - t, [(p["n"], p["done"], p["info"]) for p in people]))
for L in layers:
    print("  person %d %-8s at (%d, %d) %dx%d %s alpha>0: %d px" % (L["person"], L["kind"], L["left"], L["top"], L["width"], L["height"], L["rgba"].dtype, int((L["rgba"][..., 3] > 0).sum())))
over = P.lay_over(img8, layers)
# the same through the float path
ref = rgb.copy()
for f in fs:
    ref = P.composite(ref, P.retouch_face(rgb, f))
d = np.abs(over - ref).max() * 255
print("8-bit layers laid over vs the float composite: largest difference %.2f levels" % d)
# 16 bit
img16 = (img8.astype(np.uint32) * 32768 // 255).astype(np.uint16)
people16, layers16 = P.retouch_frame(img16, finder())
over16 = P.lay_over(img16, layers16)
print("16 bit: %d layers, dtype %s; laid over vs 8-bit result: largest difference %.2f levels" % (len(layers16), layers16[0]["rgba"].dtype, np.abs(over16 - over).max() * 255))
# only person 2
if len(fs) > 1:
    p2, l2 = P.retouch_frame(img8, finder(), only=[2])
    print("only=[2]:", [(p["n"], p["done"]) for p in p2], sorted({L["person"] for L in l2}))
