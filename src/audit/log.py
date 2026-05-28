"""Append-only JSONL audit log."""
import json
import os
from datetime import datetime, timezone


def append_entry(path: str, entry: dict) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    entry = {**entry, "logged_at": datetime.now(timezone.utc).isoformat()}
    with open(path, "a") as f:
        f.write(json.dumps(entry) + "\n")


def read_audit_log(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]
