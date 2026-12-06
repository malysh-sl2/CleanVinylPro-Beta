"""The retouch of one face: where the skin is, what is wrong on it, and the layers that mend it.

Everything here is ordinary image arithmetic (NumPy, OpenCV) on the processor; the only models are the two of
faces.py that find the face and its landmarks. A frame is float32 RGB in 0..1 (the values of the document, gamma and
all - nothing is converted). Lengths are measured in `u`, one hundredth of the size of the face, so a face of 300 px
and a face of 1500 px get the same treatment. A frame may also be given as Photoshop gives it - 8 bit (0..255) or
16 bit (0..32768): only the piece around a face is turned into float, never the whole frame.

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
NOSE_WINGS = [64, 48, 49, 129, 98, 294, 278, 279, 358, 327]
NOSE_ALL = [168, 6, 197, 195, 5, 4, 1, 2, 98, 327, 64, 294, 48, 278, 129, 358, 49, 279, 198, 420, 131, 360, 114, 343,
            217, 437, 174, 399, 188, 412, 193, 417]
GLABELLA = [9, 107, 336, 55, 285, 8, 168]

DEFAULTS = {"spots": 60, "hairs": 50, "tone": 40, "shine": 30, "undereye": 30, "eyes": 20, "teeth": 30}
LUMA = np.array([0.299, 0.587, 0.114], np.float32)


FULL = {np.dtype(np.uint8): 255.0, np.dtype(np.uint16): 32768.0}     # white, as Photoshop counts it


def to_unit(a):
    """A piece of a frame as float32 0..1."""
    full = FULL.get(a.dtype)
    if full is None:
        return np.ascontiguousarray(a, dtype=np.float32)
    return np.minimum(a.astype(np.float32) * np.float32(1.0 / full), np.float32(1.0))


def from_unit(a, dtype):
    """float 0..1 back to the numbers of the document."""
    full = FULL.get(np.dtype(dtype))
    if full is None:
        return np.ascontiguousarray(a, dtype=dtype)
    return np.rint(np.clip(a, 0.0, 1.0) * full).astype(dtype)


def luma(rgb):
    return rgb @ LUMA


def gauss(img, sigma):
    """Gaussian blur. A wide one is made on a smaller copy of the picture: the result is smooth anyway, and a blur of
    40 px over two million pixels is otherwise the slowest thing in the whole retouch."""
    if sigma <= 0.05:
        return img
    if sigma < 8.0:
        return cv2.GaussianBlur(img, (0, 0), float(sigma), borderType=cv2.BORDER_REFLECT)
    f = int(sigma // 4)
    h, w = img.shape[:2]
    small = cv2.resize(img, (max(1, w // f), max(1, h // f)), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), float(sigma) / f, borderType=cv2.BORDER_REFLECT)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)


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
    """Grows a mask by r px with a round brush. A wide growth is read off the distance to the mask (fast at any r)."""
    r = int(round(r))
    if r <= 0:
        return mask
    if r <= 3:
        return cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    far = cv2.distanceTransform((mask <= 0.5).astype(np.uint8), cv2.DIST_L2, 3)
    return (far <= r).astype(np.float32)


def erode(mask, r):
    r = int(round(r))
    if r <= 0:
        return mask
    if r <= 3:
        return cv2.erode(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    deep = cv2.distanceTransform((mask > 0.5).astype(np.uint8), cv2.DIST_L2, 3)
    return (deep > r).astype(np.float32)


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
        self.rgb = to_unit(rgb[self.y0:self.y1, self.x0:self.x1, :3])
        self.shape = self.rgb.shape[:2]
        self.pts = face.pts[:, :2] - np.array([self.x0, self.y0], np.float32)
        self._masks()
        # moles and spots, filled in by retouch_face: a hair is never looked for THROUGH one of them (a dark dot with
        # a bit of skin relief beside it reads as a line, and the mole would be mended away as "a hair")
        self.blobs = np.zeros(self.shape, np.float32)

    def loop(self, idx):
        return self.pts[idx]

    def _oval_to_hairline(self):
        """The landmarks end in the middle of the forehead. The oval is drawn higher, by 0.3 of the face, and what is
        hair up there is taken out afterwards by its texture and its darkness."""
        pts = self.loop(OVAL).copy()
        up = self.pts[10] - self.pts[152]
        size = float(np.hypot(*up))
        up = up / max(1e-6, size)
        eyes = self.pts[[33, 263]].mean(axis=0)
        h = (pts - eyes) @ up                              # how far above the eye line each point of the oval is
        lift_px = 0.30 * size * smoothstep(h / max(1e-6, float(h.max())), 0.0, 1.0)
        return pts + up[None, :] * lift_px[:, None]

    def _masks(self):
        u, sh = self.u, self.shape
        self.oval = _poly(sh, self._oval_to_hairline())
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
        # where nothing is MENDED (spots, hairs), though the tone may still be evened: the lid and the socket up to
        # the brow, the crease under the eye, the wings of the nose, the rim of the lips. What looks like a spot or
        # a hair there is a lash, a fold or make-up.
        sockets = np.zeros(sh, np.float32)
        for eye, brow in ((EYE_L, BROW_L), (EYE_R, BROW_R)):
            hull = cv2.convexHull(np.round(self.loop(eye + brow)).astype(np.int32))
            sockets = np.maximum(sockets, _poly(sh, hull.reshape(-1, 2)))
        under = np.maximum(_poly(sh, self.loop(UNDER_L)), _poly(sh, self.loop(UNDER_R)))
        wings = _poly(sh, cv2.convexHull(np.round(self.loop(NOSE_WINGS)).astype(np.int32)).reshape(-1, 2))
        self.under_eyes = under
        self.no_mend = np.minimum(1.0, np.maximum.reduce([
            dilate(sockets, 2.0 * u), dilate(self.eyes, 6.5 * u), dilate(under, 1.5 * u), dilate(self.nostrils, 2.5 * u),
            dilate(wings, 2.5 * u), dilate(self.lips, 2.2 * u)]))
        # where a thin dark line is far more often a crease of the skin than a hair: between the brows, the nose and
        # its sides, the folds from the nose to the corners of the mouth, around the mouth and under the lower lip
        nose = _poly(sh, cv2.convexHull(np.round(self.loop(NOSE_ALL)).astype(np.int32)).reshape(-1, 2))
        glab = _poly(sh, cv2.convexHull(np.round(self.loop(GLABELLA)).astype(np.int32)).reshape(-1, 2))
        folds = np.zeros(sh, np.float32)
        for a, b in ((129, 61), (358, 291)):
            p0, p1 = self.pts[a], self.pts[b]
            p2 = p1 + 0.6 * (p1 - p0)
            cv2.polylines(folds, [np.round(np.array([p0, p1, p2])).astype(np.int32)], False, 1.0, max(1, int(round(5.0 * u))), cv2.LINE_AA)
        corners = np.zeros(sh, np.float32)
        for c in (61, 291):                                # the corners of the mouth: smile lines
            cv2.circle(corners, tuple(int(round(v)) for v in self.pts[c]), int(round(7.0 * u)), 1.0, -1, cv2.LINE_AA)
        self.creases = np.minimum(1.0, np.maximum.reduce([dilate(nose, 1.5 * u), dilate(glab, 1.5 * u), folds,
                                                          dilate(self.lips, 4.5 * u), corners]))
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
        self.across = (float(-up[1]), float(up[0]))        # the direction of the brow line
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


# ----------------------------------------------------------------------------------------------------------------
# Mending: spots and stray hairs
# ----------------------------------------------------------------------------------------------------------------
def heal(rgb, mask, clean, u):
    """Mends the pixels of `mask` (0 or 1) from the skin around them.

    The colour comes from the nearest clean skin (`clean`, 0 or 1) on every side; the grain - pores, the noise of the
    camera - is borrowed from clean skin a little way off, so the mended place is not smoother than its surroundings.
    Returns the mended picture; outside the feathered mask it equals `rgb` exactly."""
    hole = (mask > 0.5).astype(np.float32)
    src = clean * (1.0 - dilate(hole, 1.0))
    fill = None
    for sigma in (4.8 * u, 2.4 * u, 1.2 * u, 0.6 * u):                 # coarse first, the finest that has support wins
        f, wsum = ncblur(rgb, src, sigma)
        if fill is None:
            fill = f
        else:
            t = smoothstep(wsum, 0.18, 0.32)[..., None]
            fill = fill * (1.0 - t) + f * t
    # the grain of clean skin, from several directions; a pixel takes the first source that is clean
    smooth, _ = ncblur(rgb, clean, 0.7 * u)
    grain_src = rgb - smooth
    # grain is small; what is large in this difference is the edge of a shadow or of a nostril, and must not be copied
    sel = src > 0.5
    if int(sel.sum()) > 50:
        lim = 3.0 * 1.4826 * float(np.median(np.abs(grain_src[sel]))) + 1e-4
        grain_src = np.clip(grain_src, -lim, lim)
    grain_src = grain_src * src[..., None]
    grain = np.zeros_like(rgb)
    have = np.zeros(rgb.shape[:2], np.float32)
    d = max(3, int(round(2.5 * u)))
    for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d), (d, d), (-d, -d), (2 * d, -d), (-2 * d, d)):
        m = np.float32([[1, 0, dx], [0, 1, dy]])
        g = cv2.warpAffine(grain_src, m, (rgb.shape[1], rgb.shape[0]), flags=cv2.INTER_NEAREST, borderValue=0)
        ok = cv2.warpAffine(src, m, (rgb.shape[1], rgb.shape[0]), flags=cv2.INTER_NEAREST, borderValue=0)
        take = ok * (1.0 - have)
        grain += g * take[..., None]
        have = np.maximum(have, ok)
        if float((hole * (1.0 - have)).sum()) < 1.0:
            break
    soft = np.clip(gauss(dilate(hole, 1.0), 0.8) * 1.5 - 0.1, 0.0, 1.0)[..., None]
    return rgb * (1.0 - soft) + (fill + grain) * soft, soft[..., 0]


_DEBUG = None           # a developer's hook (tools/portrait): a list here collects the measures of every candidate


def _spot_pass(region, k):
    """One search for small round marks on the skin at the sensitivity k (0..1).
    Returns (mask of spots, mask of moles, number of spots, number of moles), the masks as uint8 0/1."""
    u, skin = region.u, region.skin_hard
    zero = np.zeros(region.shape, np.uint8)
    sel = skin > 0.5
    if int(sel.sum()) < 400:
        return zero, zero.copy(), 0, 0
    L, a = region.lab[..., 0], region.lab[..., 1]
    Ls, _ = ncblur(L, skin, 0.35 * u)
    As, _ = ncblur(a, skin, 0.35 * u)
    Lb, _ = ncblur(L, skin, 2.5 * u)
    Ab, _ = ncblur(a, skin, 2.5 * u)
    dL, dA = (Ls - Lb) * skin, (As - Ab) * skin
    sL = 1.4826 * float(np.median(np.abs(dL[sel] - np.median(dL[sel])))) + 1e-3
    sA = 1.4826 * float(np.median(np.abs(dA[sel] - np.median(dA[sel])))) + 1e-3
    t_a = max(1.4, (4.5 - 2.5 * k) * sA)                   # how much redder than the skin around
    t_l = max(1.6, (5.0 - 2.5 * k) * sL)                   # how much darker
    red, dark = dA > t_a, dL < -t_l
    # how much of the skin around is dark specks: on stubble (and on freckles) it is a lot
    specks = gauss((dark & sel).astype(np.float32), 3.0 * u) / np.maximum(gauss(skin, 3.0 * u), 0.05)
    # not at the rim of the skin and not beside hair: the tips of a fringe look like dark spots
    inner = (erode(skin, 1.5 * u) > 0.5) & (dilate(region.hairmass, 2.5 * u) < 0.5)
    cand = ((red | dark) & inner & (region.no_mend < 0.5)).astype(np.uint8)
    cand = cv2.morphologyEx(cand, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, lbl, st, _ = cv2.connectedComponentsWithStats(cand, 8)
    out, kept = zero, zero.copy()
    H, W = region.shape
    a_min, a_max = 0.5 * u * u, 70.0 * u * u               # from a speck to a big pimple; a blotch is not a spot
    spots = moles = 0
    for i in range(1, n):
        area = int(st[i, cv2.CC_STAT_AREA])
        if area < a_min or area > a_max:
            continue
        bw, bh = int(st[i, cv2.CC_STAT_WIDTH]), int(st[i, cv2.CC_STAT_HEIGHT])
        if max(bw, bh) > 3.0 * min(bw, bh) or area < 0.38 * bw * bh:
            continue                                       # long or ragged: a hair, a crease - not a spot
        x, y = int(st[i, cv2.CC_STAT_LEFT]), int(st[i, cv2.CC_STAT_TOP])
        m = lbl[y:y + bh, x:x + bw] == i
        m_dl, m_da = float(dL[y:y + bh, x:x + bw][m].mean()), float(dA[y:y + bh, x:x + bw][m].mean())
        field = float(Lb[y:y + bh, x:x + bw][m].mean())
        if m_dl < -max(5.0, 0.18 * field) or (area >= 1.5 * u * u and m_dl < -max(4.0, 0.12 * field) and m_da < 0.8 * t_a):
            kept[y:y + bh, x:x + bw][m] = 1                # clearly darker than the skin: a mole - it stays
            moles += 1
            continue
        # A spot stands out from the skin on EVERY side. The shady side of the nose or of a fold is dark and reddish
        # too, but the shade goes on along it: there the "spot" is only the darkest bit of an edge.
        pad = int(round(2.2 * u)) + 1
        bx0, by0, bx1, by1 = max(0, x - pad), max(0, y - pad), min(W, x + bw + pad), min(H, y + bh + pad)
        cm = lbl[by0:by1, bx0:bx1] == i
        far = cv2.distanceTransform((~cm).astype(np.uint8), cv2.DIST_L2, 3)
        ring = (far > 0.6 * u) & (far <= 2.0 * u) & sel[by0:by1, bx0:bx1]
        cys, cxs = np.nonzero(cm)
        rys, rxs = np.nonzero(ring)
        quad = ((np.arctan2(rys - cys.mean(), rxs - cxs.mean()) + np.pi) / (0.5 * np.pi)).astype(np.int32) % 4
        l_ring, a_ring = Ls[by0:by1, bx0:bx1][ring], As[by0:by1, bx0:bx1][ring]
        # (the median of a side: another spot close by must not make a whole side "red")
        sides = [(float(np.median(l_ring[quad == q])), float(np.median(a_ring[quad == q]))) for q in range(4)
                 if int((quad == q).sum()) >= 6]
        if len(sides) < 3:
            continue                                       # no skin around it to compare with
        l_spot, a_spot = float(Ls[by0:by1, bx0:bx1][cm].mean()), float(As[by0:by1, bx0:bx1][cm].mean())
        darker = min(v[0] for v in sides) - l_spot
        redder = a_spot - max(v[1] for v in sides)
        if _DEBUG is not None:
            _DEBUG.append((x + bw // 2, y + bh // 2, area / (u * u), m_dl, m_da, darker / t_l, redder / t_a,
                           float(region.creases[y:y + bh, x:x + bw][m].mean()), float(specks[y:y + bh, x:x + bw][m].mean())))
        if max(0.0, darker / t_l) + max(0.0, redder / t_a) < 0.5:
            continue                                       # one of its sides is as dark and as red: the edge of a shade
        if darker < -1.2 * t_l:
            continue                                       # something much darker lies right beside it: a hair, a shade
        if m_dl > 1.5:
            continue                                       # lighter than the skin around: a lit rim, not a spot
        if redder < 0.8 * t_a and float(specks[y:y + bh, x:x + bw][m].mean()) > 0.06:
            continue                                       # one dark speck among many: stubble, freckles
        if m_dl < -0.5 * field:
            continue                                       # as dark as a hole: not skin at all
        if m_da < t_a and float(region.creases[y:y + bh, x:x + bw][m].mean()) > 0.5:
            continue                                       # dark but not red, beside the nose or the mouth: a shadow
        out[y:y + bh, x:x + bw][m] = 1
        spots += 1
    return out, kept, spots, moles


def find_spots(region, strength):
    """Pimples, red marks and small dark specks on the skin. Moles stay: a mole is dark and not red.

    Returns (mask of what to mend, info, mask of the moles that stay). Each place is judged against the skin right
    around it, so shade and blush do not count. The moles are looked for at one fixed sensitivity, whatever the
    slider says - also when the slider is at 0 - because other effects must know where they are."""
    u = region.u
    k = max(0.0, strength) / 100.0
    out, kept, spots, moles = _spot_pass(region, max(k, 0.6))
    if strength <= 0:
        out, spots = np.zeros(region.shape, np.uint8), 0
    elif k < 0.6:
        out, _, spots, _ = _spot_pass(region, k)
        out = out & (1 - kept)
    mask = dilate(out.astype(np.float32), 0.45 * u + 0.5) if spots else np.zeros(region.shape, np.float32)
    mole_mask = dilate(kept.astype(np.float32), 0.45 * u + 0.5) if moles else np.zeros(region.shape, np.float32)
    mask = mask * (1.0 - mole_mask)
    return mask, {"spots": spots, "moles_kept": moles}, mole_mask


N_DIRS = 12
FUZZ_MAX = 0.058


def _line_kernels(sigma_n):
    """Second-derivative-across, Gaussian-along kernels: each answers to a thin line of one direction."""
    sigma_t = 3.5 * sigma_n
    half = int(math.ceil(3.0 * sigma_t))
    ys, xs = np.mgrid[-half:half + 1, -half:half + 1].astype(np.float32)
    out = []
    for i in range(N_DIRS):
        th = math.pi * i / N_DIRS
        t = xs * math.cos(th) + ys * math.sin(th)          # along the line
        nn = -xs * math.sin(th) + ys * math.cos(th)        # across it
        g = (nn * nn / sigma_n ** 4 - 1.0 / sigma_n ** 2) * np.exp(-nn * nn / (2 * sigma_n ** 2)) * np.exp(-t * t / (2 * sigma_t ** 2))
        g -= g.mean()
        g /= np.abs(g).sum()
        out.append(g.astype(np.float32))
    return out


def _ridges(rel, sigma_n):
    """(answer, direction index, thin-ridge flag) of the line filter: the answer of the best direction at each
    pixel, and whether the pixel is the crest of its line (no neighbour across the line answers more)."""
    resp = np.stack([cv2.filter2D(rel, cv2.CV_32F, kn, borderType=cv2.BORDER_REFLECT) for kn in _line_kernels(sigma_n)])
    idx = resp.argmax(axis=0).astype(np.uint8)
    best = resp.max(axis=0)
    crest = np.zeros(best.shape, bool)
    h, w = best.shape
    pad = np.pad(best, 1, mode="edge")
    for i in range(N_DIRS):
        th = math.pi * i / N_DIRS
        dx, dy = int(round(-math.sin(th))), int(round(math.cos(th)))          # one step across the line
        a = pad[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
        b = pad[1 - dy:1 - dy + h, 1 - dx:1 - dx + w]
        crest |= (idx == i) & (best >= a) & (best >= b)
    return best, idx, crest


def _find_hairs(region, strength, dbg=None):
    """Stray hairs that lie on the skin, as a mask: thin, long, sharp dark lines. A lock, a fringe, a beard, lashes
    and brows are not stray hairs. The fine relief of the skin answers the same filter in short bits of every
    direction; a hair is an answer that keeps its direction for a long way. A crease of the skin is long too, but
    it is wide and soft: it answers a wide filter more than the thin one."""
    info = {"hairs": 0}
    if strength <= 0:
        return np.zeros(region.shape, np.float32), info
    u, skin = region.u, region.skin_hard
    sel = skin > 0.5
    if int(sel.sum()) < 400:
        return np.zeros(region.shape, np.float32), info
    k = strength / 100.0
    y = luma(region.rgb)
    field, _ = ncblur(y, skin, 2.0 * u)
    rel = (y / np.maximum(field, 0.02) - 1.0) * skin
    s_fine = max(0.7, 0.24 * u)
    best, idx, crest = _ridges(rel, s_fine)
    wide = _ridges(rel, 2.6 * s_fine)[0]
    noise = 1.4826 * float(np.median(np.abs(best[sel] - np.median(best[sel])))) + 1e-6
    t_lo, t_hi = (3.6 - 1.5 * k) * noise, (7.1 - 3.5 * k) * noise
    near = (erode(skin, 1.5 * u) > 0.5) & (region.no_mend < 0.5) & (region.creases < 0.5)
    near &= dilate(region.hairmass, 1.5 * u) < 0.5
    near &= dilate(region.blobs, 1.0 * u) < 0.5            # a mole or a spot is not a piece of a hair
    thin = crest & (best > t_lo) & near
    run = 8.0 * u                                          # a hair keeps its direction at least this far
    three = np.ones((3, 3), np.uint8)
    lines = np.zeros(region.shape, bool)
    for j in range(N_DIRS):
        d = (idx.astype(np.int16) - j) % N_DIRS
        part = thin & ((d <= 1) | (d >= N_DIRS - 1))
        n, lbl, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(part.astype(np.uint8), three), 8)
        if n <= 1:
            continue
        diag = np.hypot(st[:, cv2.CC_STAT_WIDTH], st[:, cv2.CC_STAT_HEIGHT])
        count = np.bincount(lbl[part], minlength=n)        # crest pixels of each piece
        # one line: long, covered without big gaps, and not several lines side by side
        good = (diag >= run) & (count >= 0.7 * diag) & (count <= 1.7 * diag)
        good[0] = False
        if good.any():
            lines |= part & good[lbl]
    # A lock is not stray hairs, it stays: there the hair hides the skin, so the place as a whole is darker than
    # the skin around it. (A veil of thin hairs over a cheek is many hairs, but the skin shows through.)
    wide_field, _ = ncblur(y, skin, 7.0 * u)
    band = gauss(y, 1.2 * u) / np.maximum(wide_field, 0.02)
    bundle = dilate(((band < 0.87) & sel).astype(np.float32), 1.2 * u) > 0.5
    # A place that is all SHORT fine lines - down on a cheek in side light, stubble, the edge of a short haircut -
    # is not a place with a stray hair on it: what looks like a long line there is a chain of short ones.
    fuzz = gauss((thin & ~lines).astype(np.float32), 2.0 * u)
    if dbg is not None:
        dbg.update(thin=thin, runs=lines.copy(), bundle=bundle, best=best / noise, near=near)
    lines &= ~bundle
    # Where the hairs lie so close that little skin is left between them, there is nothing sound to mend them from:
    # that is the edge of the hair, or a tuft. Only the hairs with clean skin beside them are mended.
    crowd = dilate((gauss(lines.astype(np.float32), 1.5 * u) > 0.17).astype(np.float32), 1.0 * u) > 0.5
    lines &= ~crowd
    n, lbl, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(lines.astype(np.uint8), three), 8)
    out = np.zeros(region.shape, np.uint8)
    for i in range(1, n):
        x, yy, bw, bh = (int(st[i, c]) for c in (cv2.CC_STAT_LEFT, cv2.CC_STAT_TOP, cv2.CC_STAT_WIDTH, cv2.CC_STAT_HEIGHT))
        diag = math.hypot(bw, bh)
        if diag < (18.0 - 9.0 * k) * u:
            continue                                       # short: a crumb left by a lock, or no hair at all
        m = (lbl[yy:yy + bh, x:x + bw] == i) & lines[yy:yy + bh, x:x + bw]
        f = best[yy:yy + bh, x:x + bw][m]
        if f.size < 8:
            continue
        peak = float(np.percentile(f, 90))
        ratio = float(np.median(f)) / float(np.median(np.maximum(wide[yy:yy + bh, x:x + bw][m], 1e-6)))
        fz = float(fuzz[yy:yy + bh, x:x + bw][m].mean())
        if dbg is not None:
            dbg.setdefault("comps", []).append((diag / u, peak / noise, ratio, fz, x, yy))
        if fz > FUZZ_MAX:
            continue                                       # the place is fuzzy: down, stubble - not a stray hair
        if peak < t_hi and not (peak >= 0.75 * t_hi and diag >= 14.0 * u):
            continue                                       # faint: only a long one is surely a hair
        if ratio < 1.3:
            continue                                       # wide and soft: a crease of the skin, not a hair
        if float(region.forehead[yy:yy + bh, x:x + bw][m].mean()) > 0.5:
            ys_, xs_ = np.nonzero(m)
            cov = np.cov(np.stack([xs_, ys_]).astype(np.float64))
            evals, evecs = np.linalg.eigh(cov)
            main = evecs[:, 1]                             # the direction the line runs in
            if evals[1] > 9.0 * max(evals[0], 1e-6) and abs(main[0] * region.across[0] + main[1] * region.across[1]) > 0.94:
                continue                                   # straight along the brows: a line of the forehead
        out[yy:yy + bh, x:x + bw][m] = 1
        info["hairs"] += 1
    mask = dilate(out.astype(np.float32), 0.12 * u + 1.3)
    return mask, info


# ----------------------------------------------------------------------------------------------------------------
# Wide corrections: even tone, shine, under the eyes. Each returns what to ADD to the picture.
# ----------------------------------------------------------------------------------------------------------------
def even_tone(rgb, region, strength):
    """Blotches go, pores stay. The picture is split into three: the large forms (light and shade of the face), the
    middle (patches of redness, unevenness - a few px to a few tens of px wide) and the fine grain (pores, hairs).
    Only the middle is turned down, and only its quiet part: a mole, a fold, the edge of a shadow are loud and keep
    their shape. Nothing is blurred."""
    if strength <= 0:
        return np.zeros_like(rgb)
    u, w = region.u, region.skin
    k = strength / 100.0
    fine, _ = ncblur(rgb, region.skin_hard, 0.55 * u)
    large, _ = ncblur(rgb, region.skin_hard, 5.0 * u)
    mid = fine - large
    y_mid = luma(mid)
    c_mid = mid - y_mid[..., None]                         # the colour part of the middle: redness, sallow patches
    t_y, t_c = 0.035, 0.030                                # "quiet" is below about 9 levels of 255
    d_y = -0.75 * k * t_y * np.tanh(y_mid / t_y)
    d_c = -min(1.0, 1.05 * k) * t_c * np.tanh(c_mid / t_c)
    return (d_y[..., None] + d_c) * w[..., None]


def tame_shine(rgb, region, strength):
    """Shine: where the skin glares, it is brought back toward the lightness and the colour of the skin beside it.
    The glare keeps its place and its shape (it models the face); it only stops being a white patch."""
    if strength <= 0:
        return np.zeros_like(rgb)
    u, w = region.u, region.skin
    k = strength / 100.0
    sel = region.skin_hard > 0.5
    y = luma(rgb)
    ys, _ = ncblur(y, region.skin_hard, 0.9 * u)
    med, hi = float(np.median(ys[sel])), float(np.percentile(ys[sel], 97))
    if hi - med < 0.06:
        return np.zeros_like(rgb)                          # no glare on this face
    knee = med + 0.45 * (hi - med)
    excess = np.maximum(ys - knee, 0.0)
    # glare is less saturated than skin: measure it, so that a fair forehead in full light is not taken for shine
    mx, mn = rgb.max(axis=2), rgb.min(axis=2)
    sat = (mx - mn) / np.maximum(mx, 0.02)
    sat_s, _ = ncblur(sat, region.skin_hard, 0.9 * u)
    sat_ref = float(np.median(sat_s[sel]))
    glare = smoothstep(sat_ref - sat_s, 0.02, 0.12) * smoothstep(excess, 0.0, 0.06)
    d_y = -0.6 * k * excess * glare
    # colour: toward the hue of the skin at this lightness
    ref = np.median(rgb[sel], axis=0)
    ref = ref / max(1e-6, float(luma(ref)))
    target = ref[None, None, :] * np.clip(y + d_y, 0, 1)[..., None]
    out = rgb + d_y[..., None]
    out = out + (target - out) * (0.55 * k * glare)[..., None]
    return (out - rgb) * w[..., None]


def lift_under_eyes(rgb, region, strength):
    """Under the eyes: the dark, bluish band below the lower lid is brought toward the lightness and the colour of
    the cheek under it. Only the smooth part moves - the skin there keeps every line and pore."""
    if strength <= 0:
        return np.zeros_like(rgb)
    u = region.u
    k = strength / 100.0
    zone = gauss(region.under_eyes, 1.6 * u) * region.skin * (1.0 - smoothstep(dilate(region.eyes, 1.2 * u), 0.0, 1.0))
    if float(zone.sum()) < 20:
        return np.zeros_like(rgb)
    smooth, _ = ncblur(rgb, region.skin_hard, 2.2 * u)
    # the cheek just below the band is the reference
    ring = np.clip(dilate(region.under_eyes, 5.0 * u) - dilate(region.under_eyes, 1.5 * u), 0, 1) * region.skin_hard
    ring = ring * (1.0 - dilate(region.eyes, 6.0 * u))
    ref, wsum = ncblur(rgb, ring, 4.0 * u)
    ok = (wsum > 0.03)[..., None]
    delta = np.where(ok, ref - smooth, 0.0)
    dy = luma(delta)
    delta = np.where((dy > 0)[..., None], delta, 0.0)       # only lighten: a band that is already light is left alone
    delta = np.clip(delta, -0.12, 0.12)
    return 0.7 * k * delta * zone[..., None]


# ----------------------------------------------------------------------------------------------------------------
# Eyes and teeth
# ----------------------------------------------------------------------------------------------------------------
def brighten_eyes(rgb, region, strength):
    """(what to add, mask): a little more light and clarity inside the eye opening; the white loses some red."""
    if strength <= 0:
        return np.zeros_like(rgb), np.zeros(region.shape, np.float32)
    u = region.u
    k = strength / 100.0
    m = gauss(erode(region.eyes, 0.35 * u), 0.5 * u)
    if float(m.sum()) < 12:
        return np.zeros_like(rgb), np.zeros(region.shape, np.float32)
    y = luma(rgb)
    sharp = rgb - gauss(rgb, 0.6 * u)
    out = rgb + 0.6 * k * sharp                            # clarity: the iris pattern, the lash line
    out = out * (1.0 + 0.10 * k)                           # light
    # the white of the eye: bright and pale pixels of the opening lose a part of their colour cast
    sel = region.eyes > 0.5
    if int(sel.sum()) > 12:
        thr = float(np.percentile(y[sel], 60))
        white = smoothstep(y, thr, thr + 0.08)
        grey = luma(out)[..., None]
        out = out + (grey - out) * (0.35 * k * white)[..., None]
    return (np.clip(out, 0, 1) - rgb) * m[..., None], m


def whiten_teeth(rgb, region, strength):
    """(what to add, mask): teeth less yellow and a little lighter. Lips, gums and the dark of the mouth are not teeth."""
    if strength <= 0:
        return np.zeros_like(rgb), np.zeros(region.shape, np.float32)
    u = region.u
    k = strength / 100.0
    sel = region.mouth > 0.5
    if int(sel.sum()) < 6.0 * u * u:
        return np.zeros_like(rgb), np.zeros(region.shape, np.float32)       # the mouth is closed
    lab = region.lab
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    lips_sel = (region.lips > 0.5) & ~sel
    a_lips = float(np.median(a[lips_sel])) if int(lips_sel.sum()) > 20 else 25.0
    l_hi = float(np.percentile(L[sel], 85))
    teeth = sel & (L > 0.62 * l_hi) & (a < 0.55 * a_lips) & (b > -2.0)
    if int(teeth.sum()) < 3.0 * u * u:
        return np.zeros_like(rgb), np.zeros(region.shape, np.float32)
    m = gauss(teeth.astype(np.float32), 0.35 * u) * gauss(region.mouth, 0.3 * u)
    lab2 = lab.copy()
    lab2[..., 2] = b - 0.55 * k * np.maximum(b - 2.0, 0.0)  # less yellow
    lab2[..., 1] = a - 0.35 * k * np.maximum(a, 0.0)        # less red
    lab2[..., 0] = np.minimum(100.0, L + 6.0 * k * (1.0 - L / 100.0) * 2.0)
    out = from_lab(lab2)
    return (out - rgb) * m[..., None], m


# ----------------------------------------------------------------------------------------------------------------
# One face
# ----------------------------------------------------------------------------------------------------------------
def retouch_face(rgb, face, params=None):
    """Retouches one face of the frame `rgb` (float32 RGB 0..1, or 8 / 16 bit as Photoshop gives it; never changed).

    Returns {"rect": (x0, y0, x1, y1) of the region in the frame, "layers": {name: (rgb, alpha)}, "info": {...}};
    each layer is the size of the region, its alpha is 0..1 and is zero where the layer has nothing to say."""
    p = dict(DEFAULTS)
    p.update({k: float(v) for k, v in (params or {}).items() if k in DEFAULTS})
    region = Region(rgb, face)
    src = region.rgb
    info = {"u": round(region.u, 2), "skin_px": int((region.skin_hard > 0.5).sum())}
    layers = {}
    if info["skin_px"] < 400:
        info["note"] = "no skin found"
        return {"rect": (region.x0, region.y0, region.x1, region.y1), "layers": layers, "info": info}
    # 1. what is mended
    spots, i1, moles = find_spots(region, p["spots"])
    region.blobs = np.maximum(spots, moles)
    hairs, i2 = find_hairs(region, p["hairs"])
    hairs = hairs * (1.0 - moles)                          # a mole stays, whatever lies across it
    info.update(i1)
    info.update(i2)
    mend = np.maximum(spots, hairs)
    if float(mend.sum()) > 0:
        healed, soft = heal(src, mend, region.skin_hard * (1.0 - mend), region.u)
    else:
        healed, soft = src, np.zeros(region.shape, np.float32)
    # 2. the wide corrections, computed on the mended picture
    wide = even_tone(healed, region, p["tone"])
    wide = wide + tame_shine(healed + wide, region, p["shine"])
    wide = wide + lift_under_eyes(healed + wide, region, p["undereye"])
    if float(moles.sum()) > 0:
        wide = wide * (1.0 - np.clip(gauss(dilate(moles, 0.3 * region.u), 0.3 * region.u) * 1.3, 0, 1))[..., None]   # a mole stays as it is
    w_alpha = np.clip(gauss((np.abs(wide).max(axis=2) > 0.25 / 255.0).astype(np.float32), 0.6 * region.u) * 1.5, 0, 1)
    w_alpha = w_alpha * (region.skin > 0.01)
    if float(w_alpha.sum()) > 1:
        layers["skin"] = (np.clip(src + wide, 0, 1), w_alpha)
    if float(soft.sum()) > 1:
        layers["defects"] = (np.clip(healed + wide, 0, 1), soft)
    # 3. eyes and teeth
    d_eyes, m_eyes = brighten_eyes(src, region, p["eyes"])
    d_teeth, m_teeth = whiten_teeth(src, region, p["teeth"])
    m = np.clip(np.maximum(m_eyes, m_teeth), 0, 1)
    info["teeth"] = bool(float(m_teeth.sum()) > 1)
    if float(m.sum()) > 1:
        # the additions already carry their masks; the layer is the result itself, shown where the masks are
        res = src + d_eyes + d_teeth
        strong = np.maximum(m, 1e-3)[..., None]
        layers["eyes"] = (np.clip(src + (res - src) / strong, 0, 1), m)
    return {"rect": (region.x0, region.y0, region.x1, region.y1), "layers": layers, "info": info}


def composite(rgb, result):
    """The frame with the layers of one face laid over it in their order - what Photoshop will show."""
    x0, y0, x1, y1 = result["rect"]
    out = rgb.copy()
    part = out[y0:y1, x0:x1]
    for name in ("skin", "defects", "eyes"):
        if name in result["layers"]:
            layer, alpha = result["layers"][name]
            part[...] = part * (1.0 - alpha[..., None]) + layer * alpha[..., None]
    return out


class _Small:
    """A region shrunk for a search: the same masks at a smaller size (only what the search reads)."""

    def __init__(self, region, k):
        h, w = region.shape
        size = (max(8, int(round(w * k))), max(8, int(round(h * k))))

        def sm(a):
            return cv2.resize(a, size, interpolation=cv2.INTER_AREA)

        self.u = region.u * size[0] / float(w)
        self.rgb = sm(region.rgb)
        self.shape = self.rgb.shape[:2]
        for name in ("skin_hard", "no_mend", "creases", "hairmass", "forehead", "nostrils", "blobs"):
            setattr(self, name, (sm(getattr(region, name)) > 0.5).astype(np.float32))
        self.across = region.across


def find_hairs(region, strength, dbg=None):
    """Stray hairs on the skin of the face, as a mask of the region. A big face is searched at the size at which a
    hair is a line one or two pixels wide - the filters are made for that - and the mask is enlarged afterwards."""
    if region.u <= 5.5 or strength <= 0:
        return _find_hairs(region, strength, dbg)
    k = 4.5 / region.u
    mask, info = _find_hairs(_Small(region, k), strength, dbg)
    h, w = region.shape
    big = cv2.resize(mask, (w, h), interpolation=cv2.INTER_LINEAR)
    return (big > 0.35).astype(np.float32), info


# ----------------------------------------------------------------------------------------------------------------
# A whole frame: every face, and the layers as Photoshop wants them
# ----------------------------------------------------------------------------------------------------------------
LAYER_ORDER = ("skin", "defects", "eyes")        # bottom first


def frame_for_finder(img):
    """An 8-bit BGR copy of the frame for the face models (they are OpenCV's and want BGR)."""
    rgb = img[..., :3]
    if rgb.dtype == np.uint16:
        rgb = np.minimum(rgb >> 7, 255).astype(np.uint8)
    elif rgb.dtype != np.uint8:
        rgb = from_unit(rgb, np.uint8)
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def retouch_frame(img, finder, params=None, only=None, progress=None):
    """Retouches every face of a frame - or only the people named in `only` (numbers from 1, left to right).

    `img` is (H, W, 3 or 4) RGB(A), 8 or 16 bit as Photoshop gives it, or float 0..1; it is never changed.
    Returns (people, layers):
      people - left to right: {"n", "box": [x0, y0, x1, y1] of the face, "done": bool, "info": {...}};
      layers - in the order they must lie, bottom first: {"person", "kind", "left", "top", "width", "height",
               "rgba"}; "rgba" has the type of `img`, is cut to where the layer has something to say and is
               transparent everywhere else.
    """
    def say(pct, text):
        if progress is not None:
            progress(int(pct), text)

    say(5, "Шукаю обличчя...")
    faces = finder.find(frame_for_finder(img))
    wanted = None if only is None else {int(v) for v in only}
    dtype = img.dtype
    full = FULL.get(np.dtype(dtype), 1.0)
    people, layers = [], []
    todo = [n for n in range(1, len(faces) + 1) if wanted is None or n in wanted]
    for n, face in enumerate(faces, start=1):
        x, y = face.pts[:, 0], face.pts[:, 1]
        person = {"n": n, "box": [int(x.min()), int(y.min()), int(math.ceil(x.max())), int(math.ceil(y.max()))],
                  "done": False, "info": {}}
        people.append(person)
        if n not in todo:
            continue
        say(10 + 85 * todo.index(n) // max(1, len(todo)), f"Ретушую обличчя {n} з {len(faces)}...")
        res = retouch_face(img, face, params)
        person["done"], person["info"] = True, res["info"]
        x0, y0 = res["rect"][0], res["rect"][1]
        for kind in LAYER_ORDER:
            if kind not in res["layers"]:
                continue
            rgb, alpha = res["layers"][kind]
            a_int = np.rint(np.clip(alpha, 0.0, 1.0) * full) if full != 1.0 else alpha
            ys, xs = np.nonzero(a_int > 0)
            if ys.size == 0:
                continue
            t, b, l, r = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
            rgba = np.empty((b - t, r - l, 4), dtype)
            rgba[..., :3] = from_unit(rgb[t:b, l:r], dtype)
            rgba[..., 3] = from_unit(alpha[t:b, l:r], dtype)
            layers.append({"person": n, "kind": kind, "left": x0 + l, "top": y0 + t, "width": r - l, "height": b - t,
                           "rgba": rgba})
    say(97, "Готово")
    return people, layers


def lay_over(img, layers):
    """The frame with the layers laid over it the way Photoshop lays ordinary layers - for checks and pictures.
    Returns float32 RGB 0..1."""
    out = to_unit(img[..., :3]).copy()
    for layer in layers:
        t, l = layer["top"], layer["left"]
        b, r = t + layer["height"], l + layer["width"]
        rgba = to_unit(layer["rgba"])
        a = rgba[..., 3:4]
        out[t:b, l:r] = out[t:b, l:r] * (1.0 - a) + rgba[..., :3] * a
    return out

