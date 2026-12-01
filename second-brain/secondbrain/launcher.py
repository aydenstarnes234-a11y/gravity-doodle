"""`python -m secondbrain open` / `stop` - what the `ayden` command runs.

open: if the app isn't running, (re)build the React dashboard when needed, start the server in
the background, wait until it answers, then open the dashboard in your browser.
stop: stop the background server.
"""
from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # .../second-brain
WEB = ROOT / "web"
STATE = Path(os.environ.get("SECOND_BRAIN_HOME") or Path.home() / ".second-brain")
PID_FILE = STATE / "server.pid"
LOG_FILE = STATE / "server.log"


def port() -> int:
    return int(os.environ.get("PORT", "5000"))


def is_running(p: int | None = None, timeout: float = 0.5) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{p or port()}/api/session", timeout=timeout) as r:
            return r.status == 200
    except OSError:
        return False


def needs_build(web: Path = WEB) -> bool:
    """True if the React app was never built or a source file changed since the last build."""
    built = web / "dist" / "index.html"
    if not built.exists():
        return True
    newest = max((f.stat().st_mtime for f in (web / "src").rglob("*") if f.is_file()), default=0)
    for name in ("index.html", "package.json", "vite.config.ts"):
        if (web / name).exists():
            newest = max(newest, (web / name).stat().st_mtime)
    return newest > built.stat().st_mtime


def build(web: Path = WEB) -> bool:
    npm = shutil.which("npm")
    if not npm:
        print("Node.js/npm not found - install Node.js 20+ to build the React dashboard (using the classic pages for now).")
        return False
    if not (web / "node_modules").exists():
        print("Installing dashboard packages (first run only)...")
        if subprocess.run([npm, "install"], cwd=web).returncode:
            return False
    print("Building the dashboard...")
    return subprocess.run([npm, "run", "build"], cwd=web).returncode == 0


def start_server() -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    log = open(LOG_FILE, "ab")
    kwargs: dict = {"cwd": ROOT, "stdout": log, "stderr": log, "stdin": subprocess.DEVNULL}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True  # keeps running after the terminal closes
    proc = subprocess.Popen([sys.executable, "-m", "secondbrain"], **kwargs)
    PID_FILE.write_text(str(proc.pid))


def open_dashboard(wait_seconds: float = 20.0) -> int:
    p = port()
    if not is_running(p):
        if needs_build() and not build():
            print("Dashboard build failed - see the messages above.")
        print(f"Starting Second Brain on port {p} (log: {LOG_FILE})...")
        start_server()
        deadline = time.time() + wait_seconds
        while not is_running(p):
            if time.time() > deadline:
                print(f"The server didn't start. Check {LOG_FILE}")
                return 1
            time.sleep(0.3)
    url = f"http://127.0.0.1:{p}/"
    print(f"Opening {url}")
    webbrowser.open(url)
    return 0


def stop() -> int:
    if not PID_FILE.exists():
        print("Second Brain isn't running in the background.")
        return 0
    pid = int(PID_FILE.read_text().strip() or 0)
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
        else:
            os.kill(pid, signal.SIGTERM)
        print("Stopped Second Brain.")
    except ProcessLookupError:
        print("Second Brain wasn't running.")
    PID_FILE.unlink(missing_ok=True)
    return 0
