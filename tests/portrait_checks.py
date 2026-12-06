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


def to16(img8):
    return (img8.astype(np.uint32) * 32768 // 255).astype(np.uint16)


def laid(img, layers):
    return P.lay_over(img, layers)


def levels(a, b):
    """The largest difference of two float pictures, in 8-bit levels."""
    return float(np.abs(a - b).max() * 255.0)


def same_layers(a, b):
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if any(x[key] != y[key] for key in ("person", "kind", "left", "top", "width", "height")):
            return False
        if x["rgba"].dtype != y["rgba"].dtype or not np.array_equal(x["rgba"], y["rgba"]):
            return False
    return True


ALL_OFF = {key: 0 for key in P.DEFAULTS}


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
    people, layers = P.retouch_frame(frame, finder())
    seconds = time.monotonic() - t0
    out = laid(frame, layers)
    f_in, f_clean = P.to_unit(frame), P.to_unit(clean)
    info = people[0]["info"] if people else {}
    check("engine: the photo that was given is not changed", hashlib.sha256(frame.tobytes()).hexdigest() == before_hash)
    check("engine: the layers are skin, defects, eyes - in this order, for person 1",
          [(l["person"], l["kind"]) for l in layers] == [(1, "skin"), (1, "defects"), (1, "eyes")],
          str([(l["person"], l["kind"]) for l in layers]))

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
    check("engine: the planted mole stays", mole_change <= 4.0, f"largest change on it {mole_change:.1f} levels")
    p100, l100 = P.retouch_frame(frame, finder(), {"spots": 100, "hairs": 100})
    mole_100 = float(np.abs(laid(frame, l100) - f_in)[d_mole].max() * 255.0)
    check("engine: the mole stays with both sliders of defects at 100", mole_100 <= 4.0,
          f"largest change on it {mole_100:.1f} levels; moles kept {p100[0]['info'].get('moles_kept')}")
    p0, l0 = P.retouch_frame(frame, finder(), dict(ALL_OFF, hairs=100))
    mole_h = float(np.abs(laid(frame, l0) - f_in)[d_mole].max() * 255.0)
    check("engine: the hair search alone does not take the mole for a hair", mole_h <= 1.0, f"largest change {mole_h:.1f} levels")

    people_off, layers_off = P.retouch_frame(frame, finder(), ALL_OFF)
    check("engine: every slider at 0 - no layer at all", len(layers_off) == 0 and len(people_off) == 1 and people_off[0]["done"],
          f"layers {len(layers_off)}")

    changed = np.abs(out - f_in).max(axis=2) > 0
    x0, y0, x1, y1 = people[0]["box"]
    grow = 0.6 * face.size
    far = np.ones((h, w), bool)
    far[max(0, int(y0 - grow)):int(y1 + grow), max(0, int(x0 - grow)):int(x1 + grow)] = False
    check("engine: nothing changes away from the face", int(changed.sum()) > 1000 and int((changed & far).sum()) == 0,
          f"changed {int(changed.sum())} px, of them away from the face {int((changed & far).sum())}")
    tight = True
    inside = True
    for l in layers:
        a = l["rgba"][..., 3]
        tight &= bool(a[0].any() and a[-1].any() and a[:, 0].any() and a[:, -1].any())
        inside &= l["left"] >= 0 and l["top"] >= 0 and l["left"] + l["width"] <= w and l["top"] + l["height"] <= h
        inside &= l["rgba"].shape == (l["height"], l["width"], 4) and l["rgba"].dtype == np.uint8
    check("engine: every layer lies inside the photo and is cut to what it changes", tight and inside)
    limit = float(np.abs(out - f_in).max() * 255.0)
    check("engine: no wild pixel in the result", np.isfinite(out).all() and limit < 110, f"largest change {limit:.0f} levels")

    one = {}
    for key in P.DEFAULTS:
        _, ls = P.retouch_frame(frame, finder(), dict(ALL_OFF, **{key: 80}))
        one[key] = (sorted({l["kind"] for l in ls}), float(np.abs(laid(frame, ls) - f_in).mean() * 255.0 * 1000))
    want = {"spots": ["defects"], "hairs": ["defects"], "tone": ["skin"], "shine": ["skin"], "undereye": ["skin"],
            "eyes": ["eyes"], "teeth": ["eyes"]}
    wrong = {k: v[0] for k, v in one.items() if v[0] != want[k]}
    check("engine: each slider alone writes only into its own layer", not wrong,
          str(wrong) if wrong else ", ".join(f"{k} -> {v[0][0]}" for k, v in one.items()))
    weaker = []
    for key in ("tone", "shine", "undereye", "eyes", "teeth"):
        _, ls = P.retouch_frame(frame, finder(), dict(ALL_OFF, **{key: 20}))
        low = float(np.abs(laid(frame, ls) - f_in).mean() * 255.0 * 1000)
        if not (0 < low < one[key][1]):
            weaker.append(f"{key}: 20 -> {low:.2f}, 80 -> {one[key][1]:.2f}")
    check("engine: a slider at 80 changes more than at 20, and at 20 it changes something", not weaker, "; ".join(weaker))

    again_p, again_l = P.retouch_frame(frame, finder())
    check("engine: the same photo twice gives the same layers, byte for byte", same_layers(layers, again_l))

    rgba = np.dstack([frame, np.full((h, w), 255, np.uint8)])
    _, l_rgba = P.retouch_frame(rgba, finder())
    check("engine: a photo with a fourth channel gives the same layers", same_layers(layers, l_rgba))

    f16 = to16(frame)
    p16, l16 = P.retouch_frame(f16, finder())
    d16 = levels(laid(f16, l16), out)
    check("engine: a 16-bit photo gives 16-bit layers and the same picture",
          all(l["rgba"].dtype == np.uint16 for l in l16) and len(l16) == 3 and d16 <= 1.01
          and max(int(l["rgba"].max()) for l in l16) <= 32768,
          f"differs from the 8-bit result by at most {d16:.2f} levels")
    _, lf = P.retouch_frame(f_in, finder())
    df = levels(laid(f_in, lf), out)
    check("engine: a photo given as fractions 0..1 gives the same picture", df <= 1.01, f"differs by at most {df:.2f} levels")

    pair = two_faces()
    pp, pl = P.retouch_frame(pair, finder())
    xs = [p["box"][0] for p in pp]
    check("engine: two people are numbered left to right and both are retouched",
          len(pp) == 2 and xs == sorted(xs) and [p["n"] for p in pp] == [1, 2] and all(p["done"] for p in pp)
          and sorted({l["person"] for l in pl}) == [1, 2], f"people {len(pp)}, boxes start at x {xs}")
    p2, l2 = P.retouch_frame(pair, finder(), only=[2])
    half = pair.shape[1] // 2
    left_changed = int((np.abs(laid(pair, l2) - P.to_unit(pair)).max(axis=2) > 0)[:, :half - 40].sum())
    check("engine: «only person 2» leaves person 1 alone",
          [p["done"] for p in p2] == [False, True] and {l["person"] for l in l2} == {2} and left_changed == 0
          and same_layers(l2, [l for l in pl if l["person"] == 2]),
          f"done {[p['done'] for p in p2]}, changed px on the side of person 1: {left_changed}")
    p_none, l_none = P.retouch_frame(pair, finder(), only=[])
    p_far, l_far = P.retouch_frame(pair, finder(), only=[7])
    check("engine: nobody chosen, or a number nobody has - nothing is done, the people are still listed",
          len(l_none) == 0 and len(l_far) == 0 and len(p_none) == 2 and len(p_far) == 2 and not any(p["done"] for p in p_none + p_far))

    pn, ln = P.retouch_frame(no_face(), finder())
    check("engine: a photo without a face - nobody, no layers", pn == [] and ln == [])

    x0, y0, x1, y1 = people[0]["box"]
    cut = np.ascontiguousarray(frame[y0 + 30:, x0 + 40:x1 + 10])          # the face runs out of the frame on two sides
    try:
        pc, lc = P.retouch_frame(cut, finder())
        ok = all(l["left"] >= 0 and l["top"] >= 0 and l["left"] + l["width"] <= cut.shape[1]
                 and l["top"] + l["height"] <= cut.shape[0] for l in lc) and np.isfinite(laid(cut, lc)).all()
        check("engine: a face cut by the edge of the photo does not stop it", ok, f"faces {len(pc)}, layers {len(lc)}")
    except Exception as exc:
        check("engine: a face cut by the edge of the photo does not stop it", False, f"{type(exc).__name__}: {exc}")
    try:
        tiny = [P.retouch_frame(np.full(shape, 120, np.uint8), finder()) for shape in ((64, 64, 3), (64, 900, 3), (900, 64, 3))]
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
              and info.get("defaults") == P.DEFAULTS and info.get("busy") is False, f"{st} {info.get('app')} {info.get('version')}")

        refused = []
        for name, headers in (("Origin of a site", {"Origin": "https://evil.example"}),
                              ("Origin of a local page", {"Origin": "http://localhost:3000"}),
                              ("Sec-Fetch-Site cross-site", {"Sec-Fetch-Site": "cross-site"}),
                              ("Sec-Fetch-Site same-site", {"Sec-Fetch-Site": "same-site"}),
                              ("a foreign Host", {"Host": "evil.example"})):
            st_g, body_g, hd_g = http("/health", headers=headers)
            st_p, _, _ = http("/retouch", packet(frame), headers=headers)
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
        _, direct = P.retouch_frame(frame, finder())
        check("http: /retouch answers with the very layers the engine makes",
              st == 200 and head.get("ok") and same_layers(layers, direct) and head.get("width") == w and head.get("height") == h
              and tail == sum(l["length"] for l in head["layers"]) and [p["n"] for p in head["people"]] == [1]
              and head.get("params") == P.DEFAULTS, f"{st}, {len(layers)} layers, {took:.2f} s")
        st, body, _ = http("/progress?job_id=job-1")
        pr = json.loads(body)
        st2, body2, _ = http("/progress?job_id=nobody")
        check("http: /progress knows a finished job and shrugs at an unknown one",
              pr.get("done") is True and pr.get("pct") == 99 and json.loads(body2) == {"ok": True, "pct": 0, "stage": "", "done": False})

        pair = two_faces()
        p16 = np.dstack([to16(pair), np.full(pair.shape[:2], 32768, np.uint16)])
        st, body, _ = http("/retouch", packet(p16, only=[2], params={"spots": 1000, "tone": "abc", "junk": 5, "eyes": -3}))
        head, layers, _ = parse_answer(body) if st == 200 else ({}, [], 0)
        _, direct16 = P.retouch_frame(p16, finder(), {"spots": 100, "eyes": 0}, only=[2])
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
        ok_work = st == 200 and len(parse_answer(body)[1]) == 3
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
             "face_landmark_468.onnx": (2687351, None)}
    wrong = []
    for name, (size, digest) in sizes.items():
        path = os.path.join(SERVER_DIR, "models", name)
        got = os.path.getsize(path) if os.path.isfile(path) else -1
        if got != size:
            wrong.append(f"{name}: {got} bytes")
        elif digest and hashlib.sha256(open(path, "rb").read()).hexdigest() != digest:
            wrong.append(f"{name}: other contents")
    check("setup: both model files are whole", not wrong, "; ".join(wrong))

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
