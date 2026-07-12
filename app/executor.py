import subprocess


def run_action(action: dict) -> None:
    kind = action.get("action")
    if kind == "click":
        subprocess.run(["xdotool", "mousemove", str(action["x"]), str(action["y"])], check=True)
        subprocess.run(["xdotool", "click", "1"], check=True)
    elif kind == "double_click":
        subprocess.run(["xdotool", "mousemove", str(action["x"]), str(action["y"])], check=True)
        subprocess.run(["xdotool", "click", "--repeat", "2", "1"], check=True)
    elif kind == "type":
        subprocess.run(["xdotool", "type", "--", action["text"]], check=True)
    elif kind == "key":
        subprocess.run(["xdotool", "key", action["key"]], check=True)
    elif kind == "scroll":
        button = "4" if action.get("direction", "up") == "up" else "5"
        subprocess.run(["xdotool", "click", button], check=True)
    elif kind == "done":
        return
    else:
        raise ValueError(f"unknown action: {kind}")
