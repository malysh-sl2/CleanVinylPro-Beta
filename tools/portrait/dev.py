"""Developer's bench: faces of the owner's frames, their regions, and before/after pictures of an effect.

    from dev import *        (run with /tmp/cpenv/bin/python, cwd /tmp/w31)
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, "/home/user/CleanVinylPro-Beta/CleanPortraitPro/server")
import faces as F  # noqa: E402
import portrait as P  # noqa: E402

U = "/tmp/arena-coding-uploads"
LOOK = "/tmp/look"
FRAMES = {"3522": "0Q5A3522 копия.jpg", "0942": "0Q5A0942.jpg", "2507": "0Q5A2507 копия.jpg", "3534": "0Q5A3534 копия.jpg",
          "3384": "0Q5A3384 оригінал.jpg", "2": "2.jpg", "3": "3.jpg", "1": "1.jpg", "3411": "0Q5A3411.jpg",
          "3413": "0Q5A3413 оригінал.jpg", "3417": "0Q5A3417 копия.jpg"}
_ff = None
_cache = {}


def finder():
    global _ff
    if _ff is None:
        _ff = F.FaceFinder()
    return _ff


def frame(key):
    """(bgr uint8, rgb float 0..1, faces) of a frame, cached."""
    if key not in _cache:
        bgr = cv2.imdecode(np.fromfile(os.path.join(U, FRAMES[key]), np.uint8), cv2.IMREAD_COLOR)
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        _cache[key] = (bgr, rgb, finder().find(bgr))
    return _cache[key]


def region(key, i):
    bgr, rgb, fs = frame(key)
    return P.Region(rgb, fs[i])


def show(rgb, gamma=1.0):
    """float RGB 0..1 -> BGR uint8 for a look (gamma < 1 lifts a dark face; for the look only)."""
    x = np.clip(rgb, 0, 1)
    if gamma != 1.0:
        x = x ** gamma
    return cv2.cvtColor((x * 255 + 0.5).astype(np.uint8), cv2.COLOR_RGB2BGR)


def tint(rgb, mask, colour=(0, 1, 0), a=0.45):
    c = np.array(colour, np.float32)
    m = np.clip(mask, 0, 1)[..., None] * a
    return rgb * (1 - m) + c * m


def save(name, img_bgr, scale=1.0):
    if scale != 1.0:
        img_bgr = cv2.resize(img_bgr, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC if scale > 1 else cv2.INTER_AREA)
    path = os.path.join(LOOK, name)
    cv2.imwrite(path, img_bgr, [cv2.IMWRITE_JPEG_QUALITY, 93])
    return path


def side(*imgs, gap=8):
    h = max(i.shape[0] for i in imgs)
    out = []
    for i in imgs:
        if i.shape[0] < h:
            i = np.vstack([i, np.zeros((h - i.shape[0], i.shape[1], 3), np.uint8)])
        out.append(i)
        out.append(np.full((h, gap, 3), 255, np.uint8))
    return np.hstack(out[:-1])
