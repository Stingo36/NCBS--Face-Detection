import logging, os, time

LOG_DIR = "Logs"
os.makedirs(LOG_DIR, exist_ok=True)

logger = logging.getLogger("app_performance")
logger.setLevel(logging.INFO)

# Prevent adding duplicate handlers
if not logger.handlers:
    file_handler = logging.FileHandler(os.path.join(LOG_DIR, "app_performance.log"), mode='a', encoding='utf-8')
    stream_handler = logging.StreamHandler()
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
    file_handler.setFormatter(formatter)
    stream_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)

_last_log_time = 0


def log_app_performance(
    fps,
    faces_count,
    detection_time=None,
    recognition_time=None,
    network_latency=None,
    total_process_time=None,
    face_match_time=None,
    log_interval=5.0,
):
    """Logs app performance to both console and file."""
    global _last_log_time
    now = time.time()
    if (now - _last_log_time) < log_interval:
        return
    _last_log_time = now

    msg_parts = [f"🎯 FPS: {fps:.1f}", f"🧍 Faces: {faces_count}"]
    if detection_time is not None:
        msg_parts.append(f"⏱️ Detect: {detection_time*1000:.1f}ms")
    if recognition_time is not None:
        msg_parts.append(f"🔍 Recognize: {recognition_time*1000:.1f}ms")
    if network_latency is not None:
        msg_parts.append(f"🌐 Net: {network_latency*1000:.1f}ms")
    if total_process_time is not None:
        msg_parts.append(f"⚡ Total: {total_process_time*1000:.1f}ms")
    if face_match_time is not None:
        msg_parts.append(f"⏳ MatchTotal: {face_match_time*1000:.1f}ms")

    msg = " | ".join(msg_parts)
    logger.info(msg)
