#!/usr/bin/env python3
import cv2, time
from config import FRAME_W, FRAME_H, SMOOTHING, RECOGNITION_COOLDOWN, DRAW_FILTERED
from camera_thread import frame_q, start_camera_thread, stop_flag
from detection import detect_faces, is_frontal_face
from recognition_worker import (
    enqueue_for_recognition, recognition_results, recognition_lock,
    start_recognition_thread, recognition_latency_log, face_match_latency_log
)
from helpers import draw_smooth_box, iou, log_event
from attendance import handle_name_enter

# 🧩 New imports for performance
from app_performance_logger import log_app_performance
from system_performance_logger import log_system_performance

# ------------------------------------------------------------
# 🧩 INITIALIZATION
# ------------------------------------------------------------
print("🎥 YuNet + CompreFace — Face Recognition (Frontal-only Mode)")
start_camera_thread()
start_recognition_thread(num_workers=8)

faces_prev = []
frames, fps_time, fps_display = 0, time.time(), 0.0
next_track_id = 1
visible_names_prev = set()

# ------------------------------------------------------------
# 🧩 MAIN LOOP
# ------------------------------------------------------------
cv2.namedWindow("YuNet + CompreFace", cv2.WINDOW_NORMAL)
cv2.resizeWindow("YuNet + CompreFace", FRAME_W, FRAME_H)

while True:
    loop_start = time.time()  # 🕓 Start total process timer

    if frame_q.empty():
        time.sleep(0.001)
        continue
    frame = frame_q.get()

    # 🔍 DIGITAL ZOOM + ROI crop to focus on door area
    h, w = frame.shape[:2]
    zoom_factor = 2.0
    cx, cy = w // 2, int(h * 0.65)
    nw, nh = int(w / zoom_factor), int(h / zoom_factor)
    x1, y1 = max(0, cx - nw // 2), max(0, cy - nh // 2)
    x2, y2 = min(w, cx + nw // 2), min(h, cy + nh // 2)
    frame = frame[y1:y2, x1:x2]
    frame = cv2.resize(frame, (FRAME_W, FRAME_H))

    # --------------------------------------------------------
    # DETECTION
    # --------------------------------------------------------
    t_det_start = time.time()
    detected, filtered_profile_boxes = detect_faces(
        frame, FRAME_W, FRAME_H,
        DRAW_FILTERED=DRAW_FILTERED,
        is_frontal_face_fn=is_frontal_face
    )
    detection_time = time.time() - t_det_start

    new_faces = []
    used_prev = [False] * len(faces_prev)

    # --------------------------------------------------------
    # TRACKING + RECOGNITION
    # --------------------------------------------------------
    for d in detected:
        best_iou, best_idx = 0.0, -1
        for i, p in enumerate(faces_prev):
            score = iou(d, p)
            if score > best_iou:
                best_iou, best_idx = score, i

        if best_iou > 0.15 and best_idx != -1:
            p = faces_prev[best_idx]
            used_prev[best_idx] = True

            x = p[0] * (1 - SMOOTHING) + d[0] * SMOOTHING
            y = p[1] * (1 - SMOOTHING) + d[1] * SMOOTHING
            w_b = p[2] * (1 - SMOOTHING) + d[2] * SMOOTHING
            h_b = p[3] * (1 - SMOOTHING) + d[3] * SMOOTHING
            alpha = min(1.0, p[4] + 0.1)
            name = p[5]
            last_seen = time.time()
            track_id = p[7]
            last_req_time = p[8]

            # consume recognition results if any
            if name is None and track_id is not None:
                with recognition_lock:
                    if track_id in recognition_results:
                        n, sim, ts = recognition_results.pop(track_id)
                        if n:
                            name = n
                            log_event("✅ Match found",
                                      [x, y, w_b, h_b, alpha, name, last_seen, track_id, last_req_time])

            # re-enqueue if needed
            if name is None:
                if (time.time() - last_req_time) >= RECOGNITION_COOLDOWN:
                    xi, yi, wi, hi = map(int, [x, y, w_b, h_b])
                    xi = max(0, xi); yi = max(0, yi)
                    wi = min(wi, FRAME_W - xi); hi = min(hi, FRAME_H - yi)
                    crop = frame[yi:yi+hi, xi:xi+wi]
                    if track_id is None:
                        track_id = next_track_id
                        next_track_id += 1
                    if enqueue_for_recognition(track_id, crop):
                        last_req_time = time.time()

            new_faces.append([x, y, w_b, h_b, alpha, name, last_seen, track_id, last_req_time])

        else:
            # New track
            x, y, w_b, h_b = map(int, [d[0], d[1], d[2], d[3]])
            x = max(0, x); y = max(0, y)
            w_b = min(w_b, FRAME_W - x); h_b = min(h_b, FRAME_H - y)
            crop = frame[y:y+h_b, x:x+w_b]
            track_id = next_track_id; next_track_id += 1
            last_req_time = 0.0
            if enqueue_for_recognition(track_id, crop):
                last_req_time = time.time()
            new_face_data = [d[0], d[1], d[2], d[3], d[4], None, time.time(), track_id, last_req_time]
            log_event("🆕 New frontal face", new_face_data)
            new_faces.append(new_face_data)

    for i, p in enumerate(faces_prev):
        if not used_prev[i]:
            log_event("❌ Face lost", p)

    faces_prev = new_faces

    # --------------------------------------------------------
    # VISUALIZATION
    # --------------------------------------------------------
    vis = frame.copy()

    if DRAW_FILTERED:
        for (fx, fy, fw, fh) in filtered_profile_boxes:
            vis = draw_smooth_box(vis, fx, fy, fw, fh, opacity=0.4,
                                  label="ignored: side face", color=(0, 180, 255), alpha_overlay=0.25)

    visible_names_now = set()
    for (x, y, w_b, h_b, a, name, _, _, _) in faces_prev:
        label = name if name else None
        vis = draw_smooth_box(vis, x, y, w_b, h_b, opacity=a, label=label, color=(0,255,0))
        if name:
            visible_names_now.add(name)

    # Attendance enter/exit
    entered = visible_names_now - visible_names_prev
    for nm in entered:
        handle_name_enter(nm)
    visible_names_prev = visible_names_now

    # FPS
    frames += 1
    if frames % 15 == 0:
        fps_display = frames / (time.time() - fps_time)
        frames, fps_time = 0, time.time()
    cv2.putText(vis, f"{fps_display:.1f} FPS", (12, 32),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(vis, f"{fps_display:.1f} FPS", (12, 32),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2, cv2.LINE_AA)

    # --------------------------------------------------------
    # 🧩 PERFORMANCE LOGGING
    # --------------------------------------------------------
    total_process_time = time.time() - loop_start

    # average recognition/network/match time
    if recognition_latency_log:
        avg_net, avg_recog = map(lambda x: sum(x)/len(x), zip(*recognition_latency_log))
    else:
        avg_net = avg_recog = None

    if face_match_latency_log:
        avg_match_time = sum(t for _, t in face_match_latency_log) / len(face_match_latency_log)
    else:
        avg_match_time = None

    log_app_performance(
        fps=fps_display,
        faces_count=len(faces_prev),
        detection_time=detection_time,
        recognition_time=avg_recog,
        network_latency=avg_net,
        total_process_time=total_process_time,
        face_match_time=avg_match_time
    )
    log_system_performance()

    # --------------------------------------------------------
    # DISPLAY
    # --------------------------------------------------------
    cv2.imshow("YuNet + CompreFace", vis)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cv2.destroyAllWindows()
print("✅ Exited cleanly.")
