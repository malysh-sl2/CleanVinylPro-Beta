"""The two people of the owner's frame 0Q5A0942, outlined BY HAND for the window sketch - not by a model.

The outline of both together is read from the picture (they stand against a blown-out wall). The border between
mother and son is a polygon traced on an enlarged view, in percent of the frame; so are the few places where the
picture cannot tell a person from the backdrop. Good for a sketch shown at a ninth of the size, and for nothing else.
"""
import cv2
import numpy as np

# the son, from the top of his head down the side that touches the mother, then generously around the wall side
SON = [(59.3, 44.9), (58.3, 45.2), (57.5, 45.8), (57.0, 46.6), (56.8, 47.4), (56.5, 48.4), (56.3, 49.6), (56.2, 50.8),
       (56.4, 51.9), (56.6, 52.3), (57.2, 52.8), (57.3, 54.0), (57.5, 55.3), (57.3, 56.5), (57.2, 58.0), (57.0, 59.5),
       (57.0, 60.3), (55.5, 60.4), (53.6, 60.5), (53.0, 59.8), (52.4, 58.8), (51.9, 57.5), (51.5, 56.0), (51.4, 55.0),
       (51.8, 54.5), (52.6, 53.9), (53.3, 53.2), (53.8, 52.4), (53.9, 51.6), (53.5, 51.2), (53.2, 50.6), (53.2, 49.5),
       (52.7, 49.1), (52.2, 49.3), (52.0, 48.7), (51.4, 48.7), (51.1, 49.4), (50.9, 49.9), (50.2, 50.0), (49.3, 49.9),
       (48.7, 50.2), (48.2, 51.0), (47.6, 52.0), (47.5, 53.2), (47.6, 54.6), (47.6, 56.0), (48.0, 58.0), (48.5, 60.0),
       (49.2, 62.0), (49.8, 63.6), (50.5, 64.8), (52.0, 65.1), (53.5, 64.6), (54.0, 65.2), (54.0, 68.0), (54.0, 71.0),
       (54.1, 73.6), (55.6, 73.7), (55.7, 76.5), (55.5, 78.0), (55.6, 80.0), (56.2, 81.0), (56.6, 83.0), (57.0, 85.0),
       (57.0, 87.4), (55.5, 87.6), (55.3, 95.5), (90.0, 95.5), (90.0, 43.0), (59.3, 43.0)]
# faded denim of the son's hip, as light as the wall behind it: counted as person by hand
SON_HIP = [(62.0, 72.6), (70.2, 72.7), (70.0, 73.5), (69.6, 74.4), (69.0, 75.0), (68.2, 75.8), (67.2, 76.3), (66.2, 76.9),
           (65.2, 77.3), (64.4, 77.8), (64.2, 78.6), (64.3, 80.0), (64.4, 81.2), (64.6, 82.2), (62.0, 82.2)]
# contact shadows on the floor: under the son's lying leg and foot, under the mother's hem and toes - no person
FLOOR_CUT = [[(63.1, 87.5), (64.5, 87.25), (67.0, 86.9), (70.0, 86.45), (73.0, 86.05), (76.0, 85.5), (77.8, 85.15),
              (79.5, 85.3), (79.5, 89.0), (63.1, 89.0)],
             [(78.5, 84.5), (79.5, 84.05), (82.5, 83.95), (85.2, 83.7), (86.0, 84.5), (86.0, 86.0), (78.5, 86.0)],
             [(36.0, 87.55), (41.2, 87.5), (41.2, 89.5), (36.0, 89.5)],
             [(41.2, 88.05), (47.4, 88.0), (47.4, 89.5), (41.2, 89.5)],
             [(47.4, 87.45), (52.5, 87.4), (55.5, 87.3), (56.6, 87.3), (56.6, 89.5), (47.4, 89.5)]]
# the mother's fingers on the son's shoulder: an island of "mother" on the far side of the son
MOTHER_FINGERS = [(64.0, 52.2), (65.0, 51.9), (65.9, 53.0), (66.4, 54.5), (66.3, 55.3), (65.2, 55.1), (64.6, 54.2), (64.1, 53.2)]


def poly(shape, pts):
    h, w = shape
    m = np.zeros((h, w), np.uint8)
    p = np.array([[x * w / 100.0, y * h / 100.0] for x, y in pts], np.float32)
    cv2.fillPoly(m, [np.round(p * 16).astype(np.int32)], 255, lineType=cv2.LINE_AA, shift=4)
    return m > 127


def people(bgr):
    """bgr: the CLEANED frame at any size. Returns (mother, son) as boolean masks."""
    h, w = bgr.shape[:2]
    mx = bgr.max(2).astype(np.int16); mn = bgr.min(2).astype(np.int16)
    back = (mn > 172) & ((mx - mn) < 24)                               # the blown-out wall
    floor = np.zeros((h, w), bool); floor[int(h * 0.84):] = True        # the floor: its soft shadows are no person
    back |= floor & (mn > 150) & ((mx - mn) < 30)
    fg = (~back).astype(np.uint8)
    fg[poly((h, w), SON_HIP)] = 1
    for cut in FLOOR_CUT:
        fg[poly((h, w), cut)] = 0
    k = max(3, int(round(w / 320)) | 1)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1)))
    box = np.zeros_like(fg); box[int(h * 0.18):int(h * 0.96), int(w * 0.22):int(w * 0.88)] = 1
    fg &= box
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg, 8)
    keep = np.zeros_like(fg)
    for i in range(1, n):
        if st[i, 4] > 0.002 * h * w:
            keep[lab == i] = 1
    flood = cv2.copyMakeBorder(keep, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0)
    cv2.floodFill(flood, None, (0, 0), 2)
    holes = (flood[1:-1, 1:-1] == 0).astype(np.uint8)
    nh, lh, sh, _ = cv2.connectedComponentsWithStats(holes, 4)
    for i in range(1, nh):
        if sh[i, 4] < 0.00012 * h * w:          # small holes only: the gap between two people stays open
            keep[lh == i] = 1
    fgb = keep.astype(bool)
    son = fgb & poly((h, w), SON) & ~poly((h, w), MOTHER_FINGERS)
    return fgb & ~son, son
