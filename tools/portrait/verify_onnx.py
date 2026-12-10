"""Compares the converted ONNX with the TFLite original: ONNX Runtime and OpenCV DNN against the TFLite interpreter."""
import sys

import cv2
import numpy as np
import onnxruntime as ort
from ai_edge_litert.interpreter import Interpreter

tfl, onx = sys.argv[1], sys.argv[2]
it = Interpreter(model_path=tfl)
it.allocate_tensors()
i0 = it.get_input_details()[0]["index"]
o_lm = [d for d in it.get_output_details() if d["shape"][-1] == 1404][0]["index"]
o_fl = [d for d in it.get_output_details() if d["shape"][-1] == 1][0]["index"]
sess = ort.InferenceSession(onx, providers=["CPUExecutionProvider"])
onames = [o.name for o in sess.get_outputs()]
oshapes = [o.shape for o in sess.get_outputs()]
print("onnx outputs:", list(zip(onames, oshapes)))
net = cv2.dnn.readNetFromONNX(onx)
rng = np.random.default_rng(0)
worst_ort, worst_cv = 0.0, 0.0
for k in range(6):
    x = rng.random((1, 192, 192, 3), dtype=np.float32)
    if k >= 3:                                   # smooth inputs, more like a photo
        x = cv2.GaussianBlur(x[0], (0, 0), 6)[None]
    it.set_tensor(i0, x)
    it.invoke()
    ref_lm = it.get_tensor(o_lm).reshape(-1)
    ref_fl = float(it.get_tensor(o_fl).reshape(-1)[0])
    xn = np.ascontiguousarray(x.transpose(0, 3, 1, 2))
    res = dict(zip(onames, sess.run(None, {"input": xn})))
    lm = [v for v in res.values() if v.size == 1404][0].reshape(-1)
    fl = float([v for v in res.values() if v.size == 1][0].reshape(-1)[0])
    net.setInput(xn)
    cvo = net.forward(onames)
    lm_cv = [v for v in cvo if v.size == 1404][0].reshape(-1)
    fl_cv = float([v for v in cvo if v.size == 1][0].reshape(-1)[0])
    d1, d2 = float(np.abs(lm - ref_lm).max()), float(np.abs(lm_cv - ref_lm).max())
    worst_ort, worst_cv = max(worst_ort, d1), max(worst_cv, d2)
    print(f"case {k}: landmarks max|diff| ort {d1:.5f} px, opencv {d2:.5f} px | flag tflite {ref_fl:.3f} ort {fl:.3f} opencv {fl_cv:.3f}")
print("worst: ort %.5f, opencv %.5f (pixels of the 192 px input)" % (worst_ort, worst_cv))
sys.exit(0 if worst_ort < 0.01 and worst_cv < 0.01 else 1)
