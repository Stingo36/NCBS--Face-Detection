import logging, os, time, psutil
try:
    import GPUtil
except ImportError:
    GPUtil = None

LOG_DIR = "Logs"
os.makedirs(LOG_DIR, exist_ok=True)

logger = logging.getLogger("system_performance")
logger.setLevel(logging.INFO)

if not logger.handlers:
    file_handler = logging.FileHandler(os.path.join(LOG_DIR, "system_performance.log"), mode='a', encoding='utf-8')
    stream_handler = logging.StreamHandler()
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
    file_handler.setFormatter(formatter)
    stream_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)

_last_log_time = 0


def get_gpu_info():
    if not GPUtil:
        return "⚙️ GPU: N/A"
    try:
        g = GPUtil.getGPUs()[0]
        return f"⚙️ GPU {g.name}: {g.load*100:.1f}% | VRAM {g.memoryUtil*100:.1f}%"
    except Exception:
        return "⚙️ GPU: Error"


def log_system_performance(log_interval=5.0):
    """Log CPU, RAM, Disk, and GPU usage to both console and file."""
    global _last_log_time
    now = time.time()
    if now - _last_log_time < log_interval:
        return
    _last_log_time = now

    cpu = psutil.cpu_percent(interval=None)
    mem = psutil.virtual_memory().percent
    disk = psutil.disk_usage('/').percent
    gpu = get_gpu_info()
    msg = f"💻 CPU: {cpu:.1f}% | 🧩 RAM: {mem:.1f}% | 💾 Disk: {disk:.1f}% | {gpu}"
    logger.info(msg)
