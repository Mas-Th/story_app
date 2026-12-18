"""Local, durable queue. n8n drives the same stage transitions as the CLI."""

import argparse
import fcntl
import json
import os
import signal
import sqlite3
import subprocess
import sys
import time
import uuid
from contextlib import ExitStack
from pathlib import Path

from checkpoint import write
from contracts_v1 import Job
from intake import read_job
from speech import local_service
from video import FRONT

ROOT = FRONT.parent
OUT = FRONT / "output"
DATA = OUT / ".queue"
STAGES = ("script", "brief", "images", "voice", "cache", "render", "review")
WORKER = Path(__file__).with_name("worker.py")


def open_db():
    DATA.mkdir(exist_ok=True, parents=True)
    db = sqlite3.connect(DATA / "queue.sqlite", timeout=10)
    db.row_factory = sqlite3.Row
    db.executescript("""
    PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS jobs(
      seq INTEGER PRIMARY KEY, name TEXT NOT NULL, payload TEXT NOT NULL,
      batch TEXT, stage TEXT NOT NULL, result TEXT, error TEXT,
      updated TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE UNIQUE INDEX IF NOT EXISTS live_job ON jobs(name)
      WHERE stage NOT IN ('done','failed');
    CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,stage TEXT NOT NULL);
    """)
    return db


def enqueue(db, path):
    job = read_job(path)
    payload = job.model_dump_json()
    old = db.execute(
        "SELECT payload FROM jobs WHERE name=? AND stage NOT IN ('done','failed')",
        (job.id,),
    ).fetchone()
    if old:
        if old[0] != payload:
            raise ValueError(f"{job.id} đã có nội dung khác đang chờ")
        return False
    db.execute(
        "INSERT INTO jobs(name,payload,stage) VALUES(?,?,'queued')", (job.id, payload)
    )
    return True


def begin(db, default=False):
    token = uuid.uuid4().hex
    with db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM jobs WHERE stage='queued'").fetchone():
            if not default:
                raise ValueError("Hàng đợi trống")
            selected = json.loads((ROOT / "03_n8n/active-job.json").read_text())
            path = (ROOT / selected["job"]).resolve(strict=True)
            if not path.is_relative_to(ROOT) or not enqueue(db, path):
                raise ValueError("Job đang chạy hoặc đường dẫn không hợp lệ")
        db.execute("INSERT INTO runs VALUES(?,?)", (token, STAGES[0]))
        db.execute(
            "UPDATE jobs SET batch=?,stage=?,updated=CURRENT_TIMESTAMP WHERE stage='queued'",
            (token, STAGES[0]),
        )
    return token


def available():
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) // 1048576
    return 0


def limit(step):
    threads = len(os.sched_getaffinity(0))
    ceiling = {"images": 4, "voice": 2, "render": 2, "review": 2}.get(step, 4)
    return max(
        1,
        min(
            ceiling,
            threads // (6 if step == "render" else 3),
            available() // (6 if step == "render" else 2),
        ),
    )


def halt(*_):
    raise KeyboardInterrupt


def stop_all(running):
    for proc in running:
        if proc.poll() is None:
            proc.terminate()
    for proc in running:
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def advance(db, token, step):
    row = db.execute("SELECT stage FROM runs WHERE id=?", (token,)).fetchone()
    if not row or row[0] != step:
        raise ValueError("Sai lô hoặc thứ tự bước. Xem ./queue.sh status")
    nxt = (STAGES + ("done",))[STAGES.index(step) + 1]
    jobs = db.execute(
        "SELECT seq,name FROM jobs WHERE batch=? AND stage=? ORDER BY seq",
        (token, step),
    ).fetchall()
    running = {}
    batch_dir = DATA / token
    batch_dir.mkdir(exist_ok=True)
    cap = limit(step)
    wait = list(reversed(jobs))
    print(
        f"{step}: {len(wait)} video, tối đa {cap} tiến trình",
        file=sys.stderr,
        flush=True,
    )
    with ExitStack() as stack:
        if step == "voice" and jobs:
            stack.enter_context(local_service(batch_dir / "tts.log"))
        try:
            while wait or running:
                while wait and len(running) < min(cap, limit(step)):
                    job = wait.pop()
                    payload = batch_dir / (str(job["seq"]) + ".json")
                    write(
                        payload,
                        json.loads(
                            db.execute(
                                "SELECT payload FROM jobs WHERE seq=?", (job["seq"],)
                            ).fetchone()[0]
                        ),
                    )
                    capture = batch_dir / f"{job['seq']}-{step}.log"
                    with capture.open("w") as stream:
                        proc = subprocess.Popen(
                            [sys.executable, str(WORKER), step, str(payload)],
                            stdout=stream,
                            stderr=subprocess.STDOUT,
                            start_new_session=True,
                            text=True,
                        )
                    running[proc] = (job, capture)
                for proc, (job, capture) in list(running.items()):
                    if proc.poll() is None:
                        continue
                    msg = capture.read_text(errors="replace").strip()
                    result = msg.splitlines()[-1] if msg else ""
                    failed = proc.returncode != 0
                    target = "failed" if failed else nxt
                    with db:
                        db.execute(
                            "UPDATE jobs SET stage=?,result=?,error=?,updated=CURRENT_TIMESTAMP WHERE seq=?",
                            (
                                target,
                                None if failed else result,
                                msg[-900:] if failed else None,
                                job["seq"],
                            ),
                        )
                    del running[proc]
                    print(
                        job["name"], target, result[:180], file=sys.stderr, flush=True
                    )
                if running:
                    time.sleep(0.1)
        finally:
            stop_all(running)
    with db:
        db.execute("UPDATE runs SET stage=? WHERE id=?", (nxt, token))
    return report(db, token)


def report(db, token):
    if not db.execute("SELECT 1 FROM runs WHERE id=?", (token,)).fetchone():
        raise ValueError("Không tìm thấy mã lô")

    counts = dict(
        db.execute(
            "SELECT stage,count(*) FROM jobs WHERE batch=? GROUP BY stage", (token,)
        )
    )
    stage = db.execute("SELECT stage FROM runs WHERE id=?", (token,)).fetchone()[0]
    rows = db.execute(
        "SELECT name,result,error FROM jobs WHERE batch=? ORDER BY seq LIMIT 20",
        (token,),
    ).fetchall()
    return dict(batch=token, next=stage, counts=counts, jobs=[dict(r) for r in rows])


def main():
    signal.signal(signal.SIGTERM, halt)
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action", choices=["add", "run", "start", "status", "resume", "retry", *STAGES]
    )
    parser.add_argument("args", nargs="*")
    opt = parser.parse_args()
    os.umask(0o077)
    db = open_db()
    if opt.action == "status":
        for row in db.execute(
            "SELECT seq,name,stage,batch,result,error FROM jobs ORDER BY seq DESC LIMIT 50"
        ):
            print(*[str(v) for v in row if v is not None])
        return
    if opt.action == "add":
        if not opt.args:
            parser.error("Cần đường dẫn job JSON")
        with db:
            db.execute("BEGIN IMMEDIATE")
            paths = []
            for arg in opt.args:
                p = Path(arg)
                paths.extend(
                    sorted([*p.glob("*.json"), *p.glob("*.txt")]) if p.is_dir() else [p]
                )
            print("Đã xếp hàng", sum(enqueue(db, p) for p in paths))
        return
    if opt.action == "retry":
        if len(opt.args) != 1:
            parser.error("retry <seq>")
        with db:
            row = db.execute(
                "SELECT payload FROM jobs WHERE seq=? AND stage='failed'",
                (opt.args[0],),
            ).fetchone()
            if not row:
                parser.error("Chỉ thử lại job lỗi")
            job = Job.model_validate_json(row[0])
            db.execute(
                "INSERT INTO jobs(name,payload,stage) VALUES(?,?,'queued')",
                (job.id, row[0]),
            )
        print("Đã xếp lại", job.id)
        return
    with (OUT / ".pipeline.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            sys.exit("Pipeline khác đang dùng tài nguyên. Thử lại sau.")
        if opt.action in ("start", "run"):
            token = begin(db, opt.action == "start")
        else:
            if len(opt.args) != 1:
                parser.error("Cần mã lô")
            token = opt.args[0]
        if opt.action in STAGES:
            result = advance(db, token, opt.action)
        else:
            result = report(db, token)
            if opt.action != "start":
                while result["next"] != "done":
                    result = advance(db, token, result["next"])
        print(json.dumps(result, ensure_ascii=False))
        if result["next"] == "done" and result["counts"].get("failed"):
            sys.exit("Có job lỗi. Xem ./queue.sh status")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
    except (ValueError, OSError, sqlite3.Error, RuntimeError) as exc:
        sys.exit(str(exc))
