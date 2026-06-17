import json
import os
from datetime import datetime
from typing import Any, Dict, List

STORE_FILE = "app/data/requests.json"


def _ensure_store():
    os.makedirs("app/data", exist_ok=True)
    if not os.path.exists(STORE_FILE):
        with open(STORE_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)


def read_requests() -> List[Dict[str, Any]]:
    _ensure_store()
    with open(STORE_FILE, "r", encoding="utf-8") as f:
      return json.load(f)


def write_requests(items: List[Dict[str, Any]]) -> None:
    _ensure_store()
    with open(STORE_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2)


def create_request_record(data: Dict[str, Any]) -> Dict[str, Any]:
    current = read_requests()
    request_number = len(current) + 1001

    record = {
        "request_id": f"REQ-{request_number}",
        **data,
        "created_at": datetime.utcnow().isoformat() + "Z"
    }

    current.insert(0, record)
    write_requests(current)
    return record


def get_request(request_id: str) -> Dict[str, Any] | None:
    current = read_requests()
    for item in current:
        if item["request_id"] == request_id:
            return item
    return None


def update_request(request_id: str, patch: Dict[str, Any]) -> Dict[str, Any]:
    current = read_requests()
    updated = None
    for idx, item in enumerate(current):
        if item["request_id"] == request_id:
            current[idx] = {**item, **patch}
            updated = current[idx]
            break

    if updated is None:
        raise ValueError(f"Request not found: {request_id}")

    write_requests(current)
    return updated