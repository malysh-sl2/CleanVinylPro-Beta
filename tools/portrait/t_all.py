import os, sys, time
import cv2
import numpy as np
from dev import *

cells = []
for key in ("0942", "2507", "3522", "3534", "3384", "2", "3", "1", "3411", "3413", "3417"):
    bgr, rgb, fs = frame(key)
    for i, f in enumerate(fs):
        t = time.time()
        res = P.retouch_face(rgb, f)
        dt = time.time() - t
        comp = P.composite(rgb, res)
        x0, y0, x1, y1 = res["rect"]
        a, b = rgb[y0:y1, x0:x1], comp[y0:y1, x0:x1]
        d = np.abs(b - a).max(axis=2) * 255
        print(f"{key} #{i + 1}: {dt:.2f} s {res['info']} layers {list(res['layers'])} | max change {d.max():.0f}")
        g = 0.6 if float(np.median(a)) < 0.25 else 1.0
        h, w = a.shape[:2]
        sl = (slice(int(0.06 * h), int(0.9 * h)), slice(int(0.1 * w), int(0.9 * w)))
        ims = [show((np.clip(x, 0, 1) ** g)[sl]) for x in (a, b)]
        k = 330.0 / ims[0].shape[1]
        ims = [cv2.resize(x, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) for x in ims]
        cell = side(*ims, gap=4)
        cv2.putText(cell, f"{key} #{i + 1}", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2, cv2.LINE_AA)
        cells.append(cell)
    import dev
    dev._cache.clear()
hmax = max(c.shape[0] for c in cells)
wmax = max(c.shape[1] for c in cells)
cells = [np.pad(c, ((0, hmax - c.shape[0]), (0, wmax - c.shape[1]), (0, 0))) for c in cells]
for part in range(0, len(cells), 6):
    chunk = cells[part:part + 6]
    while len(chunk) % 2:
        chunk.append(np.zeros_like(chunk[0]))
    rows = [np.hstack(chunk[j:j + 2]) for j in range(0, len(chunk), 2)]
    print(save(f"y1_all_{part // 6}.jpg", np.vstack(rows)))
