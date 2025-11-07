import os, json
from datetime import datetime, date
from threading import Lock
import requests
from filelock import FileLock
from config import DRUPAL_CAPTURE_URL, DRUPAL_API_KEY, VERIFY_SSL
from helpers import log_line

attendance = {}
_att_lock = Lock()
json_path = "data/attendance_records.json"

# ------------------------------------------------------------
# 🧩 REQUEST SESSION (RETRY)
# ------------------------------------------------------------
session = requests.Session()
adapter = requests.adapters.HTTPAdapter(
    max_retries=requests.adapters.Retry(total=3, backoff_factor=0.3,
                                        status_forcelist=[500, 502, 503, 504])
)
session.mount("http://", adapter)
session.mount("https://", adapter)

def today_str(): return date.today().isoformat()

def save_attendance_json():
    with _att_lock, FileLock(f"{json_path}.lock"):
        tdate = date.today().strftime("%d-%m-%Y")
        user_records = {name: {"inTime": r.get("in_time"), "outTime": r.get("out_time")}
                        for name, r in attendance.items()}
        today_entry = {"_date": tdate, "user_records": user_records}

        try:
            if os.path.exists(json_path):
                with open(json_path, "r") as jf:
                    data = json.load(jf)
                if not isinstance(data, dict) or "records" not in data:
                    data = {"records": []}
            else:
                data = {"records": []}
        except Exception:
            data = {"records": []}

        found = False
        for entry in data["records"]:
            if entry.get("_date") == tdate:
                entry["user_records"] = user_records
                found = True
                break
        if not found:
            data["records"].append(today_entry)
        with open(json_path, "w") as jf:
            json.dump(data, jf, indent=2)

def send_to_drupal(subject, event, similarity=1.0):
    payload = {
        "subject": subject,
        "timestamp": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "event": event.upper(),
        "similarity": round(similarity, 3),
    }
    headers = {"x-api-key": DRUPAL_API_KEY, "Content-Type": "application/json"}
    try:
        r = session.post(DRUPAL_CAPTURE_URL, json=payload, headers=headers,
                         verify=VERIFY_SSL, timeout=5)
        if r.ok:
            log_line(f"✅ Drupal: {event} for {subject} → {r.json().get('status')}")
        else:
            log_line(f"⚠️ Drupal rejected {event} for {subject}: {r.status_code}")
    except Exception as e:
        log_line(f"🚨 Failed to send {event} for {subject}: {e}")

def handle_name_enter(name):
    if not name: return
    tdate, tstamp = today_str(), datetime.now().strftime("%H:%M:%S")
    with _att_lock:
        rec = attendance.get(name)
        if not rec or rec.get("date") != tdate:
            attendance[name] = {"date": tdate, "in_time": tstamp, "out_time": None}
            log_line(f"[{tstamp}] 🕒 In Time for {name}")
            send_to_drupal(name, "IN")
        else:
            attendance[name]["out_time"] = tstamp
            log_line(f"[{tstamp}] 🕒 Out Time for {name}")
            send_to_drupal(name, "OUT")
    save_attendance_json()
