from pathlib import Path
import json
from datetime import datetime, timezone

DATA_PATH = Path("/opt/nerkh-rooz/data.json")

def now_iso():
    return datetime.now(timezone.utc).isoformat()

def load_data():
    if DATA_PATH.exists():
        return json.loads(DATA_PATH.read_text(encoding="utf-8"))
    return {"updated_at": None, "prices": {}}

def save_data(payload: dict):
    DATA_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
