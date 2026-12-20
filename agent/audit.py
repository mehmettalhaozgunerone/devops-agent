import json
import os
import re
import time

LOG_DIR = os.path.join(os.path.dirname(__file__), "logs")
LOG_FILE = os.path.join(LOG_DIR, "audit.jsonl")

# Sırları loglamamak için: KEY=deger, password=..., token=... gibi seyleri gizle
SECRET_PATTERN = re.compile(r"(?i)(password|passwd|secret|token|api_key|apikey)(\s*[=:]\s*)(\S+)")


def mask_secrets(text):
    return SECRET_PATTERN.sub(r"\1\2***", str(text))


def log_event(event, **data):
    os.makedirs(LOG_DIR, exist_ok=True)
    record = {
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "event": event,
    }
    for key, value in data.items():
        record[key] = mask_secrets(value) if isinstance(value, str) else value
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    log_event("test", message="merhaba", detail="password=12345")
    print("Yazildi:", LOG_FILE)