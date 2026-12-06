The two models of «Чистий Портрет Pro», both run by OpenCV on the processor.

face_detection_yunet_2023mar.onnx  (232,589 bytes)
    YuNet - finds faces. From the OpenCV Zoo: github.com/opencv/opencv_zoo, models/face_detection_yunet.
    MIT licence, Copyright (c) 2020 Shiqi Yu - licenses/YuNet_MIT.txt. The file is unchanged.

face_landmark_468.onnx  (2,687,351 bytes)
    MediaPipe Face Mesh - 468 points of one face. Copyright The MediaPipe Authors, Apache License 2.0 -
    licenses/MediaPipe_Apache-2.0.txt.
    CHANGED: this file is Google's face_landmark.tflite converted to ONNX for this program (the weights are the
    same numbers, written in another format; the converter is tools/portrait/tfl2onnx_face.py in the repository).
    Against the original its landmarks differ by 0.0002 px at most.

The trial photo of the self-test (../selftest_face.png) is a part of a NASA portrait of the astronaut Eileen
Collins - public domain, the sample picture «astronaut» of scikit-image and many other libraries.
