"""A sheet of the skin masks of several faces: green skin, red what is kept (eyes, brows, lips), blue hair mass."""
import sys

import cv2
import numpy as np
from dev import *

cells = []
for key, i in (("3522", 0), ("3522", 1), ("0942", 0), ("0942", 1), ("2507", 0), ("3534", 0), ("3534", 1), ("3384", 0),
               ("2", 0), ("3", 0), ("1", 0), ("1", 1), ("3411", 0), ("3417", 0)):
    r = region(key, i)
    g = 0.6 if r.skin_L < 45 else 1.0
    x = np.clip(r.rgb, 0, 1) ** g
    x = tint(x, r.skin, (0, 1, 0), 0.4)
    x = tint(x, r.keep, (1, 0, 0), 0.4)
    x = tint(x, r.hairmass * r.oval, (0, 0.4, 1), 0.5)
    x = tint(x, r.nostrils, (1, 1, 0), 0.6)
    im = show(x)
    k = 330.0 / max(im.shape[:2])
    im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    cell = np.zeros((350, 330, 3), np.uint8)
    cell[:im.shape[0], :im.shape[1]] = im
    cv2.putText(cell, f"{key} #{i + 1} u={r.u:.1f} L={r.skin_L:.0f}", (4, 344), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
    cells.append(cell)
cols = 5
rows = (len(cells) + cols - 1) // cols
sheet = np.zeros((rows * 350, cols * 330, 3), np.uint8)
for j, c in enumerate(cells):
    sheet[(j // cols) * 350:(j // cols) * 350 + 350, (j % cols) * 330:(j % cols) * 330 + 330] = c
print(save(sys.argv[1] if len(sys.argv) > 1 else "g1_masks.jpg", sheet))
