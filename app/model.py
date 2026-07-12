import json
import re

import requests

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5vl:7b"

SYSTEM_PROMPT = """You are a GUI automation agent driving a Linux desktop (screen resolution {width}x{height}).
Given a screenshot and a goal, propose exactly ONE next action as JSON, nothing else.

Action schema (pick one shape):
{{"action": "click", "x": int, "y": int, "reasoning": str}}
{{"action": "double_click", "x": int, "y": int, "reasoning": str}}
{{"action": "type", "text": str, "reasoning": str}}
{{"action": "key", "key": str, "reasoning": str}}  # xdotool key name, e.g. "Return", "ctrl+a"
{{"action": "scroll", "direction": "up"|"down", "reasoning": str}}
{{"action": "done", "reasoning": str}}  # goal is complete

Coordinates are absolute pixels from the top-left of the screenshot. Respond with ONLY the JSON object, no markdown fences."""


def propose_action(goal: str, image_b64: str, width: int, height: int, history: list[dict]) -> dict:
    messages = [{"role": "system", "content": SYSTEM_PROMPT.format(width=width, height=height)}]
    for step in history[-5:]:
        messages.append({"role": "assistant", "content": json.dumps(step["action"])})
        note = "approved and executed" if step["approved"] else f"rejected: {step.get('correction', 'no correction given')}"
        messages.append({"role": "user", "content": f"Previous action was {note}. Screenshot updated. Goal: {goal}"})
    messages.append({"role": "user", "content": f"Goal: {goal}", "images": [image_b64]})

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
