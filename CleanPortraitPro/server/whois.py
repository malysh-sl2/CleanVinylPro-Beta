"""Who is in the picture: for each found face - a woman, a man or a child, and an age in years.

The retouch does not need it to work; it is used only to choose how strong each effect starts for a person (a child
gets no whiter teeth, a man keeps more of the skin's texture). The panel shows the answer and the user can change it
with one click - the model is small and is sometimes wrong.

The model is the age and gender network of face-api.js (Vincent Mühler, MIT licence): a tiny Xception, 420 KB, run
here in plain NumPy - no OpenCV network, no other library. The two files in models/ are the original ones of
face-api.js, unchanged: `age_gender_model-weights_manifest.json` names the tensors, `age_gender_model-shard1` holds
them (filters as 8-bit numbers with a scale, biases as float32).
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(HERE, "models", "age_gender_model-weights_manifest.json")
MEAN_RGB = np.array([122.782, 117.001, 104.298], np.float32)
CHILD_BELOW = 13.0            # years: under this the answer is "child"
KINDS = ("woman", "man", "child")

# the points of the 68-landmark set face-api.js cuts a face by, as indexes of the 468 of Face Mesh:
# the jaw from ear to ear through the chin, the brows, the nose, the eyes, the mouth
_JAW = [234, 93, 132, 58, 172, 136, 150, 149, 176, 148, 152, 377, 400, 378, 379, 365, 397, 288, 361, 323, 454]
_BROWS = [46, 53, 52, 65, 55, 70, 63, 105, 66, 107, 276, 283, 282, 295, 285, 300, 293, 334, 296, 336]
_REST = [168, 6, 197, 195, 5, 4, 1, 2, 98, 327, 33, 133, 159, 145, 263, 362, 386, 374, 61, 291, 0, 17, 13, 14]


def _load():
    with open(MANIFEST, encoding="utf-8") as f:
        groups = json.load(f)
    out = {}
    for group in groups:
        blob = b"".join(open(os.path.join(HERE, "models", name), "rb").read() for name in group["paths"])
        at = 0
        for w in group["weights"]:
            n = int(np.prod(w["shape"]))
            q = w.get("quantization")
            if q:
                raw = np.frombuffer(blob, np.uint8 if q["dtype"] == "uint8" else np.uint16, n, at)
                at += n * raw.itemsize
                val = raw.astype(np.float32) * np.float32(q["scale"]) + np.float32(q["min"])
            else:
                val = np.frombuffer(blob, "<f4", n, at).astype(np.float32)
                at += 4 * n
            out[w["name"]] = val.reshape(w["shape"])
        if at != len(blob):
            raise ValueError("the weights file does not fit its manifest")
    return out


def _same_pad(n, k, stride):
    """TensorFlow's 'same' padding: (before, after); the odd pixel goes after."""
    out = -(-n // stride)
    total = max((out - 1) * stride + k - n, 0)
    return total // 2, total - total // 2


def _conv(x, w, b, stride):
    """An ordinary convolution, x (H, W, Cin), w (kh, kw, Cin, Cout), 'same'."""
    kh, kw, cin, cout = w.shape
    if kh == 1 and kw == 1:
        return x[::stride, ::stride] @ w[0, 0] + b
    (pt, pb), (pl, pr) = _same_pad(x.shape[0], kh, stride), _same_pad(x.shape[1], kw, stride)
    xp = np.pad(x, ((pt, pb), (pl, pr), (0, 0)))
    oh, ow = -(-x.shape[0] // stride), -(-x.shape[1] // stride)
    out = np.zeros((oh, ow, cout), np.float32)
    for i in range(kh):
        for j in range(kw):
            out += xp[i:i + (oh - 1) * stride + 1:stride, j:j + (ow - 1) * stride + 1:stride] @ w[i, j]
    return out + b


def _sep(x, p, name):
    """A depthwise 3x3 convolution, then a 1x1 one, 'same', stride 1."""
    dw, pw, b = p[name + "/depthwise_filter"], p[name + "/pointwise_filter"], p[name + "/bias"]
    xp = np.pad(x, ((1, 1), (1, 1), (0, 0)))
    h, w = x.shape[:2]
    acc = np.zeros_like(x)
    for i in range(3):
        for j in range(3):
            acc += xp[i:i + h, j:j + w] * dw[i, j, :, 0]
    return acc @ pw[0, 0] + b


def _maxpool(x):
    """3x3, stride 2, 'same'."""
    (pt, pb), (pl, pr) = _same_pad(x.shape[0], 3, 2), _same_pad(x.shape[1], 3, 2)
    xp = np.pad(x, ((pt, pb), (pl, pr), (0, 0)), constant_values=-np.inf)
    oh, ow = -(-x.shape[0] // 2), -(-x.shape[1] // 2)
    out = np.full((oh, ow, x.shape[2]), -np.inf, np.float32)
    for i in range(3):
        for j in range(3):
            out = np.maximum(out, xp[i:i + (oh - 1) * 2 + 1:2, j:j + (ow - 1) * 2 + 1:2])
    return out


def _relu(x):
    return np.maximum(x, 0.0)


def _reduction(x, p, name, activate=True):
    out = _sep(_relu(x) if activate else x, p, name + "/separable_conv0")
    out = _sep(_relu(out), p, name + "/separable_conv1")
    return _maxpool(out) + _conv(x, p[name + "/expansion_conv/filters"], p[name + "/expansion_conv/bias"], 2)


def _main(x, p, name):
    out = x
    for k in range(3):
        out = _sep(_relu(out), p, f"{name}/separable_conv{k}")
    return out + x


class WhoIs:
    """describe(rgb8, pts) -> {"kind": "woman" | "man" | "child", "age": years, "male": 0..1}."""

    def __init__(self):
        self.p = _load()

    def forward(self, face112):
        """(age in years, probability of a man) for a 112 x 112 RGB picture of a face, values 0..255."""
        p = self.p
        x = (np.asarray(face112, np.float32) - MEAN_RGB) / np.float32(256.0)
        out = _relu(_conv(x, p["entry_flow/conv_in/filters"], p["entry_flow/conv_in/bias"], 2))
        out = _reduction(out, p, "entry_flow/reduction_block_0", activate=False)
        out = _reduction(out, p, "entry_flow/reduction_block_1")
        out = _main(out, p, "middle_flow/main_block_0")
        out = _main(out, p, "middle_flow/main_block_1")
        out = _reduction(out, p, "exit_flow/reduction_block")
        out = _relu(_sep(out, p, "exit_flow/separable_conv"))
        pooled = out.mean(axis=(0, 1))
        age = float(pooled @ p["fc/age/weights"][:, 0] + p["fc/age/bias"][0])
        g = pooled @ p["fc/gender/weights"] + p["fc/gender/bias"]
        g = np.exp(g - g.max())
        return age, float(g[0] / g.sum())

    @staticmethod
    def crop(rgb8, pts):
        """The face as face-api.js cuts it: the box of its 68 landmarks grown by a fifth on every side, set into
        a black square, 112 x 112."""
        import cv2
        sel = np.asarray(pts)[_JAW + _BROWS + _REST, :2]
        x0, y0, x1, y1 = sel[:, 0].min(), sel[:, 1].min(), sel[:, 0].max(), sel[:, 1].max()
        w, h = x1 - x0, y1 - y0
        x0, x1, y0, y1 = x0 - 0.2 * w, x1 + 0.2 * w, y0 - 0.2 * h, y1 + 0.2 * h
        H, W = rgb8.shape[:2]
        x0, y0, x1, y1 = max(0, int(x0)), max(0, int(y0)), min(W, int(round(x1))), min(H, int(round(y1)))
        if x1 - x0 < 8 or y1 - y0 < 8:
            return None
        piece = rgb8[y0:y1, x0:x1, :3]
        side = max(piece.shape[:2])
        square = np.zeros((side, side, 3), np.uint8)
        oy, ox = (side - piece.shape[0]) // 2, (side - piece.shape[1]) // 2
        square[oy:oy + piece.shape[0], ox:ox + piece.shape[1]] = piece
        return cv2.resize(square, (112, 112), interpolation=cv2.INTER_LINEAR if side < 112 else cv2.INTER_AREA)

    def describe(self, rgb8, pts):
        piece = self.crop(rgb8, pts)
        if piece is None:
            return {"kind": "", "age": 0.0, "male": 0.5}
        age, male = self.forward(piece)
        kind = "child" if age < CHILD_BELOW else ("man" if male > 0.5 else "woman")
        return {"kind": kind, "age": round(age, 1), "male": round(male, 3)}
