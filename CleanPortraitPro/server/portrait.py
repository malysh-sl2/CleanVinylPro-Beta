"""The retouch of one face: where the skin is, what is wrong on it, and the layers that mend it.

Everything here is ordinary image arithmetic (NumPy, OpenCV) on the processor; the only models are the two of
faces.py that find the face and its landmarks. A frame is float32 RGB in 0..1 (the values of the document, gamma and
all - nothing is converted). Lengths are measured in `u`, one hundredth of the size of the face, so a face of 300 px
and a face of 1500 px get the same treatment.

What comes out, for each face, is up to three pieces to be laid over the photo as ordinary layers:
  "skin"    - the photo plus the wide corrections (even tone, shine, under the eyes);
  "defects" - the spots and the stray hairs mended, with the same wide corrections on top;
  "eyes"    - the eyes and the teeth.
The photo itself is never changed, and nothing outside these pieces is touched.
"""
import math

import cv2
import numpy as np

# MediaPipe Face Mesh landmark loops (checked against mediapipe.solutions.face_mesh_connections)
OVAL = [10, 109, 67, 103, 54, 21, 162, 127, 234, 93, 132, 58, 172, 136, 150, 149, 176, 148, 152, 377, 400, 378, 379,
        365, 397, 288, 361, 323, 454, 356, 389, 251, 284, 332, 297, 338]
EYE_L = [249, 263, 466, 388, 387, 386, 385, 384, 398, 362, 382, 381, 380, 374, 373, 390]     # the person's left eye
EYE_R = [7, 33, 246, 161, 160, 159, 158, 157, 173, 133, 155, 154, 153, 145, 144, 163]
BROW_L = [276, 283, 282, 295, 285, 336, 296, 334, 293, 300]
BROW_R = [46, 53, 52, 65, 55, 107, 66, 105, 63, 70]
LIPS = [0, 37, 39, 40, 185, 61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267]
MOUTH = [13, 82, 81, 80, 191, 78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312]
LID_LOW_R = [33, 7, 163, 144, 145, 153, 154, 155, 133]       # the lower lid, outer corner to inner corner
LID_LOW_L = [263, 249, 390, 373, 374, 380, 381, 382, 362]
NOSTRILS = [64, 98, 97, 2, 326, 327, 294, 290, 60]           # the bottom of the nose, wing to wing
UNDER_R = [226, 25, 110, 24, 23, 22, 26, 112, 243, 245, 128, 121, 120, 119, 118, 117, 111, 35]     # under the right eye
UNDER_L = [446, 255, 339, 254, 253, 252, 256, 341, 463, 465, 357, 350, 349, 348, 347, 346, 340, 265]

DEFAULTS = {"spots": 60, "hairs": 60, "tone": 40, "shine": 30, "undereye": 30, "eyes": 20, "teeth": 30}
LUMA = np.array([0.299, 0.587, 0.114], np.float32)


def luma(rgb):
    return rgb @ LUMA


def gauss(img, sigma):
    if sigma <= 0.05:
        return img
    return cv2.GaussianBlur(img, (0, 0), float(sigma), borderType=cv2.BORDER_REFLECT)


def ncblur(img, weight, sigma, floor=1e-3):
    """Blur that only listens to the pixels `weight` allows (normalized convolution): what is outside the skin - an
    eye, a lock of hair, the backdrop - does not leak into the result. Returns (blurred, how much weight was there)."""
    w = gauss(weight, sigma)
    if img.ndim == 3:
        num = gauss(img * weight[..., None], sigma)
        return num / np.maximum(w, floor)[..., None], w
    return gauss(img * weight, sigma) / np.maximum(w, floor), w


def smoothstep(x, lo, hi):
    """0 at lo, 1 at hi, smooth between; lo may be the larger one (then it falls)."""
    t = np.clip((x - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def to_lab(rgb):
    """CIE Lab of float RGB 0..1 (L 0..100, a and b about -128..127). The document values are taken as sRGB."""
    return cv2.cvtColor(np.clip(rgb, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab)


def from_lab(lab):
    return cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_Lab2RGB)


def _poly(shape, pts, value=1.0):
    m = np.zeros(shape, np.float32)
    cv2.fillPoly(m, [np.round(pts).astype(np.int32)], float(value), lineType=cv2.LINE_AA)
    return m


def dilate(mask, r):
    r = int(round(r))
    if r <= 0:
        return mask
    return cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))


def erode(mask, r):
    r = int(round(r))
    if r <= 0:
        return mask
    return cv2.erode(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))


class Region:
    """The piece of the frame around one face and the masks on it."""

    def __init__(self, rgb, face):
        h, w = rgb.shape[:2]
        size = float(face.size)
        cx, cy = face.center
        half = 0.95 * size
        self.x0, self.y0 = max(0, int(cx - half)), max(0, int(cy - half - 0.08 * size))
        self.x1, self.y1 = min(w, int(cx + half) + 1), min(h, int(cy + half - 0.08 * size) + 1)
        self.u = size / 100.0
        self.rgb = np.ascontiguousarray(rgb[self.y0:self.y1, self.x0:self.x1]).astype(np.float32)
        self.shape = self.rgb.shape[:2]
        self.pts = face.pts[:, :2] - np.array([self.x0, self.y0], np.float32)
        self._masks()

    def loop(self, idx):
        return self.pts[idx]

    def _masks(self):
        u, sh = self.u, self.shape
        self.oval = _poly(sh, self.loop(OVAL))
        self.eye_l, self.eye_r = _poly(sh, self.loop(EYE_L)), _poly(sh, self.loop(EYE_R))
        self.eyes = np.maximum(self.eye_l, self.eye_r)
        brows = np.maximum(_poly(sh, self.loop(BROW_L)), _poly(sh, self.loop(BROW_R)))
        self.lips = _poly(sh, self.loop(LIPS))
        self.mouth = _poly(sh, self.loop(MOUTH))
        hull = cv2.convexHull(np.round(self.loop(NOSTRILS)).astype(np.int32))
        self.nostrils = dilate(_poly(sh, hull.reshape(-1, 2)), 0.8 * u)
        # what must never be retouched as skin: the eyes with their lashes, the brows, the lips, the nostrils
        self.keep = np.maximum.reduce([dilate(self.eyes, 2.6 * u), dilate(brows, 1.8 * u), dilate(self.lips, 1.2 * u),
                                       self.nostrils])
        self.keep = np.minimum(1.0, self.keep)
        self._skin()

    def _skin(self):
        """The skin of the face: inside the oval of the landmarks, of the colour of this person's skin, and not hair.
        Hair (a fringe, a beard, a lock) is told by its fine texture, not by being dark: on a low-key frame half of
        the face is as dark as the hair, but it is smooth."""
        u = self.u
        lab = to_lab(self.rgb)
        self.lab = lab
        L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
        y = luma(self.rgb)
        hp = y - gauss(y, 0.5 * u)
        tex = np.sqrt(gauss(hp * hp, 1.5 * u)) / np.maximum(gauss(y, 1.5 * u), 0.02)     # fine contrast, relative
        self.tex = tex
        core = (erode(self.oval, 7 * u) * (1.0 - dilate(self.keep, 2 * u))) > 0.5
        if int(core.sum()) < 200:
            core = (self.oval > 0.5) & (self.keep < 0.5)
        t0 = float(np.median(tex[core]))
        ref = core & (tex < 1.25 * t0)
        ref = ref & (L >= np.percentile(L[ref], 35))            # the lit part of the sure skin tells the colour
        a0, b0 = float(np.median(a[ref])), float(np.median(b[ref]))
        L0 = float(np.median(L[ref]))
        self.skin_ab, self.skin_L, self.skin_tex = (a0, b0), L0, t0
        # colour: skin in shade keeps its hue and loses saturation in step with its lightness
        c0, hue0 = math.hypot(a0, b0), math.atan2(b0, a0)
        c = np.hypot(a, b)
        exp_c = c0 * (L + 16.0) / (L0 + 16.0)
        dh = np.abs(np.angle(np.exp(1j * (np.arctan2(b, a) - hue0))))
        ok = (dh < math.radians(35)) & (c <= 2.0 * exp_c + 4.0) & (L > 4.0)
        ok &= np.where(L > L0 + 12.0, c >= 0.12 * exp_c + 1.5, c >= 0.35 * exp_c)
        self.colour_ok = ok
        # hair, beard, lashes: a mass of fine lines. One stray hair is not a mass and stays inside, to be mended.
        mass = (tex > 2.6 * t0 + 0.02).astype(np.float32)
        mass = dilate(erode(mass, 1.0 * u), 2.2 * u)
        # a fringe that lies flat is smooth, but it is far darker than the skin beside it - and it is thick
        sure = (self.oval * (1.0 - self.keep) > 0.5) & ok & (tex < 1.6 * t0)
        field, wsum = ncblur(L, sure.astype(np.float32), 6 * u)
        self.field_L = np.where(wsum > 0.02, field, L0)
        # ... on the forehead only: lower down, the dark thing beside lit skin is the shadow of the nose or of a cheek
        up = self.pts[10] - self.pts[152]
        up /= max(1e-6, float(np.hypot(*up)))
        brow = self.pts[[105, 334, 66, 296]].mean(axis=0)
        yy, xx = np.mgrid[0:self.shape[0], 0:self.shape[1]].astype(np.float32)
        self.forehead = (((xx - brow[0]) * up[0] + (yy - brow[1]) * up[1]) > 0).astype(np.float32) * self.oval
        dark = ((L < 0.55 * self.field_L) & (wsum > 0.02) & (self.forehead > 0.5)).astype(np.uint8)
        dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(u) + 1,) * 2))
        if dark.any():
            mass = np.maximum(mass, dilate(dark.astype(np.float32), 1.5 * u))
        self.hairmass = mass
        face = self.oval * (1.0 - self.keep) * ok.astype(np.float32) * (1.0 - mass)
        face = (gauss(face, 0.5 * u) > 0.6).astype(np.float32)
        face = erode(face, 0.5 * u)
        # drop crumbs: the skin of a face is one piece (two when a nose divides a face seen from the side)
        n, lbl, st, _ = cv2.connectedComponentsWithStats((face > 0.5).astype(np.uint8), 8)
        if n > 2:
            areas = st[1:, cv2.CC_STAT_AREA]
            keep_ids = [k + 1 for k, ar in enumerate(areas) if ar >= 0.12 * areas.max()]
            face = np.isin(lbl, keep_ids).astype(np.float32)
        self.skin_hard = face
        self.skin = np.clip(gauss(face, 0.6 * u), 0, 1) * face       # soft inside, zero outside
