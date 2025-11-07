# 🧠 Face Recognition System — Timing Breakdown

2025-10-21 14:03:32,626 | INFO | 🎯 FPS: 26.8 | 🧍 Faces: 1 | ⏱️ Detect: 21.3ms | 🔍 Recognize: 197.1ms | 🌐 Net: 196.5ms | ⚡ Total: 23.9ms | ⏳ MatchTotal: 199.3ms


| Metric | Explanation |
|:---------------|:------------|
| ⏱️ **Detect:** | Time taken to **find faces** in the camera frame.  |
| 🔍 **Recognize:** | Time taken to **figure out who the person is**.  |
| 🌐 **Net:** | The **network time** to talk to the CompreFace server — basically how long it takes to send and receive the recognition result. Most of the delay comes from this. |
| ⚡ **Total:** | "Total time” is how long your system takes to handle one frame. |
| ⏳ **MatchTotal:** | The **total time** from when a face first appears to when the system finally says “This is Sahil.”  |

---
