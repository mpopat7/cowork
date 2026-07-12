import subprocess

from . import windows

# Model-friendly names -> xdotool keysyms.
_KEY_ALIASES = {
    "enter": "Return",
    "return": "Return",
    "esc": "Escape",
    "escape": "Escape",
    "tab": "Tab",
    "space": "space",
    "backspace": "BackSpace",
    "delete": "Delete",
    "del": "Delete",
    "up": "Up", "down": "Down", "left": "Left", "right": "Right",
    "pageup": "Prior", "pagedown": "Next",
    "home": "Home", "end": "End",
}


def _normalize_key(key: str) -> str:
    parts = key.split("+")
    out = []
    for p in parts:
        low = p.strip().lower()
        out.append(_KEY_ALIASES.get(low, p.strip()))
    return "+".join(out)


def run_action(action: dict) -> None:
    kind = action.get("action")
    if kind == "focus_window":
        windows.focus(action["name"])
    elif kind == "click":
        subprocess.run(["xdotool", "mousemove", str(action["x"]), str(action["y"])], check=True)
        subprocess.run(["xdotool", "click", "1"], check=True)
    elif kind == "double_click":
        subprocess.run(["xdotool", "mousemove", str(action["x"]), str(action["y"])], check=True)
        subprocess.run(["xdotool", "click", "--repeat", "2", "1"], check=True)
    elif kind == "type":
        subprocess.run(["xdotool", "type", "--", action["text"]], check=True)
    elif kind == "key":
        subprocess.run(["xdotool", "key", _normalize_key(action["key"])], check=True)
    elif kind == "scroll":
        button = "4" if action.get("direction", "up") == "up" else "5"
        subprocess.run(["xdotool", "click", button], check=True)
    elif kind == "done":
        return
    else:
        raise ValueError(f"unknown action: {kind}")
