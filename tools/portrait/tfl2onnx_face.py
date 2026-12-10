"""Converts MediaPipe's face_landmark.tflite (468 points, 192 x 192) into ONNX in NCHW layout.

The model has only CONV_2D, DEPTHWISE_CONV_2D, PRELU, ADD, MAX_POOL_2D, PAD and DEQUANTIZE (weights kept as float16).
Run once at development time; the plugin ships the .onnx and needs neither MediaPipe nor TensorFlow.

    python tfl2onnx_face.py face_landmark.tflite face_landmark_468.onnx
"""
import sys

import numpy as np
import onnx
import tflite
from onnx import TensorProto, helper, numpy_helper

OPN = {getattr(tflite.BuiltinOperator, n): n for n in dir(tflite.BuiltinOperator) if not n.startswith("_")}
NP_T = {tflite.TensorType.FLOAT32: np.float32, tflite.TensorType.FLOAT16: np.float16, tflite.TensorType.INT32: np.int32}


def same_pads(size, k, s, d=1):
    """TensorFlow SAME padding for one axis: (before, after)."""
    out = -(-size // s)
    total = max((out - 1) * s + (k - 1) * d + 1 - size, 0)
    return total // 2, total - total // 2


def convert(src, dst):
    buf = open(src, "rb").read()
    model = tflite.Model.GetRootAsModel(buf, 0)
    g = model.Subgraphs(0)

    def tshape(i):
        return [int(v) for v in g.Tensors(i).ShapeAsNumpy()]

    def const(i):
        t = g.Tensors(i)
        b = model.Buffers(t.Buffer())
        if b.DataLength() == 0:
            return None
        return np.frombuffer(b.DataAsNumpy().tobytes(), dtype=NP_T[t.Type()]).reshape(tshape(i))

    consts = {}          # tensor index -> numpy array (float32 after DEQUANTIZE)
    names = {}           # tensor index -> ONNX value name (NCHW activations)
    nodes, inits = [], []
    counter = [0]

    def new(prefix):
        counter[0] += 1
        return f"{prefix}_{counter[0]}"

    def add_init(arr, prefix):
        n = new(prefix)
        inits.append(numpy_helper.from_array(np.ascontiguousarray(arr), n))
        return n

    def weight(i):
        if i in consts:
            return consts[i]
        c = const(i)
        assert c is not None, f"tensor {i} is not a constant"
        return c.astype(np.float32) if c.dtype == np.float16 else c

    in_idx = int(g.Inputs(0))
    names[in_idx] = "input"
    n_, h_, w_, c_ = tshape(in_idx)
    graph_in = helper.make_tensor_value_info("input", TensorProto.FLOAT, [n_, c_, h_, w_])

    for k in range(g.OperatorsLength()):
        op = g.Operators(k)
        code = model.OperatorCodes(op.OpcodeIndex())
        kind = OPN[max(code.BuiltinCode(), code.DeprecatedBuiltinCode())]
        ins = [int(op.Inputs(j)) for j in range(op.InputsLength())]
        outs = [int(op.Outputs(j)) for j in range(op.OutputsLength())]
        if kind == "DEQUANTIZE":
            consts[outs[0]] = const(ins[0]).astype(np.float32)
            continue
        out_name = new("t")
        names[outs[0]] = out_name
        if kind in ("CONV_2D", "DEPTHWISE_CONV_2D"):
            o = tflite.Conv2DOptions() if kind == "CONV_2D" else tflite.DepthwiseConv2DOptions()
            o.Init(op.BuiltinOptions().Bytes, op.BuiltinOptions().Pos)
            assert o.FusedActivationFunction() == tflite.ActivationFunctionType.NONE, "fused activation not handled"
            w = weight(ins[1])
            _, ih, iw, ic = tshape(ins[0])
            if kind == "CONV_2D":
                kh, kw = w.shape[1], w.shape[2]
                w_onnx, group = w.transpose(0, 3, 1, 2), 1
            else:
                assert o.DepthMultiplier() == 1
                kh, kw = w.shape[1], w.shape[2]
                w_onnx, group = w.transpose(3, 0, 1, 2), ic
            sh, sw = o.StrideH(), o.StrideW()
            dh, dw = o.DilationHFactor(), o.DilationWFactor()
            if o.Padding() == tflite.Padding.SAME:
                pt, pb = same_pads(ih, kh, sh, dh)
                pl, pr = same_pads(iw, kw, sw, dw)
            else:
                pt = pb = pl = pr = 0
            args = [names[ins[0]], add_init(w_onnx, "w")]
            if len(ins) > 2 and ins[2] >= 0:
                args.append(add_init(weight(ins[2]), "b"))
            nodes.append(helper.make_node("Conv", args, [out_name], kernel_shape=[kh, kw], strides=[sh, sw],
                                          dilations=[dh, dw], pads=[pt, pl, pb, pr], group=group))
        elif kind == "PRELU":
            a = weight(ins[1])                         # (1, 1, C) or (C,)
            slope = a.reshape(-1, 1, 1)
            nodes.append(helper.make_node("PRelu", [names[ins[0]], add_init(slope, "slope")], [out_name]))
        elif kind == "ADD":
            o = tflite.AddOptions()
            o.Init(op.BuiltinOptions().Bytes, op.BuiltinOptions().Pos)
            assert o.FusedActivationFunction() == tflite.ActivationFunctionType.NONE
            assert ins[0] in names and ins[1] in names, "ADD with a constant is not handled"
            nodes.append(helper.make_node("Add", [names[ins[0]], names[ins[1]]], [out_name]))
        elif kind == "MAX_POOL_2D":
            o = tflite.Pool2DOptions()
            o.Init(op.BuiltinOptions().Bytes, op.BuiltinOptions().Pos)
            _, ih, iw, _ = tshape(ins[0])
            kh, kw, sh, sw = o.FilterHeight(), o.FilterWidth(), o.StrideH(), o.StrideW()
            if o.Padding() == tflite.Padding.SAME:
                pt, pb = same_pads(ih, kh, sh)
                pl, pr = same_pads(iw, kw, sw)
            else:
                pt = pb = pl = pr = 0
            nodes.append(helper.make_node("MaxPool", [names[ins[0]]], [out_name], kernel_shape=[kh, kw],
                                          strides=[sh, sw], pads=[pt, pl, pb, pr]))
        elif kind == "PAD":
            p = weight(ins[1]).astype(np.int64)        # NHWC: [[n0, n1], [h0, h1], [w0, w1], [c0, c1]]
            assert p[0].sum() == 0 and p[1].sum() == 0 and p[2].sum() == 0 and p[3][0] == 0, "only channel padding at the end"
            extra = int(p[3][1])
            n0, ih, iw, _ = tshape(ins[0])
            zeros = add_init(np.zeros((n0, extra, ih, iw), np.float32), "zeros")
            nodes.append(helper.make_node("Concat", [names[ins[0]], zeros], [out_name], axis=1))
        else:
            raise SystemExit(f"operator {kind} is not handled")

    outs_info = []
    for j in range(g.OutputsLength()):
        i = int(g.Outputs(j))
        n0, oh, ow, oc = tshape(i)
        outs_info.append(helper.make_tensor_value_info(names[i], TensorProto.FLOAT, [n0, oc, oh, ow]))
    graph = helper.make_graph(nodes, "face_landmark_468", [graph_in], outs_info, inits)
    m = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 12)], producer_name="tfl2onnx_face")
    m.ir_version = 7
    m.doc_string = ("MediaPipe Face Mesh (face_landmark.tflite, 468 landmarks), Apache License 2.0, converted to ONNX "
                    "(NCHW). Input: 1x3x192x192 RGB in [0, 1]. Outputs: 1404 values (x, y, z of 468 points in input "
                    "pixels) and the face flag (logit).")
    onnx.checker.check_model(m)
    onnx.save(m, dst)
    print("nodes:", len(nodes), "| initializers:", len(inits), "| outputs:", [o.name for o in outs_info])


if __name__ == "__main__":
    convert(sys.argv[1], sys.argv[2])
