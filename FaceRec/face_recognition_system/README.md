#### Updated on: 06-11-2025

# 🧠 Face Recognition Attendance System

A Python-based face recognition attendance tracking application that detects faces in real time using OpenCV and logs attendance automatically.  
The system also monitors **application and system performance** for better reliability in continuous operation environments (labs, offices, classrooms, etc.).

---

## 📁 Project Structure

```text
face_recognition_system/
├── data/
│   ├── attendance_records.json              # Stores attendance logs
│   └── attendance_records.json.lock         # Lock file to prevent concurrent writes
│
├── Logs/
│   ├── app_performance.log                  # Application-level performance log
│   ├── system_performance.log               # System resource usage log
│   └── face_event.log                       # Face detection and recognition events
│
├── models/
│   └── face_detection_yunet_2023mar.onnx    # ONNX model used for face detection
│
├── src/
│   ├── main.py                              # Main entry point
│   ├── camera_thread.py                     # Handles video capture and threading
│   ├── detection.py                         # Face detection logic
│   ├── recognition_worker.py                # Face recognition and matching
│   ├── attendance.py                        # Attendance record management
│   ├── app_performance_logger.py            # Logs FPS and performance metrics
│   ├── system_performance_logger.py         # Logs CPU/RAM usage
│   ├── helpers.py                           # Utility/helper functions
│   ├── config.py                            # Configuration file (paths, thresholds, etc.)
│   └── __pycache__/                         # Cached Python bytecode
│
├── Notes/
│   ├── logs.md                              # Developer notes on log formats
│   └── workflow.md                          # High-level workflow description
│
├── backups/
│   └── backup-20251021_135716.tar.gz        # Full project backup (pre-reorganization)
│
├── requirements.txt                         # Python dependencies
└── README.md                                # You are here 🙂

```

