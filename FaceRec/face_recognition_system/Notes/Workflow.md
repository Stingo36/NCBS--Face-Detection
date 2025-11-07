## FLOW DIAGRAM
```
                   ┌─────────────────────────────┐
                   │         CAMERA THREAD        │
                   │ (cv2.VideoCapture reads live)│
                   └──────────────┬───────────────┘
                                  │
                                  ▼
                      ┌──────────────────────┐
                      │      FRAME QUEUE     │
                      │ (shared buffer)      │
                      └────────────┬─────────┘
                                   │
                                   ▼
         ┌───────────────────────────────────────────────┐
         │                MAIN THREAD                    │
         │ - Reads frame from queue                      │
         │ - Detects faces (YuNet)                       │
         │ - Tracks faces & smooths bounding boxes       │
         │ - Sends new faces → Recognition Queue         │
         │ - Updates known faces from recognition result │
         │ - Draws boxes, FPS, names                     │
         │ - Handles attendance (IN/OUT)                 │
         │ - Logs app & system performance               │
         └──────────────────────┬────────────────────────┘
                                │
                                ▼
                      ┌──────────────────────┐
                      │  RECOGNITION QUEUE   │
                      │ (faces to identify)  │
                      └────────────┬─────────┘
                                   │
                                   ▼
     ┌─────────────────────────────────────────────────────┐
     │        ASYNC RECOGNITION THREAD (Event Loop)        │
     │  ┌──────────────────────────────────────────────┐   │
     │  │ 8 WORKERS (async coroutines)                 │   │
     │  │ Each worker:                                 │   │
     │  │ - takes one face                             │   │
     │  │ - sends to CompreFace API                    │   │
     │  │ - waits for response                         │   │
     │  │ - saves result → recognition_results dict     │   │
     │  └──────────────────────────────────────────────┘   │
     └───────────────────────────┬─────────────────────────┘
                                 │
                                 ▼
                    ┌────────────────────────┐
                    │  recognition_results    │
                    │  (shared dictionary)    │
                    └───────────┬────────────┘
                                │
                                ▼
              ┌──────────────────────────────────────────────┐
              │ MAIN THREAD (again)                           │
              │ - picks name & similarity                     │
              │ - marks IN/OUT attendance                     │
              │ - saves to JSON + sends to Drupal             │
              └──────────────────────────────────────────────┘
                                │
                                ▼
                 ┌──────────────────────────┐
                 │ LOGGERS (background I/O) │
                 │ - app_performance.log     │
                 │ - system_performance.log  │
                 └──────────────────────────┘

```
# 🧠 Face Recognition Workflow — Step by Step

---

## 🪟 Step 1: Camera Starts

A camera thread is started (`start_camera_thread()`).

It continuously captures frames from the camera and puts them into a queue —  
like a line of photos waiting to be checked.

📸 “Click... new frame captured... putting it in the queue…”

---

## 🧵 Step 2: The Main Watcher Loop

The main thread picks up one frame at a time from that queue.

It sends that frame to **YuNet** (face detection model) to find faces in it.

👀 “I see two faces here!”

It then:

- Checks if the face is **frontal and clear** (ignores side faces).
- Tries to **match each detected face** with previously seen faces using **IoU overlap**  
  (“is it roughly in the same place as before?”).

If a face is new → it sends it to be recognized (next step).

---

## ⚙️ Step 3: Sending Face to Recognition Workers

When a **new or unknown face** is found:

1. The main thread **crops the face image** from the frame.  
2. Converts it to **Base64** (text image).  
3. Pushes it to the **recognition queue**, which feeds the workers.

📦 “Hey assistants, please identify this person!”

---

## 👷 Step 4: How the 8 Workers Actually Work

There are **8 async workers** running under one event loop.

Each worker behaves like this:
1. Waits for a task from the recognition queue.  
2. Sends the face image to **CompreFace** via `aiohttp`.  
3. Waits for the response (non-blocking).  
4. Updates results when done.

They work **in parallel** because:
- Each network request is **asynchronous**.
- While one waits for a response, another processes the next request.

| Worker | Task |
|:-------:|:----|
| Worker 1 | Sending photo of “Person A” |
| Worker 2 | Sending photo of “Person B” |
| Worker 3 | Waiting for response |
| Worker 4 | Finished, writing result |
| Worker 5 | Retrying failed request |
| Worker 6–8 | Idle or processing next requests |

➡️ If 8 faces appear simultaneously, each worker handles one, **non-blocking**.

---

## 📬 Step 5: Getting Back the Recognition Result

When **CompreFace** replies (e.g., “This is Sahil, 98% match”):

- The worker saves it in a shared dictionary → `recognition_results`.
- The main thread checks this dictionary.
- When it finds a result, it **labels the face on the video**.

🧠 “Okay, that’s Sahil — mark him recognized.”

---

## 🕒 Step 6: Attendance Logic

When a recognized name appears clearly:

1. The app checks if that person already has an **“IN”** for the day.  
   - If **not**, saves `in_time` and calls `send_to_drupal(name, "IN")`.
2. If they already have an “IN”, updates their `out_time` and calls `send_to_drupal(name, "OUT")`.

🗂️ Everything is also saved in `attendance_records.json`.

---

## 📈 Step 7: Performance Tracking

Every few seconds, two logging functions run:

### `log_app_performance()`
- FPS  
- Detection time  
- Recognition time  
- Network latency  
- Total processing time

### `log_system_performance()`
- CPU %  
- RAM %  
- Disk %  
- GPU usage  

🧾 Logs are saved inside the **`Logs/`** folder and printed to the console.

---

## 🪟 Step 8: Display and Control

- Frames are displayed with **boxes and names**.  
- **FPS** is shown on the top-left corner.

When you press **‘q’**:
1. Camera thread stops  
2. Window closes  
3. Async workers shut down gracefully  
4. Logs saved  

✅ **Clean Exit — All Threads Closed, Logs Written.**

---

