import json, struct, sys, time, urllib.request, urllib.error
import cv2
import numpy as np
sys.path.insert(0, "/tmp/w31")
from dev import *

URL = "http://127.0.0.1:18760"

def call(path, data=None, headers=None):
    req = urllib.request.Request(URL + path, data=data, headers=headers or {}, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)

st, body, hd = call("/health")
print("health", st, json.loads(body))
print("  CORS header in the answer:", hd.get("access-control-allow-origin"))
st, body, _ = call("/health", headers={"Origin": "https://evil.example"})
print("a web page (Origin):", st, json.loads(body))
st, body, _ = call("/health", headers={"Sec-Fetch-Site": "cross-site"})
print("a web page (Sec-Fetch-Site):", st)
st, body, _ = call("/health", headers={"Host": "evil.example:18760"})
print("a foreign Host:", st)

key = sys.argv[1] if len(sys.argv) > 1 else "3522"
bgr, rgb, fs = frame(key)
img = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
h, w = img.shape[:2]

def packet(img, depth, **more):
    head = dict(width=img.shape[1], height=img.shape[0], channels=img.shape[2], bitDepth=depth, **more)
    hb = json.dumps(head).encode()
    return struct.pack("<I", len(hb)) + hb + img.tobytes()

def parse(body):
    n = struct.unpack_from("<I", body, 0)[0]
    head = json.loads(body[4:4 + n].decode())
    return head, memoryview(body)[4 + n:]

t = time.time()
st, body, _ = call("/retouch", packet(img, 8, jobId="j1", params={"spots": 60}), {"Content-Type": "application/octet-stream"})
head, px = parse(body)
print("retouch 8 bit:", st, "%.2f s" % (time.time() - t), "server %.2f s" % head["seconds"], "answer %d bytes" % len(body))
print("  people:", [(p["n"], p["done"], p["box"]) for p in head["people"]])
layers = []
for L in head["layers"]:
    a = np.frombuffer(px, np.uint8, L["length"], L["offset"]).reshape(L["height"], L["width"], 4)
    layers.append(dict(L, rgba=a))
    print("  ", L)
over = P.lay_over(img, layers)
p2, l2 = P.retouch_frame(img, finder())
print("  the same as the engine called directly:", bool(np.array_equal(over, P.lay_over(img, l2))))
print("progress:", json.loads(call("/progress?job_id=j1")[1]))
# 16 bit, RGBA, only person 1
img16 = np.dstack([(img.astype(np.uint32) * 32768 // 255).astype(np.uint16), np.full((h, w), 32768, np.uint16)])
st, body, _ = call("/retouch", packet(img16, 16, only=[1]), {})
head, px = parse(body)
print("retouch 16 bit RGBA only [1]:", st, head["bitDepth"], [(p["n"], p["done"]) for p in head["people"]], [(L["person"], L["kind"], L["length"] == L["width"] * L["height"] * 8) for L in head["layers"]])
# broken packets
for name, data in (("empty", b""), ("header too long", struct.pack("<I", 999) + b"{}"), ("no sizes", struct.pack("<I", 2) + b"{}xxxx"),
                   ("cut off", packet(img, 8)[:1000]), ("5 channels", struct.pack("<I", 52) + json.dumps(dict(width=100, height=100, channels=5, bitDepth=8)).encode().ljust(52) + b"x" * 100)):
    st, body, _ = call("/retouch", data, {})
    print("  broken (%s): %d %s" % (name, st, json.loads(body).get("error")))
# a frame without a face
blank = np.full((400, 600, 3), 128, np.uint8)
st, body, _ = call("/retouch", packet(blank, 8), {})
head, px = parse(body)
print("no face:", st, head["people"], head["layers"], len(px))
