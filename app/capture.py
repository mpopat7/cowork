import base64
import time
from pathlib import Path

import mss

SCREENSHOT_DIR = Path(__file__).resolve().parent.parent / "screenshots"


def grab_screen() -> tuple[Path, str, int, int]:
    """Capture the primary monitor. Returns (path, base64_png, width, height)."""
    SCREENSHOT_DIR.mkdir(exist_ok=True)
    with mss.mss() as sct:
        monitor = sct.monitors[1]
        shot = sct.grab(monitor)
        path = SCREENSHOT_DIR / f"{int(time.time() * 1000)}.png"
        mss.tools.to_png(shot.rgb, shot.size, output=str(path))
        b64 = base64.b64encode(path.read_bytes()).decode("ascii")
        return path, b64, shot.size[0], shot.size[1]
