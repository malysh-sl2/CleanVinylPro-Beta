"""The retouch of a frame: where the skin is, what is wrong on it, and the layers that mend it.

Everything here is ordinary image arithmetic (NumPy, OpenCV) on the processor; the only models are the two of
faces.py that find a face and its landmarks (and the small one of whois.py that says who it is). A frame is float32
RGB in 0..1 (the values of the document, gamma and all - nothing is converted). Lengths are measured in `u`, one
hundredth of the size of a face, so a face of 300 px and a face of 1500 px get the same treatment. A frame may also
be given as Photoshop gives it - 8 bit (0..255) or 16 bit (0..32768): only pieces of it are turned into float.

What comes out (retouch_frame) are layers for the whole frame, to be laid over the photo:
  "defects"   - the spots and the stray hairs of every face, mended: an ordinary layer of pixels;
  one layer for each correction that has a slider - even tone, smoothness, shine, under the eyes, eyes, teeth, and
  the tone and the smoothness of the skin of the body - in the blend mode Linear Light, holding the correction at
  full strength. The opacity of such a layer IS the slider: moving it needs no computation at all.
The photo itself is never changed, and nothing outside these layers is touched.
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

# The standard values are a retoucher's: clean the skin, keep its texture, keep the light. So the two sliders that
# take texture away («Гладкість», «Тіло: гладкість») and the one that takes light away («Блиск») stand at 0.
DEFAULTS = {"spots": 60, "hairs": 50, "tone": 60, "smooth": 0, "shine": 0, "undereye": 30, "eyes": 20, "teeth": 30,
            "body_tone": 60, "body_smooth": 0}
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


def soft_inside(hard, width):
    """`hard` (0 or 1) with a rim that is soft on the INSIDE: next to nothing at every rim of it - the outline, a
    hole, a bay - and 1 from `width` px inward. A correction weighted by it ends nowhere in a step. (A blurred
    mask does not do that: at a rim it is one half, and beside a small hole - a glint that has not the colour of
    skin - much more, so the skin evened around the glint ended in a line.) The side of the picture is no rim."""
    d = cv2.distanceTransform((hard > 0.5).astype(np.uint8), cv2.DIST_L2, 3)
    return smoothstep(d, 0.0, float(width)).astype(np.float32)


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
        self.skin_px = int((face > 0.5).sum())
        # how deep inside the oval a pixel is: a correction that must not stop in a line at the oval fades with it
        deep = cv2.distanceTransform((self.oval > 0.5).astype(np.uint8), cv2.DIST_L2, 3)
        self.inner = smoothstep(deep, 0.0, 5.0 * u)
        # until attach() says more, the skin of this piece of the frame is the skin of the face
        self.wide_hard, self.wide = self.skin_hard, self.skin
        far = cv2.distanceTransform((self.oval <= 0.5).astype(np.uint8), cv2.DIST_L2, 3)
        self.near = (1.0 - smoothstep(far, 0.0, 14.0 * u)).astype(np.float32)

    def attach(self, skin):
        """Takes in what the whole frame knows (FrameSkin). `wide_hard` and `wide` become ALL the skin in this piece
        of the frame - the face, and the ears, the neck, a hand beside it: the oval of the landmarks is not where
        skin ends, and a correction that stops at it leaves a line across a cheek (0.1.0 did, between a cheek and an
        ear). `near` says how much a pixel belongs to this face: 1 on it, fading to 0 within 14u around it; beyond,
        the skin belongs to the body."""
        u = self.u
        ext = skin.piece(self.lab, self.x0, self.y0, u) * (erode(self.oval, 1.0 * u) < 0.5) * (self.keep < 0.5)
        self.wide_hard = np.maximum(self.skin_hard, ext.astype(np.float32))
        wide = np.clip(gauss(self.wide_hard, 0.6 * u), 0, 1) * self.wide_hard
        # inside the oval a correction may stop at the lips or at an eyebrow - their own edge hides it; beyond the
        # oval the skin is told by its colour, and there a rim can lie in the middle of smooth skin
        self.wide = wide * self.inner + np.minimum(wide, soft_inside(self.wide_hard, 1.5 * u)) * (1.0 - self.inner)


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


def _spot_pass(region, k, speck=0.0):
    """One search for small round marks on the skin at the sensitivity k (0..1). A dark mark smaller than `speck`
    (in u²) is a speck to be cleaned like any spot; a larger one is a mole.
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
        if area >= speck * u * u and (m_dl < -max(5.0, 0.18 * field)
                                      or (area >= 1.5 * u * u and m_dl < -max(4.0, 0.12 * field) and m_da < 0.8 * t_a)):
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


SPECK = 1.0             # u²: a dark mark smaller than this is a speck (about 2 mm across on a real face), not a mole


def find_spots(region, strength):
    """Pimples, red marks and small dark specks on the skin. Moles stay: a mole is dark, not red, and not tiny.

    Returns (mask of what to mend, info, mask of the moles that stay). Each place is judged against the skin right
    around it, so shade and blush do not count. The moles are looked for at one fixed sensitivity, whatever the
    slider says - also when the slider is at 0 - because other effects must know where they are. What counts as
    tiny grows with the slider: at 0 every dark mark is a mole, from the standard 60 on a dark mark under SPECK is
    cleaned (a retoucher's «чистка» takes the small dark dots and leaves the moles a face is known by)."""
    u = region.u
    k = max(0.0, strength) / 100.0
    speck = SPECK * min(1.0, k / 0.6)
    out, kept, spots, moles = _spot_pass(region, max(k, 0.6), speck)
    if strength <= 0:
        out, spots = np.zeros(region.shape, np.uint8), 0
    elif k < 0.6:
        out, _, spots, _ = _spot_pass(region, k, speck)
        out = out & (1 - kept)
    mask = dilate(out.astype(np.float32), 0.45 * u + 0.5) if spots else np.zeros(region.shape, np.float32)
    mole_mask = dilate(kept.astype(np.float32), 0.45 * u + 0.5) if moles else np.zeros(region.shape, np.float32)
    mask = mask * (1.0 - mole_mask)
    return mask, {"spots": spots, "moles_kept": moles}, mole_mask


N_DIRS = 12
FUZZ_MAX = 0.058
# A thin LIGHT line on the skin is more often relief than hair: the lit ridge of a wrinkle, a gap between the dark
# hairs of a fringe, a vein. A fair hair in the light is far clearer than those. On the owner's frames the light
# hairs answered 7.8 to 15.3 times the noise and 0.07 to 0.10 of the lightness of the skin; the relief that was
# taken for hair at first, 5.1 to 6.5 times and 0.03 to 0.04. So a light line has to answer LIGHT_HAIR times more
# than a dark one, at least LIGHT_FLOOR of the lightness, and gets no allowance for being long.
LIGHT_HAIR = 1.3
LIGHT_FLOOR = 0.05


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


def _line_answers(rel, sigma_n):
    """The answers of the line filter in its twelve directions - positive where a DARK line of that direction runs,
    negative where a light one does."""
    return np.stack([cv2.filter2D(rel, cv2.CV_32F, kn, borderType=cv2.BORDER_REFLECT) for kn in _line_kernels(sigma_n)])


def _ridges(resp):
    """(answer, direction index, thin-ridge flag) from the answers of the line filter: the answer of the best
    direction at each pixel, and whether the pixel is the crest of its line (no neighbour across the line answers
    more)."""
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
    """Stray hairs that lie on the skin, as a mask: thin, long, sharp lines - dark ones on lighter skin, and light
    ones (fair hair in the light) on darker skin. A lock, a fringe, a beard, lashes and brows are not stray hairs.
    The fine relief of the skin answers the same filter in short bits of every direction; a hair is an answer that
    keeps its direction for a long way. A crease of the skin is long too, but it is wide and soft: it answers a wide
    filter more than the thin one."""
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
    wide_field, _ = ncblur(y, skin, 7.0 * u)
    band = gauss(y, 1.2 * u) / np.maximum(wide_field, 0.02)
    near = (erode(skin, 1.5 * u) > 0.5) & (region.no_mend < 0.5) & (region.creases < 0.5)
    near &= dilate(region.hairmass, 1.5 * u) < 0.5
    near &= dilate(region.blobs, 1.0 * u) < 0.5            # a mole or a spot is not a piece of a hair
    s_fine = max(0.7, 0.24 * u)
    thin, wide = _line_answers(rel, s_fine), _line_answers(rel, 2.6 * s_fine)
    out = np.zeros(region.shape, np.uint8)
    for dark in (True, False):
        # A lock is not stray hairs, it stays: there the hair hides the skin, so the place as a whole is darker
        # than the skin around it - or, for fair hair in the light, lighter. (A veil of thin hairs over a cheek is
        # many hairs, but the skin shows through.)
        lock = (band < 0.87) if dark else (band > 1.15)
        if not dark:
            thin, wide = -thin, -wide                      # the same filter, the other way up
        found, count = _hair_lines(region, thin, wide, near, lock & sel, k, 1.0 if dark else LIGHT_HAIR, dbg if dark else None)
        out |= found
        info["hairs"] += count
    mask = dilate(out.astype(np.float32), 0.12 * u + 1.3)
    return mask, info


def _hair_lines(region, thin_answers, wide_answers, near, lock, k, strict=1.0, dbg=None):
    """The hairs of one kind (dark, or light) from the answers of the thin and of the wide line filter, turned so
    that a hair answers above zero. `strict`: how many times clearer than a dark hair a line has to be.
    Returns (mask uint8, how many)."""
    u, sel = region.u, region.skin_hard > 0.5
    best, idx, crest = _ridges(thin_answers)
    wide = wide_answers.max(axis=0)
    noise = 1.4826 * float(np.median(np.abs(best[sel] - np.median(best[sel])))) + 1e-6
    t_lo, t_hi = (3.6 - 1.5 * k) * noise, (7.1 - 3.5 * k) * noise * strict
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
    bundle = dilate(lock.astype(np.float32), 1.2 * u) > 0.5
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
    hairs = 0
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
        if peak < t_hi and not (strict == 1.0 and peak >= 0.75 * t_hi and diag >= 14.0 * u):
            continue                                       # faint: only a long DARK one is surely a hair
        if strict > 1.0 and peak < LIGHT_FLOOR:
            continue                                       # a light line hardly lighter than the skin: relief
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
        hairs += 1
    return out, hairs


# ----------------------------------------------------------------------------------------------------------------
# Corrections of the skin: even tone, smoothness, shine, under the eyes. Each returns what to ADD to the picture
# at FULL strength (its slider at 100). A slider only scales that - in Photoshop it is the opacity of the layer
# the addition lies in, which is why those sliders work at once, with no new computation.
# ----------------------------------------------------------------------------------------------------------------
TONE_Y, TONE_C = 0.035, 0.030        # even tone: "quiet" is below about 9 levels of 255 (lightness, colour)
SMOOTH_T = 0.022                     # smoothness: "quiet" is below about 6 levels


def edge_calm(hard, sigma):
    """1 deep inside the skin, 0 at its rim, for a correction that compares a pixel with a wide average of the skin
    around it. Near the rim that average is lopsided - it has skin on one side only - and where the light falls
    off toward the rim (a cheek turning away, the side of an arm) the comparison then finds a "dark patch" that is
    only the form of the body, and lightens it up to a hard line at the rim. How lopsided the average is can be
    measured: it is the distance from the pixel to the middle of the skin the average listens to."""
    h, w = hard.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    m = np.maximum(gauss(hard, sigma), 1e-3)
    cx = gauss(hard * xx, sigma) / m - xx
    cy = gauss(hard * yy, sigma) / m - yy
    return 1.0 - smoothstep(np.hypot(cx, cy) / float(sigma), 0.25, 0.70)


# What a retoucher keeps and what a retoucher cleans is told by SIZE. In u, a hundredth of the face:
#   texture   under BAND_A            pores, the grain of the skin                        kept («Гладкість» takes it)
#   relief    BAND_A to BAND_B        bumps, pits, flaky patches, fine red lines          evened: this is the cleaning
#   blotch    BAND_B to BAND_C        patches of colour; in LIGHTNESS this size is        the colour is evened, the
#                                     already the light lying on the face                lightness hardly
#   light     over BAND_C             the light and the shade that model the face         never touched
BAND_A, BAND_B, BAND_C = 0.30, 1.0, 5.0
RELIEF = 0.11           # relief: "quiet" is under about a ninth of the lightness of the place (a bump in a glare is
#                         as many levels as the glare is bright)
BLOTCH_Y = 0.2          # of the lightness of a blotch only this share may go: the light pattern must stay


def _bands(rgb, mask, u):
    """The skin blurred at the three limits of the bands: (fine, mid, large)."""
    fine, _ = ncblur(rgb, mask, max(0.7, BAND_A * u))
    mid, _ = ncblur(rgb, mask, BAND_B * u)
    large, _ = ncblur(rgb, mask, BAND_C * u)
    return fine, mid, large


def _evening(fine, mid, large, mask, u):
    """What takes the relief and the blotches of the skin away, at full strength: (for the relief, for the blotches).
    Each takes the quiet part only: a fold, the rim of a shadow, a mole are loud and keep most of their shape."""
    relief, blotch = fine - mid, mid - large
    y_r, y_b = luma(relief), luma(blotch)
    lim = RELIEF * np.maximum(luma(large), 0.06)
    d_r = (-lim * np.tanh(y_r / lim))[..., None] - TONE_C * np.tanh((relief - y_r[..., None]) / TONE_C)
    # Two blurs do not cut a picture cleanly in two: the relief as it is found here still holds a little of the
    # texture. What is taken away must hold none, so it is itself made as coarse as the limit of the texture.
    d_r, _ = ncblur(d_r, mask, max(0.7, BAND_A * u))
    d_b = (-BLOTCH_Y * TONE_Y * np.tanh(y_b / TONE_Y))[..., None] - TONE_C * np.tanh((blotch - y_b[..., None]) / TONE_C)
    return d_r, d_b


def even_tone(rgb, hard, soft, u):
    """The cleaning of the skin as a retoucher does it by dodging and burning: the relief goes - bumps, pits, flaky
    patches - and the uneven colour; the texture (pores) and the light on the face stay. The texture and the light
    are not protected by a mask or a guess: they are other SIZES than the ones this takes (the table above), so
    nothing is blurred. `hard` is the skin (0 or 1), `soft` the same with a soft rim."""
    d_r, d_b = _evening(*_bands(rgb, hard, u), hard, u)
    return d_r * (soft * edge_calm(hard, BAND_B * u))[..., None] + d_b * (soft * edge_calm(hard, BAND_C * u))[..., None]


def smooth_skin(rgb, hard, soft, u):
    """Smoothness: the texture itself - pores, the finest grain of the skin - is turned down (its quiet part; a
    hair, a lash, an edge are loud). A retoucher does not do this, and the standard value is 0: it is here for a
    skin that has to look powdered."""
    s_lo = max(0.5, 0.14 * u)
    s_hi = max(1.9 * s_lo, BAND_A * u)
    a, _ = ncblur(rgb, hard, s_lo)
    b, _ = ncblur(rgb, hard, s_hi)
    return (-SMOOTH_T * np.tanh((a - b) / SMOOTH_T)) * soft[..., None]


def calm_body(rgb, hard, soft, u):
    """(even tone, smoothness) for the skin of a body - the same two corrections as on a face, made in one go.

    On a face the spots are mended and the moles found before anything is evened, and the landmarks say where the
    nose and the lips are. On a body nothing says so, and two kinds of things stand out of the skin too much to be
    blotches:

    a SHARP thing - a mole, a red dot, a chain on the neck, a hair lying on a shoulder. Evened like skin, only the
    blurred part of it would be taken away: a pale ring with the thing still in the middle. So the sharp things are
    found first and the skin is looked at once more WITHOUT them. The thing itself is not touched; under it the
    tone of the skin around simply goes on, so it moves together with its surroundings.

    a SOFT thing - the crest of a knuckle, a tendon, the fold of an ear, the crease between the breasts. That is
    the form of the body. It has no edge that a seam could hide behind, so it is not cut out: the tone is simply
    evened less and less toward it, over a distance as wide as its slopes, and the thing stays whole - crest,
    slopes and shadow. (Cut out like a mole, the crest of a knuckle stood as a pale patch with a hard edge on skin
    evened flat around it; evened like a blotch, the fold of an ear went soft.)"""
    s_lo = max(0.5, 0.14 * u)
    s_mid = max(1.9 * s_lo, 0.55 * u)

    def split(mask):
        a, wa = ncblur(rgb, mask, s_lo)
        b, wb = ncblur(rgb, mask, s_mid)
        c, _ = ncblur(rgb, mask, 5.0 * u)
        return a - b, b - c, np.minimum(wa, wb)

    def grown(mask, radius):
        r = max(1, int(round(radius)))
        return cv2.dilate(mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))

    def loudness(mid, y_mid):
        return np.maximum(np.abs(y_mid) / TONE_Y, np.abs(mid - y_mid[..., None]).max(axis=2) / TONE_C)

    small, mid, _ = split(hard)
    y_mid = luma(mid)
    on_skin = hard > 0.5
    sharp = (np.abs(small).max(axis=2) > 2.2 * SMOOTH_T) & on_skin
    # an edge, not a glint: a few bright pixels on the crest of a knuckle do not make it a mole
    sharp &= gauss(sharp.astype(np.float32), 0.5 * u) > 0.12
    known = hard
    things = None
    if sharp.any():
        # what stands out in the wide band belongs to a sharp thing only beside it: the inside of a large mole
        things = grown(sharp | ((loudness(mid, y_mid) > 1.8) & on_skin & (grown(sharp, 2.0 * u) > 0)), 1.0 * u)
        small, mid, seen = split(hard * (1.0 - things))
        # where the skin beside a thing can speak for the place; toward a thing this fades over one u, so that
        # what is carried on under the thing meets the skin around it without a step
        known = smoothstep(seen, 0.25, 0.5) * hard * smoothstep(gauss(1.0 - things.astype(np.float32), 0.6 * u), 0.5, 0.95)
        y_mid = luma(mid)
    # the corrections themselves, in the bands of the table above, of the skin without the sharp things
    seen_skin = hard * (1.0 - things) if sharp.any() else hard
    d_r, d_b = _evening(*_bands(rgb, seen_skin, u), seen_skin, u)
    tone = d_r * edge_calm(hard, BAND_B * u)[..., None] + d_b * edge_calm(hard, BAND_C * u)[..., None]
    # the form of the body: where the skin stands out far more than a blotch does, and around that place
    form = smoothstep(loudness(mid, y_mid), 1.3, 2.3) * known
    form = np.clip(gauss(grown(form > 0.5, 1.0 * u).astype(np.float32), 1.5 * u), 0.0, 1.0)
    plain = 1.0 - smoothstep(form, 0.1, 0.6)
    tone = tone * plain[..., None]
    if sharp.any():
        fill, _ = ncblur(tone, known, 1.5 * u)
        tone = tone * known[..., None] + fill * (1.0 - known)[..., None]
    tone = tone * soft[..., None]
    # the smoothness (the texture itself) too: the fine part of an edge - the rim of an ear against the temple - is
    # its sharpness
    t_lo, _ = ncblur(rgb, seen_skin, s_lo)
    t_hi, _ = ncblur(rgb, seen_skin, max(1.9 * s_lo, BAND_A * u))
    smooth = (-SMOOTH_T * np.tanh((t_lo - t_hi) / SMOOTH_T)) * (soft * known * plain)[..., None]
    return tone, smooth


def tame_shine(rgb, region):
    """Shine: where the skin glares, it is brought back toward the lightness and the colour of the skin beside it.
    The glare keeps its place and its shape (it models the face); it only stops being a white patch."""
    u, w = region.u, region.skin * region.inner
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
    d_y = -0.6 * excess * glare
    # colour: toward the hue of the skin at this lightness
    ref = np.median(rgb[sel], axis=0)
    ref = ref / max(1e-6, float(luma(ref)))
    target = ref[None, None, :] * np.clip(y + d_y, 0, 1)[..., None]
    out = rgb + d_y[..., None]
    out = out + (target - out) * (0.55 * glare)[..., None]
    return (out - rgb) * w[..., None]


def lift_under_eyes(rgb, region):
    """Under the eyes: the dark, bluish band below the lower lid is brought toward the lightness and the colour of
    the cheek under it. Only the smooth part moves - the skin there keeps every line and pore."""
    u = region.u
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
    return 0.7 * delta * zone[..., None]


# ----------------------------------------------------------------------------------------------------------------
# Eyes and teeth (full strength, like the corrections above)
# ----------------------------------------------------------------------------------------------------------------
def brighten_eyes(rgb, region):
    """A little more light and clarity inside the eye opening; the white loses some red."""
    u = region.u
    m = gauss(erode(region.eyes, 0.35 * u), 0.5 * u)
    if float(m.sum()) < 12:
        return np.zeros_like(rgb)
    y = luma(rgb)
    sharp = rgb - gauss(rgb, 0.6 * u)
    out = rgb + 0.6 * sharp                                # clarity: the iris pattern, the lash line
    out = out * 1.10                                       # light
    # the white of the eye: bright and pale pixels of the opening lose a part of their colour cast
    sel = region.eyes > 0.5
    if int(sel.sum()) > 12:
        thr = float(np.percentile(y[sel], 60))
        white = smoothstep(y, thr, thr + 0.08)
        grey = luma(out)[..., None]
        out = out + (grey - out) * (0.35 * white)[..., None]
    return (np.clip(out, 0, 1) - rgb) * m[..., None]


def whiten_teeth(rgb, region):
    """Teeth less yellow and a little lighter. Lips, gums and the dark of the mouth are not teeth."""
    u = region.u
    zero = np.zeros_like(rgb)
    sel = region.mouth > 0.5
    if int(sel.sum()) < 6.0 * u * u:
        return zero                                        # the mouth is closed
    lab = region.lab
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    lips_sel = (region.lips > 0.5) & ~sel
    a_lips = float(np.median(a[lips_sel])) if int(lips_sel.sum()) > 20 else 25.0
    l_hi = float(np.percentile(L[sel], 85))
    teeth = sel & (L > 0.62 * l_hi) & (a < 0.55 * a_lips) & (b > -2.0)
    if int(teeth.sum()) < 3.0 * u * u:
        return zero
    m = gauss(teeth.astype(np.float32), 0.35 * u) * gauss(region.mouth, 0.3 * u)
    lab2 = lab.copy()
    lab2[..., 2] = b - 0.55 * np.maximum(b - 2.0, 0.0)      # less yellow
    lab2[..., 1] = a - 0.35 * np.maximum(a, 0.0)            # less red
    lab2[..., 0] = np.minimum(100.0, L + 6.0 * (1.0 - L / 100.0) * 2.0)
    return (from_lab(lab2) - rgb) * m[..., None]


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
# The skin of the whole frame: ears, the neck, hands, a belly, legs
# ----------------------------------------------------------------------------------------------------------------
def frame_rgb8(img):
    """An 8-bit RGB copy of the frame, whatever its depth."""
    rgb = img[..., :3]
    if rgb.dtype == np.uint16:
        return np.minimum(rgb >> 7, 255).astype(np.uint8)
    if rgb.dtype != np.uint8:
        return from_unit(rgb, np.uint8)
    return rgb


def frame_for_finder(img):
    """An 8-bit BGR copy of the frame for the face models (they are OpenCV's and want BGR)."""
    return cv2.cvtColor(frame_rgb8(img), cv2.COLOR_RGB2BGR)


def skin_colour(lab, models):
    """(sure, likely): which pixels have the colour of the skin of one of the found faces. `models` is a list of
    (L, a, b) of those faces. Skin keeps its hue wherever it is and loses saturation in step with its lightness;
    a warm grey backdrop has the hue but far too little colour, a red dress far too much, fair hair is yellower."""
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    c = np.hypot(a, b)
    hue = np.arctan2(b, a)
    sure = np.zeros(L.shape, bool)
    likely = np.zeros(L.shape, bool)
    for L0, a0, b0 in models:
        c0, hue0 = math.hypot(a0, b0), math.atan2(b0, a0)
        ratio = c / np.maximum(c0 * (L + 16.0) / (L0 + 16.0), 1e-3)
        dh = np.degrees(np.angle(np.exp(1j * (hue - hue0))))            # + is yellower, - is redder
        lit = L > L0 + 10.0                                              # a lit place is paler
        likely |= (L > 6.0) & (dh > -18.0) & (dh < 10.0) & (ratio < 1.9) & (ratio > np.where(lit, 0.36, 0.45))
        sure |= (L > 6.0) & (dh > -11.0) & (dh < 7.0) & (ratio < 1.6) & (ratio > 0.62)
    return sure, likely


def pale_skin_colour(lab, models, between=False):
    """Which pixels may be skin in a light so strong that it has washed the colour out: the hue of a found face,
    lighter than it, with a tenth to a half of the colour skin should have there. Pure white has none of it, and a
    cream wall has all of it - so this alone decides nothing (see FrameSkin). With `between`, also everything from
    there up to the colour of plain skin, at any lightness: what lies between a glare and the skin around it."""
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    c = np.hypot(a, b)
    hue = np.arctan2(b, a)
    pale = np.zeros(L.shape, bool)
    for L0, a0, b0 in models:
        c0, hue0 = math.hypot(a0, b0), math.atan2(b0, a0)
        ratio = c / np.maximum(c0 * (L + 16.0) / (L0 + 16.0), 1e-3)
        dh = np.degrees(np.angle(np.exp(1j * (hue - hue0))))
        if between:
            pale |= (L > 6.0) & (np.abs(dh) < 30.0) & (ratio > 0.08) & (ratio < 1.9)
        else:
            pale |= (L > L0) & (np.abs(dh) < 30.0) & (ratio > 0.08) & (ratio <= 0.45)
    return pale


class FrameSkin:
    """Where bare skin is in the whole frame, told by the colour of the faces that were found: the frame is looked
    at small, and a piece of it is then cut out exactly at full size (`piece`). No model: a thing of the colour of
    skin - a nude dress, a wooden floor in warm light - can be taken for skin; hair is told by its texture. Skin
    that a hard light has washed nearly white has not the colour of skin; it is taken in by where it lies
    (`_take_glare`)."""
    WORK = 1500.0

    def __init__(self, img, regions):
        h, w = img.shape[:2]
        self.h, self.w = h, w
        good = [r for r in regions if r.skin_px >= 400]
        self.models = [(r.skin_L, r.skin_ab[0], r.skin_ab[1]) for r in good]
        self.u = float(np.median([r.u for r in good])) if good else 1.0
        self.k = min(1.0, self.WORK / float(max(h, w)))
        self.mask = None
        self.pale = None
        self.glare = []                                    # (area, share of its rim that is skin, steepness, taken)
        self.pieces = []                                   # (x0, y0, x1, y1) of each piece of skin, px of the frame
        if not good:
            return
        k = self.k
        sw, sh = max(1, int(round(w * k))), max(1, int(round(h * k)))
        rgb = cv2.resize(frame_rgb8(img), (sw, sh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
        sure, likely = skin_colour(to_lab(rgb), self.models)
        u = max(0.5, self.u * k)
        # a body is around its face: 4.5 faces to each side, 1.5 up, 9.5 down
        zone = np.zeros((sh, sw), bool)
        own = np.zeros((sh, sw), bool)
        for r in good:
            size, (cx, cy) = 100.0 * r.u * k, ((r.x0 + r.x1) * 0.5 * k, (r.y0 + r.y1) * 0.5 * k)
            zone[max(0, int(cy - 1.5 * size)):int(cy + 9.5 * size) + 1, max(0, int(cx - 4.5 * size)):int(cx + 4.5 * size) + 1] = True
            x0, y0, x1, y1 = int(r.x0 * k), int(r.y0 * k), min(sw, int(math.ceil(r.x1 * k))), min(sh, int(math.ceil(r.y1 * k)))
            if x1 > x0 and y1 > y0:
                own[y0:y1, x0:x1] |= cv2.resize(r.skin_hard, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA) > 0.5
        # hair is a mass of fine lines; the skin of the faces says how calm skin is on this frame
        y = luma(rgb)
        hp = y - gauss(y, max(0.7, 0.5 * u))
        s = max(1.2, 1.5 * u)
        tex = np.sqrt(gauss(hp * hp, s)) / np.maximum(gauss(y, s), 0.02)
        ref = own & likely
        t0 = float(np.median(tex[ref])) if int(ref.sum()) > 50 else float(np.percentile(tex[likely & zone], 40)) if (likely & zone).any() else 0.01
        mass = dilate(erode((tex > 2.6 * t0 + 0.02).astype(np.float32), max(1.0, u)), max(1.5, 2.0 * u))
        cand = (likely & zone & (mass < 0.5)).astype(np.uint8)
        r_px = max(1, int(round(0.8 * u)))
        ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_px + 1, 2 * r_px + 1))
        cand = cv2.morphologyEx(cv2.morphologyEx(cand, cv2.MORPH_OPEN, ker), cv2.MORPH_CLOSE, ker)
        n, lbl, st, _ = cv2.connectedComponentsWithStats(cand, 8)
        keep = np.zeros(n, bool)
        for i in range(1, n):
            area = int(st[i, cv2.CC_STAT_AREA])
            if area < 60.0 * u * u:
                continue                                   # a crumb
            x, yy, bw, bh = (int(st[i, c]) for c in (cv2.CC_STAT_LEFT, cv2.CC_STAT_TOP, cv2.CC_STAT_WIDTH, cv2.CC_STAT_HEIGHT))
            part = lbl[yy:yy + bh, x:x + bw] == i
            if float(sure[yy:yy + bh, x:x + bw][part].mean()) < 0.20:
                continue                                   # has the hue of skin but not its colour: a warm wall, a floor
            keep[i] = True
        self.mask = keep[lbl]
        self.labels = np.where(self.mask, lbl, 0)
        self.pale = np.zeros((sh, sw), bool)
        if self.mask.any():
            self._take_glare(to_lab(rgb), zone & (mass < 0.5), u)
        m = max(2, int(round(8.0 * u)))
        for i in np.nonzero(keep)[0]:
            ys, xs = np.nonzero(self.labels == i)
            x, yy, bw, bh = int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)
            self.pieces.append((int(i), max(0, int((x - m) / k)), max(0, int((yy - m) / k)),
                                min(w, int(math.ceil((x + bw + m) / k))), min(h, int(math.ceil((yy + bh + m) / k)))))

    def _take_glare(self, lab, where, u):
        """Skin in a glare: a belly or a shoulder lit so hard that the place is nearly white. By its colour it is not
        skin - a cream wall has the same - but it LIES IN skin and the skin passes into it without an edge. So a
        washed-out place is taken for skin when skin is half or more of what surrounds it and the colour changes
        slowly across their border; a strap, a window between an arm and the body have an edge there, a wall is not
        surrounded by skin. (Left out, the glare on a belly stood as a pale band with its grain in skin that was
        evened and smoothed.) `u` is the unit of the faces in px of this small picture."""
        pale = pale_skin_colour(lab, self.models) & where & ~self.mask
        if not pale.any():
            return
        ker = np.ones((3, 3), np.uint8)
        skin = self.mask.copy()                            # as it is before any glare is taken
        # how fast the colour changes, Lab units per pixel: an edge is where it jumps - in lightness or in colour (a
        # forehead against a backdrop of its own lightness is an edge too)
        steep = np.sqrt(sum(cv2.Sobel(lab[..., c], cv2.CV_32F, 1, 0, ksize=3) ** 2 +
                            cv2.Sobel(lab[..., c], cv2.CV_32F, 0, 1, ksize=3) ** 2 for c in range(3))) / 8.0
        # between plain skin and a glare the colour passes through what is neither; skin reaches a glare through
        # it - but never across an edge
        between = pale_skin_colour(lab, self.models, between=True) & where & (steep <= 3.0)
        reach = max(2, int(round(1.5 * u)))
        grown = skin.copy()
        for _ in range(reach):
            grown = (cv2.dilate(grown.astype(np.uint8), ker) > 0) & (between | skin)
        n, lbl, st, _ = cv2.connectedComponentsWithStats(pale.astype(np.uint8), 8)
        m = reach + 2
        wide_ker = np.ones((2 * reach + 1, 2 * reach + 1), np.uint8)
        for i in range(1, n):
            area = int(st[i, cv2.CC_STAT_AREA])
            if area < 4:
                continue
            x, y, bw, bh = (int(st[i, c]) for c in (cv2.CC_STAT_LEFT, cv2.CC_STAT_TOP, cv2.CC_STAT_WIDTH, cv2.CC_STAT_HEIGHT))
            x0, y0, x1, y1 = max(0, x - m), max(0, y - m), min(lbl.shape[1], x + bw + m), min(lbl.shape[0], y + bh + m)
            part = lbl[y0:y1, x0:x1] == i
            rim = (cv2.dilate(part.astype(np.uint8), ker) > 0) & ~part
            at_skin = rim & grown[y0:y1, x0:x1]
            share = float(at_skin.sum()) / max(1, int(rim.sum()))
            steepness = float(np.median(steep[y0:y1, x0:x1][at_skin])) if at_skin.any() else 99.0
            taken = share >= 0.5 and steepness <= 3.0
            self.glare.append((area, round(share, 2), round(steepness, 2), taken))
            if taken:
                wide = cv2.dilate(part.astype(np.uint8), wide_ker) > 0
                near = self.labels[y0:y1, x0:x1][wide & skin[y0:y1, x0:x1]]
                if near.size == 0:
                    continue
                part = part | (wide & grown[y0:y1, x0:x1] & ~skin[y0:y1, x0:x1])
                self.labels[y0:y1, x0:x1][part] = int(np.bincount(near).argmax())
                self.mask[y0:y1, x0:x1][part] = True
                self.pale[y0:y1, x0:x1][part] = True

    def piece(self, lab, x0, y0, u=None, label=None):
        """The skin inside a piece of the frame, at full size and exact to the pixel: `lab` is the Lab picture of that
        piece, (x0, y0) its corner in the frame; with `label`, only the piece of skin of that number (two pieces
        whose rectangles overlap must not both answer for the same skin). Returns float32 0 or 1."""
        h, w = lab.shape[:2]
        if self.mask is None:
            return np.zeros((h, w), np.float32)
        u = self.u if u is None else u
        k = self.k
        sh, sw = self.labels.shape
        sx0, sy0 = max(0, int(x0 * k) - 1), max(0, int(y0 * k) - 1)
        sx1, sy1 = min(sw, int(math.ceil((x0 + w) * k)) + 2), min(sh, int(math.ceil((y0 + h) * k)) + 2)
        if sx1 <= sx0 or sy1 <= sy0:
            return np.zeros((h, w), np.float32)
        part = self.labels[sy0:sy1, sx0:sx1]
        part = (part > 0) if label is None else (part == label)
        if not part.any():
            return np.zeros((h, w), np.float32)
        # the small mask of this place, grown by a pixel and enlarged; its rim is then cut by the colour of the
        # full-size pixels
        grown = cv2.dilate(part.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)
        m = np.float32([[1.0 / k, 0, sx0 / k - x0 + 0.5 / k - 0.5], [0, 1.0 / k, sy0 / k - y0 + 0.5 / k - 0.5]])
        big = cv2.warpAffine(grown, m, (w, h), flags=cv2.INTER_LINEAR, borderValue=0)
        _, likely = skin_colour(lab, self.models)
        if self.pale[sy0:sy1, sx0:sx1].any():              # skin in a glare, where the frame says there is one
            glare = cv2.dilate(self.pale[sy0:sy1, sx0:sx1].astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)
            likely |= pale_skin_colour(lab, self.models, between=True) & (cv2.warpAffine(glare, m, (w, h), flags=cv2.INTER_LINEAR, borderValue=0) > 0.5)
        fine = ((big > 0.5) & likely).astype(np.float32)
        fine = erode((gauss(fine, 0.5 * u) > 0.6).astype(np.float32), 0.5 * u)
        # A small island that has not the colour of skin but lies IN the skin - a mole, a pale mark, a link of a
        # chain - is skin with a thing on it, not a hole: left as a hole it would stay untouched while the skin
        # around it is evened, and stand out more than before.
        n, lbl, st, _ = cv2.connectedComponentsWithStats((fine < 0.5).astype(np.uint8), 4)
        if n > 2:
            small = st[:, cv2.CC_STAT_AREA] <= 40.0 * u * u
            inside = (st[:, cv2.CC_STAT_LEFT] > 0) & (st[:, cv2.CC_STAT_TOP] > 0) & \
                     (st[:, cv2.CC_STAT_LEFT] + st[:, cv2.CC_STAT_WIDTH] < w) & (st[:, cv2.CC_STAT_TOP] + st[:, cv2.CC_STAT_HEIGHT] < h)
            fill = small & inside
            fill[0] = False
            if fill.any():
                fine = np.maximum(fine, fill[lbl].astype(np.float32))
        return fine


class Sheet:
    """A picture the size of the frame that is zero almost everywhere: kept as its non-zero patches."""

    def __init__(self):
        self.items = []                                    # (x0, y0, array)

    def add(self, x0, y0, arr):
        if arr is not None and arr.size and float(np.abs(arr).max()) > 0:
            self.items.append((int(x0), int(y0), arr))

    def box(self):
        if not self.items:
            return None
        return (min(x for x, _, _ in self.items), min(y for _, y, _ in self.items),
                max(x + a.shape[1] for x, _, a in self.items), max(y + a.shape[0] for _, y, a in self.items))

    def cut(self, x0, y0, x1, y1, channels=None):
        """The sum of the patches over the rectangle (x0, y0, x1, y1)."""
        shape = (y1 - y0, x1 - x0) if channels is None else (y1 - y0, x1 - x0, channels)
        out = np.zeros(shape, np.float32)
        for px, py, arr in self.items:
            ax0, ay0, ax1, ay1 = max(x0, px), max(y0, py), min(x1, px + arr.shape[1]), min(y1, py + arr.shape[0])
            if ax1 > ax0 and ay1 > ay0:
                out[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] += arr[ay0 - py:ay1 - py, ax0 - px:ax1 - px]
        return out


# ----------------------------------------------------------------------------------------------------------------
# A whole frame: every face, the skin of the body, and the layers as Photoshop wants them
# ----------------------------------------------------------------------------------------------------------------
LIVE_KEYS = ("tone", "smooth", "shine", "undereye", "eyes", "teeth", "body_tone", "body_smooth")
SEARCH_KEYS = ("spots", "hairs")
FACE_KEYS = ("tone", "smooth", "shine", "undereye", "eyes", "teeth")
KINDS = ("woman", "man", "child")
# How much of each correction a person of a kind gets (1 = as the slider says). The author's choice, not a rule:
# a man keeps more of the texture of his skin, a child gets a light hand and no whiter teeth.
KIND_FACTORS = {
    "woman": {},
    "man": {"tone": 0.8, "smooth": 0.5, "undereye": 0.7, "eyes": 0.7, "teeth": 0.8},
    "child": {"tone": 0.6, "smooth": 0.3, "shine": 0.6, "undereye": 0.3, "eyes": 0.6, "teeth": 0.0},
}
# ...and by how near the person was photographed: on a close-up the texture of the skin is the picture, from afar
# it cannot be seen and the skin may be evened more.
PLAN_FACTORS = {"close": {"smooth": 0.7}, "medium": {}, "far": {"smooth": 1.25, "tone": 1.1}}

_NOISE = np.random.default_rng(20261206).random((256, 256, 3), dtype=np.float32)


def plan_of(face_size, frame_shape):
    """How near: by the size of the face against the shorter side of the frame."""
    rel = float(face_size) / float(max(1, min(frame_shape[0], frame_shape[1])))
    return "close" if rel >= 0.30 else "medium" if rel >= 0.12 else "far"


def to_linear_light(delta, on, x0, y0, dtype):
    """What to ADD (float, 0..1 = black to white) as the pixels of a Photoshop layer in the mode Linear Light.

    Such a layer shows  photo + 2 * layer - white: mid grey changes nothing, and the opacity of the layer scales the
    addition - that is what makes a slider instant. With 8 bits the layer can say 0, +2, +4... and -1, -3, -5...
    levels only (128 is "nothing", 127 is -1), so each pixel is rounded up or down by a fixed pattern of noise that
    keeps the average right: no band can form on smooth skin. `on` is where the layer exists at all."""
    h, w = delta.shape[:2]
    out = np.zeros((h, w, 4), dtype)
    ys, xs = np.nonzero(on)
    if ys.size == 0:
        return out
    d = delta[ys, xs]                                      # only where the layer exists: the rest stays empty
    if np.dtype(dtype) == np.uint8:
        t = d * 255.0
        r = _NOISE[(ys + y0) % 256, (xs + x0) % 256]
        up = 128.0 + np.floor(np.maximum(t, 0.0) * 0.5 + r)                    # 128 + n  adds 2n
        dn = 127.0 - np.floor(np.maximum(-t - 1.0, 0.0) * 0.5 + r)            # 127 - n  takes 2n + 1
        small = np.where(r < -t, 127.0, 128.0)                                # between -1 and 0
        code = np.where(t >= 0.0, up, np.where(t > -1.0, small, dn))
        out[ys, xs, :3] = np.clip(code, 0, 255).astype(np.uint8)
        out[ys, xs, 3] = 255
    elif np.dtype(dtype) == np.uint16:
        out[ys, xs, :3] = np.clip(np.rint(16384.0 + d * 16384.0), 0, 32768).astype(np.uint16)
        out[ys, xs, 3] = 32768
    else:
        out[ys, xs, :3] = np.clip(0.5 + d * 0.5, 0, 1)
        out[ys, xs, 3] = 1.0
    return out


def linear_light_adds(rgba):
    """What a Linear Light layer adds, in 0..1 - the inverse of to_linear_light, as Photoshop counts it."""
    rgb = rgba[..., :3]
    if rgb.dtype == np.uint8:
        code = rgb.astype(np.float32)
        return np.where(code >= 128.0, 2.0 * code - 256.0, 2.0 * code - 255.0) / 255.0
    if rgb.dtype == np.uint16:
        return (2.0 * rgb.astype(np.float32) - 32768.0) / 32768.0
    return 2.0 * rgb.astype(np.float32) - 1.0


def _cut_layer(kind, blend, opacity, x0, y0, rgba):
    """A layer cut to where it has something to say; None when it is empty."""
    ys, xs = np.nonzero(rgba[..., 3] > 0)
    if ys.size == 0:
        return None
    t, b, l, r = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
    return {"kind": kind, "blend": blend, "opacity": int(round(min(100.0, max(0.0, opacity)))),
            "left": x0 + l, "top": y0 + t, "width": r - l, "height": b - t, "rgba": np.ascontiguousarray(rgba[t:b, l:r])}


def retouch_frame(img, finder, params=None, only=None, progress=None, live=True, kinds=None, who=None):
    """Retouches a frame: every face - or only the people named in `only` (numbers from 1, left to right) - and the
    bare skin of the bodies.

    `img` is (H, W, 3 or 4) RGB(A), 8 or 16 bit as Photoshop gives it, or float 0..1; it is never changed.
    `kinds` may name the kind of a person, {number: "woman" | "man" | "child"}; a person not named there is asked
    of `who` (whois.WhoIs) when it is given, and is a "woman" otherwise.

    Returns (people, layers):
      people - left to right: {"n", "box": [x0, y0, x1, y1] of the face, "done", "kind", "age", "plan", "info"};
      layers - in the order they must lie, bottom first: {"kind", "blend", "opacity", "left", "top", "width",
               "height", "rgba"}; "rgba" has the type of `img` and is cut to where the layer has something to say.

    With `live` (the default) the layers are: "defects" - the mended spots and hairs, an ordinary layer - and one
    layer for each slider of LIVE_KEYS, in the mode "linearLight", holding that correction at full strength, with
    the slider's value as its opacity. Without `live` there is ONE ordinary layer, "retouch", with everything in
    it at the strength the sliders say - for a Photoshop that would not take the mode.
    """
    def say(pct, text):
        if progress is not None:
            progress(int(pct), text)

    p = dict(DEFAULTS)
    p.update({k: float(v) for k, v in (params or {}).items() if k in DEFAULTS})
    say(4, "Шукаю обличчя...")
    found = finder.find(frame_for_finder(img))
    wanted = None if only is None else {int(v) for v in only}
    dtype = img.dtype
    H, W = img.shape[:2]
    people, regions = [], []
    rgb8 = frame_rgb8(img) if (who is not None and found) else None
    for n, face in enumerate(found, start=1):
        x, y = face.pts[:, 0], face.pts[:, 1]
        person = {"n": n, "box": [int(x.min()), int(y.min()), int(math.ceil(x.max())), int(math.ceil(y.max()))],
                  "done": False, "kind": "woman", "age": 0, "plan": plan_of(face.size, (H, W)), "info": {}}
        given = (kinds or {}).get(n, (kinds or {}).get(str(n)))
        if given in KINDS:
            person["kind"] = given
        elif who is not None:
            try:
                d = who.describe(rgb8, face.pts)
                if d["kind"] in KINDS:
                    person["kind"], person["age"] = d["kind"], int(round(d["age"]))
            except Exception:
                pass                                       # the retouch does not depend on knowing who it is
        people.append(person)
        regions.append(Region(img, face))
    todo = [n for n in range(1, len(found) + 1) if wanted is None or n in wanted]

    say(12, "Шукаю шкіру...")
    skin = FrameSkin(img, regions)
    near = Sheet()                                         # how much each pixel belongs to a face - any face
    for region in regions:
        region.attach(skin)
        near.add(region.x0, region.y0, region.near)

    adds = {key: Sheet() for key in LIVE_KEYS}             # what each slider adds, at full strength
    mended, mended_a = Sheet(), Sheet()                    # the mended pixels minus the photo, and how much of them
    for n, region in enumerate(regions, start=1):
        if n not in todo:
            continue
        person = people[n - 1]
        say(15 + 50 * todo.index(n) // max(1, len(todo)), f"Ретушую обличчя {n} з {len(found)}...")
        info = {"u": round(region.u, 2), "skin_px": region.skin_px}
        person["info"] = info
        if region.skin_px < 400:
            info["note"] = "no skin found"
            continue
        person["done"] = True
        src = region.rgb
        spots, i1, moles = find_spots(region, p["spots"])
        region.blobs = np.maximum(spots, moles)
        hairs, i2 = find_hairs(region, p["hairs"])
        hairs = hairs * (1.0 - moles)                      # a mole stays, whatever lies across it
        info.update(i1)
        info.update(i2)
        mend = np.maximum(spots, hairs)
        if float(mend.sum()) > 0:
            healed, soft = heal(src, mend, region.skin_hard * (1.0 - mend), region.u)
            # (heal() gives the photo with the mended pixels already mixed in by `soft`; the layer must hold the
            #  mended pixels themselves, or the soft rim would be applied twice)
            mended.add(region.x0, region.y0, np.where(soft[..., None] > 1e-3, (healed - src) / np.maximum(soft, 1e-3)[..., None], 0.0).astype(np.float32))
            mended_a.add(region.x0, region.y0, soft)
        else:
            healed = src
        # this face's share of every pixel: two faces close together, and the body beyond, divide the skin
        total = near.cut(region.x0, region.y0, region.x1, region.y1)
        share = region.near / np.maximum(total, 1.0)
        calm = 1.0
        if float(moles.sum()) > 0:                         # a mole stays as it is
            calm = 1.0 - np.clip(gauss(dilate(moles, 0.3 * region.u), 0.3 * region.u) * 1.3, 0, 1)
        mult = dict(KIND_FACTORS[person["kind"]])
        for key, f in PLAN_FACTORS[person["plan"]].items():
            mult[key] = mult.get(key, 1.0) * f
        made = {
            "tone": even_tone(healed, region.wide_hard, region.wide, region.u) * (share * calm)[..., None],
            "smooth": smooth_skin(healed, region.wide_hard, region.wide, region.u) * (share * calm)[..., None],
            "shine": tame_shine(healed, region) * (np.ones_like(share) * calm)[..., None],
            "undereye": lift_under_eyes(healed, region) * (np.ones_like(share) * calm)[..., None],
            "eyes": brighten_eyes(src, region),
            "teeth": whiten_teeth(src, region),
        }
        info["teeth"] = bool(float(np.abs(made["teeth"]).max()) > 0)
        for key in FACE_KEYS:
            f = mult.get(key, 1.0)
            if f > 0:
                adds[key].add(region.x0, region.y0, made[key] * np.float32(f))

    if not any(person["done"] for person in people):
        say(97, "Готово")
        return people, []                                  # nobody was to be retouched: the bodies neither
    # the skin of the bodies: everything the faces have not taken
    for i, (label, x0, y0, x1, y1) in enumerate(skin.pieces):
        say(68 + 20 * i // max(1, len(skin.pieces)), "Ретушую шкіру тіла...")
        rgb = to_unit(img[y0:y1, x0:x1, :3])
        rest = 1.0 - np.minimum(near.cut(x0, y0, x1, y1), 1.0)
        if float(rest.max()) <= 0.0:
            continue
        hard = skin.piece(to_lab(rgb), x0, y0, label=label)
        if float(hard.sum()) < 200:
            continue
        soft = soft_inside(hard, 1.5 * skin.u)
        tone, smooth = calm_body(rgb, hard, soft, skin.u)
        adds["body_tone"].add(x0, y0, tone * rest[..., None])
        adds["body_smooth"].add(x0, y0, smooth * rest[..., None])
    say(90, "Складаю шари...")
    layers = []
    tiny = 0.2 / 255.0
    if live:
        box = mended_a.box()
        if box is not None:
            x0, y0, x1, y1 = box
            a = np.clip(mended_a.cut(x0, y0, x1, y1), 0.0, 1.0)
            rgba = np.zeros((y1 - y0, x1 - x0, 4), dtype)
            rgba[..., :3] = from_unit(to_unit(img[y0:y1, x0:x1, :3]) + mended.cut(x0, y0, x1, y1, 3), dtype)
            rgba[..., 3] = from_unit(a, dtype)
            layer = _cut_layer("defects", "normal", 100, x0, y0, rgba)
            if layer:
                layers.append(layer)
        for key in LIVE_KEYS:
            box = adds[key].box()
            if box is None:
                continue
            x0, y0, x1, y1 = box
            d = adds[key].cut(x0, y0, x1, y1, 3)
            on = np.abs(d).max(axis=2) > tiny
            if not on.any():
                continue
            on = cv2.dilate(on.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
            layer = _cut_layer(key, "linearLight", p[key], x0, y0, to_linear_light(d, on, x0, y0, dtype))
            if layer:
                layers.append(layer)
    else:
        boxes = [b for b in [mended_a.box()] + [adds[key].box() for key in LIVE_KEYS if p[key] > 0] if b is not None]
        if boxes:
            x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
            x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
            d = mended.cut(x0, y0, x1, y1, 3) * np.clip(mended_a.cut(x0, y0, x1, y1), 0.0, 1.0)[..., None]
            for key in LIVE_KEYS:
                if p[key] > 0:
                    d += adds[key].cut(x0, y0, x1, y1, 3) * np.float32(p[key] / 100.0)
            a = (np.abs(d).max(axis=2) > tiny).astype(np.float32)
            rgba = np.zeros((y1 - y0, x1 - x0, 4), dtype)
            rgba[..., :3] = from_unit(to_unit(img[y0:y1, x0:x1, :3]) + d, dtype)
            rgba[..., 3] = from_unit(a, dtype)
            layer = _cut_layer("retouch", "normal", 100, x0, y0, rgba)
            if layer:
                layers.append(layer)
    say(97, "Готово")
    return people, layers


def lay_over(img, layers, opacity=None):
    """The frame with the layers laid over it the way Photoshop lays them - for checks and pictures. `opacity` may
    give other opacities than the layers carry, {kind: 0..100} - what moving a slider does. Float32 RGB 0..1."""
    out = to_unit(img[..., :3]).copy()
    for layer in layers:
        t, l = layer["top"], layer["left"]
        b, r = t + layer["height"], l + layer["width"]
        rgba = layer["rgba"]
        op = float((opacity or {}).get(layer["kind"], layer.get("opacity", 100))) / 100.0
        a = to_unit(rgba[..., 3:4]) * op
        if layer.get("blend", "normal") == "linearLight":
            mixed = np.clip(out[t:b, l:r] + linear_light_adds(rgba), 0.0, 1.0)
        else:
            mixed = to_unit(rgba[..., :3])
        out[t:b, l:r] = out[t:b, l:r] * (1.0 - a) + mixed * a
    return out
