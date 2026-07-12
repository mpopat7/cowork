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


_BROWSER_HINTS = ("chromium", "chrome", "firefox", "mozilla", "brave", "edge")


def _activate(win_id: str) -> None:
    # No --sync: it hangs under mutter/GNOME when the WM doesn't confirm activation.
    subprocess.run(["xdotool", "windowraise", win_id], check=False, timeout=5)
    subprocess.run(["xdotool", "windowactivate", win_id], check=False, timeout=5)


def focus(name_substr: str) -> str:
    """Activate the first visible window whose title contains name_substr. Returns its id."""
    ids = subprocess.run(
        ["xdotool", "search", "--onlyvisible", "--name", name_substr],
        capture_output=True, text=True, timeout=5,
    ).stdout.split()
    if not ids:
        raise ValueError(f"no visible window matching {name_substr!r}")
    _activate(ids[0])
    return ids[0]


def focus_browser(hint: str = "") -> str:
    """Activate a browser window. If hint is given, match it; else match any known browser. Returns its id."""
    candidates = [hint] if hint else list(_BROWSER_HINTS)
    for name in candidates:
        for win_id in subprocess.run(
            ["xdotool", "search", "--onlyvisible", "--name", name],
            capture_output=True, text=True, timeout=5,
        ).stdout.split():
            title = _name(win_id).lower()
            if any(b in title for b in _BROWSER_HINTS):
                _activate(win_id)
                return win_id
    raise ValueError("no browser window found (is Chromium/Firefox open?)")
