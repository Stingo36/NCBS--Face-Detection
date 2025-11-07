import os
from dotenv import load_dotenv

# ------------------------------------------------------------
# 🧩 LOAD ENV
# ------------------------------------------------------------
load_dotenv()

# 🧩 MODEL PATH
MODEL_PATH = "/var/www/html/YamiSukehiro/FaceRec/face_recognition_system/models/face_detection_yunet_2023mar.onnx"

# 🧩 CAMERA CONFIG
# VIDEO_SOURCE = 0
VIDEO_SOURCE = (
"rtsp://admin:test%40123@172.16.218.89:554/live1s3.sdp?"
    "rtsp_transport=tcp&fflags=+genpts+igndts&max_delay=5000000&stimeout=2000000"
)



FRAME_W, FRAME_H = 640, 480
DETECT_W, DETECT_H = 480, 360
QUEUE_SIZE = 2
SMOOTHING = 0.4
THRESHOLD_RECOGNITION = 0.99
RECOGNITION_COOLDOWN = 0.5
DRAW_FILTERED = True

# 🧩 DRUPAL ENDPOINT CONFIG
DRUPAL_CAPTURE_URL = os.getenv("DRUPAL_CAPTURE_URL")
DRUPAL_API_KEY = os.getenv("DRUPAL_API_KEY")
VERIFY_SSL = os.getenv("VERIFY_SSL", "false").lower() == "true"

# 🧩 COMPRE-FACE CONFIG
COMPRE_URL = os.getenv("COMPRE_URL")
API_KEY = os.getenv("COMPRE_API_KEY")
HEADERS = {"x-api-key": API_KEY, "Content-Type": "application/json"}

# 🧩 ENVIRONMENT FIXES
os.environ["OPENCV_VIDEOIO_PRIORITY_GSTREAMER"] = "1"
os.environ["OPENCV_LOG_LEVEL"] = "SILENT"
os.environ["PYTHONWARNINGS"] = "ignore"
