"""Local, durable queue. n8n drives the same stage transitions as the CLI."""

import argparse
from capacity import available, budget, split
import delivery
import json
import layout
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
from speech import live_ports
from video import FRONT

ROOT = FRONT.parent
OUT = FRONT / "output"
DATA = OUT / ".queue"
STAGES = ("script", "brief", "images", "voice", "cache", "render", "review")
WORKER = Path(__file__).with_name("worker.py")


def open_db():
    DATA.mkdir(exist_ok=True, parents=True)
    db = sqlite3.connect(DATA / "queue.sqlite", timeout=60)
    db.row_factory = sqlite3.Row
    db.executescript("""
    PRAGMA journal_mode=WAL;
    PRAGMA synchronous=FULL;
    CREATE TABLE IF NOT EXISTS jobs(
      seq INTEGER PRIMARY KEY, name TEXT NOT NULL, payload TEXT NOT NULL,
      batch TEXT, stage TEXT NOT NULL, result TEXT, error TEXT,
      updated TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE UNIQUE INDEX IF NOT EXISTS live_job ON jobs(name)
      WHERE stage NOT IN ('done','failed');
    CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,stage TEXT NOT NULL);
    """)
    delivery.install(db)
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
    # Only the latest terminal version is eligible for deduplication.
    # A newer failed or changed version must remain eligible for processing.
    latest = db.execute(
        "SELECT stage,payload FROM jobs WHERE name=? ORDER BY seq DESC LIMIT 1",
        (job.id,),
    ).fetchone()
    if latest and latest["stage"] == "done" and latest["payload"] == payload:
        return False
    cur = db.execute(
        "INSERT INTO jobs(name,payload,stage) VALUES(?,?,'queued')", (job.id, payload)
    )
    delivery.seal(db, cur.lastrowid, payload)
    return True


def begin(db, default=False):
    token = uuid.uuid4().hex
    with db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM jobs WHERE stage='queued'").fetchone():
            if not default:
                raise ValueError("Hàng đợi trống")
            open_runs = db.execute("SELECT id FROM runs WHERE stage!='done'").fetchall()
            if len(open_runs) == 1:
                return open_runs[0][0]
            if open_runs:
                raise ValueError("Có nhiều lô dở dang. Dùng resume với đúng mã lô.")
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


def limit(step):
    if step == "render":
        return min(4, max(1, budget(step, available()) // 2))
    if step == "voice":
        return budget(step, available())
    return max(1, min(6, len(os.sched_getaffinity(0)) // 2, available() // 2))


def halt(*_):
    raise KeyboardInterrupt


def stop_all(running):
    for proc in running:
        if proc.poll() is None:
            proc.terminate()
    for proc in running:
        try:
            proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def advance(db, token, step, lock=None):
    row = db.execute("SELECT stage FROM runs WHERE id=?", (token,)).fetchone()
    if row and (*STAGES, "done").index(row[0]) > STAGES.index(step):
        return report(db, token)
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
    cap = min(limit(step), len(jobs))
    total = budget(step, available()) if step in ("voice", "render") else max(cap, 1)
    slots = split(total, cap)
    pending = list(jobs)
    ready_at = {}
    print(
        f"{step}: {len(jobs)} video, tối đa {cap} tiến trình",
        file=sys.stderr,
        flush=True,
    )

    def finish(job, status, result, error, attempt):
        with db:
            delivery.record(db, job["seq"], step, attempt, status, result or error)
            db.execute(
                "UPDATE jobs SET stage=?,result=?,error=?,updated=CURRENT_TIMESTAMP WHERE seq=?",
                (nxt if status == "ack" else status, result, error, job["seq"]),
            )
        print(
            job["name"], status, str(result or error)[:180], file=sys.stderr, flush=True
        )

    with ExitStack() as stack:
        if step == "voice" and jobs:
            ports = live_ports(stack, batch_dir / "tts.log", total)
            slots = [
                ports[i :: min(cap, len(ports))] for i in range(min(cap, len(ports)))
            ]
            if not slots:
                slots = [[]]
        try:
            while pending or running:
                while slots and pending and len(running) < limit(step):
                    job = next(
                        (
                            j
                            for j in pending
                            if ready_at.get(j["seq"], 0) <= time.monotonic()
                        ),
                        None,
                    )
                    if job is None:
                        break
                    pending.remove(job)
                    seq = job["seq"]
                    row = db.execute(
                        "SELECT payload,sha FROM jobs JOIN envelopes USING(seq) WHERE seq=?",
                        (seq,),
                    ).fetchone()
                    old = db.execute(
                        "SELECT attempt FROM delivery WHERE seq=? AND step=?",
                        (seq, step),
                    ).fetchone()
                    attempt = old[0] if old else 0
                    if row is None or delivery.checksum(row[0]) != row[1]:
                        finish(job, "failed", None, "Sai SHA-256 gói đầu vào", attempt)
                        continue
                    payload = batch_dir / f"{seq}.json"
                    write(payload, json.loads(row[0]))
                    result = delivery.recover(payload, step)
                    if result:
                        finish(job, "ack", result, None, attempt)
                        continue
                    slot = slots.pop()
                    if step == "voice" and not slot:
                        slots.append(slot)
                        finish(
                            job, "waiting", None, "Không có máy TTS sẵn sàng", attempt
                        )
                        continue
                    env = os.environ.copy()
                    env["YT_INPUT_SHA"] = delivery.checksum(payload.read_text())
                    if step == "voice":
                        env["YT_SLOT_PORTS"] = ",".join(str(i) for i in slot)
                    if step == "render":
                        env["YT_SLOT_TABS"] = str(len(slot))
                    attempt += 1
                    with db:
                        delivery.record(db, seq, step, attempt, "running")
                    capture = batch_dir / f"{seq}-{step}-{attempt}.log"
                    try:
                        with capture.open("a") as stream:
                            proc = subprocess.Popen(
                                [sys.executable, str(WORKER), step, str(payload)],
                                env=env,
                                stdout=stream,
                                stderr=subprocess.STDOUT,
                                pass_fds=(() if lock is None else (lock.fileno(),)),
                                start_new_session=True,
                                text=True,
                            )
                    except OSError as exc:
                        slots.append(slot)
                        finish(
                            job,
                            "waiting" if delivery.temporary(exc) else "failed",
                            None,
                            str(exc),
                            attempt,
                        )
                        continue
                    running[proc] = (job, capture, slot, attempt, payload)
                for proc, (job, capture, slot, attempt, payload) in list(
                    running.items()
                ):
                    if proc.poll() is None:
                        continue
                    slots.append(slot)
                    del running[proc]
                    result = delivery.recover(payload, step)
                    if result:
                        finish(job, "ack", result, None, attempt)
                        continue
                    msg = (
                        capture.read_text(errors="replace").strip()[-900:]
                        or f"Thiếu biên nhận, mã thoát {proc.returncode}"
                    )
                    transient = proc.returncode in (0, 75, -9, -15, -2, 130, 137, 143)
                    if transient and attempt < 3:
                        ready_at[job["seq"]] = time.monotonic() + 2**attempt
                        with db:
                            delivery.record(
                                db, job["seq"], step, attempt, "backoff", msg
                            )
                        pending.append(job)
                    else:
                        finish(
                            job,
                            "waiting" if transient else "failed",
                            None,
                            msg,
                            attempt,
                        )
                if running or pending:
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
        "SELECT seq,name,stage,result,error FROM jobs WHERE batch=? ORDER BY seq LIMIT 20",
        (token,),
    ).fetchall()
    status = (
        "running"
        if stage != "done"
        else (
            "waiting"
            if counts.get("waiting")
            else "failed"
            if counts.get("failed")
            else "done"
        )
    )
    return dict(
        batch=token,
        next=stage,
        status=status,
        counts=counts,
        jobs=[dict(r) for r in rows],
    )


def interleave(args):
    """One chapter from each input directory per round."""
    groups = []
    for arg in args:
        p = layout.input_path(arg)
        files = sorted([*p.glob("*.json"), *p.glob("*.txt")]) if p.is_dir() else [p]
        if files:
            groups.append(iter(files))
    while groups:
        active = []
        for group in groups:
            path = next(group, None)
            if path is not None:
                yield path
                active.append(group)
        groups = active


def main():
    signal.signal(signal.SIGTERM, halt)
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action",
        choices=[
            "add",
            "run",
            "start",
            "status",
            "inspect",
            "resume",
            "retry",
            *STAGES,
        ],
    )
    parser.add_argument("args", nargs="*")
    opt = parser.parse_args()
    os.umask(0o077)
    db = open_db()
    if opt.action == "inspect":
        if len(opt.args) != 1:
            parser.error("inspect <batch>")
        token = opt.args[0]
        info = report(db, token)
        info["jobs"] = [
            dict(r)
            for r in db.execute(
                "SELECT seq,name,stage,result,error,updated FROM jobs WHERE batch=? ORDER BY seq",
                (token,),
            )
        ]
        info["steps"] = [
            dict(r)
            for r in db.execute(
                "SELECT j.name,d.* FROM delivery d JOIN jobs j USING(seq) WHERE j.batch=? ORDER BY seq,d.updated",
                (token,),
            )
        ]
        print(json.dumps(info, ensure_ascii=False))
        return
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
            paths = interleave(opt.args)
            print("Đã xếp hàng", sum(enqueue(db, p) for p in paths))
        return
    if opt.action == "retry":
        if len(opt.args) != 1:
            parser.error("retry <seq>")
        with db:
            row = db.execute(
                "SELECT payload,sha FROM jobs LEFT JOIN envelopes USING(seq) WHERE seq=? AND stage='failed'",
                (opt.args[0],),
            ).fetchone()
            if not row:
                parser.error("Chỉ thử lại job lỗi")
            if row[1] and delivery.checksum(row[0]) != row[1]:
                raise ValueError("Gói bị thay đổi, cần nạp lại bản gốc")
            job = Job.model_validate_json(row[0])
            cur = db.execute(
                "INSERT INTO jobs(name,payload,stage) VALUES(?,?,'queued')",
                (job.id, row[0]),
            )
            delivery.seal(db, cur.lastrowid, row[0])
        print("Đã xếp lại", job.id)
        return
    with (OUT / ".pipeline.lock").open("a") as lock:
        delivery.acquire(lock)
        if opt.action in ("start", "run"):
            token = begin(db, opt.action == "start")
        else:
            if len(opt.args) != 1:
                parser.error("Cần mã lô")
            token = opt.args[0]
        if opt.action == "resume":
            delivery.resume_waiting(db, token, STAGES)
        if opt.action in STAGES:
            result = advance(db, token, opt.action, lock)
        else:
            result = report(db, token)
            if opt.action != "start":
                while result["next"] != "done":
                    result = advance(db, token, result["next"], lock)
        print(json.dumps(result, ensure_ascii=False))
        if result["next"] == "done" and result["counts"].get("waiting"):
            sys.exit(f"Còn job chờ. Chạy ./queue.sh resume {token}")
        if result["next"] == "done" and result["counts"].get("failed"):
            sys.exit("Có job lỗi. Xem ./queue.sh status")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
    except (ValueError, OSError, sqlite3.Error, RuntimeError) as exc:
        sys.exit(str(exc))
