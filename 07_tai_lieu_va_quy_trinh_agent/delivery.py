"""Durable stage acknowledgments. Only the coordinator writes to SQLite."""

import errno
import fcntl
import hashlib
import json
import sys

from checkpoint import write


class TemporaryFailure(RuntimeError):
    pass


def temporary(exc):
    return isinstance(exc, (TemporaryFailure, TimeoutError, ConnectionError)) or (
        isinstance(exc, OSError)
        and exc.errno
        in {
            errno.EBUSY,
            errno.EAGAIN,
            errno.ENOMEM,
            errno.ETIMEDOUT,
            errno.ENFILE,
            errno.EMFILE,
            errno.ENOSPC,
        }
    )


def acquire(lock):
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print(
            "Đang chờ tiến trình trước trả khóa. Ctrl+C để dừng chờ.",
            file=sys.stderr,
            flush=True,
        )
        fcntl.flock(lock, fcntl.LOCK_EX)


def checksum(payload):
    return hashlib.sha256(payload.encode()).hexdigest()


def install(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS envelopes(seq INTEGER PRIMARY KEY, sha TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS delivery(
      seq INTEGER, step TEXT, attempt INTEGER NOT NULL, status TEXT NOT NULL,
      detail TEXT, updated TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(seq,step));
    """)
    with db:
        for seq, payload in db.execute(
            "SELECT seq,payload FROM jobs WHERE stage NOT IN ('failed','done') AND seq NOT IN (SELECT seq FROM envelopes)"
        ):
            seal(db, seq, payload)


def seal(db, seq, payload):
    db.execute("INSERT OR IGNORE INTO envelopes VALUES(?,?)", (seq, checksum(payload)))


def record(db, seq, step, attempt, status, detail=None):
    db.execute(
        "INSERT OR REPLACE INTO delivery(seq,step,attempt,status,detail) VALUES(?,?,?,?,?)",
        (seq, step, attempt, status, detail),
    )


def identity(path, step):
    return dict(
        batch=path.parent.name,
        seq=int(path.stem),
        step=step,
        sha=checksum(path.read_text()),
    )


def receipt(path, step):
    return path.with_suffix("." + step + ".ack.json")


def confirm(path, step, result):
    body = dict(**identity(path, step), result=result)
    write(
        receipt(path, step),
        dict(body=body, sha=checksum(json.dumps(body, sort_keys=True))),
    )


def recover(path, step):
    ack = receipt(path, step)
    if not ack.exists():
        return None
    try:
        obj = json.loads(ack.read_text())
        body = obj["body"]
        if checksum(json.dumps(body, sort_keys=True)) != obj["sha"]:
            return None
        result = body.pop("result")
        if body == identity(path, step) and isinstance(result, str) and result:
            return result
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
    return None


def resume_waiting(db, token, stages):
    with db:
        rows = db.execute(
            """SELECT j.seq,d.step FROM jobs j JOIN delivery d USING(seq)
            WHERE j.batch=? AND j.stage='waiting' AND d.status='waiting'""",
            (token,),
        ).fetchall()
        if not rows:
            return
        current = db.execute("SELECT stage FROM runs WHERE id=?", (token,)).fetchone()[
            0
        ]
        earliest = min([current] + [r[1] for r in rows], key=(*stages, "done").index)
        for seq, step in rows:
            db.execute("UPDATE jobs SET stage=?,error=NULL WHERE seq=?", (step, seq))
            record(db, seq, step, 0, "resumed")
        db.execute("UPDATE runs SET stage=? WHERE id=?", (earliest, token))
