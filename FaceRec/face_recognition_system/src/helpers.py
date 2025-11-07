import logging, time, cv2, os
from logging.handlers import RotatingFileHandler

# ------------------------------------------------------------
# 🧩 LOGGING SETUP
# ------------------------------------------------------------
LOG_FILE = "Logs/face_event.log"
os.makedirs(os.path.dirname(LOG_FILE) or ".", exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=3),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("face_system")

def log_line(text): logger.info(text)

def now_hms(): return time.strftime('%I:%M:%S %p')

def draw_smooth_box(img, x, y, w, h, opacity=1.0, label=None, color=(0,255,0), alpha_overlay=0.4):
    overlay = img.copy()
    x, y, w, h = map(int, [x, y, w, h])
    cv2.rectangle(overlay, (x, y), (x + w, y + h), color, 2, cv2.LINE_AA)
    img = cv2.addWeighted(overlay, alpha_overlay, img, 1 - alpha_overlay, 0)
    if label:
        cv2.putText(img, label, (x, y - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2, cv2.LINE_AA)
    return img

def iou(box1, box2):
    x1, y1, w1, h1 = box1[:4]
    x2, y2, w2, h2 = box2[:4]
    xi1, yi1 = max(x1, x2), max(y1, y2)
    xi2, yi2 = min(x1 + w1, x2 + w2), min(y1 + h1, y2 + h2)
    inter = max(0, xi2 - xi1) * max(0, yi2 - yi1)
    union = w1 * h1 + w2 * h2 - inter
    return inter / union if union > 0 else 0

def log_event(event_type, face_data):
    x, y, w, h, a, name, t, track_id, _ = face_data
    msg = (f"{event_type}: ({int(x)}, {int(y)}, {int(w)}, {int(h)}) "
           f"name={name}, opacity={a:.2f}, last_seen={t:.2f}, track={track_id}")
    logger.info(msg)
