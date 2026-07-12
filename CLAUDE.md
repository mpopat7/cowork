# Cowork

Local, self-hosted computer-use agent (Claude Cowork / Gemini Live analog) that drives Mercury's own Ubuntu desktop via a screenshot-loop and a vision model, gated behind a confirm-before-click UI. Runs entirely on Mercury — no other machine involved.

## Commands

Run the server:
```bash
cd /home/mercury/dev/projects/personal/cowork
.venv/bin/uvicorn app.main:app --reload --port 8420
```
Open `http://localhost:8420` in a browser on Mercury's own desktop (the agent drives this same display, so open it there, not remotely).

Install/update dependencies:
```bash
.venv/bin/pip install -r requirements.txt
```

## Prerequisites

- `ollama serve` running with `qwen2.5vl:7b` pulled (`ollama pull qwen2.5vl:7b`).
- `xdotool` and `scrot` installed (`sudo apt install xdotool scrot`) — scrot isn't used directly yet (mss handles capture) but is the fallback if mss has issues on this ARM64/X11 setup.
- An X11 session (`$XDG_SESSION_TYPE` = `x11`) — `xdotool` does not work under Wayland.

## Configuration

| Setting | Location | Purpose |
|---|---|---|
| `MODEL` | `app/model.py` | Ollama model used for GUI grounding (default `qwen2.5vl:7b`) |
| `OLLAMA_URL` | `app/model.py` | Ollama chat endpoint (default `http://localhost:11434/api/chat`) |
| history window | `app/model.py::propose_action` | last 5 steps fed back as context (`history[-5:]`) |

## Architecture

- `app/capture.py` — grabs the primary monitor via `mss`, saves a PNG to `screenshots/`, returns the path + base64 + resolution. Does not decide anything.
- `app/model.py` — sends the screenshot + goal + recent history to the local Ollama vision model, parses its response into one action dict. Does not execute or log.
- `app/executor.py` — runs a single action (`click`/`double_click`/`type`/`key`/`scroll`/`done`) via `xdotool`. Trusts the action dict is well-formed; does not validate coordinates against screen bounds.
- `app/logger.py` — appends one JSONL line per step (goal, screenshot path, action, approved, correction) to `logs/examples.jsonl`. This is the training-data feed for the future LoRA fine-tuning step — never deletes or rewrites past entries.
- `app/main.py` — FastAPI app holding one in-memory `SESSION` (single task, no persistence across restarts). Orchestrates capture → model → confirm gate → execute/log → repeat. `/api/start`, `/api/approve`, `/api/reject`, `/api/stop`.
- `app/static/` — single-page UI: goal input, screenshot with a marker on the proposed click point, Approve/Reject/Stop, and a correction box for rejected actions.

## Build order (from the pinned portfolio idea)

1. **Done** — tabbed web UI shell, one prompted task, confirm-before-click gate, approval/correction logger.
2. Use it daily; let `logs/examples.jsonl` accumulate ~150–300 clean examples for a task.
3. "Graduate" that task to a fine-tuned LoRA adapter on the `qwen2.5vl` base, hot-swapped in — not built yet.

The UI currently supports one tab; multi-tab (one adapter per task) is deferred until step 3 is reached, per the original scoping conversation.
