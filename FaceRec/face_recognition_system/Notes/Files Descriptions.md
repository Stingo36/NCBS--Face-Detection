# 🧩 Face Recognition Attendance System — Process Flow Documentation

## 1. System Startup
### ➤ `main.py`
This is the **entry point** — the program that ties everything together.

**What it does:**
- Imports all required modules and functions.
- Starts background threads:
  - `start_camera_thread()` → continuously captures frames.
  - `start_recognition_thread()` → starts async face recognition workers.
- Initializes the OpenCV display window.
- Enters the **main processing loop** that runs until you quit (`q`).

---

## 🎥 2. Frame Capture
### ➤ `camera_thread.py`
Handles **video input**.

**Functions:**
- **`start_camera_thread()`**
  - Starts a daemon thread running `cam_reader()`.
- **`cam_reader()`**
  - Opens the webcam (`VIDEO_SOURCE`).
  - Continuously reads frames (`cv2.VideoCapture`).
  - Cleans/normalizes frames (BGR conversion).
  - Pushes frames into the global queue `frame_q` for the main loop.

🧩 Acts as a **frame producer**, continuously supplying frames.

---

## 🧠 3. Face Detection
### ➤ `detection.py`
Handles **YuNet-based face detection**.

**Functions:**
- `parse_detection(d)` → parses YuNet’s output into readable format `(x, y, w, h, score, landmarks)`.
- `is_frontal_face()` → filters side or partial faces using aspect ratio, area, and confidence.
- `detect_faces()` → performs detection, applies filtering, and returns:
  - `detected`: list of frontal faces.
  - `filtered_profile_boxes`: ignored (side) faces.

**Output:** bounding boxes of valid, frontal faces.

---

## 🔁 4. Tracking + Recognition Queue
Back in `main.py`:

Each detected face is compared to the previous frame’s faces using **IoU (intersection over union)** from `helpers.iou()`.

**Logic:**
- If a face matches a previous one → update tracking info.
- If it’s new → assign a new `track_id` and enqueue it for recognition.

**Enqueue happens via:**
`recognition_worker.enqueue_for_recognition(track_id, crop)`

**Tasks:**
- Encodes the face crop to base64.
- Adds it to the async recognition queue (`recognition_q`).
- Records when detection first occurred.

---

## 🧬 5. Face Recognition (Async Workers)
### ➤ `recognition_worker.py`
Handles **sending face images to CompreFace API** asynchronously.

**Functions:**
- `encode_face()` → Resizes and encodes a face to JPEG + base64.
- `recog_worker_async()` → Async worker that:
  - Pulls a job from the queue.
  - Sends it to CompreFace API using `aiohttp`.
  - Records:
    - `network_latency`
    - `total_recog_time`
    - `face_match_total_time`
  - Stores recognition results:
    ```python
    recognition_results[track_id] = (name, similarity, timestamp)
    ```
- `start_recognition_thread(num_workers=8)` → launches multiple async workers.
- `enqueue_for_recognition()` → adds cropped faces to the queue if valid.

🧠 This is your **background face recognition system**, fully async + multi-threaded.

---

## 👁️ 6. Drawing and UI Display
### ➤ `helpers.py`
Handles **visual overlays**, logging, and math utilities.

**Main functions:**
- `draw_smooth_box()` → draws a rectangle + label around faces with opacity.
- `iou()` → calculates overlap between faces for tracking.
- `log_event()` → structured logs (new face, lost face, match found).
- `log_line()` → generic console/file logger.

Used heavily by `main.py` for both **visual feedback** and **logs**.

---

## 👤 7. Attendance Handling
### ➤ `attendance.py`
Whenever a face is recognized (`name` is identified):

**`handle_name_enter(name)`** runs:
- Checks if the person already has an entry for today.
- If not → logs **In Time**.
- If already in → logs **Out Time**.
- Calls `send_to_drupal()` to send this event to the Drupal API.
- Calls `save_attendance_json()` to persist it locally.

**Sub-functions:**
- `send_to_drupal(subject, event)`
  - Sends a POST request with name, event, and timestamp.
  - Uses retry-enabled `requests.Session`.
- `save_attendance_json()`
  - Writes attendance data to `data/attendance_records.json`.
  - Uses `FileLock` to prevent write conflicts.

💾 Handles **local + remote attendance logging**.

---

## 📊 8. Performance Logging
Two loggers provide detailed runtime monitoring:

### ➤ `app_performance_logger.py`
**Function:** `log_app_performance(...)`
Logs every few seconds:
- FPS
- Faces count
- Detection, recognition, network, match, and total times  
→ writes to `Logs/app_performance.log`

### ➤ `system_performance.py`
**Function:** `log_system_performance()`
Logs:
- CPU usage
- RAM usage
- Disk usage
- GPU load & VRAM (if available)  
→ writes to `Logs/system_performance.log`

---

## ⚙️ 9. Config and Environment
### ➤ `config.py`
Centralized configuration using `.env`.

**Defines:**
- Camera settings (source, width, height)
- Detection model path
- CompreFace API endpoint + key
- Drupal API endpoint + key
- Thresholds and constants

Also sets environment variables to **quiet OpenCV logs**.

---

## 🏁 10. Program End
When you press **`q`** in the OpenCV window:
- The main loop exits.
- The camera thread and recognition workers stop automatically (daemon threads).
- OpenCV windows close.
- A “✅ Exited cleanly.” message is printed.

---

## 🔄 End-to-End Flow Summary


```text
main.py
 ├── start_camera_thread() ───> camera_thread.py → reads frames → frame_q
 ├── start_recognition_thread() ─> recognition_worker.py → async CompreFace workers
 ├── loop:
 │     ├── get frame → detection.detect_faces()
 │     ├── match faces (helpers.iou)
 │     ├── enqueue_for_recognition() for new faces
 │     ├── get recognition results → if name found:
 │     │       └── attendance.handle_name_enter(name)
 │     ├── draw boxes + FPS overlay (helpers.draw_smooth_box)
 │     ├── log performance (app_performance_logger + system_performance)
 │     └── display window
 └── exit cleanly
```


---

## ✅ What Happens When a Person Appears
1. Camera captures frame.  
2. YuNet detects a **frontal face**.  
3. Face is sent to **CompreFace**.  
4. CompreFace returns the person’s name.  
5. Attendance handler:
   - Records **IN** or **OUT**.  
   - Saves locally in `attendance_records.json`.  
   - Sends to Drupal server.  
6. Performance logs are written every few seconds.
