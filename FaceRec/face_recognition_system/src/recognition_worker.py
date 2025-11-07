import cv2, time, base64, queue, asyncio, aiohttp, threading, random
from collections import deque
from config import COMPRE_URL, HEADERS, THRESHOLD_RECOGNITION
from helpers import log_event, log_line

# ------------------------------------------------------------
# 🧩 GLOBALS
# ------------------------------------------------------------
recognition_q = queue.Queue(maxsize=64)
recognition_results = {}
recognition_lock = threading.Lock()
stop_flag = False

# For latency measurement
recognition_latency_log = deque(maxlen=100)   # (network_time, total_recog_time)
face_match_latency_log = deque(maxlen=100)    # (track_id, match_total_time)
face_detected_times = {}  # {track_id: time when first detection happened}


# ------------------------------------------------------------
# 🧩 HELPER: FACE ENCODER + VALIDATION
# ------------------------------------------------------------
def encode_face(face_crop):
    """Resize and encode a face image to base64 safely."""
    if (
        face_crop is None
        or face_crop.size == 0
        or face_crop.shape[0] < 60
        or face_crop.shape[1] < 60
    ):
        # Too small or invalid crop
        return None
    face_crop = cv2.resize(face_crop, (160, 160))
    ok, buf = cv2.imencode(".jpg", face_crop)
    if not ok or buf is None:
        return None
    return base64.b64encode(buf).decode("utf-8")


# ------------------------------------------------------------
# 🧩 ASYNC WORKER
# ------------------------------------------------------------
async def recog_worker_async(session, worker_id):
    """Continuously pull jobs from queue and call CompreFace asynchronously."""
    while not stop_flag:
        try:
            track_id, img_b64 = await asyncio.get_event_loop().run_in_executor(
                None, recognition_q.get, True, 0.1
            )
        except queue.Empty:
            await asyncio.sleep(0.01)
            continue

        if not img_b64:
            continue

        payload = {"file": img_b64, "det_prob_threshold": 0.7}
        t0 = time.time()
        network_latency = 0.0
        total_recog_time = 0.0

        try:
            t_net_start = time.time()
            async with session.post(COMPRE_URL, headers=HEADERS, json=payload, timeout=6) as r:
                network_latency = time.time() - t_net_start
                if r.status == 200:
                    data = await r.json()
                    name, sim = None, 0.0
                    if data.get("result"):
                        subjects = data["result"][0].get("subjects", [])
                        if subjects:
                            subj = subjects[0]
                            n = subj.get("subject")
                            s = subj.get("similarity", 0.0)
                            if s >= THRESHOLD_RECOGNITION:
                                name, sim = n, s

                    with recognition_lock:
                        now = time.time()
                        recognition_results[track_id] = (name, sim, now)

                        # 🕒 Face Match Total Time (from first detection → match received)
                        if track_id in face_detected_times:
                            total_match_time = now - face_detected_times.pop(track_id)
                            face_match_latency_log.append((track_id, total_match_time))

                elif r.status in (502, 503, 504):
                    log_line(f"⚠️ Worker {worker_id}: CompreFace {r.status}, retrying...")
                    await asyncio.sleep(random.uniform(0.1, 0.3))
                    recognition_q.put((track_id, img_b64))

                elif r.status == 400:
                    pass
                else:
                    log_line(f"⚠️ Worker {worker_id}: CompreFace returned {r.status}")
                    with recognition_lock:
                        recognition_results[track_id] = (None, 0.0, time.time())

        except asyncio.TimeoutError:
            log_line(f"⏱️ Worker {worker_id}: request timeout, re-queueing")
            recognition_q.put((track_id, img_b64))
        except aiohttp.ClientError as e:
            log_line(f"🌐 Worker {worker_id}: network error {e}")
            await asyncio.sleep(0.2)
        except Exception as e:
            log_line(f"❌ Worker {worker_id}: unexpected error {e}")
            with recognition_lock:
                recognition_results[track_id] = (None, 0.0, time.time())
        finally:
            total_recog_time = time.time() - t0
            recognition_latency_log.append((network_latency, total_recog_time))


# ------------------------------------------------------------
# 🧩 START EVENT LOOP + ASYNC WORKERS
# ------------------------------------------------------------
def start_recognition_thread(num_workers=8):
    """Launches an asyncio loop with multiple async workers."""
    loop = asyncio.new_event_loop()

    async def runner():
        connector = aiohttp.TCPConnector(limit_per_host=50, ttl_dns_cache=300)
        timeout = aiohttp.ClientTimeout(total=8)
        async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
            workers = [recog_worker_async(session, i + 1) for i in range(num_workers)]
            await asyncio.gather(*workers)

    def loop_thread():
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(runner())
        except Exception as e:
            log_line(f"🚨 Async loop error: {e}")

    threading.Thread(target=loop_thread, daemon=True).start()
    log_line(f"🚀 Started {num_workers} async CompreFace workers")


# ------------------------------------------------------------
# 🧩 ENQUEUE FOR RECOGNITION
# ------------------------------------------------------------
def enqueue_for_recognition(track_id, face_crop):
    """Adds a cropped face to recognition queue if valid."""
    img_b64 = encode_face(face_crop)
    if not img_b64:
        return False
    if not recognition_q.full():
        recognition_q.put((track_id, img_b64))
        # record first detection timestamp if new
        if track_id not in face_detected_times:
            face_detected_times[track_id] = time.time()
        return True
    return False
