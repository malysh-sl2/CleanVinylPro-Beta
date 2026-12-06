The models of «Чистий Портрет Pro». All run on the processor: the first two by OpenCV, the third by plain NumPy.

face_detection_yunet_2023mar.onnx  (232,589 bytes)
    YuNet - finds faces. From the OpenCV Zoo: github.com/opencv/opencv_zoo, models/face_detection_yunet.
    MIT licence, Copyright (c) 2020 Shiqi Yu - licenses/YuNet_MIT.txt. The file is unchanged.

face_landmark_468.onnx  (2,687,351 bytes)
    MediaPipe Face Mesh - 468 points of one face. Copyright The MediaPipe Authors, Apache License 2.0 -
    licenses/MediaPipe_Apache-2.0.txt.
    CHANGED: this file is Google's face_landmark.tflite converted to ONNX for this program (the weights are the
    same numbers, written in another format; the converter is tools/portrait/tfl2onnx_face.py in the repository).
    Against the original its landmarks differ by 0.0002 px at most.

age_gender_model-shard1  (429,708 bytes)  and  age_gender_model-weights_manifest.json  (7,774 bytes)
    The age and gender network of face-api.js - says whether a face is a woman's, a man's or a child's (the panel
    shows the answer, and the user can change it). From github.com/justadudewhohacks/face-api.js, folder weights.
    MIT licence, Copyright (c) 2018 Vincent Mühler - licenses/face-api.js_MIT.txt. Both files are unchanged; the
    network is run by ../whois.py, which gives the same numbers as face-api.js itself.

The trial photo of the self-test (../selftest_face.png) is a part of a NASA portrait of the astronaut Eileen
Collins - public domain, the sample picture «astronaut» of scikit-image and many other libraries.
