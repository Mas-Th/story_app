#!/usr/bin/env python3
"""Start all enabled YouTube project servers and stream their logs together."""

from __future__ import annotations

import fcntl
import json
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "servers.json"
LOG_DIR = ROOT / "logs"


def node_path_environment() -> dict[str, str]:
    env = os.environ.copy()
    node_bins = sorted(Path.home().glob(".nvm/versions/node/*/bin"), reverse=True)
    existing = env.get("PATH", "")
    env["PATH"] = os.pathsep.join([*(str(path) for path in node_bins), existing])
    return env


def read_server_config() -> list[dict[str, Any]]:
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Không đọc được {CONFIG_PATH.name}: {exc}") from exc

    servers = data.get("servers")
    if not isinstance(servers, list):
        raise SystemExit("servers.json cần có danh sách 'servers'.")

    enabled: list[dict[str, Any]] = []
    names: set[str] = set()
    for item in servers:
        if not isinstance(item, dict):
            raise SystemExit("Mỗi server trong servers.json phải là một object.")
        if not item.get("enabled", True):
            continue

        name, cwd, command = item.get("name"), item.get("cwd"), item.get("command")
        if not isinstance(name, str) or not name or name in names:
            raise SystemExit(f"Tên server bị thiếu hoặc trùng: {name!r}")
        if not isinstance(cwd, str) or not isinstance(command, list) or not command:
            raise SystemExit(f"Server {name}: cần có 'cwd' và mảng 'command'.")
        if not all(isinstance(part, str) and part for part in command):
            raise SystemExit(f"Server {name}: mọi phần tử trong 'command' phải là chuỗi.")

        working_dir = (ROOT / cwd).resolve()
        if not working_dir.is_relative_to(ROOT) or not working_dir.is_dir():
            raise SystemExit(f"Thư mục không hợp lệ cho server {name}: {cwd}")

        names.add(name)
        enabled.append({**item, "working_dir": working_dir})

    if not enabled:
        raise SystemExit("Không có server nào được bật trong servers.json.")
    return enabled


def pump_logs(name: str, process: subprocess.Popen[str], log_file: Any) -> None:
    assert process.stdout is not None
    try:
        for line in process.stdout:
            log_file.write(line)
            log_file.flush()
            print(f"[{name}] {line}", end="", flush=True)
    finally:
        log_file.close()


def stop_servers(processes: list[tuple[str, subprocess.Popen[str]]]) -> None:
    for _name, process in processes:
        if process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass

    deadline = time.monotonic() + 8
    while time.monotonic() < deadline and any(p.poll() is None for _, p in processes):
        time.sleep(0.1)

    for _name, process in processes:
        if process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

    for _name, process in processes:
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            pass


def main() -> int:
    servers = read_server_config()
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    with (LOG_DIR / ".launcher.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("Dự án đã có phiên chạy. Không mở thêm máy chủ.")
            print("Xem nhật ký trong logs/. Nếu chạy nền, dùng systemctl --user status youtube-local")
            return 0
        return run_servers(servers)


def run_servers(servers: list[dict[str, Any]]) -> int:
    env = node_path_environment()
    processes: list[tuple[str, subprocess.Popen[str]]] = []
    log_threads: list[threading.Thread] = []
    log_files: list[Any] = []

    try:
        for server in servers:
            name = server["name"]
            log_path = LOG_DIR / f"{name}.log"
            log_file = log_path.open("a", encoding="utf-8")
            log_files.append(log_file)
            try:
                process = subprocess.Popen(
                    server["command"],
                    cwd=server["working_dir"],
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                    start_new_session=True,
                )
            except OSError as exc:
                log_file.close()
                raise RuntimeError(f"Không khởi động được {name}: {exc}") from exc

            processes.append((name, process))
            thread = threading.Thread(
                target=pump_logs,
                args=(name, process, log_file),
                daemon=True,
            )
            thread.start()
            log_threads.append(thread)
            print(f"Đã khởi động {name} (PID {process.pid}); log: logs/{name}.log")

        print("Đã gửi lệnh khởi động. Nhấn Ctrl+C để dừng cả nhóm.", flush=True)
        running = dict(processes)
        failed = False
        while running:
            for name, process in list(running.items()):
                code = process.poll()
                if code is not None:
                    print(f"Server {name} đã dừng (mã {code}).", flush=True)
                    failed |= code != 0
                    del running[name]
            time.sleep(0.25)
        return int(failed)
    except KeyboardInterrupt:
        print("\nĐang dừng các server...", flush=True)
        return 0
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    finally:
        stop_servers(processes)
        for thread in log_threads:
            thread.join(timeout=2)
        for log_file in log_files:
            if not log_file.closed:
                log_file.close()
        print("Đã dừng nhóm server.", flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
