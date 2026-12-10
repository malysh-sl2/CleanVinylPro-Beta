"""The landmarks of faces.py against MediaPipe's own Face Mesh on the same faces (run in the venv with mediapipe)."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, "/home/user/CleanVinylPro-Beta/CleanPortraitPro/server")
from faces import FaceFinder  # noqa: E402
import mediapipe as mp  # noqa: E402

U = "/tmp/arena-coding-uploads"
ff = FaceFinder()
mesh = mp.solutions.face_mesh.FaceMesh(static_image_mode=True, max_num_faces=1, refine_landmarks=False,
                                       min_detection_confidence=0.3)
rows = []
for n in ("0Q5A0942.jpg", "0Q5A2507 копия.jpg", "0Q5A3522 копия.jpg", "0Q5A3534 копия.jpg", "2.jpg", "3.jpg",
          "0Q5A3384 оригінал.jpg", "0Q5A3411.jpg", "1.jpg"):
    im = cv2.imdecode(np.fromfile(os.path.join(U, n), np.uint8), cv2.IMREAD_COLOR)
    for i, f in enumerate(ff.find(im)):
        cx, cy = f.center
        r = int(f.size * 1.1)
        x0, y0 = max(0, int(cx) - r), max(0, int(cy) - r)
        crop = im[y0:int(cy) + r, x0:int(cx) + r]
        res = mesh.process(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
        if not res.multi_face_landmarks:
            rows.append((n, i + 1, None))
            continue
        lm = res.multi_face_landmarks[0].landmark
        ref = np.array([[p.x * crop.shape[1] + x0, p.y * crop.shape[0] + y0] for p in lm[:468]], np.float32)
        d = np.linalg.norm(ref - f.pts[:, :2], axis=1)
        rows.append((n, i + 1, (float(d.mean()), float(np.percentile(d, 95)), f.size)))
for n, i, v in rows:
    if v is None:
        print(f"{n:24s} #{i}: MediaPipe found no face in the crop")
    else:
        print(f"{n:24s} #{i}: mean distance {v[0]:5.1f} px, 95 % {v[1]:5.1f} px, face {v[2]:.0f} px -> {100 * v[0] / v[2]:.1f} % of the face")
