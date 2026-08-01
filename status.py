"""
status.py
Lightweight run-status heartbeat for the dashboard. Pipeline stages merge
fields into data/status.json; dashboard.py polls it. Writes go through a
temp file + os.replace so a concurrent read never sees torn JSON.
"""
import json
import os
import time

DATA_DIR = "data"
STATUS_PATH = os.path.join(DATA_DIR, "status.json")
MAX_EVENTS = 80


def _read():
    try:
        with open(STATUS_PATH) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def update(**fields):
    os.makedirs(DATA_DIR, exist_ok=True)
    st = _read()
    st.update(fields)
    st["updated_at"] = time.time()
    tmp = STATUS_PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(st, f)
    os.replace(tmp, STATUS_PATH)


def event(msg):
    st = _read()
    ev = st.get("events", [])
    ev.append({"ts": time.time(), "msg": msg})
    update(events=ev[-MAX_EVENTS:])


def counter(name, inc=1):
    st = _read()
    counters = st.get("counters", {})
    counters[name] = counters.get(name, 0) + inc
    update(counters=counters)
