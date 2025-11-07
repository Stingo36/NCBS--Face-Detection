import cv2, time, threading, queue
from config import FRAME_W, FRAME_H, VIDEO_SOURCE, QUEUE_SIZE

frame_q = queue.Queue(maxsize=QUEUE_SIZE)
stop_flag = False

def cam_reader():
    # cap = cv2.VideoCapture(VIDEO_SOURCE)
    cap = cv2.VideoCapture(VIDEO_SOURCE, cv2.CAP_FFMPEG)
    if not cap.isOpened():
        raise RuntimeError("❌ Cannot open video source — check device or RTSP URL.")
    cap.set(3, FRAME_W)
    cap.set(4, FRAME_H)
    while not stop_flag:
        ret, frame = cap.read()
        if not ret or frame is None or frame.size == 0:
            time.sleep(0.002)
            continue
        if len(frame.shape) == 2:
            frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
        elif frame.shape[2] == 4:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
        if not frame_q.full():
            frame_q.put(frame)
    cap.release()

def start_camera_thread():
    threading.Thread(target=cam_reader, daemon=True).start()
