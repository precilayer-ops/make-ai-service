"""Windows-safe development hot-reloader for Make AI Service.

Uvicorn's built-in `--reload` terminates its worker on Windows via
`os.kill(pid, signal.CTRL_C_EVENT)`, which broadcasts Ctrl+C across the entire
shared Windows console — crashing `run.js`, `Scripts/start-all.js`, and sibling
dev servers on every file change while often leaving orphaned Python processes
bound to port 4006/4007.

This supervisor runs Uvicorn *without* `--reload` inside an isolated process
group (`CREATE_NEW_PROCESS_GROUP`) on Windows and shuts it down on reload using
`CTRL_BREAK_EVENT` (`SIGBREAK`, handled natively by Uvicorn), with a Win32
kill-on-close Job Object and parent-PID monitor so no orphaned Uvicorn worker
can linger bound to port 4006/4007.
"""

from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import os
import signal
import subprocess
import sys
import threading
from pathlib import Path

from watchfiles import PythonFilter, watch

BASE_DIR = Path(__file__).resolve().parent
WATCH_PATHS = ("api", "core", "services", "schemas", "config.py", "server.py")


class _Win32ProcessSupervisor:
    """Windows helper: kill-on-close Job Object for child Uvicorn + parent-death handle check."""

    def __init__(self, parent_pid: int | None) -> None:
        self._k32 = None
        self._job_handle = None
        self._parent_handle = None
        if sys.platform != "win32":
            return

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._k32 = k32

        class _IO_COUNTERS(ctypes.Structure):
            _fields_ = [
                (name, ctypes.c_uint64)
                for name in (
                    "ReadOperationCount",
                    "WriteOperationCount",
                    "OtherOperationCount",
                    "ReadTransferCount",
                    "WriteTransferCount",
                    "OtherTransferCount",
                )
            ]

        class _JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_int64),
                ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", wintypes.DWORD),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", wintypes.DWORD),
                ("SchedulingClass", wintypes.DWORD),
            ]

        class _JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("BasicLimitInformation", _JOBOBJECT_BASIC_LIMIT_INFORMATION),
                ("IoInfo", _IO_COUNTERS),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t),
            ]

        job = k32.CreateJobObjectW(None, None)
        if job:
            info = _JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
            info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):
                self._job_handle = job
            else:
                k32.CloseHandle(job)

        target_ppid = parent_pid or os.getppid()
        if target_ppid and target_ppid > 0:
            # SYNCHRONIZE = 0x00100000: lets WaitForSingleObject detect exact parent exit safely.
            handle = k32.OpenProcess(0x00100000, False, target_ppid)
            if handle:
                self._parent_handle = handle

    def assign_child(self, proc: subprocess.Popen[bytes]) -> None:
        if self._k32 and self._job_handle and getattr(proc, "_handle", None):
            self._k32.AssignProcessToJobObject(self._job_handle, int(proc._handle))

    def parent_exited(self) -> bool:
        if self._k32 and self._parent_handle:
            return self._k32.WaitForSingleObject(self._parent_handle, 0) == 0
        return False

    def close(self) -> None:
        if self._k32:
            if self._parent_handle:
                self._k32.CloseHandle(self._parent_handle)
                self._parent_handle = None
            if self._job_handle:
                self._k32.CloseHandle(self._job_handle)
                self._job_handle = None


def _spawn_server(
    host: str,
    port: int,
    win_guard: _Win32ProcessSupervisor,
) -> subprocess.Popen[bytes]:
    """Launch Uvicorn without its internal reloader in an isolated process group."""
    cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "server:app",
        "--host",
        host,
        "--port",
        str(port),
        "--timeout-graceful-shutdown",
        "2",
    ]
    kwargs: dict = {"cwd": str(BASE_DIR)}
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    proc = subprocess.Popen(cmd, **kwargs)
    win_guard.assign_child(proc)
    return proc


def _stop_server(proc: subprocess.Popen[bytes] | None, timeout: float = 4.0) -> None:
    """Stop the Uvicorn child process tree without emitting console-wide CTRL_C_EVENT."""
    if proc is None or proc.poll() is not None:
        return

    if sys.platform == "win32":
        try:
            # Targets ONLY the child process group created with CREATE_NEW_PROCESS_GROUP.
            os.kill(proc.pid, signal.CTRL_BREAK_EVENT)
            proc.wait(timeout=timeout)
            return
        except (OSError, subprocess.TimeoutExpired):
            pass

        subprocess.run(
            ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        try:
            proc.wait(timeout=2.0)
        except subprocess.TimeoutExpired:
            pass
    else:
        proc.terminate()
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=2.0)


def _watch_targets() -> list[Path]:
    """Return existing code paths to watch while ignoring uploads, docs, tests, and .venv."""
    return [BASE_DIR / rel for rel in WATCH_PATHS if (BASE_DIR / rel).exists()]


def run_reloader(host: str, port: int, parent_pid: int | None = None) -> int:
    """Run Uvicorn under a Windows-safe WatchFiles supervisor loop."""
    targets = _watch_targets()
    print(
        f"[make-ai-service] WatchFiles supervisor active on: "
        f"{[str(p.relative_to(BASE_DIR)) for p in targets]}",
        flush=True,
    )

    stop_event = threading.Event()

    def _request_stop(_signum: int, _frame: object) -> None:
        stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(sig, _request_stop)
        except (ValueError, OSError):
            pass

    ignore_dirs = [str(BASE_DIR / d) for d in ("uploads", ".venv", "docs", "tests", "__pycache__")]
    watch_filter = PythonFilter(ignore_paths=ignore_dirs)
    win_guard = _Win32ProcessSupervisor(parent_pid)

    proc: subprocess.Popen[bytes] | None = _spawn_server(host, port, win_guard)
    try:
        for changes in watch(
            *targets,
            watch_filter=watch_filter,
            debounce=500,
            step=50,
            rust_timeout=1000,
            yield_on_timeout=True,
            stop_event=stop_event,
            raise_interrupt=False,
            ignore_permission_denied=True,
        ):
            if stop_event.is_set() or win_guard.parent_exited():
                break

            if not changes:
                if proc is not None and proc.poll() is not None:
                    code = proc.returncode
                    proc = None
                    print(
                        f"[make-ai-service] Server stopped (exit code {code}). "
                        "Waiting for next file save to restart...",
                        flush=True,
                    )
                continue

            changed_names = ", ".join(
                sorted(
                    {
                        str(Path(path).resolve().relative_to(BASE_DIR))
                        if Path(path).resolve().is_relative_to(BASE_DIR)
                        else path
                        for _change, path in changes
                    }
                )
            )
            print(f"[make-ai-service] Detected changes in {changed_names}. Reloading...", flush=True)
            _stop_server(proc)
            if stop_event.is_set() or win_guard.parent_exited():
                break
            proc = _spawn_server(host, port, win_guard)
    except KeyboardInterrupt:
        pass
    finally:
        stop_event.set()
        _stop_server(proc)
        win_guard.close()

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Windows-safe dev hot-reloader for Make AI Service")
    parser.add_argument("--host", default=os.getenv("HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=int(os.getenv("PORT", "4006")))
    raw_ppid = os.getenv("AI_PARENT_PID", "").strip()
    parent_pid = int(raw_ppid) if raw_ppid.isdigit() else None
    args = parser.parse_args()
    return run_reloader(args.host, args.port, parent_pid=parent_pid)


if __name__ == "__main__":
    raise SystemExit(main())
