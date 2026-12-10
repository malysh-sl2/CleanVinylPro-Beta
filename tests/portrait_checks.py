#!/usr/bin/env python3
"""
Checks of «Чистий Портрет Pro» (the folder CleanPortraitPro): the engine, the local server, the installer's helper.

    python tests/portrait_checks.py                  every check below (about a minute)
    python tests/portrait_checks.py engine http      only these groups: engine | http | setup
    python tests/portrait_checks.py install          the installer end to end in a copy of the folder
                                                     (creates an environment and downloads the libraries: minutes)
    python tests/portrait_checks.py frames <folder>  writes the trial frames for tests/portrait_panel.test.js

Run it with a Python that has the server's libraries (CleanPortraitPro/server/requirements.txt).

The face of every check is the public-domain portrait CleanPortraitPro/server/selftest_face.png (the astronaut
Eileen Collins, NASA), enlarged to the size a face has on a studio frame, with three defects PLANTED where their
place is known: a red pimple, a dark mole and a thin hair. No client photo is needed, and none is in the repository.

Nothing here opens Photoshop: what the panel does with a document is checked by tests/portrait_panel.test.js
against a stand-in for Photoshop, and by nobody against Photoshop itself.
"""
import hashlib
import math
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# (CPP_APP_DIR points the checks at another copy of the folder - tests/portrait_try_defects.py proves with it that
# they notice a broken one)
APP_DIR = os.environ.get("CPP_APP_DIR") or os.path.join(ROOT, "CleanPortraitPro")
SERVER_DIR = os.path.join(APP_DIR, "server")
sys.path.insert(0, SERVER_DIR)

import cv2  # noqa: E402
import numpy as np  # noqa: E402

import faces  # noqa: E402
import portrait as P  # noqa: E402

TEST_PORT = 18791
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(("PASS  " if ok else "FAIL  ") + name + (f"  [{detail}]" if detail else ""), flush=True)
    return bool(ok)


# ----------------------------------------------------------------------------------------------------------------
# Trial frames
# ----------------------------------------------------------------------------------------------------------------
_finder = None


def finder():
    global _finder
    if _finder is None:
        _finder = faces.FaceFinder()
    return _finder


def base_face(k=4):
    small = faces.read_picture(os.path.join(SERVER_DIR, "selftest_face.png"))
    bgr = cv2.resize(small, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def _blob(img, cx, cy, r, delta):
    """A soft round mark: `delta` (RGB, in levels) at its centre."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    g = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * (r / 2.0) ** 2)))
    g[g < 0.02] = 0
    return np.clip(img + g[..., None] * np.array(delta, np.float32), 0, 255)


def _hair(img, p0, p1, bend, dark):
    """A thin dark line, one pixel wide, slightly bent. Returns (picture, where the line is)."""
    h, w = img.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    t = np.linspace(0, 1, 60)
    p0, p1 = np.array(p0, np.float32), np.array(p1, np.float32)
    d = p1 - p0
    n = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-6)
    line = p0[None] + t[:, None] * d[None] + (np.sin(t * np.pi) * bend)[:, None] * n[None]
    cv2.polylines(mask, [np.round(line * 8).astype(np.int32)], False, 255, 1, cv2.LINE_AA, 3)
    m = cv2.GaussianBlur(mask.astype(np.float32) / 255.0, (0, 0), 0.6)
    return np.clip(img * (1 - m[..., None] * dark), 0, 255), m


def planted_frame(k=4):
    """(frame uint8 RGB, the clean picture, facts): the face with a pimple, a mole and a hair where `facts` says."""
    clean = base_face(k)
    face = finder().find(cv2.cvtColor(clean, cv2.COLOR_RGB2BGR))[0]
    u = face.size / 100.0
    pts = face.pts[:, :2]
    spot = pts[205] + np.array([0.0, 2.0]) * u               # the cheek on the left of the picture
    mole = pts[425] + np.array([2.0, 6.0]) * u               # the other cheek
    img = clean.astype(np.float32)
    img = _blob(img, spot[0], spot[1], 2.2 * u, (22, -26, -20))          # red, a little darker
    img = _blob(img, mole[0], mole[1], 1.6 * u, (-95, -90, -80))         # dark brown, not red
    img, hair = _hair(img, pts[205] + np.array([-9.0, -10.0]) * u, pts[205] + np.array([-3.0, 14.0]) * u, 2.0 * u, 0.45)
    img = np.clip(img + np.random.default_rng(5).normal(0, 1.5, img.shape), 0, 255)     # grain, as a camera gives
    return np.rint(img).astype(np.uint8), clean, {"u": u, "spot": spot, "mole": mole, "hair": hair > 0.5, "face": face}


def disc(shape, c, r):
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    return (xx - c[0]) ** 2 + (yy - c[1]) ** 2 <= r * r


def two_faces(k=3):
    """Two people side by side: the planted face and its mirror image (the mirror is person 2)."""
    one, _, _ = planted_frame(k)
    return np.ascontiguousarray(np.hstack([one, one[:, ::-1]]))


def no_face(h=480, w=640):
    yy, xx = np.mgrid[0:h, 0:w]
    img = np.dstack([100 + 60 * xx / w, 110 + 40 * yy / h, 120 + 0 * xx]).astype(np.float32)
    img += np.random.default_rng(1).normal(0, 2, img.shape)
    return np.clip(img, 0, 255).astype(np.uint8)


def skin_of(region, light, colour=1.0):
    """Skin of the colour of a face at other lightnesses (`light` is an array of factors, 1 = as lit as the face):
    the hue of that face, and as much colour as skin has at that lightness - RGB in levels. `colour` below 1 gives
    the same hue with less colour than skin has: a grey wall in warm light."""
    L0, (a0, b0) = region.skin_L, region.skin_ab
    L = np.clip(L0 * np.asarray(light, np.float32), 5.0, 98.0)
    gain = colour * (L + 16.0) / (L0 + 16.0)
    lab = np.dstack([L, a0 * gain, b0 * gain]).astype(np.float32)
    return P.from_lab(lab) * 255.0


def body_frame(k=4):
    """(frame, facts): the planted face with a piece of "body" under it - a square of skin of the colour of that
    face, with three quiet blotches and a mole on it, and a fourth blotch with a mole in its middle - and, beside
    it, two things that are NOT skin: a square of saturated red (a dress) and one of warm grey (a backdrop in warm
    light). All on plain grey."""
    one, clean, facts = planted_frame(k)
    h, w = one.shape[:2]
    region = P.Region(one, facts["face"])
    sel = region.skin_hard > 0.5
    skin_rgb = np.median(region.rgb[sel], axis=0) * 255.0
    rng = np.random.default_rng(11)
    canvas = np.full((h + 700, w, 3), 118.0, np.float32)
    canvas[:h] = one
    yy, xx = np.mgrid[0:360, 0:360].astype(np.float32)
    patch = skin_of(region, 0.80 + 0.18 * xx / 360.0)                                   # lit from one side
    spots = []
    for cx, cy in ((90, 100), (250, 120), (170, 270)):
        g = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * 14.0 ** 2)))
        patch += g[..., None] * np.array((7.0, -5.0, -4.0), np.float32)                 # a quiet reddish blotch
        spots.append((cx, cy))
    mole = (270, 250)
    g = np.exp(-(((xx - mole[0]) ** 2 + (yy - mole[1]) ** 2) / (2 * 3.2 ** 2)))
    patch += g[..., None] * np.array((-90.0, -85.0, -75.0), np.float32)
    on_blotch = (90, 200)                                                               # a mole that sits on a blotch
    g = np.exp(-(((xx - on_blotch[0]) ** 2 + (yy - on_blotch[1]) ** 2) / (2 * 14.0 ** 2)))
    patch += g[..., None] * np.array((7.0, -5.0, -4.0), np.float32)
    g = np.exp(-(((xx - on_blotch[0]) ** 2 + (yy - on_blotch[1]) ** 2) / (2 * 3.2 ** 2)))
    patch += g[..., None] * np.array((-90.0, -85.0, -75.0), np.float32)
    x0, y0 = 120, h + 170
    canvas[y0:y0 + 360, x0:x0 + 360] = patch
    red = (x0 + 420, y0, x0 + 620, y0 + 200)
    canvas[red[1]:red[3], red[0]:red[2]] = (176.0, 22.0, 30.0)
    # The hue of skin with half of its colour, and lit: about (169, 155, 145). Its colour lies inside what MAY be
    # skin and outside what surely is, so only the rule «a fifth of a piece must surely be skin» keeps it out. (A
    # darker one, as this was at first, has so little colour that the grain alone scatters its hue, and it was
    # dropped as crumbs: the check passed with that rule switched off.)
    warm = (x0 + 420, y0 + 230, x0 + 620, y0 + 360)
    canvas[warm[1]:warm[3], warm[0]:warm[2]] = skin_of(region, np.full((130, 200), 0.80, np.float32), colour=0.53)
    canvas += rng.normal(0, 1.5, canvas.shape)
    frame = np.rint(np.clip(canvas, 0, 255)).astype(np.uint8)
    facts = dict(facts, patch=(x0, y0, x0 + 360, y0 + 360), spots=[(x0 + cx, y0 + cy) for cx, cy in spots],
                 body_mole=(x0 + mole[0], y0 + mole[1]), mole_on_blotch=(x0 + on_blotch[0], y0 + on_blotch[1]), red=red, warm=warm)
    return frame, facts


def form_frame(k=4):
    """(frame, facts): the body frame with two things on its skin that are neither blotches nor moles.

    A crest - the back of a knuckle: a soft bright ridge, 26 levels high, with a few glints on its top. It is the
    form of the body. And a bay: a notch of white that comes into the skin from its rim - a glint that has not the
    colour of skin - with a quiet blotch at its tip, so that there is something to even right beside it."""
    frame, facts = body_frame(k)
    px0, py0, px1, py1 = facts["patch"]
    img = frame.astype(np.float32)
    yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]].astype(np.float32)
    cx, cy = px0 + 62, py0 + 300
    img += (26.0 * np.exp(-((xx - cx) ** 2) / (2 * 5.0 ** 2)) * np.exp(-((yy - cy) ** 2) / (2 * 14.0 ** 2)))[..., None]
    for dy in (-12, -5, 3, 10):
        img[cy + dy, cx + (dy % 2)] += 30.0
    bx, by = px0 + 280, py0 + 190
    g = np.exp(-(((xx - bx) ** 2 + (yy - by) ** 2) / (2 * 14.0 ** 2)))
    img += g[..., None] * np.array((7.0, -5.0, -4.0), np.float32)
    bay = (px0 + 300, by - 7, px1, by + 7)
    img[bay[1]:bay[3], bay[0]:bay[2]] = 250.0
    return np.rint(np.clip(img, 0, 255)).astype(np.uint8), dict(facts, crest=(cx, cy), bay=bay)


def glare_frame(k=4):
    """(frame, facts): a face and, under it, a square of skin with three washed-out things of ONE colour - nearly
    white, a fifth of the colour of skin, about (248, 239, 233):

    a glare      the skin passes into it smoothly and surrounds it - skin lit too hard; it is skin
    a window     the same colour with a hard edge, enclosed by the skin - a strap, the wall seen between an arm and
                 the body; it is not skin
    a wall       the skin passes into it smoothly along one side, but it is not enclosed - a cream wall behind a
                 shoulder; it is not skin"""
    one, clean, facts = planted_frame(k)
    h, w = one.shape[:2]
    region = P.Region(one, facts["face"])
    rng = np.random.default_rng(13)
    canvas = np.full((h + 700, w, 3), 118.0, np.float32)
    canvas[:h] = one
    x0, y0, side = 40, h + 100, 560
    yy, xx = np.mgrid[0:side, 0:side].astype(np.float32)
    patch = skin_of(region, 0.80 + 0.10 * xx / side)
    washed = skin_of(region, np.full((side, side), 1.17, np.float32), colour=0.22)
    gx, gy = 170, 180
    mix = np.exp(-(((xx - gx) ** 2 + (yy - gy) ** 2) / (2 * 50.0 ** 2)))[..., None]
    patch = patch * (1.0 - mix) + washed * mix
    win = (330, 330, 480, 480)
    patch[win[1]:win[3], win[0]:win[2]] = washed[win[1]:win[3], win[0]:win[2]]
    ramp = np.clip((xx - (side - 60)) / 60.0, 0.0, 1.0)[..., None]
    ramp = ramp * ramp * (3.0 - 2.0 * ramp)
    canvas[y0:y0 + side, x0:x0 + side] = patch * (1.0 - ramp) + washed * ramp
    wall = (x0 + side, y0, min(w - 20, x0 + side + 400), y0 + side)
    canvas[wall[1]:wall[3], wall[0]:wall[2]] = washed[0, 0]
    canvas += rng.normal(0, 1.5, canvas.shape)
    return np.rint(np.clip(canvas, 0, 255)).astype(np.uint8), dict(
        facts, patch=(x0, y0, x0 + side, y0 + side), glare=(x0 + gx, y0 + gy),
        window=(x0 + win[0], y0 + win[1], x0 + win[2], y0 + win[3]), wall=wall)


def relief_frame(k=4):
    """(frame, facts): a face and, under it, a square of skin for the three things a retoucher tells apart by size:

    the light     a soft glare 30 levels high and 90 px across (wider than any blotch) - it must STAY
    the relief    small bumps and pits, 9 levels and 7 px across, twelve on the slope of the glare and twelve on
                  plain skin - they must GO (in the glare too)
    the texture   pores: a grain of 3 levels a little coarser than a pixel, on a plain part of the square - it must
                  STAY (grain that differs from pixel to pixel proves nothing: it is far from the size of the
                  relief, and a correction that leaks into the texture leaves it alone)"""
    one, clean, facts = planted_frame(k)
    h, w = one.shape[:2]
    region = P.Region(one, facts["face"])
    rng = np.random.default_rng(17)
    canvas = np.full((h + 700, w, 3), 118.0, np.float32)
    canvas[:h] = one
    x0, y0, side = 40, h + 100, 560
    yy, xx = np.mgrid[0:side, 0:side].astype(np.float32)
    patch = skin_of(region, 0.74 + 0.08 * xx / side)
    glare = (170, 170)
    patch += (30.0 * np.exp(-(((xx - glare[0]) ** 2 + (yy - glare[1]) ** 2) / (2 * 45.0 ** 2))))[..., None]
    bumps = []
    for i in range(12):
        a = 2 * math.pi * i / 12
        for cx, cy in ((glare[0] + 60 * math.cos(a), glare[1] + 60 * math.sin(a)), (400 + 60 * math.cos(a), 170 + 60 * math.sin(a))):
            sign = 1.0 if i % 2 == 0 else -1.0
            patch += (sign * 9.0 * np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * 3.0 ** 2))))[..., None]
            bumps.append((x0 + cx, y0 + cy, sign))
    plain = (300, 330, 500, 500)
    pores = cv2.GaussianBlur(rng.normal(0, 1.0, (plain[3] - plain[1] + 80, plain[2] - plain[0] + 80)).astype(np.float32), (0, 0), 0.8)
    patch[plain[1] - 40:plain[3] + 40, plain[0] - 40:plain[2] + 40] += (3.0 * pores / float(pores.std()))[..., None]
    canvas[y0:y0 + side, x0:x0 + side] = patch
    canvas += rng.normal(0, 1.5, canvas.shape)
    return np.rint(np.clip(canvas, 0, 255)).astype(np.uint8), dict(
        facts, patch=(x0, y0, x0 + side, y0 + side), glare=(x0 + glare[0], y0 + glare[1]), bumps=bumps,
        plain=(x0 + plain[0], y0 + plain[1], x0 + plain[2], y0 + plain[3]))


def shade_frame(k=4):
    """(frame, facts): the planted face in a low light (0.55 of its lightness) with two more things on it: a LIGHT
    hair - a fair hair that catches the light - on the cheek that has the mole, and a tiny dark dot on the chin,
    as dark as the mole and a quarter of its size (the search sees 0.85 u² of it; of the mole, 3.3 u²)."""
    one, clean, facts = planted_frame(k)
    u = facts["u"]
    pts = facts["face"].pts[:, :2]
    img = one.astype(np.float32) * 0.55
    dot = pts[175] + np.array([0.0, -2.0]) * u
    m = np.zeros(img.shape[:2], np.uint8)
    cv2.circle(m, (int(round(dot[0] * 8)), int(round(dot[1] * 8))), int(round(0.42 * u * 8)), 255, -1, cv2.LINE_AA, 3)
    img = np.clip(img + cv2.GaussianBlur(m.astype(np.float32) / 255.0, (0, 0), 0.6)[..., None] * np.array((-62, -60, -54), np.float32), 0, 255)
    img, hair = _hair(img, pts[425] + np.array([10.0, -13.0]) * u, pts[425] + np.array([6.0, 10.0]) * u, 1.5 * u, -0.5)
    return np.rint(np.clip(img, 0, 255)).astype(np.uint8), dict(facts, light_hair=hair > 0.5, dot=dot)


def ear_frame(k=4):
    """(frame, facts): the planted face with skin that goes on BEYOND the oval of its landmarks - a round piece of
    the colour of its skin, a little darker, set against the side of the face as an ear or a neck is - and a quiet
    reddish blotch lying right across the oval. Version 0.1.0 evened the tone inside the oval only: the half of
    such a blotch that is inside went, the half outside stayed, with a line between them."""
    one, clean, facts = planted_frame(k)
    h, w = one.shape[:2]
    face = facts["face"]
    u = facts["u"]
    region = P.Region(one, face)
    pts = face.pts[:, :2]
    side = pts[454]                                         # the side of the face, at the height of the cheek
    out = side - pts[1]
    out = out / (np.linalg.norm(out) + 1e-6)                # from the nose outward
    centre = side + 7.0 * u * out
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    inside = (np.hypot(xx - centre[0], yy - centre[1]) <= 17.0 * u).astype(np.float32)
    alpha = cv2.GaussianBlur(inside, (0, 0), 1.5)[..., None]
    img = one.astype(np.float32) * (1 - alpha) + skin_of(region, np.full((h, w), 0.90, np.float32)) * alpha
    g = np.exp(-(((xx - side[0]) ** 2 + (yy - side[1]) ** 2) / (2 * (2.6 * u) ** 2)))
    img += g[..., None] * np.array((8.0, -5.0, -4.0), np.float32)
    img += np.random.default_rng(7).normal(0, 1.5, img.shape) * alpha
    return np.rint(np.clip(img, 0, 255)).astype(np.uint8), dict(facts, side=side, out=out, ear=inside > 0.5)


def to16(img8):
    return (img8.astype(np.uint32) * 32768 // 255).astype(np.uint16)


def laid(img, layers, opacity=None):
    return P.lay_over(img, layers, opacity)


def levels(a, b):
    """The largest difference of two float pictures, in 8-bit levels."""
    return float(np.abs(a - b).max() * 255.0)


def same_layers(a, b):
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if any(x[key] != y[key] for key in ("kind", "blend", "opacity", "left", "top", "width", "height")):
            return False
        if x["rgba"].dtype != y["rgba"].dtype or not np.array_equal(x["rgba"], y["rgba"]):
            return False
    return True


def adds_of(layer, shape):
    """What a Linear Light layer adds at full opacity, as a float picture of the frame (levels of 255)."""
    out = np.zeros(shape[:2] + (3,), np.float32)
    t, l = layer["top"], layer["left"]
    on = P.to_unit(layer["rgba"][..., 3:4])
    out[t:t + layer["height"], l:l + layer["width"]] = P.linear_light_adds(layer["rgba"]) * on * 255.0
    return out


ALL_OFF = {key: 0 for key in P.DEFAULTS}
ALL_FULL = {key: 100 for key in P.LIVE_KEYS}
_who = None


def who():
    global _who
    if _who is None:
        import whois
        _who = whois.WhoIs()
    return _who


# ----------------------------------------------------------------------------------------------------------------
# The engine
# ----------------------------------------------------------------------------------------------------------------
def check_engine():
    frame, clean, facts = planted_frame()
    u, spot, mole, hair = facts["u"], facts["spot"], facts["mole"], facts["hair"]
    h, w = frame.shape[:2]
    face = facts["face"]
    pts = face.pts[:, :2]

    found = finder().find(cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))
    eyes_y = (pts[33][1] + pts[263][1]) / 2.0
    check("engine: one face is found on the trial photo, the right way up",
          len(found) == 1 and 380 < found[0].size < 480 and eyes_y < pts[1][1] < pts[13][1] < pts[152][1]
          and pts[33][0] < pts[1][0] < pts[263][0],
          f"faces {len(found)}, size {found[0].size:.0f} px" if found else "none")

    other = faces.FaceFinder()
    other.yunet_path, other.mesh_path = "/no/such/file.onnx", "/no/such/file.onnx"
    got = other.find(cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))
    by_bytes = True
    try:
        cv2.dnn.readNetFromONNX(faces._file_bytes(os.path.join(faces.MODELS_DIR, faces.MESH_FILE)))
    except Exception:
        by_bytes = False
    check("engine: the models are handed to OpenCV as bytes (a folder named in Cyrillic cannot hide them)",
          len(got) == 1 and by_bytes, f"faces {len(got)}, landmark model from bytes: {by_bytes}")

    before_hash = hashlib.sha256(frame.tobytes()).hexdigest()
    t0 = time.monotonic()
    people, layers = P.retouch_frame(frame, finder(), who=who())
    seconds = time.monotonic() - t0
    out = laid(frame, layers)
    f_in, f_clean = P.to_unit(frame), P.to_unit(clean)
    info = people[0]["info"] if people else {}
    by_kind = {l["kind"]: l for l in layers}
    check("engine: the photo that was given is not changed", hashlib.sha256(frame.tobytes()).hexdigest() == before_hash)
    listed = [(l["kind"], l["blend"], l["opacity"]) for l in layers]
    live_kinds = [k for k in P.LIVE_KEYS if k in by_kind]
    check("engine: the layers are the mended spots (ordinary) and then one Linear Light layer for a slider, in the "
          "order of the sliders, each with the slider's value as its opacity",
          listed[:1] == [("defects", "normal", 100)]
          and listed[1:] == [(k, "linearLight", P.DEFAULTS[k]) for k in live_kinds]
          and all(k in by_kind for k in ("tone", "smooth", "shine", "undereye", "eyes", "teeth")), str(listed))

    d_spot = disc((h, w), spot, 1.0 * u)

    def redness(pic):
        return float((pic[..., 0] - pic[..., 1])[d_spot].mean() * 255.0)

    r_clean, r_in, r_out = redness(f_clean), redness(f_in), redness(out)
    check("engine: the planted pimple is mended", r_in - r_clean > 25 and abs(r_out - r_clean) < 8 and info.get("spots", 0) >= 1,
          f"redness: clean skin {r_clean:.1f}, planted {r_in:.1f}, after {r_out:.1f}; spots found {info.get('spots')}")

    dark_in = float((f_clean - f_in)[hair].mean() * 255.0)
    dark_out = float((f_clean - out)[hair].mean() * 255.0)
    check("engine: the planted hair is mended", dark_in > 30 and dark_out < 0.2 * dark_in and info.get("hairs", 0) >= 1,
          f"darker than clean skin by {dark_in:.1f} levels, after by {dark_out:.1f}; hairs found {info.get('hairs')}")

    d_mole = disc((h, w), mole, 0.9 * u)
    mole_change = float(np.abs(out - f_in)[d_mole].max() * 255.0)
    mole_full = float(np.abs(laid(frame, layers, ALL_FULL) - f_in)[d_mole].max() * 255.0)
    check("engine: the planted mole stays - also with every slider at 100", mole_change <= 4.0 and mole_full <= 6.0,
          f"largest change on it {mole_change:.1f} levels, with the sliders at 100: {mole_full:.1f}")
    p100, l100 = P.retouch_frame(frame, finder(), {"spots": 100, "hairs": 100})
    mole_100 = float(np.abs(laid(frame, l100) - f_in)[d_mole].max() * 255.0)
    check("engine: the mole stays with both sliders of defects at 100", mole_100 <= 4.0,
          f"largest change on it {mole_100:.1f} levels; moles kept {p100[0]['info'].get('moles_kept')}")
    p0, l0 = P.retouch_frame(frame, finder(), dict(ALL_OFF, hairs=100))
    mole_h = float(np.abs(laid(frame, l0) - f_in)[d_mole].max() * 255.0)
    check("engine: the hair search alone does not take the mole for a hair", mole_h <= 1.0, f"largest change {mole_h:.1f} levels")

    people_off, layers_off = P.retouch_frame(frame, finder(), ALL_OFF)
    _, plain_off = P.retouch_frame(frame, finder(), ALL_OFF, live=False)
    check("engine: every slider at 0 - nothing is mended, the layers of the sliders lie there at opacity 0 and the "
          "photo looks as it was; asked for one ordinary layer, there is none",
          "defects" not in [l["kind"] for l in layers_off] and all(l["opacity"] == 0 for l in layers_off) and len(layers_off) >= 5
          and levels(laid(frame, layers_off), f_in) == 0.0 and plain_off == [] and people_off[0]["done"],
          f"layers {[(l['kind'], l['opacity']) for l in layers_off]}, plain {len(plain_off)}")

    full = laid(frame, layers, ALL_FULL)
    changed = np.abs(full - f_in).max(axis=2) > 0
    region = P.Region(frame, face)
    skin = P.FrameSkin(frame, [region])
    k = skin.k
    grown = cv2.dilate(skin.mask.astype(np.uint8), np.ones((5, 5), np.uint8))
    allowed = cv2.resize(grown, (w, h), interpolation=cv2.INTER_NEAREST) > 0
    allowed[region.y0:region.y1, region.x0:region.x1] |= (region.oval > 0.5) | (region.wide_hard > 0.5)
    allowed = cv2.dilate(allowed.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    stray = int((changed & ~allowed).sum())
    check("engine: nothing changes where there is neither the face nor skin", int(changed.sum()) > 1000 and stray == 0,
          f"changed {int(changed.sum())} px, of them away from the face and the skin {stray}")
    tight = True
    inside = True
    for l in layers:
        a = l["rgba"][..., 3]
        tight &= bool(a[0].any() and a[-1].any() and a[:, 0].any() and a[:, -1].any())
        inside &= l["left"] >= 0 and l["top"] >= 0 and l["left"] + l["width"] <= w and l["top"] + l["height"] <= h
        inside &= l["rgba"].shape == (l["height"], l["width"], 4) and l["rgba"].dtype == np.uint8
    check("engine: every layer lies inside the photo and is cut to what it changes", tight and inside)
    limit = float(np.abs(full - f_in).max() * 255.0)
    check("engine: no wild pixel in the result, with every slider at 100", np.isfinite(full).all() and limit < 110,
          f"largest change {limit:.0f} levels")
    # where a layer lies, to the pixel: the layer of the eyes adds clarity - the fine detail of the eyes themselves -
    # so what it adds fits the detail of the photo best when it is not shifted at all
    grey = np.array([0.299, 0.587, 0.114], np.float32)
    eye_adds = adds_of(by_kind["eyes"], frame.shape) @ grey
    detail = (f_in - P.gauss(f_in, 0.6 * u)) @ grey
    fits = {}
    for dy in (-1, 0, 1):
        for dx in (-2, -1, 0, 1, 2):
            fits[(dx, dy)] = float((eye_adds * np.roll(detail, (dy, dx), axis=(0, 1))).sum())
    best = max(fits, key=fits.get)
    check("engine: a layer lies where its correction belongs, to the pixel: what the layer of the eyes adds fits the "
          "detail of the eyes best unshifted", best == (0, 0) and fits[(0, 0)] > 0,
          f"the best fit is at a shift of {best} px; one pixel aside it is {100.0 * max(fits[(1, 0)], fits[(-1, 0)]) / max(fits[(0, 0)], 1e-9):.0f} % of that")

    # ---- the sliders: a layer of its own each, its opacity is the slider
    alone = {}
    for key in P.LIVE_KEYS:
        if key in by_kind:
            alone[key] = [float(np.abs(laid(frame, [by_kind[key]], {key: v}) - f_in).mean() * 255.0 * 1000) for v in (0, 20, 80)]
    weaker = [f"{key}: {v}" for key, v in alone.items() if not (v[0] == 0.0 and 0 < v[1] < v[2])]
    check("engine: the layer of a slider does nothing at opacity 0, something at 20 and more at 80", not weaker and len(alone) >= 6,
          "; ".join(weaker) if weaker else ", ".join(f"{k} {v[1]:.0f}<{v[2]:.0f}" for k, v in alone.items()))
    moved_p = dict(P.DEFAULTS, tone=85, smooth=5, shine=0, undereye=100, eyes=61, teeth=7, body_tone=3, body_smooth=99)
    _, moved = P.retouch_frame(frame, finder(), moved_p, who=who())
    same_pixels = len(moved) == len(layers) and all(
        a["kind"] == b["kind"] and np.array_equal(a["rgba"], b["rgba"]) and (a["left"], a["top"]) == (b["left"], b["top"])
        and b["opacity"] == (100 if b["kind"] == "defects" else int(moved_p[b["kind"]])) for a, b in zip(layers, moved))
    check("engine: the layer of a slider holds the same pixels whatever the slider says - only its opacity is the "
          "slider's value: moving a slider needs no new computation", same_pixels,
          str([(l["kind"], l["opacity"]) for l in moved]))
    worst = []
    for name, params in (("standard", {}), ("all at 100", ALL_FULL), ("tone 85, the rest 0", dict(ALL_OFF, tone=85)),
                         ("eyes 70, teeth 100", dict(ALL_OFF, eyes=70, teeth=100, spots=60, hairs=50))):
        _, live_l = P.retouch_frame(frame, finder(), params, who=who())
        _, one_layer = P.retouch_frame(frame, finder(), params, live=False, who=who())
        diff = np.abs(laid(frame, live_l) - laid(frame, one_layer)) * 255.0
        worst.append((name, float(diff.max()), float(diff.mean()), [(l["kind"], l["blend"]) for l in one_layer]))
    check("engine: asked for ONE ordinary layer (a Photoshop that would not take Linear Light), the picture is the "
          "same - to within the rounding of the 8-bit layers",
          all(mx <= 8.0 and mean <= 0.25 and kinds == [("retouch", "normal")] for _, mx, mean, kinds in worst),
          "; ".join(f"{name}: largest {mx:.1f}, mean {mean:.3f}" for name, mx, mean, _ in worst))
    _, only_spots = P.retouch_frame(frame, finder(), dict(ALL_OFF, spots=80))
    _, only_hairs = P.retouch_frame(frame, finder(), dict(ALL_OFF, hairs=80))
    s_def = [l for l in only_spots if l["kind"] == "defects"]
    h_def = [l for l in only_hairs if l["kind"] == "defects"]
    check("engine: «spots» and «hairs» write into the layer of the mended places and nowhere else",
          len(s_def) == 1 and len(h_def) == 1 and levels(laid(frame, only_spots), laid(frame, s_def)) == 0.0
          and levels(laid(frame, only_hairs), laid(frame, h_def)) == 0.0
          and float(np.abs(laid(frame, s_def) - f_in)[d_spot].max()) > 0 and float(np.abs(laid(frame, h_def) - f_in)[hair].max()) > 0)

    # ---- a Linear Light layer says what was meant
    rng = np.random.default_rng(3)
    want = np.concatenate([np.full((64, 64, 3), v, np.float32) for v in (-7.3, -1.7, -0.5, 0.0, 0.4, 1.0, 2.5, 30.0)], axis=1) / 255.0
    want = np.concatenate([want, (rng.uniform(-12, 12, want.shape) / 255.0).astype(np.float32)], axis=0)
    coded = P.to_linear_light(want, np.ones(want.shape[:2], bool), 5, 9, np.uint8)
    back = P.linear_light_adds(coded) * 255.0
    bands = [abs(float(back[:64, i * 64:(i + 1) * 64].mean()) - v) for i, v in enumerate((-7.3, -1.7, -0.5, 0.0, 0.4, 1.0, 2.5, 30.0))]
    coded16 = P.to_linear_light(want, np.ones(want.shape[:2], bool), 5, 9, np.uint16)
    err16 = float(np.abs(P.linear_light_adds(coded16) * 255.0 - want * 255.0).max())
    zero = P.to_linear_light(np.zeros((8, 8, 3), np.float32), np.ones((8, 8), bool), 0, 0, np.uint8)
    check("engine: an 8-bit Linear Light layer says what was meant - on average exactly, at a pixel to within 2 levels; "
          "a 16-bit one exactly; «nothing» is grey 128",
          max(bands) < 0.06 and float(np.abs(back - want * 255.0).max()) <= 2.0 and err16 < 0.01
          and bool((zero[..., :3] == 128).all()) and int(coded[..., 3].min()) == 255,
          f"averages off by at most {max(bands):.3f} levels, a pixel by at most {float(np.abs(back - want * 255.0).max()):.2f}; 16 bit {err16:.4f}")

    # ---- no correction ends in a line across the skin (0.1.0: a hard line between a cheek and an ear)
    ear, ef = ear_frame()
    ep, el = P.retouch_frame(ear, finder(), who=who())
    e_tone = [l for l in el if l["kind"] == "tone"]
    e_body = [l for l in el if l["kind"] == "body_tone"]
    side, outward = ef["side"], ef["out"]
    red_cut = np.zeros(ear.shape[:2], np.float32)
    for l in e_tone + e_body:                             # with both sliders at 100: the face and what lies beyond it
        add = adds_of(l, ear.shape)
        red_cut += -(add[..., 0] - add[..., 1])
    red_cut = cv2.GaussianBlur(red_cut, (0, 0), 1.5)       # (the rounding noise of the 8-bit layer averaged out)

    def at(point):
        return float(red_cut[int(round(point[1])), int(round(point[0]))])

    # where the oval of the face - as the engine draws it on THIS frame - crosses the line through the blotch
    e_face = finder().find(cv2.cvtColor(ear, cv2.COLOR_RGB2BGR))
    cross = None
    if len(e_face) == 1:
        e_region = P.Region(ear, e_face[0])
        q = side - np.array([e_region.x0, e_region.y0])
        steps = np.arange(-40.0, 40.5, 1.0)
        inside_oval = [e_region.oval[int(round(q[1] + t * outward[1])), int(round(q[0] + t * outward[0]))] > 0.5 for t in steps]
        flips = [float(steps[i]) for i in range(1, len(steps)) if inside_oval[i - 1] and not inside_oval[i]]
        cross = flips[0] if len(flips) == 1 else None
    t0 = cross if cross is not None else 0.0

    def planted(t):
        """How much redder (R - G, levels) the planted blotch is, t px from its middle."""
        return 13.0 * float(np.exp(-(t * t) / (2.0 * (2.6 * ef["u"]) ** 2)))

    r_mid = at(side)
    part_in, part_out = at(side + (t0 - 7.0) * outward) / planted(t0 - 7.0), at(side + (t0 + 7.0) * outward) / planted(t0 + 7.0)
    along = [at(side + (t0 + t) * outward) for t in np.arange(-12.0, 12.5, 1.0)]
    jump = max(abs(a - b) for a, b in zip(along, along[1:]))
    check("engine: a blotch lying across the oval of the face is evened on BOTH sides of the oval, with no step "
          "between them (0.1.0 stopped at the oval: a hard line between a cheek and an ear)",
          cross is not None and abs(cross) <= 12.0 and len(e_tone) == 1 and r_mid > 4.0 and part_in > 0.25 and part_out > 0.25
          and 0.5 < part_in / max(part_out, 1e-6) < 2.0 and jump < 0.2 * r_mid,
          f"the oval crosses the blotch {'nowhere' if cross is None else f'{cross:+.0f} px from its middle'}; of the planted "
          f"redness the tone layer takes {100 * part_in:.0f} % at 7 px inside the oval and {100 * part_out:.0f} % at 7 px "
          f"outside; the largest step from one pixel to the next across the oval {jump:.2f} levels")
    again_p, again_l = P.retouch_frame(frame, finder(), who=who())
    check("engine: the same photo twice gives the same layers, byte for byte", same_layers(layers, again_l))

    rgba = np.dstack([frame, np.full((h, w), 255, np.uint8)])
    _, l_rgba = P.retouch_frame(rgba, finder(), who=who())
    check("engine: a photo with a fourth channel gives the same layers", same_layers(layers, l_rgba))

    f16 = to16(frame)
    p16, l16 = P.retouch_frame(f16, finder(), who=who())
    diff16 = np.abs(laid(f16, l16) - out) * 255.0
    check("engine: a 16-bit photo gives 16-bit layers and the same picture",
          all(l["rgba"].dtype == np.uint16 for l in l16) and [l["kind"] for l in l16] == [l["kind"] for l in layers]
          and float(diff16.max()) <= 4.5 and float(diff16.mean()) <= 0.3 and max(int(l["rgba"].max()) for l in l16) <= 32768,
          f"differs from the 8-bit result by at most {float(diff16.max()):.2f} levels, {float(diff16.mean()):.3f} on average")
    _, lf = P.retouch_frame(f_in, finder(), who=who())
    diff_f = np.abs(laid(f_in, lf) - out) * 255.0
    check("engine: a photo given as fractions 0..1 gives the same picture", float(diff_f.max()) <= 4.5 and float(diff_f.mean()) <= 0.3,
          f"differs by at most {float(diff_f.max()):.2f} levels")

    # ---- who is who, and how near
    as_child_p, as_child = P.retouch_frame(frame, finder(), kinds={1: "child"}, who=who())
    kid = {l["kind"]: l for l in as_child}
    ratio = float(np.abs(adds_of(kid["tone"], frame.shape)).mean() / max(1e-6, np.abs(adds_of(by_kind["tone"], frame.shape)).mean()))
    check("engine: the woman of the trial photo is called a woman; called a child by the user, she gets a lighter hand "
          "and no whiter teeth",
          people[0]["kind"] == "woman" and 15 <= people[0]["age"] <= 60 and as_child_p[0]["kind"] == "child"
          and "teeth" in by_kind and "teeth" not in kid and 0.5 < ratio < 0.7,
          f"called {people[0]['kind']}, {people[0]['age']} years; as a child the tone layer is {ratio:.2f} of the woman's")
    no_who_p, _ = P.retouch_frame(frame, finder())
    check("engine: without the model that says who it is the retouch still works (everybody is a woman)",
          no_who_p[0]["kind"] == "woman" and no_who_p[0]["done"])
    check("engine: how near a person is - by the size of the face in the frame",
          people[0]["plan"] == "close" and P.plan_of(430, (1024, 1024)) == "close" and P.plan_of(430, (2400, 3000)) == "medium"
          and P.plan_of(390, (5760, 3840)) == "far", f"the trial photo: {people[0]['plan']}")

    # ---- the skin of the body
    body, bf = body_frame()
    bp, bl = P.retouch_frame(body, finder(), who=who())
    b_in = P.to_unit(body)
    b_full = laid(body, bl, ALL_FULL)
    b_kind = {l["kind"]: l for l in bl}
    px0, py0, px1, py1 = bf["patch"]

    def blotch(pic):
        """How much redder the three planted blotches are than the skin of the patch around them, levels."""
        red = (pic[..., 0] - pic[..., 1]) * 255.0
        vals = []
        for cx, cy in bf["spots"]:
            ring = disc(pic.shape, (cx, cy), 40) & ~disc(pic.shape, (cx, cy), 26)
            vals.append(float(red[disc(pic.shape, (cx, cy), 7)].mean() - red[ring].mean()))
        return float(np.mean(vals))

    b_before, b_std, b_after = blotch(b_in), blotch(laid(body, bl)), blotch(b_full)
    d_bm = disc(body.shape, bf["body_mole"], 4)
    bm_change = float(np.abs(b_full - b_in)[d_bm].max() * 255.0)
    bm_dark = float((b_in.mean(axis=2)[disc(body.shape, bf["body_mole"], 30) & ~disc(body.shape, bf["body_mole"], 14)].mean()
                     - b_in.mean(axis=2)[disc(body.shape, bf["body_mole"], 2)].mean()) * 255.0)
    bm_dark_after = float((b_full.mean(axis=2)[disc(body.shape, bf["body_mole"], 30) & ~disc(body.shape, bf["body_mole"], 14)].mean()
                           - b_full.mean(axis=2)[disc(body.shape, bf["body_mole"], 2)].mean()) * 255.0)
    check("engine: the skin of a body is found by the colour of the face and evened: quiet blotches fade, with the "
          "sliders at 100 nearly to nothing",
          "body_tone" in b_kind and "body_smooth" in b_kind and b_before > 5.0 and b_after < 0.35 * b_before and b_after < b_std < b_before,
          f"blotches redder than the skin around by {b_before:.1f} levels, standard {b_std:.1f}, at 100: {b_after:.1f}")
    check("engine: a mole on the body stays as dark against its skin as it was",
          bm_dark > 40 and abs(bm_dark_after - bm_dark) <= 0.04 * bm_dark,
          f"darker than the skin around by {bm_dark:.0f} levels, after by {bm_dark_after:.0f} (it moved by {bm_change:.0f} with its skin)")

    # a mole on a blotch: how much redness is taken away right beside the mole, and a little farther from it
    mb = bf["mole_on_blotch"]
    took = ((b_full[..., 0] - b_full[..., 1]) - (b_in[..., 0] - b_in[..., 1])) * 255.0
    took_near = float(took[disc(body.shape, mb, 9) & ~disc(body.shape, mb, 5)].mean())
    took_far = float(took[disc(body.shape, mb, 16) & ~disc(body.shape, mb, 12)].mean())
    mb_dark, mb_dark_after = (float((pic.mean(axis=2)[disc(body.shape, mb, 15) & ~disc(body.shape, mb, 9)].mean()
                                     - pic.mean(axis=2)[disc(body.shape, mb, 2)].mean()) * 255.0) for pic in (b_in, b_full))
    check("engine: a blotch under a mole is evened right up to the mole, and the mole stays as dark against it - no ring "
          "of the old tone is left around a mole",
          took_far <= -2.0 and took_near <= 0.6 * took_far and mb_dark > 40 and abs(mb_dark_after - mb_dark) <= 0.06 * mb_dark,
          f"of the redness, {-took_near:.1f} levels are taken 5 to 9 px from the mole and {-took_far:.1f} at 12 to 16 px; the mole is "
          f"darker than the skin beside it by {mb_dark:.0f} levels, after by {mb_dark_after:.0f}")
    b_changed = np.abs(b_full - b_in).max(axis=2) > 0
    not_skin = np.zeros(body.shape[:2], bool)
    for x0, y0, x1, y1 in (bf["red"], bf["warm"]):
        not_skin[y0 - 12:y1 + 12, x0 - 12:x1 + 12] = True
    plain_grey = np.ones(body.shape[:2], bool)
    plain_grey[:h] = False
    plain_grey[py0 - 14:py1 + 14, px0 - 14:px1 + 14] = False
    inside_patch = np.zeros(body.shape[:2], bool)
    inside_patch[py0 + 40:py1 - 40, px0 + 40:px1 - 40] = True
    check("engine: what only looks like skin is left alone - a red dress, a grey backdrop in warm light, plain grey",
          int((b_changed & not_skin).sum()) == 0 and int((b_changed & plain_grey).sum()) == 0
          and float((b_changed & inside_patch).sum()) > 0.6 * float(inside_patch.sum()),
          f"changed px: on the red and the warm grey {int((b_changed & not_skin).sum())}, on plain grey "
          f"{int((b_changed & plain_grey).sum())}, of the middle of the skin {100.0 * (b_changed & inside_patch).sum() / inside_patch.sum():.0f} %")
    edge = np.abs(b_full - b_in).max(axis=2) * 255.0
    rim_band = np.zeros(body.shape[:2], bool)
    rim_band[py0:py1, px0:px1] = True
    rim_band[py0 + 6:py1 - 6, px0 + 6:px1 - 6] = False
    check("engine: at the rim of a piece of skin the corrections of the tone fade out - no bright or dark line along it",
          float(np.abs(adds_of(b_kind["body_tone"], body.shape))[rim_band].max()) <= 2.5,
          f"the tone layer adds at most {float(np.abs(adds_of(b_kind['body_tone'], body.shape))[rim_band].max()):.1f} levels within 6 px of the rim "
          f"(inside: up to {float(np.abs(adds_of(b_kind['body_tone'], body.shape))[inside_patch].max()):.1f})")

    # ---- the form of a body, and a rim in the middle of smooth skin (16 bit: its layers are exact, not dithered)
    form, ff = form_frame()
    _, fl = P.retouch_frame(to16(form), finder(), who=who())
    f_kind = {l["kind"]: l for l in fl}
    f_tone, f_smooth = adds_of(f_kind["body_tone"], form.shape), adds_of(f_kind["body_smooth"], form.shape)
    cx, cy = ff["crest"]
    top = (slice(cy - 7, cy + 8), slice(cx - 3, cx + 4))
    around = f_tone[cy - 30:cy + 31, cx - 30:cx + 31]
    step = max(float(np.abs(np.diff(around, axis=0)).max()), float(np.abs(np.diff(around, axis=1)).max()))
    tone_top, smooth_top = float(np.abs(f_tone[top]).max()), float(np.abs(f_smooth[top]).max())
    check("engine: the form of a body stays - the crest of a knuckle is neither evened nor smoothed, and the tone "
          "around it changes without a step (cut out like a mole, it stood as a pale patch with a hard edge)",
          tone_top <= 1.0 and smooth_top <= 1.0 and step <= 1.5 and float(np.abs(around).max()) >= 2.0,
          f"on the top of the crest the tone layer adds up to {tone_top:.2f} levels and the smoothness layer {smooth_top:.2f}; "
          f"around it the tone layer adds up to {float(np.abs(around).max()):.1f}, neighbours differ by at most {step:.2f}")
    bx0, by0, bx1, by1 = ff["bay"]
    bay_rim = np.zeros(form.shape[:2], bool)
    bay_rim[by0 - 2:by1 + 2, bx0 - 2:bx1] = True
    bay_rim[by0:by1, bx0:bx1] = False
    bay_far = np.zeros(form.shape[:2], bool)
    bay_far[by0 - 14:by1 + 14, bx0 - 14:bx0 + 10] = True
    bay_far[by0 - 8:by1 + 8, bx0 - 8:bx1] = False
    f_abs = np.abs(f_tone).max(axis=2)
    check("engine: beside a glint that has not the colour of skin the evening fades to nothing - the evened skin does "
          "not end in a line around it",
          float(f_abs[bay_rim].max()) <= 0.6 and float(f_abs[bay_far].max()) >= 2.0 and float(f_abs[by0:by1, bx0:bx1].max()) == 0.0,
          f"the tone layer adds up to {float(f_abs[bay_rim].max()):.2f} levels within 2 px of the glint, "
          f"{float(f_abs[bay_far].max()):.1f} at 8 to 14 px from it, {float(f_abs[by0:by1, bx0:bx1].max()):.1f} on it")

    # ---- skin in a glare
    lit, lf = glare_frame()
    _, ll = P.retouch_frame(lit, finder(), who=who())
    lit_changed = np.abs(laid(lit, ll, ALL_FULL) - P.to_unit(lit)).max(axis=2) > 0
    gx0, gy0, gx1, gy1 = lf["patch"]
    wx0, wy0, wx1, wy1 = lf["window"]
    ax0, ay0, ax1, ay1 = lf["wall"]
    in_glare = 100.0 * float(lit_changed[disc(lit.shape, lf["glare"], 30)].mean())
    in_plain = 100.0 * float(lit_changed[gy0 + 380:gy0 + 520, gx0 + 60:gx0 + 260].mean())
    in_window = int(lit_changed[wy0 + 40:wy1 - 40, wx0 + 40:wx1 - 40].sum())
    in_wall = int(lit_changed[ay0 + 40:ay1 - 40, ax0 + 60:ax1 - 20].sum())
    check("engine: skin in a glare - washed nearly white, the skin passing into it without an edge and lying around it - "
          "is retouched with the skin around it (left out, it stood as a pale band with its grain on an evened belly); "
          "the same colour with a hard edge, and the same colour not enclosed by skin, are left alone",
          in_glare >= 90.0 and in_plain >= 60.0 and in_window == 0 and in_wall == 0,
          f"changed px: of the glare {in_glare:.0f} %, of plain skin {in_plain:.0f} %, inside the hard-edged window {in_window}, "
          f"inside the wall {in_wall}")

    # ---- what a retoucher cleans and what a retoucher keeps (the owner on 0.2.0: «текстуру шкіри не зберегло, має
    #      бути світловий малюнок, не замилено, має бути зроблена чистка»)
    rel, rf = relief_frame()
    _, rl = P.retouch_frame(rel, finder(), who=who())

    def skin_measures(pic):
        """Of the relief frame, in levels: (the height of the glare, the bumps in the glare, the bumps on plain
        skin, the texture - what is finer than the engine's own limit of the texture)."""
        y = pic.mean(axis=2) * 255.0
        g = rf["glare"]
        height = float(y[disc(y.shape, g, 10)].mean() - y[disc(y.shape, g, 150) & ~disc(y.shape, g, 130)].mean())
        amp = ([], [])
        for i, (bx, by, sign) in enumerate(rf["bumps"]):
            c = (int(round(bx)), int(round(by)))
            amp[i % 2].append(sign * float(y[disc(y.shape, c, 1.6)].mean() - y[disc(y.shape, c, 12) & ~disc(y.shape, c, 8)].mean()))
        x0, y0, x1, y1 = rf["plain"]
        t = y[y0:y1, x0:x1]
        return height, float(np.mean(amp[0])), float(np.mean(amp[1])), float((t - cv2.GaussianBlur(t, (0, 0), max(0.7, P.BAND_A * rf["u"]))).std())

    k0 = skin_measures(P.to_unit(rel))
    k_std = skin_measures(laid(rel, rl))
    k_full = skin_measures(laid(rel, rl, {"body_tone": 100, "body_smooth": 0}))
    k_soft = skin_measures(laid(rel, rl, {"body_tone": 0, "body_smooth": 100}))
    check("engine: the cleaning is done - the relief of the skin (small bumps and pits) fades, in a glare as on plain "
          "skin: at the standard values by a quarter and more, at 100 by nearly a half and more",
          k0[1] > 6 and k0[2] > 6 and max(k_std[1] / k0[1], k_std[2] / k0[2]) < 0.76 and max(k_full[1] / k0[1], k_full[2] / k0[2]) < 0.56,
          f"bumps of {k0[1]:.1f} levels in the glare: standard {k_std[1]:.1f}, at 100 {k_full[1]:.1f}; of {k0[2]:.1f} on plain skin: "
          f"{k_std[2]:.1f}, {k_full[2]:.1f}")
    check("engine: the light stays - a soft glare on the skin keeps its height while the bumps on it go",
          k0[0] > 25 and k_std[0] > 0.95 * k0[0] and k_full[0] > 0.93 * k0[0],
          f"the glare is {k0[0]:.1f} levels high; standard {k_std[0]:.1f} ({100 * k_std[0] / k0[0]:.0f} %), "
          f"with the slider at 100 {k_full[0]:.1f} ({100 * k_full[0] / k0[0]:.0f} %)")
    check("engine: the texture stays - the pores of the skin keep their strength at the standard values (within 5 %) and "
          "with the tone slider at 100 (within 7 %); only the slider «Гладкість» takes them",
          k_std[3] > 0.95 * k0[3] and k_full[3] > 0.93 * k0[3] and k_soft[3] < 0.85 * k0[3],
          f"pores {k0[3]:.2f} levels; standard {k_std[3]:.2f} ({100 * k_std[3] / k0[3]:.0f} %), tone at 100 {k_full[3]:.2f} "
          f"({100 * k_full[3] / k0[3]:.0f} %), smoothness at 100 {k_soft[3]:.2f} ({100 * k_soft[3] / k0[3]:.0f} %)")
    # the brightest patch of the face's skin (its lightness over a few u, not single glints: those are relief)
    face_region = P.Region(frame, facts["face"])
    fx0, fy0 = face_region.x0, face_region.y0
    fh, fw = face_region.shape
    lit = P.gauss(f_in[fy0:fy0 + fh, fx0:fx0 + fw].mean(axis=2), 2.0 * u) * (P.erode(face_region.skin_hard, 4.0 * u) > 0.5)
    ly, lx = np.unravel_index(int(lit.argmax()), lit.shape)
    top_in = float(lit[ly, lx] * 255.0)
    top_out = float(P.gauss(out[fy0:fy0 + fh, fx0:fx0 + fw].mean(axis=2), 2.0 * u)[ly, lx] * 255.0)
    check("engine: the standard values take neither the texture nor the light: «Гладкість», «Блиск» and «Тіло: гладкість» "
          "stand at 0, and the brightest patch of the face stays as bright as it was",
          P.DEFAULTS["smooth"] == 0 and P.DEFAULTS["shine"] == 0 and P.DEFAULTS["body_smooth"] == 0
          and by_kind["smooth"]["opacity"] == 0 and by_kind["shine"]["opacity"] == 0 and abs(top_out - top_in) <= 3.5,
          f"standard values {P.DEFAULTS}; the brightest patch of the face {top_in:.1f} levels, after {top_out:.1f}")

    # ---- a light hair, a tiny dark dot
    shade, sf = shade_frame()
    s_in = P.to_unit(shade)
    hair_l = sf["light_hair"]
    beside = (cv2.dilate(hair_l.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0) & ~(cv2.dilate(hair_l.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)

    def stands_out(pic, inner, outer, sign):
        return sign * float((pic.mean(axis=2)[inner].mean() - pic.mean(axis=2)[outer].mean()) * 255.0)

    dot_in, dot_out = disc(shade.shape, sf["dot"], 0.5 * sf["u"]), disc(shade.shape, sf["dot"], 3.0 * sf["u"]) & ~disc(shade.shape, sf["dot"], 1.8 * sf["u"])
    mole_in, mole_out = disc(shade.shape, sf["mole"], 0.5 * sf["u"]), disc(shade.shape, sf["mole"], 3.0 * sf["u"]) & ~disc(shade.shape, sf["mole"], 1.8 * sf["u"])
    sp, sl = P.retouch_frame(shade, finder(), who=who())
    s_out = laid(shade, sl)
    _, sl_nohair = P.retouch_frame(shade, finder(), {"hairs": 0}, who=who())
    sp_nospot, sl_nospot = P.retouch_frame(shade, finder(), {"spots": 0}, who=who())
    h0, h1, h_off = stands_out(s_in, hair_l, beside, 1), stands_out(s_out, hair_l, beside, 1), stands_out(laid(shade, sl_nohair), hair_l, beside, 1)
    check("engine: a LIGHT hair on darker skin - a fair hair that catches the light - is mended like a dark one",
          h0 > 15 and h1 < 0.2 * h0 and h_off > 0.7 * h0,
          f"lighter than the skin beside it by {h0:.1f} levels, after by {h1:.1f}; with the hair slider at 0 by {h_off:.1f}")
    d0, d1, d_off = stands_out(s_in, dot_in, dot_out, -1), stands_out(s_out, dot_in, dot_out, -1), stands_out(laid(shade, sl_nospot), dot_in, dot_out, -1)
    q0, q1 = stands_out(s_in, mole_in, mole_out, -1), stands_out(s_out, mole_in, mole_out, -1)
    check("engine: a tiny dark dot is cleaned and the mole stays; with the spots slider at 0 the dot is kept like a mole",
          d0 > 30 and d1 < 0.15 * d0 and d_off > 0.9 * d0 and q0 > 30 and abs(q1 - q0) <= 0.06 * q0
          and sp_nospot[0]["info"].get("moles_kept", 0) == sp[0]["info"].get("moles_kept", 0) + 1,
          f"the dot is darker than the skin around by {d0:.1f} levels, after by {d1:.1f}, with the slider at 0 by {d_off:.1f}; "
          f"the mole by {q0:.1f}, after by {q1:.1f}; moles kept {sp[0]['info'].get('moles_kept')}, with the slider at 0 "
          f"{sp_nospot[0]['info'].get('moles_kept')}")

    # ---- two people
    pair = two_faces()
    pp, pl = P.retouch_frame(pair, finder(), who=who())
    xs = [p["box"][0] for p in pp]
    check("engine: two people are numbered left to right and both are retouched",
          len(pp) == 2 and xs == sorted(xs) and [p["n"] for p in pp] == [1, 2] and all(p["done"] for p in pp)
          and [l["kind"] for l in pl][:3] == ["defects", "tone", "smooth"], f"people {len(pp)}, boxes start at x {xs}")
    p2, l2 = P.retouch_frame(pair, finder(), only=[2], who=who())
    half = pair.shape[1] // 2
    faces2 = finder().find(cv2.cvtColor(pair, cv2.COLOR_RGB2BGR))
    left_face = np.zeros(pair.shape[:2], np.uint8)
    cv2.fillPoly(left_face, [np.round(faces2[0].pts[P.OVAL, :2]).astype(np.int32)], 1)
    left_changed = int(((np.abs(laid(pair, l2, ALL_FULL) - P.to_unit(pair)).max(axis=2) > 0) & (left_face > 0)).sum())
    right_same = levels(laid(pair, l2)[:, half + 120:], laid(pair, pl)[:, half + 120:])
    check("engine: «only person 2» leaves the face of person 1 alone and retouches person 2 as before",
          [p["done"] for p in p2] == [False, True] and left_changed == 0 and right_same <= 4.0,
          f"done {[p['done'] for p in p2]}, changed px on the face of person 1: {left_changed}; person 2 differs by {right_same:.1f} levels")
    p_none, l_none = P.retouch_frame(pair, finder(), only=[])
    p_far, l_far = P.retouch_frame(pair, finder(), only=[7])
    _, l_body_none = P.retouch_frame(body, finder(), only=[])
    check("engine: nobody chosen, or a number nobody has - nothing is done (the body neither), the people are still listed",
          len(l_none) == 0 and len(l_far) == 0 and len(l_body_none) == 0 and len(p_none) == 2 and len(p_far) == 2
          and not any(p["done"] for p in p_none + p_far), f"layers {len(l_none)}, {len(l_far)}, with a body in the frame {len(l_body_none)}")

    pn, ln = P.retouch_frame(no_face(), finder(), who=who())
    check("engine: a photo without a face - nobody, no layers", pn == [] and ln == [])

    x0, y0, x1, y1 = people[0]["box"]
    cut = np.ascontiguousarray(frame[y0 + 30:, x0 + 40:x1 + 10])          # the face runs out of the frame on two sides
    try:
        pc, lc = P.retouch_frame(cut, finder(), who=who())
        ok = all(l["left"] >= 0 and l["top"] >= 0 and l["left"] + l["width"] <= cut.shape[1]
                 and l["top"] + l["height"] <= cut.shape[0] for l in lc) and np.isfinite(laid(cut, lc)).all()
        check("engine: a face cut by the edge of the photo does not stop it", ok, f"faces {len(pc)}, layers {len(lc)}")
    except Exception as exc:
        check("engine: a face cut by the edge of the photo does not stop it", False, f"{type(exc).__name__}: {exc}")
    try:
        tiny = [P.retouch_frame(np.full(shape, 120, np.uint8), finder(), who=who()) for shape in ((64, 64, 3), (64, 900, 3), (900, 64, 3))]
        check("engine: a tiny photo and a narrow strip do not stop it", all(t == ([], []) for t in tiny))
    except Exception as exc:
        check("engine: a tiny photo and a narrow strip do not stop it", False, f"{type(exc).__name__}: {exc}")
    check("engine: one face of studio size takes seconds, not minutes", seconds < 30, f"{seconds:.2f} s on {os.cpu_count()} cores")


# ----------------------------------------------------------------------------------------------------------------
# The server
# ----------------------------------------------------------------------------------------------------------------
def http(path, data=None, headers=None, method=None, port=TEST_PORT, timeout=120):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, headers=headers or {},
                                 method=method or ("POST" if data is not None else "GET"))
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.status, r.read(), {k.lower(): v for k, v in r.headers.items()}
    except urllib.error.HTTPError as e:
        return e.code, e.read(), {k.lower(): v for k, v in e.headers.items()}


def packet(img, **more):
    head = dict(width=img.shape[1], height=img.shape[0], channels=img.shape[2], bitDepth=16 if img.dtype == np.uint16 else 8, **more)
    hb = json.dumps(head).encode()
    return struct.pack("<I", len(hb)) + hb + img.tobytes()


def raw_packet(head: dict, body: bytes = b""):
    hb = json.dumps(head).encode()
    return struct.pack("<I", len(hb)) + hb + body


def parse_answer(body):
    n = struct.unpack_from("<I", body, 0)[0]
    head = json.loads(body[4:4 + n].decode())
    px = memoryview(body)[4 + n:]
    dtype = np.uint16 if head.get("bitDepth") == 16 else np.uint8
    layers = []
    for l in head.get("layers", []):
        a = np.frombuffer(px, dtype, l["width"] * l["height"] * 4, l["offset"]).reshape(l["height"], l["width"], 4)
        layers.append(dict(l, rgba=a))
    return head, layers, len(px)


def start_server(folder=SERVER_DIR, port=TEST_PORT, args=(), env_more=None, wait=20.0):
    env = os.environ.copy()
    env["CLEAN_PORTRAIT_TEST_PORT"] = str(port)
    env["PYTHONIOENCODING"] = "utf-8"
    env.update(env_more or {})
    proc = subprocess.Popen([sys.executable, os.path.join(folder, "server.py"), *args], cwd=folder, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    t0 = time.monotonic()
    while time.monotonic() - t0 < wait:
        if proc.poll() is not None:
            break
        try:
            if http("/health", port=port, timeout=1)[0] == 200:
                return proc
        except Exception:
            time.sleep(0.15)
    return proc


def stop_proc(proc):
    if proc.poll() is None:
        proc.kill()
    try:
        proc.wait(timeout=5)
    except Exception:
        pass
    try:
        return proc.stdout.read().decode("utf-8", errors="replace")
    except Exception:
        return ""


def port_free(port=TEST_PORT):
    s = socket.socket()
    if os.name != "nt":
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        s.bind(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def check_http():
    if not port_free():
        check("http: the test port is free", False, f"port {TEST_PORT} is taken - a server left from another run?")
        return
    frame, _, _ = planted_frame(3)
    h, w = frame.shape[:2]
    proc = start_server()
    try:
        st, body, hd = http("/health")
        info = json.loads(body) if st == 200 else {}
        import re
        text = open(os.path.join(SERVER_DIR, "server.py"), encoding="utf-8").read()
        version = re.search(r'^APP_VERSION = "([^"]+)"', text, re.M).group(1)
        check("http: /health says who answers and that it is ready",
              st == 200 and info.get("ok") is True and info.get("app") == "cleanportraitpro" and info.get("version") == version
              and info.get("defaults") == P.DEFAULTS and info.get("busy") is False and info.get("live") == list(P.LIVE_KEYS)
              and info.get("who") is True, f"{st} {info.get('app')} {info.get('version')}")

        refused = []
        for name, headers in (("Origin of a site", {"Origin": "https://evil.example"}),
                              ("Origin of a local page", {"Origin": "http://localhost:3000"}),
                              ("Sec-Fetch-Site cross-site", {"Sec-Fetch-Site": "cross-site"}),
                              ("Sec-Fetch-Site same-site", {"Sec-Fetch-Site": "same-site"}),
                              ("a foreign Host", {"Host": "evil.example"})):
            st_g, body_g, hd_g = http("/health", headers=headers)
            # (a small photo: the door is shut on the headers, before the photo is read - a big one would still be
            #  on its way when the answer comes, and the sender would see a broken connection instead of the 403)
            st_p, _, _ = http("/retouch", packet(np.full((64, 64, 3), 120, np.uint8)), headers=headers)
            st_s, _, _ = http("/shutdown", b"", headers=headers)
            if not (st_g == 403 and st_p == 403 and st_s == 403 and "вебсторінкам" in json.loads(body_g).get("error", "")):
                refused.append(f"{name}: {st_g}/{st_p}/{st_s}")
        st_o, _, hd_o = http("/retouch", None, {"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"}, method="OPTIONS")
        alive = http("/health")[0] == 200
        check("http: a web page is refused - reading, sending a photo and stopping the server alike",
              not refused and st_o == 403 and alive, "; ".join(refused) or f"OPTIONS {st_o}")
        let_in = [http("/health", headers=hh)[0] for hh in ({"Origin": "null"}, {"Origin": "uxp://plugin"}, {"Sec-Fetch-Site": "none"}, {"Host": f"localhost:{TEST_PORT}"})]
        check("http: a caller that is not a web page is let in", let_in == [200] * 4, str(let_in))
        cors = [k for k in list(hd) + list(hd_o) if k.startswith("access-control")]
        check("http: no answer carries a permission for web pages (Access-Control-...)", not cors, str(cors))

        t0 = time.monotonic()
        st, body, hd = http("/retouch", packet(frame, jobId="job-1"), {"Content-Type": "application/octet-stream"})
        took = time.monotonic() - t0
        head, layers, tail = parse_answer(body) if st == 200 else ({}, [], 0)
        _, direct = P.retouch_frame(frame, finder(), who=who())
        check("http: /retouch answers with the very layers the engine makes - their kinds, blend modes, opacities, "
              "places and pixels - and says who is on the photo",
              st == 200 and head.get("ok") and same_layers(layers, direct) and head.get("width") == w and head.get("height") == h
              and tail == sum(l["length"] for l in head["layers"]) and [p["n"] for p in head["people"]] == [1]
              and head["people"][0].get("kind") == "woman" and head["people"][0].get("plan") in ("close", "medium", "far")
              and head.get("live") is True and head.get("params") == P.DEFAULTS and len(layers) >= 6,
              f"{st}, {len(layers)} layers, {took:.2f} s")
        st, body, _ = http("/retouch", packet(frame, live=False, kinds={"1": "child", "9": "man", "2": "a cat"}))
        head1, one_layer, _ = parse_answer(body) if st == 200 else ({}, [], 0)
        _, direct1 = P.retouch_frame(frame, finder(), live=False, kinds={1: "child"}, who=who())
        check("http: asked without «live» it answers with one ordinary layer; a person the user has named is who the "
              "user says, and a name it does not know is ignored",
              st == 200 and head1.get("live") is False and [(l["kind"], l["blend"], l["opacity"]) for l in one_layer] == [("retouch", "normal", 100)]
              and head1["people"][0]["kind"] == "child" and same_layers(one_layer, direct1),
              f"{st}, layers {[(l['kind'], l['blend']) for l in one_layer]}, person 1 is {head1.get('people', [{}])[0].get('kind')}")
        st, body, _ = http("/progress?job_id=job-1")
        pr = json.loads(body)
        st2, body2, _ = http("/progress?job_id=nobody")
        check("http: /progress knows a finished job and shrugs at an unknown one",
              pr.get("done") is True and pr.get("pct") == 99 and json.loads(body2) == {"ok": True, "pct": 0, "stage": "", "done": False})

        pair = two_faces()
        p16 = np.dstack([to16(pair), np.full(pair.shape[:2], 32768, np.uint16)])
        st, body, _ = http("/retouch", packet(p16, only=[2], params={"spots": 1000, "tone": "abc", "junk": 5, "eyes": -3}))
        head, layers, _ = parse_answer(body) if st == 200 else ({}, [], 0)
        _, direct16 = P.retouch_frame(p16, finder(), {"spots": 100, "eyes": 0}, only=[2], who=who())
        check("http: 16 bit, four channels, one person of two, sliders out of range - all as asked",
              st == 200 and head.get("bitDepth") == 16 and [p["done"] for p in head["people"]] == [False, True]
              and same_layers(layers, direct16) and head["params"] == dict(P.DEFAULTS, spots=100.0, eyes=0.0),
              f"{st}, params {head.get('params')}")

        broken = {
            "an empty request": b"",
            "a header longer than the data": struct.pack("<I", 999) + b"{}123456",
            "a header that is not JSON": struct.pack("<I", 8) + b"not json" + b"x" * 100,
            "no sizes": raw_packet({"channels": 3}, b"x" * 100),
            "five channels": raw_packet({"width": 100, "height": 100, "channels": 5, "bitDepth": 8}, b"x" * 100),
            "twelve bits": raw_packet({"width": 100, "height": 100, "channels": 3, "bitDepth": 12}, b"x" * 100),
            "a negative width": raw_packet({"width": -100, "height": 100, "channels": 3, "bitDepth": 8}, b"x" * 100),
            "a side of 10 px": raw_packet({"width": 10, "height": 400, "channels": 3, "bitDepth": 8}, b"x" * 12000),
            "a side of 70000 px": raw_packet({"width": 70000, "height": 100, "channels": 3, "bitDepth": 8}, b"x" * 100),
            "pixels cut off": packet(frame)[:5000],
            "sizes as words": raw_packet({"width": "wide", "height": 100}, b"x" * 100),
        }
        bad = []
        for name, data in broken.items():
            st, body, _ = http("/retouch", data)
            try:
                err = json.loads(body).get("error", "")
            except Exception:
                err = ""
            if st != 400 or not err or not any("а" <= ch <= "я" for ch in err.lower()):
                bad.append(f"{name}: {st} «{err[:40]}»")
        check("http: a broken request gets a plain sentence (400), never a crash", not bad and http("/health")[0] == 200, "; ".join(bad))

        st, body, _ = http("/retouch", packet(no_face()))
        head, layers, tail = parse_answer(body) if st == 200 else ({}, [], -1)
        check("http: a photo without a face - an answer with nobody in it", st == 200 and head.get("people") == [] and layers == [] and tail == 0)

        answers = [None, None]

        def ask(i):
            answers[i] = http("/retouch", packet(frame, jobId=f"twin-{i}"))

        threads = [threading.Thread(target=ask, args=(i,)) for i in range(2)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        both = all(a and a[0] == 200 and same_layers(parse_answer(a[1])[1], direct) for a in answers)
        check("http: two requests at once are both answered correctly", both)

        st, body, _ = http("/shutdown", b"")
        t0 = time.monotonic()
        while proc.poll() is None and time.monotonic() - t0 < 5:
            time.sleep(0.1)
        check("http: /shutdown stops the server", st == 200 and proc.poll() == 0, f"exit code {proc.poll()}")
    finally:
        log = stop_proc(proc)
    check("http: the window of the server names each request in one line and no pixel",
          log.count("[retouch]") >= 5 and len(log) < 6000 and "Traceback" not in log, f"{len(log)} characters")

    # a second server on a taken port
    first = start_server()
    try:
        second = start_server(wait=6)
        t0 = time.monotonic()
        while second.poll() is None and time.monotonic() - t0 < 8:
            time.sleep(0.1)
        said = stop_proc(second)
        check("http: a second server on the same port says so in plain words and leaves",
              second.returncode == 1 and "зайнятий" in said and "Traceback" not in said, f"exit {second.returncode}: {said.strip()[:70]}")
    finally:
        stop_proc(first)

    # without a window: a copy of the folder, so that nothing is written into the repository
    tmp = tempfile.mkdtemp(prefix="cpp_quiet_")
    try:
        copy = os.path.join(tmp, "server")
        shutil.copytree(SERVER_DIR, copy, ignore=shutil.ignore_patterns(".venv", "__pycache__", "*.log"))
        before = set(os.listdir(copy))
        quiet = start_server(copy, args=("--quiet",), env_more={"CLEAN_PORTRAIT_TEST_IDLE": "3"})
        st, body, _ = http("/retouch", packet(frame))
        ok_work = st == 200 and len(parse_answer(body)[1]) >= 6
        t0 = time.monotonic()
        while quiet.poll() is None and time.monotonic() - t0 < 15:
            time.sleep(0.2)
        left_by_itself = quiet.poll() == 0
        out = stop_proc(quiet)
        new = sorted(set(os.listdir(copy)) - before - {"__pycache__"})
        log = open(os.path.join(copy, "server.log"), encoding="utf-8").read() if os.path.exists(os.path.join(copy, "server.log")) else ""
        check("http: without a window it prints nothing, writes server.log and leaves by itself when idle",
              ok_work and left_by_itself and out.strip() == "" and "запуск без вікна" in log and "[retouch]" in log and "[idle]" in log,
              f"worked {ok_work}, left by itself {left_by_itself}, printed {len(out)} characters")
        check("http: a photo is written nowhere - the only new file is the log, and it is small",
              new == ["server.log"] and len(log) < 3000, f"new files {new}, log {len(log)} characters")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ----------------------------------------------------------------------------------------------------------------
# The installer's helper, the batch files, the package
# ----------------------------------------------------------------------------------------------------------------
def load_module(name, path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def setup_cmd(command, port=TEST_PORT, folder=SERVER_DIR):
    env = os.environ.copy()
    env["CLEAN_PORTRAIT_TEST_PORT"] = str(port)
    env["PYTHONIOENCODING"] = "utf-8"
    p = subprocess.run([sys.executable, os.path.join(folder, "setup_env.py"), command], env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
    return p.returncode, p.stdout.decode("utf-8", errors="replace")


class Fake(threading.Thread):
    """Something else on the port: answers every request with `payload` (JSON) - and, as an older version of this
    program would, stops listening when it is asked to /shutdown (if `obeys`)."""

    def __init__(self, payload, obeys):
        super().__init__(daemon=True)
        from http.server import BaseHTTPRequestHandler, HTTPServer
        fake = self
        self.asked_to_stop = False

        class Handler(BaseHTTPRequestHandler):
            def _answer(self):
                if self.path == "/shutdown":
                    fake.asked_to_stop = True
                data = json.dumps(payload).encode() if payload is not None else b"<html>hello</html>"
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                if self.path == "/shutdown" and obeys:
                    threading.Thread(target=fake.server.shutdown, daemon=True).start()

            do_GET = do_POST = _answer

            def log_message(self, *a):
                pass

        self.server = HTTPServer(("127.0.0.1", TEST_PORT), Handler)

    def run(self):
        self.server.serve_forever(poll_interval=0.05)
        self.server.server_close()

    def close(self):
        try:
            self.server.shutdown()
        except Exception:
            pass
        self.join(timeout=3)


def check_setup():
    import re
    setup = load_module("cpp_setup_env", os.path.join(SERVER_DIR, "setup_env.py"))
    cleaning = os.path.join(ROOT, "CleanVinylPro2", "server", "setup_launcher.py")
    if os.path.isfile(cleaning):
        theirs = load_module("cvp_setup_launcher", cleaning)
        args = (r"D:\Plugin Photoshop\Папка \"з\" пробілом", r"D:\Plugin Photoshop\Папка \"з\" пробілом\start.bat")
        check("setup: the script that starts the server without a window is built exactly as the cleaning plugin's",
              setup.quiet_vbs(*args) == theirs.quiet_vbs(*args))
    else:
        check("setup: the script that starts the server without a window is built exactly as the cleaning plugin's",
              True, "skipped: the folder CleanVinylPro2 is not here")

    if os.environ.get("CPP_APP_DIR"):
        check("setup: the package is up to date", True, "skipped: the checks look at a copy of the folder")
    else:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_portrait.py"), "--check"], capture_output=True, text=True)
        check("setup: the package is up to date; one version, one port, one start address everywhere; CRLF in the batch files",
              r.returncode == 0, (r.stdout.strip().splitlines() or [""])[-1][:150])

    sizes = {"face_detection_yunet_2023mar.onnx": (232589, "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"),
             "face_landmark_468.onnx": (2687351, None),
             "age_gender_model-shard1": (429708, "49f92bbc0afef2342c4385e4a2b0acb6d7a727c6f0aa539499719a81acf9abaa"),
             "age_gender_model-weights_manifest.json": (7774, None)}
    wrong = []
    for name, (size, digest) in sizes.items():
        path = os.path.join(SERVER_DIR, "models", name)
        got = os.path.getsize(path) if os.path.isfile(path) else -1
        if got != size:
            wrong.append(f"{name}: {got} bytes")
        elif digest and hashlib.sha256(open(path, "rb").read()).hexdigest() != digest:
            wrong.append(f"{name}: other contents")
    check("setup: the four model files are whole", not wrong, "; ".join(wrong))

    # the batch files
    bad = []
    for name in ("install_windows.bat", "start_server.bat", "stop_server.bat"):
        text = open(os.path.join(APP_DIR, name), encoding="utf-8").read().replace("\r\n", "\n")
        labels = {m.lower() for m in re.findall(r"^:([A-Za-z_][\w]*)\s*$", text, re.M)}
        for target in re.findall(r"\b(?:goto|call)\s+:([A-Za-z_]\w*)", text, re.I):
            if target.lower() not in labels and target.lower() != "eof":
                bad.append(f"{name}: no label :{target}")
        depth = 0
        for no, line in enumerate(text.split("\n"), 1):
            stripped = line.strip()
            if depth > 0 and stripped.startswith("::"):
                bad.append(f"{name}:{no}: a :: comment inside a block")
            if not stripped.startswith("::") and not stripped.lower().startswith("echo"):
                depth += stripped.count("(") - stripped.count(")")
            elif stripped.lower().startswith("echo") and depth > 0 and (")" in stripped or "(" in stripped):
                bad.append(f"{name}:{no}: a bracket in an echo inside a block")
        if depth != 0:
            bad.append(f"{name}: brackets do not match")
        for rel in re.findall(r'"(server\\[\w.\\]+\.py)"', text):
            if not os.path.isfile(os.path.join(APP_DIR, rel.replace("\\", os.sep))):
                bad.append(f"{name}: names {rel}, which is not there")
        if not text.startswith("@echo off\nchcp 65001 >nul\n"):
            bad.append(f"{name}: does not start with @echo off / chcp 65001")
    check("setup: the batch files - every label exists, brackets match, the files they name are there", not bad, "; ".join(bad))

    if not port_free():
        check("setup: the test port is free", False)
        return
    rc0, _ = setup_cmd("status")
    proc = start_server()
    try:
        rc1, _ = setup_cmd("status")
        rc2, said = setup_cmd("stop")
        t0 = time.monotonic()
        while proc.poll() is None and time.monotonic() - t0 < 5:
            time.sleep(0.1)
        rc3, said3 = setup_cmd("stop")
        check("setup: «status» tells a running server from none, «stop» stops it",
              rc0 == 1 and rc1 == 0 and rc2 == 0 and proc.poll() == 0 and "зупинено" in said and rc3 == 0 and "не працює" in said3,
              f"status {rc0} -> {rc1}, stop {rc2}, the server left with {proc.poll()}")
    finally:
        stop_proc(proc)

    old = Fake({"ok": True, "app": "cleanportraitpro", "version": "0.0.1"}, obeys=True)
    old.start()
    try:
        rc, _ = setup_cmd("status")
        check("setup: a server of another version of this program is asked to leave before a new one starts",
              rc == 1 and old.asked_to_stop and port_free(), f"status {rc}, asked to stop: {old.asked_to_stop}")
    finally:
        old.close()
    for name, payload in (("another program that speaks JSON", {"ok": True, "app": "cleanvinylpro2", "version": "4.24.0"}),
                          ("another program that speaks something else", None)):
        other = Fake(payload, obeys=True)
        other.start()
        try:
            rc, _ = setup_cmd("status")
            rc_stop, said = setup_cmd("stop")
            check(f"setup: {name} on the port is left alone, and the start is refused",
                  rc == 3 and not other.asked_to_stop and rc_stop == 1, f"status {rc}, stop {rc_stop}")
        finally:
            other.close()

    git = shutil.which("git")
    tag = "cvp2-v4.24.0"
    if git and subprocess.run([git, "-C", ROOT, "rev-parse", "-q", "--verify", f"refs/tags/{tag}"], capture_output=True).returncode == 0:
        r = subprocess.run([git, "-C", ROOT, "diff", "--quiet", tag, "--", "CleanVinylPro2", "CleanVinylPro2.zip"])
        check(f"setup: the cleaning program is byte for byte what release {tag} is", r.returncode == 0)
    else:
        check("setup: the cleaning program is byte for byte what its release is", True, f"skipped: no git or no tag {tag} here")


def check_install():
    """The installer's Python part, end to end, in a copy of the folder. Windows-only steps (the registry, the
    Adobe installer) are not reached here."""
    tmp = tempfile.mkdtemp(prefix="cpp_install_")
    try:
        app = os.path.join(tmp, "Папка з пробілом", "CleanPortraitPro")
        shutil.copytree(APP_DIR, app, ignore=shutil.ignore_patterns(".venv", "__pycache__", "*.log"))
        env = os.environ.copy()
        env["CLEAN_PORTRAIT_TEST_PORT"] = str(TEST_PORT)
        env["PYTHONIOENCODING"] = "utf-8"
        base = getattr(sys, "_base_executable", None) or sys.executable

        def install():
            t0 = time.monotonic()
            p = subprocess.run([base, os.path.join(app, "server", "setup_env.py"), "install"], env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=1500)
            return p.returncode, p.stdout.decode("utf-8", errors="replace"), time.monotonic() - t0

        rc, out, sec = install()
        py = os.path.join(app, "server", ".venv", "bin", "python") if os.name != "nt" else os.path.join(app, "server", ".venv", "Scripts", "python.exe")
        check("install: a first installation creates the environment, gets the libraries and passes its self-test",
              rc == 0 and os.path.isfile(py) and "Самоперевірка пройшла." in out and "завантажуємо" in out,
              f"exit {rc}, {sec:.0f} s; last line: {out.strip().splitlines()[-1][:80] if out.strip() else ''}")
        log = os.path.join(app, "server", "install.log")
        check("install: what it said is kept in server/install.log",
              os.path.isfile(log) and "Самоперевірка пройшла." in open(log, encoding="utf-8").read())
        check("install: the little script for the start without a window is written (UTF-16, names start_server.bat --quiet)",
              'start_server.bat"" --quiet"""' in open(os.path.join(app, "server", "launch_server_quiet.vbs"), encoding="utf-16").read())
        rc, out, sec = install()
        check("install: a second installation downloads nothing", rc == 0 and "уже є і працює" in out and "уже встановлено" in out
              and "завантажуємо" not in out, f"exit {rc}, {sec:.0f} s")
        os.remove(py)
        rc, out, sec = install()
        check("install: an environment whose Python is gone is made anew", rc == 0 and "створюємо" in out and os.path.isfile(py), f"exit {rc}, {sec:.0f} s")
        os.remove(os.path.join(app, "server", "models", "face_landmark_468.onnx"))
        rc, out, sec = install()
        check("install: a missing model file is named, and the installation stops", rc == 1 and "face_landmark_468.onnx" in out)
        shutil.copy(os.path.join(APP_DIR, "server", "models", "face_landmark_468.onnx"), os.path.join(app, "server", "models"))
        shutil.rmtree(os.path.join(app, "server", ".venv"))
        with open(os.path.join(app, "server", "requirements.txt"), "w", encoding="utf-8") as f:
            f.write("numpy==0.0.0.1\n")             # a version that does not exist: pip must fail, and at once
        rc, out, sec = install()
        last = open(log, encoding="utf-8").read().split("setup_env.py install =====")[-1]
        check("install: when pip fails, the reason it gave is copied into server/install.log",
              rc == 1 and "Бібліотеки не встановилися" in out
              and any("ERROR" in row and "numpy==0.0.0.1" in row for row in last.splitlines()),
              f"exit {rc}, {sec:.0f} s; the log of this attempt has {len(last.splitlines())} lines")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ----------------------------------------------------------------------------------------------------------------
def write_frames(folder):
    """The trial frames for tests/portrait_panel.test.js: raw pixels and frames.json that describes them."""
    os.makedirs(folder, exist_ok=True)
    one, _, _ = planted_frame(3)
    pair = two_faces()
    listed = {}
    for name, img in (("one", one), ("two", pair), ("none", no_face())):
        img.tofile(os.path.join(folder, name + ".rgb"))
        listed[name] = {"file": name + ".rgb", "width": int(img.shape[1]), "height": int(img.shape[0]), "channels": 3, "bitDepth": 8}
    with open(os.path.join(folder, "frames.json"), "w", encoding="utf-8") as f:
        json.dump(listed, f)
    print("frames:", ", ".join(f"{k} {v['width']}x{v['height']}" for k, v in listed.items()))


def main() -> int:
    args = sys.argv[1:]
    if args[:1] == ["frames"]:
        write_frames(args[1])
        return 0
    groups = {"engine": check_engine, "http": check_http, "setup": check_setup, "install": check_install}
    wanted = [a for a in args if a in groups] or ["engine", "http", "setup"]
    t0 = time.monotonic()
    print(f"OpenCV {cv2.__version__}, NumPy {np.__version__}, Python {sys.version.split()[0]}")
    for name in wanted:
        try:
            groups[name]()
        except Exception as exc:
            import traceback
            traceback.print_exc()
            check(f"{name}: the checks themselves ran to the end", False, f"{type(exc).__name__}: {exc}")
    failed = [r for r in RESULTS if not r[1]]
    print(f"\n{len(RESULTS)} checks, {len(failed)} failed, {time.monotonic() - t0:.0f} s")
    for name, _, detail in failed:
        print("  FAILED:", name, f"[{detail}]" if detail else "")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
