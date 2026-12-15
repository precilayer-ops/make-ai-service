const { spawn, execFileSync } = require("child_process");
const path = require("path");
const fs = require("fs");
const os = require("os");

const isWin = os.platform() === "win32";
const venvPythonWin = path.join(__dirname, ".venv", "Scripts", "python.exe");
const venvPythonNix = path.join(__dirname, ".venv", "bin", "python");

let pythonBin = isWin ? "python" : "python3";
if (isWin && fs.existsSync(venvPythonWin)) {
  pythonBin = venvPythonWin;
} else if (!isWin && fs.existsSync(venvPythonNix)) {
  pythonBin = venvPythonNix;
}

const instanceArg = (process.argv[2] || "pipl").toLowerCase();
const isNdcs = instanceArg.includes("ndcs");
const instanceName = isNdcs ? "NDCS" : "PIPL";
const port = isNdcs ? 4007 : 4006;

console.log(`[make-ai-service] Launching AI service for instance ${instanceName} on port ${port}...`);
console.log(`[make-ai-service] Using Python: ${pythonBin}`);

const env = {
  ...process.env,
  NODE_ENV: process.env.NODE_ENV || "development",
  INSTANCE: instanceName,
  PORT: String(port),
  PYTHONUNBUFFERED: "1",
  AI_PARENT_PID: String(process.pid),
};

// Use our Windows-safe WatchFiles supervisor instead of `uvicorn --reload`,
// which emits console-wide CTRL_C_EVENT on Windows and crashes sibling dev servers.
const args = [
  path.join(__dirname, "dev_reloader.py"),
  "--host", "0.0.0.0",
  "--port", String(port),
];

const child = spawn(pythonBin, args, {
  cwd: __dirname,
  env,
  stdio: "inherit",
  shell: false,
});

let shuttingDown = false;
function cleanupChild(signalName) {
  if (shuttingDown || child.exitCode !== null) return;
  shuttingDown = true;

  if (!isWin) {
    try {
      child.kill(signalName || "SIGTERM");
    } catch (_e) {}
    return;
  }

  // Allow dev_reloader.py to handle console SIGINT and gracefully stop its child Uvicorn group;
  // force-kill the tree only if it fails to exit within the grace window or on SIGTERM.
  const delayMs = signalName === "SIGTERM" ? 1500 : 5000;
  const timer = setTimeout(() => {
    if (child.exitCode === null && child.pid) {
      try {
        execFileSync("taskkill", ["/PID", String(child.pid), "/T", "/F"], { stdio: "ignore" });
      } catch (_e) {}
    }
  }, delayMs);
  timer.unref();
}

process.on("SIGINT", () => cleanupChild("SIGINT"));
process.on("SIGTERM", () => cleanupChild("SIGTERM"));

child.on("close", (code) => {
  console.log(`[make-ai-service] Process exited with code ${code}`);
  process.exit(code ?? 0);
});

child.on("error", (err) => {
  console.error(`[make-ai-service] Failed to start process: ${err.message}`);
  process.exit(1);
});
