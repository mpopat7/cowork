import json
import time
from pathlib import Path

LOG_PATH = Path(__file__).resolve().parent.parent / "logs" / "examples.jsonl"


def log_example(goal: str, screenshot_path: str, action: dict, approved: bool, correction: dict | None = None) -> None:
    LOG_PATH.parent.mkdir(exist_ok=True)
    entry = {
        "timestamp": time.time(),
        "goal": goal,
        "screenshot": screenshot_path,
        "action": action,
        "approved": approved,
        "correction": correction,
    }
    with LOG_PATH.open("a") as f:
        f.write(json.dumps(entry) + "\n")
