"""Finds the faces of every uploaded frame and draws each with its landmark outlines (a look for the developer)."""
import os
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, "/home/user/CleanVinylPro-Beta/CleanPortraitPro/server")
from faces import FaceFinder  # noqa: E402

U = "/tmp/arena-coding-uploads"
OVAL = [10, 109, 67, 103, 54, 21, 162, 127, 234, 93, 132, 58, 172, 136, 150, 149, 176, 148, 152, 377, 400, 378, 379,
        365, 397, 288, 361, 323, 454, 356, 389, 251, 284, 332, 297, 338]
L_EYE = [249, 263, 466, 388, 387, 386, 385, 384, 398, 362, 382, 381, 380, 374, 373, 390]
R_EYE = [7, 33, 246, 161, 160, 159, 158, 157, 173, 133, 155, 154, 153, 145, 144, 163]
L_BROW = [276, 283, 282, 295, 285, 336, 296, 334, 293, 300]
R_BROW = [46, 53, 52, 65, 55, 107, 66, 105, 63, 70]
LIPS = [0, 37, 39, 40, 185, 61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267]
MOUTH = [13, 82, 81, 80, 191, 78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312]

names = sorted(f for f in os.listdir(U) if f.lower().endswith(".jpg"))
if len(sys.argv) > 1:
    names = [n for n in names if any(a in n for a in sys.argv[1:])]
ff = FaceFinder()
cells = []
for n in names:
    im = cv2.imdecode(np.fromfile(os.path.join(U, n), np.uint8), cv2.IMREAD_COLOR)
    t = time.time()
    faces = ff.find(im)
    dt = time.time() - t
    print(f"{n:26s} {im.shape[1]}x{im.shape[0]}  faces {len(faces)}  {dt:.2f} s  " + "  ".join(
        f"[size {f.size:.0f} flag {f.flag:.2f} det {f.score:.2f} roll {f.roll:+.0f}]" for f in faces))
    for i, f in enumerate(faces):
        cx, cy = f.center
        r = int(f.size * 0.85)
        x0, y0 = max(0, int(cx) - r), max(0, int(cy) - r)
        crop = im[y0:int(cy) + r, x0:int(cx) + r].copy()
        k = 300.0 / max(crop.shape[:2])
        crop = cv2.resize(crop, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        crop = np.clip(255.0 * (crop / 255.0) ** 0.6, 0, 255).astype(np.uint8)
        for loop, col in ((OVAL, (0, 255, 255)), (L_EYE, (0, 255, 0)), (R_EYE, (0, 255, 0)), (L_BROW, (255, 180, 0)),
                          (R_BROW, (255, 180, 0)), (LIPS, (60, 60, 255)), (MOUTH, (255, 0, 255))):
            p = ((f.pts[loop, :2] - (x0, y0)) * k).astype(np.int32)
            cv2.polylines(crop, [p], True, col, 1, cv2.LINE_AA)
        cell = np.zeros((320, 300, 3), np.uint8)
        cell[:crop.shape[0], :crop.shape[1]] = crop
        cv2.putText(cell, f"{n[:16]} #{i + 1}", (4, 314), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
        cells.append(cell)
cols = 6
rows = (len(cells) + cols - 1) // cols
for part in range(0, rows, 3):
    chunk = cells[part * cols:(part + 3) * cols]
    sheet = np.zeros((3 * 320, cols * 300, 3), np.uint8)
    for j, c in enumerate(chunk):
        sheet[(j // cols) * 320:(j // cols) * 320 + 320, (j % cols) * 300:(j % cols) * 300 + 300] = c
    out = f"/tmp/look/f1_faces_{part // 3}.jpg"
    cv2.imwrite(out, sheet[:((len(chunk) + cols - 1) // cols) * 320], [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(out)
