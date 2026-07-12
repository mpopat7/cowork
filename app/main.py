from pathlib import Path
from typing import Optional

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import capture, executor, logger, model

APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent

app = FastAPI(title="Cowork")
app.mount("/screenshots", StaticFiles(directory=ROOT_DIR / "screenshots"), name="screenshots")
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")

SESSION: dict = {"state": "idle", "goal": None, "history": [], "screenshot_url": None, "pending_action": None}


class StartRequest(BaseModel):
    goal: str


class RejectRequest(BaseModel):
    correction: Optional[dict] = None


def _propose_next() -> None:
    path, b64, width, height = capture.grab_screen()
    action = model.propose_action(SESSION["goal"], b64, width, height, SESSION["history"])
    SESSION["screenshot_url"] = f"/screenshots/{path.name}"
    SESSION["pending_action"] = action
    SESSION["state"] = "done" if action.get("action") == "done" else "awaiting_approval"


@app.get("/")
def index():
    return FileResponse(APP_DIR / "static" / "index.html")


@app.get("/api/state")
def get_state():
    return SESSION


@app.post("/api/start")
def start(req: StartRequest):
    SESSION.update(state="idle", goal=req.goal, history=[], screenshot_url=None, pending_action=None)
    _propose_next()
    return SESSION


@app.post("/api/approve")
def approve():
    action = SESSION["pending_action"]
    executor.run_action(action)
    logger.log_example(SESSION["goal"], SESSION["screenshot_url"], action, approved=True)
    SESSION["history"].append({"action": action, "approved": True})
    if action.get("action") == "done":
        SESSION["state"] = "done"
    else:
        _propose_next()
    return SESSION


@app.post("/api/reject")
def reject(req: RejectRequest):
    action = SESSION["pending_action"]
    logger.log_example(SESSION["goal"], SESSION["screenshot_url"], action, approved=False, correction=req.correction)
    SESSION["history"].append({"action": action, "approved": False, "correction": req.correction})
    _propose_next()
    return SESSION


@app.post("/api/stop")
def stop():
    SESSION["state"] = "stopped"
    return SESSION
