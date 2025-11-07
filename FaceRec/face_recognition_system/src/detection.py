import cv2, os
import numpy as np
from config import MODEL_PATH, DETECT_W, DETECT_H
from helpers import log_line

# ------------------------------------------------------------
# 🧩 LOAD MODEL
# ------------------------------------------------------------
if not os.path.exists(MODEL_PATH):
    raise FileNotFoundError(f"❌ Missing model: {MODEL_PATH}")

net = cv2.FaceDetectorYN.create(MODEL_PATH, "", (DETECT_W, DETECT_H))
net.setScoreThreshold(0.5)
net.setNMSThreshold(0.4)

# ------------------------------------------------------------
# 🧩 LANDMARK / FRONTALITY
# YuNet returns: [x, y, w, h, score,
#   l_ex, l_ey, r_ex, r_ey, n_x, n_y, l_mx, l_my, r_mx, r_my]
# ------------------------------------------------------------
def parse_detection(d):
    d = d.flatten().tolist()
    x, y, w, h = d[0], d[1], d[2], d[3]
    score = d[4] if len(d) > 4 else 0.0
    landmarks = None
    if len(d) >= 15:
        l_ex, l_ey = d[5], d[6]
        r_ex, r_ey = d[7], d[8]
        n_x, n_y  = d[9], d[10]
        l_mx, l_my = d[11], d[12]
        r_mx, r_my = d[13], d[14]
        landmarks = {
            "left_eye":  (l_ex, l_ey),
            "right_eye": (r_ex, r_ey),
            "nose":      (n_x, n_y),
            "mouth_l":   (l_mx, l_my),
            "mouth_r":   (r_mx, r_my),
        }
    return x, y, w, h, score, landmarks


def is_frontal_face(bbox, landmarks=None, scale_x=1.0, scale_y=1.0):
    """
    Simplified and stable 'frontality' check for top-mounted cameras.
    Ignores unreliable landmark geometry. Uses box aspect ratio + confidence.
    """

    x, y, w, h = bbox
    eps = 1e-6
    aspect = w / max(h, eps)

    # Reject faces that are too thin (side faces look narrow)
    if aspect < 0.55:
        return False

    # Reject extremely wide boxes (false positives / top of head)
    if aspect > 2.0:
        return False

    # Optional: use detection area to ignore small far faces
    area = w * h
    if area < 5000:
        return False

    # If YuNet gives score, accept high-confidence ones
    # (front faces usually have stronger confidence)
    if isinstance(bbox, (list, tuple)) and len(bbox) >= 5:
        score = bbox[4]
        if score < 0.55:
            return False

    # Otherwise assume it's okay
    return True


def detect_faces(frame, FRAME_W, FRAME_H, DRAW_FILTERED=False, is_frontal_face_fn=None):
    net.setInputSize((DETECT_W, DETECT_H))
    small = cv2.resize(frame, (DETECT_W, DETECT_H))
    retval, faces = net.detect(small)
    detected = []
    filtered_profile_boxes = []

    if retval and faces is not None:
        for f in faces:
            x, y, w_b, h_b, score, lm = parse_detection(f)
            sx = FRAME_W / DETECT_W
            sy = FRAME_H / DETECT_H
            x *= sx; y *= sy; w_b *= sx; h_b *= sy

            if w_b < 40 or h_b < 40:
                continue

            if not is_frontal_face_fn((x, y, w_b, h_b), lm):
                if DRAW_FILTERED:
                    filtered_profile_boxes.append((x, y, w_b, h_b))
                continue

            detected.append([x, y, w_b, h_b, 1.0, None, 0.0, None, 0.0])

    return detected, filtered_profile_boxes
