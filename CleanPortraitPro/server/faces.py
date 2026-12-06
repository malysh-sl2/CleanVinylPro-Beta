"""Faces of a frame: where each one is and its 468 landmarks.

Two small models, both run by OpenCV on the processor (no video card, no other library):
  models/face_detection_yunet_2023mar.onnx - YuNet, finds faces (OpenCV Zoo, MIT licence);
  models/face_landmark_468.onnx            - MediaPipe Face Mesh, 468 points of one face (Apache 2.0),
                                             converted from face_landmark.tflite (tools/portrait/tfl2onnx_face.py).

Coordinates are pixels of the frame that was given, x to the right, y down.
"""
import math
import os

# OpenCV 5 prints a warning of its own each time the detector is made ("Targets are not supported by the new graph
# engine for now"): it means nothing here - the processor is the target anyway - and only worries who reads the window.
os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")

import cv2  # noqa: E402
import numpy as np  # noqa: E402

try:
    cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_ERROR)
except Exception:
    pass

MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
YUNET_FILE = "face_detection_yunet_2023mar.onnx"
MESH_FILE = "face_landmark_468.onnx"
MESH_SIDE = 192                 # the input of the landmark model
ROI_SCALE = 1.5                 # the square given to the landmark model, in sizes of the face (as MediaPipe does)
DETECT_SIDES = (960, 1920)      # the frame is searched at these longer sides: big faces and small ones
MIN_FACE = 48                   # px of the frame: a smaller face has nothing to retouch
FLAG_MIN = 0.5                  # "this is a face" of the landmark model


class Face:
    """One face: box (x, y, w, h), score of the detector, landmarks 468 x 3 (x, y in px, z in px of depth), roll in degrees."""

    def __init__(self, box, score, pts, flag, roll):
        self.box = tuple(float(v) for v in box)
        self.score = float(score)
        self.pts = np.asarray(pts, np.float32)
        self.flag = float(flag)
        self.roll = float(roll)

    @property
    def center(self):
        return float(self.pts[:, 0].mean()), float(self.pts[:, 1].mean())

    @property
    def size(self):
        """The larger side of the box around the landmarks, px."""
        return float(max(np.ptp(self.pts[:, 0]), np.ptp(self.pts[:, 1])))


def _file_bytes(path):
    with open(path, "rb") as f:
        return np.frombuffer(f.read(), np.uint8)


def read_picture(path):
    """A picture file as BGR 8 bit - read through Python, for the same reason as the models."""
    return cv2.imdecode(_file_bytes(path), cv2.IMREAD_COLOR)


def _sigmoid(v):
    return 1.0 / (1.0 + math.exp(-float(v)))


def _iou(a, b):
    ax0, ay0, ax1, ay1 = a[0], a[1], a[0] + a[2], a[1] + a[3]
    bx0, by0, bx1, by1 = b[0], b[1], b[0] + b[2], b[1] + b[3]
    iw, ih = min(ax1, bx1) - max(ax0, bx0), min(ay1, by1) - max(ay0, by0)
    if iw <= 0 or ih <= 0:
        return 0.0
    inter = iw * ih
    return inter / (a[2] * a[3] + b[2] * b[3] - inter)


class FaceFinder:
    def __init__(self, models_dir=MODELS_DIR):
        self.yunet_path = os.path.join(models_dir, YUNET_FILE)
        self.mesh_path = os.path.join(models_dir, MESH_FILE)
        for p in (self.yunet_path, self.mesh_path):
            if not os.path.isfile(p):
                raise FileNotFoundError(p)
        # The files are read by Python and handed over as bytes: OpenCV itself cannot open a file on Windows when a
        # folder of its path has letters outside the system code page (a folder named in Cyrillic, for one).
        self._yunet_bytes = _file_bytes(self.yunet_path)
        try:
            self._net = cv2.dnn.readNetFromONNX(_file_bytes(self.mesh_path))
        except (cv2.error, TypeError):
            self._net = cv2.dnn.readNetFromONNX(self.mesh_path)
        self._out = self._net.getUnconnectedOutLayersNames()
        self._det = None

    # ------------------------------------------------------------------ detection
    def _yunet(self, bgr):
        h, w = bgr.shape[:2]
        if self._det is None:
            try:
                self._det = cv2.FaceDetectorYN.create("onnx", self._yunet_bytes, np.empty(0, np.uint8), (w, h),
                                                      0.6, 0.3, 5000)
            except (cv2.error, TypeError):
                self._det = cv2.FaceDetectorYN.create(self.yunet_path, "", (w, h), 0.6, 0.3, 5000)
        self._det.setInputSize((w, h))
        _, found = self._det.detect(bgr)
        return [] if found is None else [f.astype(np.float32) for f in found]

    def detect(self, bgr, sides=DETECT_SIDES):
        """Faces as (box, five points, score) in px of `bgr`. The frame is searched at several sizes, and once more
        lifted out of the dark: a low-key frame hides a face from the detector."""
        h, w = bgr.shape[:2]
        cands = []
        for side in sides:
            k = side / float(max(h, w))
            small = bgr if k >= 1 else cv2.resize(bgr, (max(1, round(w * k)), max(1, round(h * k))), interpolation=cv2.INTER_AREA)
            kk = small.shape[1] / float(w)
            variants = [small]
            if float(small.mean()) < 90:
                variants.append(lift(small))
            for im in variants:
                for f in self._yunet(im):
                    box = f[:4] / kk
                    kps = f[4:14].reshape(5, 2) / kk
                    cands.append((box, kps, float(f[14])))
            if k >= 1:
                break
        cands.sort(key=lambda c: -c[2])
        kept = []
        for c in cands:
            if c[0][2] < MIN_FACE * 0.6 or c[0][3] < MIN_FACE * 0.6:
                continue
            if all(_iou(c[0], q[0]) < 0.3 for q in kept):
                kept.append(c)
        return kept

    # ------------------------------------------------------------------ landmarks
    def _mesh(self, bgr, cx, cy, size, angle):
        """The landmark model on a rotated square of the frame. Returns (points 468 x 3 in px of the frame, flag)."""
        s = size / MESH_SIDE
        ca, sa = math.cos(angle), math.sin(angle)
        half = MESH_SIDE / 2.0
        m = np.array([[ca * s, -sa * s, cx - (ca * half - sa * half) * s],
                      [sa * s, ca * s, cy - (sa * half + ca * half) * s]], np.float32)
        src, mm = bgr, m
        if s > 2.0:                                   # shrink first: a 192 px picture of a 700 px face must not alias
            k = int(s / 1.5)
            r = int(math.ceil(size * 0.75)) + 2 * k
            x0, y0 = max(0, int(cx) - r), max(0, int(cy) - r)
            x1, y1 = min(bgr.shape[1], int(cx) + r), min(bgr.shape[0], int(cy) + r)
            x1, y1 = x0 + (x1 - x0) // k * k, y0 + (y1 - y0) // k * k
            if x1 - x0 >= 4 * k and y1 - y0 >= 4 * k:
                src = cv2.resize(bgr[y0:y1, x0:x1], ((x1 - x0) // k, (y1 - y0) // k), interpolation=cv2.INTER_AREA)
                # a point (X, Y) of the frame is ((X - x0) / k - c, (Y - y0) / k - c) of the small one, c = (k - 1) / (2k)
                c = (k - 1) / (2.0 * k)
                mm = m.copy()
                mm[0] /= k
                mm[1] /= k
                mm[0, 2] = (m[0, 2] - x0) / k - c
                mm[1, 2] = (m[1, 2] - y0) / k - c
        crop = cv2.warpAffine(src, mm, (MESH_SIDE, MESH_SIDE), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        if float(crop.mean()) < 70:                   # a face in the dark: the model was taught on ordinary light
            crop = lift(crop)
        blob = cv2.dnn.blobFromImage(crop, 1.0 / 255.0, (MESH_SIDE, MESH_SIDE), swapRB=True, crop=False)
        self._net.setInput(blob)
        outs = self._net.forward(self._out)
        lm = [o for o in outs if o.size == 1404][0].reshape(468, 3).astype(np.float32)
        flag = _sigmoid([o for o in outs if o.size == 1][0].reshape(-1)[0])
        pts = np.empty((468, 3), np.float32)
        pts[:, 0] = m[0, 0] * lm[:, 0] + m[0, 1] * lm[:, 1] + m[0, 2]
        pts[:, 1] = m[1, 0] * lm[:, 0] + m[1, 1] * lm[:, 1] + m[1, 2]
        pts[:, 2] = lm[:, 2] * s
        return pts, flag

    @staticmethod
    def _roi_from_points(pts):
        """The square for the next pass, from the landmarks themselves (MediaPipe: points 33 and 263 set the angle)."""
        a, b = pts[33, :2], pts[263, :2]
        angle = math.atan2(float(b[1] - a[1]), float(b[0] - a[0]))
        ca, sa = math.cos(-angle), math.sin(-angle)
        x, y = pts[:, 0], pts[:, 1]
        rx, ry = x * ca - y * sa, x * sa + y * ca            # the points in the frame turned upright
        cxr, cyr = (rx.min() + rx.max()) / 2.0, (ry.min() + ry.max()) / 2.0
        size = ROI_SCALE * max(float(np.ptp(rx)), float(np.ptp(ry)))
        ca, sa = math.cos(angle), math.sin(angle)
        return cxr * ca - cyr * sa, cxr * sa + cyr * ca, size, angle

    def landmarks(self, bgr, box, kps):
        """Two passes: from the box of the detector, then from the landmarks of the first pass."""
        re, le = kps[0], kps[1]                               # the person's right eye is on the left of the picture
        angle = math.atan2(float(le[1] - re[1]), float(le[0] - re[0]))
        cx, cy = box[0] + box[2] / 2.0, box[1] + box[3] / 2.0
        size = ROI_SCALE * max(box[2], box[3])
        pts, flag = self._mesh(bgr, cx, cy, size, angle)
        for _ in range(2):
            if flag < 0.1:
                break
            pts, flag = self._mesh(bgr, *self._roi_from_points(pts))
        return pts, flag

    def find(self, bgr):
        """Every face of the frame that the landmark model confirms, left to right."""
        faces = []
        for box, kps, score in self.detect(bgr):
            pts, flag = self.landmarks(bgr, box, kps)
            if flag < FLAG_MIN:
                continue
            a, b = pts[33, :2], pts[263, :2]
            roll = math.degrees(math.atan2(float(b[1] - a[1]), float(b[0] - a[0])))
            f = Face(box, score, pts, flag, roll)
            if f.size >= MIN_FACE:
                faces.append(f)
        faces.sort(key=lambda f: f.center[0])
        return faces


def lift(bgr):
    """A dark picture made readable for the models: gamma 0.5 on a copy. Never used for the result."""
    lut = (255.0 * (np.arange(256) / 255.0) ** 0.5 + 0.5).astype(np.uint8)
    return cv2.LUT(bgr, lut)
