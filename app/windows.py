import subprocess

# WM chrome / desktop shell windows that are never user task targets.
_IGNORE = ("mutter guard window", "Desktop Icons", "gnome-shell", "Recent")


def _name(win_id: str) -> str:
    try:
        return subprocess.run(
            ["xdotool", "getwindowname", win_id],
            capture_output=True, text=True, timeout=5,
        ).stdout.strip()
    except subprocess.SubprocessError:
        return ""


def list_windows() -> list[str]:
    """Titles of visible application windows, most-recently-active-ish first."""
    try:
        ids = subprocess.run(
            ["xdotool", "search", "--onlyvisible", "--name", ".*"],
            capture_output=True, text=True, timeout=5,
        ).stdout.split()
    except subprocess.SubprocessError:
        return []
    titles = []
    for win_id in ids:
        name = _name(win_id)
        if name and not any(skip in name for skip in _IGNORE) and name not in titles:
            titles.append(name)
    return titles


def active_window() -> str:
    try:
        win_id = subprocess.run(
            ["xdotool", "getactivewindow"],
            capture_output=True, text=True, timeout=5,
        ).stdout.strip()
        return _name(win_id)
    except subprocess.SubprocessError:
        return ""


def focus(name_substr: str) -> None:
    """Activate the first visible window whose title contains name_substr."""
    ids = subprocess.run(
        ["xdotool", "search", "--onlyvisible", "--name", name_substr],
        capture_output=True, text=True, timeout=5,
    ).stdout.split()
    if not ids:
        raise ValueError(f"no visible window matching {name_substr!r}")
    subprocess.run(["xdotool", "windowactivate", "--sync", ids[0]], check=True, timeout=5)
