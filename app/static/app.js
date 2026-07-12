const goalInput = document.getElementById("goal-input");
const startBtn = document.getElementById("start-btn");
const stopBtn = document.getElementById("stop-btn");
const runPanel = document.getElementById("run-panel");
const screenshot = document.getElementById("screenshot");
const clickMarker = document.getElementById("click-marker");
const status = document.getElementById("status");
const actionJson = document.getElementById("action-json");
const approveBtn = document.getElementById("approve-btn");
const rejectBtn = document.getElementById("reject-btn");
const correctionInput = document.getElementById("correction-input");
const stuckWarning = document.getElementById("stuck-warning");
const errorMsg = document.getElementById("error-msg");

async function post(path, body) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  return res.json();
}

function render(state) {
  if (state.screenshot_url) {
    screenshot.src = state.screenshot_url + "?t=" + Date.now();
  }
  const action = state.pending_action || {};
  actionJson.textContent = JSON.stringify(action, null, 2);

  if (action.action === "click" || action.action === "double_click") {
    screenshot.onload = () => {
      const rect = screenshot.getBoundingClientRect();
      const scaleX = rect.width / screenshot.naturalWidth;
      const scaleY = rect.height / screenshot.naturalHeight;
      clickMarker.style.left = action.x * scaleX + "px";
      clickMarker.style.top = action.y * scaleY + "px";
      clickMarker.hidden = false;
    };
  } else {
    clickMarker.hidden = true;
  }

  const busy = state.state === "done" || state.state === "stopped";
  approveBtn.disabled = busy;
  rejectBtn.disabled = busy;
  stopBtn.disabled = busy;
  status.textContent = `state: ${state.state} | goal: ${state.goal ?? ""}`;
  stuckWarning.hidden = !state.stuck;
  errorMsg.hidden = !state.error;
  if (state.error) errorMsg.textContent = "⚠ " + state.error;
}

startBtn.addEventListener("click", async () => {
  const goal = goalInput.value.trim();
  if (!goal) return;
  runPanel.hidden = false;
  stopBtn.disabled = false;
  status.textContent = "thinking...";
  const state = await post("/api/start", { goal });
  render(state);
});

approveBtn.addEventListener("click", async () => {
  status.textContent = "executing...";
  const state = await post("/api/approve");
  render(state);
});

rejectBtn.addEventListener("click", async () => {
  correctionInput.hidden = !correctionInput.hidden;
  if (correctionInput.hidden) return;
  correctionInput.focus();
});

correctionInput.addEventListener("keydown", async (e) => {
  if (e.key !== "Enter" || e.shiftKey) return;
  e.preventDefault();
  let correction = null;
  const raw = correctionInput.value.trim();
  if (raw) {
    try {
      correction = JSON.parse(raw);
    } catch {
      alert("Correction must be valid JSON or left blank");
      return;
    }
  }
  correctionInput.hidden = true;
  correctionInput.value = "";
  status.textContent = "thinking...";
  const state = await post("/api/reject", { correction });
  render(state);
});

stopBtn.addEventListener("click", async () => {
  const state = await post("/api/stop");
  render(state);
});
