"""Small local handoff. Never infer intent from render times or dialogue."""
import argparse
from collections import Counter
from datetime import datetime
import fcntl
import json
import os
import layout
from pathlib import Path
import sqlite3
import subprocess
import tempfile

from checkpoint import digest
from contracts_v1 import Job

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "02_frontend_remotion/output"
STATE = ROOT / "CURRENT_STATE.json"
INBOX = ROOT / "04_kiem_soat_tai_nguyen_va_xay_dung_hinh_anh/inbox"


def read(path):
    return json.loads(path.read_bytes())


def save(data):
    with tempfile.NamedTemporaryFile(dir=ROOT, prefix=".handoff-", delete=False) as f:
        f.write((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())
    os.replace(f.name, STATE)


def source(name):
    path = layout.input_path(name).resolve(strict=True)
    return str(path.relative_to(ROOT)), Job.model_validate_json(path.read_bytes())


def scan(out):
    counts = Counter()
    alerts = []
    for file in sorted(out.rglob("state.json")):
        try:
            status = read(file)["status"]
            if not isinstance(status, str):
                raise ValueError
        except (OSError, ValueError, KeyError, TypeError):
            status = "unreadable"
        counts[status] += 1
        if status not in ("done", "prepared", "restored"):
            alerts.append((file.parent.name, status))
    return dict(counts), alerts


def queue(out):
    db = out / ".queue/queue.sqlite"
    if not db.exists():
        return {}
    conn = sqlite3.connect(db.as_uri() + "?mode=ro", uri=True, timeout=2)
    try:
        return dict(conn.execute("SELECT stage,count(*) FROM jobs GROUP BY stage"))
    finally:
        conn.close()


def busy(out):
    lock = out / ".pipeline.lock"
    if not lock.exists():
        return False
    with lock.open() as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
    return False


def assets(job):
    names = {s.image for s in job.scenes if s.image}
    for scene in job.scenes:
        if scene.direction:
            names.update(layer.image for layer in scene.direction.layers)
    return sorted(n for n in names if not layout.original(n, INBOX).is_file())


def report(pin, deep=False):
    counts, alerts = scan(OUT)
    locked = busy(OUT)
    print("Video", counts, "· Queue", queue(OUT), "· Khóa", "bận" if locked else "rảnh")
    if alerts:
        print("Cần kiểm tra", len(alerts), alerts[:5])
    git = subprocess.check_output(["git", "status", "--short"], text=True).splitlines()
    print("Git", len(git), "thay đổi", *git[:5], sep=" | ")
    if not pin:
        print("Chưa chọn công việc. Xem PROJECT_MAP.md")
        return
    print("Bàn giao", pin["time"], pin["note"])
    if pin.get("series"):
        folder = ROOT / pin["series"]
        info = read(folder / "series.json")
        print(pin["series"], "·", info["model"], "·", len(list((folder / "jobs").glob("*.json"))),
              "job chương /", info["chapters"], "dự kiến")
    if not pin.get("job"):
        return
    path, job = source(pin["job"])
    if job.id != pin["id"]:
        raise ValueError("ID nguồn đã đổi, kiểm tra lại trước khi tiếp tục")
    folder = layout.output(job.id)
    state = read(folder / "state.json") if (folder / "state.json").exists() else {}
    version = state.get("active_version")
    print(job.id, state.get("status", "new"), state.get("current"), version, path)
    print("Log", folder.relative_to(ROOT) / (state.get("log") or "logs"))
    if state.get("error"):
        print("Lỗi", str(state["error"])[:240])
    missing = assets(job)
    print(len(job.scenes), "cảnh · thiếu", len(missing), "tệp ảnh khai báo", *missing[:4])
    if (folder / "job.json").exists() and source(folder / "job.json")[1] != job:
        print("Chú ý: đầu vào đã khác lần chạy gần nhất")
    if version:
        movie = folder / "final.mp4"
        current = read(folder / "current.json")
        if current["version"] != version or not movie.is_file():
            raise ValueError("Bản phát thiếu hoặc sai phiên bản")
        print(movie.relative_to(ROOT))
        if deep:
            if digest(movie) != current["sha256"]:
                raise ValueError("Sai SHA-256 của MP4")
            print("SHA-256 MP4 OK")
    if deep and missing:
        raise ValueError("Thiếu ảnh")


def run(action, pin):
    path, job = source(pin["job"])
    if job.id != pin["id"] or Path(path).is_relative_to(OUT.relative_to(ROOT)):
        raise ValueError("Kiểm tra ID và chọn job nguồn bên ngoài output")
    if action == "review":
        cmd = ["01_backend_tts/.venv/bin/python", "CONG_CU/16_quality/review.py", path]
    else:
        if busy(OUT) or assets(job):
            raise ValueError("Pipeline bận hoặc thiếu ảnh. Chạy ./local.sh")
        cmd = ["./produce.sh", path]
        if action == "prepare":
            cmd.append("--prepare-only")
        elif (layout.output(job.id)).exists():
            subprocess.run(["./versions.sh", job.id], check=True)
    logs = ROOT / ".handoff"
    logs.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=logs, prefix=job.id+"-"+action+"-", delete=False) as log:
        print("Log", log.name, flush=True)
        result = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        print(Path(log.name).read_text(errors="replace")[-700:])
        raise SystemExit(result.returncode)
    if action == "review":
        data = read(Path(log.name))
        print(data["version"], data["duration"], "giây ·", len(data["voices"]), "đoạn giọng đạt")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", nargs="?", default="status",
                        choices=["status","check","pin","prepare","render","review"])
    parser.add_argument("--job")
    parser.add_argument("--series")
    parser.add_argument("--note")
    a = parser.parse_args()
    if a.action == "pin":
        if not a.note or len(a.note)>400 or not (a.job or a.series):
            parser.error("Cần --note tối đa 400 ký tự và --series hoặc --job")
        pin = dict(time=datetime.now().isoformat(timespec="seconds"), note=a.note)
        if a.series:
            folder = layout.series_path(a.series)
            if folder.parent != layout.SERIES or not (folder/"series.json").is_file():
                parser.error("Sai thư mục bộ truyện")
            pin["series"] = str(folder.relative_to(ROOT))
        if a.job:
            path, job = source(a.job)
            pin.update(job=path, id=job.id)
        save(pin)
    else:
        if a.job or a.series or a.note:
            parser.error("Chỉ dùng tham số khi pin")
        pin = read(STATE) if STATE.exists() else {}
        if a.action in ("prepare","render","review"):
            if not pin.get("job"):
                parser.error("Chưa chọn job")
            run(a.action, pin)
    report(pin, a.action == "check")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sqlite3.Error, KeyError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)[:400])
