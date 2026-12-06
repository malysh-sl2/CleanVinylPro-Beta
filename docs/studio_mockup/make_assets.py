"""Pictures for the window sketch, made from the owner's frame 0Q5A0942. They are a client's photo: NEVER commit them.

    python make_assets.py /tmp/arena-coding-uploads .

Reads three of his files: `0Q5A0942.jpg` (the frame as shot), `аа.jpg` (his own result of the cleaning, made with
4.23.0 on his PC, with green ellipses he drew on it) and `0Q5A0942 копия44.jpg` (his result of 4.22.0: its pixels
stand in for the green lines). Writes `assets/`: the cleaned photo, the frame as a thumbnail, two faces, and the
outlines of the two people - traced by hand (people_0942.py), not found by a model.
Needs numpy and OpenCV.
"""
import os
import sys

import cv2
import numpy as np

import people_0942 as P

AMBER = (36, 165, 245)   # BGR; person 1
CYAN = (230, 195, 34)    # person 2


def cleaned(aa, patch):
    """His result without the green ellipses he drew on it."""
    hsv = cv2.cvtColor(aa, cv2.COLOR_BGR2HSV)
    g = ((hsv[..., 0] > 40) & (hsv[..., 0] < 85) & (hsv[..., 1] > 110) & (hsv[..., 2] > 90)).astype(np.uint8)
    g = cv2.dilate(g, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    g = cv2.GaussianBlur(g.astype(np.float32), (0, 0), 2)[..., None]
    return (aa.astype(np.float32) * (1 - g) + patch.astype(np.float32) * g + 0.5).astype(np.uint8)


def smooth(mask, k):
    return cv2.GaussianBlur(mask.astype(np.float32), (0, 0), k) > 0.5


def outline(canvas, mask, colour, thick, scale=3):
    """An anti-aliased outline of a boolean mask on an RGBA float canvas."""
    h, w = mask.shape
    big = cv2.resize(mask.astype(np.uint8) * 255, (w * scale, h * scale), interpolation=cv2.INTER_CUBIC)
    big = cv2.GaussianBlur(big, (0, 0), scale * 0.9)
    cs, _ = cv2.findContours((big > 127).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    line = np.zeros((h * scale, w * scale), np.uint8)
    cv2.drawContours(line, cs, -1, 255, thick * scale, cv2.LINE_AA)
    a = cv2.resize(line, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    for i in range(3):
        canvas[..., i] = canvas[..., i] * (1 - a) + colour[i] * a
    canvas[..., 3] += (255.0 - canvas[..., 3]) * a


def main(uploads, site):
    out = os.path.join(site, "assets")
    os.makedirs(out, exist_ok=True)
    W, H = 960, 1440
    frame = cv2.imread(os.path.join(uploads, "0Q5A0942.jpg"))
    clean = cleaned(cv2.imread(os.path.join(uploads, "аа.jpg")), cv2.imread(os.path.join(uploads, "0Q5A0942 копия44.jpg")))
    after = cv2.resize(clean, (W, H), interpolation=cv2.INTER_AREA)
    cv2.imwrite(os.path.join(out, "after.jpg"), after, [cv2.IMWRITE_JPEG_QUALITY, 93])
    cv2.imwrite(os.path.join(out, "before.jpg"), cv2.resize(frame, (320, 480), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 90])
    mother, son = P.people(after)
    mother, son = smooth(mother, 1.6), smooth(son, 1.6)
    people = ((mother, AMBER, 1), (son, CYAN, 2))
    # one picture for each choice: the chosen person keeps the light, the others go darker; 0 = everybody
    for chosen in (1, 2, 0):
        ov = np.zeros((H, W, 4), np.float32)
        for mask, _, idx in people:
            if chosen and idx != chosen:
                ov[..., 3] = np.maximum(ov[..., 3], cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 1.0) * 0.27 * 255.0)
        for mask, col, idx in sorted(people, key=lambda p: p[2] == chosen):      # the chosen one is drawn last, on top
            outline(ov, mask, col, 5 if chosen in (0, idx) else 3)
        cv2.imwrite(os.path.join(out, f"people_{chosen or 'all'}.png"), np.clip(ov + 0.5, 0, 255).astype(np.uint8))
    fh, fw = clean.shape[:2]
    for name, (cx, cy, half) in (("face1.jpg", (0.446, 0.262, 0.074)), ("face2.jpg", (0.611, 0.497, 0.062))):
        x, y, r = int(fw * cx), int(fh * cy), int(fw * half)
        cv2.imwrite(os.path.join(out, name), cv2.resize(clean[y - r:y + r, x - r:x + r], (176, 176), interpolation=cv2.INTER_AREA),
                    [cv2.IMWRITE_JPEG_QUALITY, 92])
    share = (int(mother.sum()) + int(son.sum())) / float(W * H)
    print(f"assets in {out}: mother {int(mother.sum())} px, son {int(son.sum())} px, together {share:.1%} of the frame")
    # the people of this frame fill about a fifth of it; anything far from that means the files are not the ones expected
    assert 0.17 < share < 0.24 and 0.4 < son.sum() / float(mother.sum()) < 0.55, "the outlines do not fit this photo"


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ".")
