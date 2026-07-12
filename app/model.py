import json
import re

import requests

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5vl:7b"

SYSTEM_PROMPT = """You are a GUI automation agent driving a Linux desktop (screen resolution {width}x{height}).
Given a screenshot and a goal, propose exactly ONE next action as JSON, nothing else.

Action schema (pick one shape):
{{"action": "open_url", "url": str, "browser": str, "reasoning": str}}  # open a URL in a NEW browser tab (handles focusing the browser, new tab, and navigation for you). "browser" is optional (e.g. "chromium").
{{"action": "focus_window", "name": str, "reasoning": str}}  # bring a window to the front by a substring of its title
{{"action": "click", "x": int, "y": int, "reasoning": str}}
{{"action": "double_click", "x": int, "y": int, "reasoning": str}}
{{"action": "type", "text": str, "reasoning": str}}
{{"action": "key", "key": str, "reasoning": str}}  # xdotool key name, e.g. "Return", "ctrl+a"
{{"action": "scroll", "direction": "up"|"down", "reasoning": str}}
{{"action": "done", "reasoning": str}}  # goal is complete

Coordinates are absolute pixels from the top-left of the screenshot.

Rules:
- If the goal is to open / go to / visit a website or URL (e.g. "open youtube", "go to a new youtube tab"), use ONE "open_url" action with the full URL. Do NOT try to do this with separate type/key steps — "open_url" already focuses the browser, opens a new tab, and navigates. After it runs, the goal is usually complete, so follow with "done".
- Keyboard input goes to the ACTIVE window. If the goal targets a specific app and that app is not the active window listed below, your FIRST action must be "focus_window" to bring it forward. Never "type" or send a shortcut into the wrong window.
- "type" sends keystrokes to whatever currently has keyboard focus. Before typing into a field, first "click" it (or focus its address bar) in an earlier step — never type into an unfocused field.
- After typing text into a field, you usually need a follow-up "key" "Return" to submit it — typing alone does not navigate.
- If a warning below says you are looping, the actions you tried are NOT working. Do not repeat them. Change approach: focus the right window first, click the target before typing, or use a different shortcut.

Respond with ONLY the JSON object, no markdown fences."""

STUCK_WARNING = (
    "WARNING: you appear to be looping — the same action(s) keep repeating and the goal is not being reached. "
    "The current approach is NOT working (likely the keystrokes are going to the wrong window, or the field is not focused). "
    "Do something DIFFERENT: use \"focus_window\" to bring the correct app forward first, or click the exact target before typing. "
    "Do not propose the same action again."
)


def _same_action(a: dict, b: dict) -> bool:
    strip = lambda d: {k: v for k, v in d.items() if k != "reasoning"}
    return strip(a) == strip(b)


def is_looping(history: list[dict], window: int = 4, threshold: int = 2) -> bool:
    """True if any action recurs >= threshold times within the last `window` steps.

    Catches both back-to-back repeats and short cycles like type->enter->type->enter.
    """
    recent = [s["action"] for s in history[-window:]]
    for i, action in enumerate(recent):
        if sum(1 for other in recent[i:] if _same_action(action, other)) >= threshold:
            return True
    return False


def propose_action(goal: str, image_b64: str, width: int, height: int, history: list[dict],
                   window_titles: list[str], active_title: str) -> dict:
    messages = [{"role": "system", "content": SYSTEM_PROMPT.format(width=width, height=height)}]
    for step in history[-5:]:
        messages.append({"role": "assistant", "content": json.dumps(step["action"])})
        note = "approved and executed" if step["approved"] else f"rejected: {step.get('correction', 'no correction given')}"
        messages.append({"role": "user", "content": f"Previous action was {note}. Screenshot updated. Goal: {goal}"})

    if is_looping(history):
        messages.append({"role": "user", "content": STUCK_WARNING})

    window_list = "; ".join(window_titles) if window_titles else "(none detected)"
    context = (
        f"Open windows: {window_list}. Active (keyboard-focused) window: {active_title or 'unknown'}.\n"
        f"Goal: {goal}"
    )
    messages.append({"role": "user", "content": context, "images": [image_b64]})

    resp = requests.post(
        OLLAMA_URL,
        json={"model": MODEL, "messages": messages, "stream": False, "options": {"temperature": 0}},
        timeout=120,
    )
    resp.raise_for_status()
    content = resp.json()["message"]["content"]
    return _parse_action(content)


def _parse_action(content: str) -> dict:
    match = re.search(r"\{.*\}", content, re.DOTALL)
    if not match:
        raise ValueError(f"model did not return JSON: {content!r}")
    return json.loads(match.group(0))
